"""Averaged charge-current target for the dé EV Charger.

The charger only accepts the levels it reports (for example 6, 8, 10, 13 and
16 A). To approximate a finer target, :class:`ChargeDither` alternates between
the two neighbouring levels so that the time-weighted mean current follows the
target. It is an error-diffusion (sigma-delta) scheme working in amperes, so it
needs no fixed time window and survives target changes.

Safety rules that never bend:

* the only write path is ``coordinator.async_set_charge_current`` with a level
  taken from the device's own list, so the installation limit and the single
  written code are enforced there;
* a level change needs a minimum dwell time, except stepping *down* to a level
  that is above the target's upper neighbour;
* nothing is written while the data is stale, the device is offline or the
  charge is not running;
* failures back off instead of retrying blindly, and the last confirmed level
  is held.
"""

from __future__ import annotations

import logging
import time
from dataclasses import dataclass, field
from typing import Any, Protocol

from homeassistant.exceptions import HomeAssistantError

from .api import TuyaDevice
from .charger_control import (
    allowed_levels,
    current_setpoint,
    supports_charge_control,
)
from .const import CHARGE_SHADOW_STALE_AFTER
from .utils import coerce_float, redact_identifier


class _CoordinatorProtocol(Protocol):
    """Subset of the coordinator that the charge controller uses."""

    data: dict[str, TuyaDevice] | None

    def shadow_age(self, device_id: str) -> float | None:
        pass

    @property
    def charge_lock_busy(self) -> bool:
        pass

    async def async_set_charge_current(self, device_id: str, requested: float) -> int:
        pass


_LOGGER = logging.getLogger(__name__)

DITHER_TICK = 15.0
DITHER_MIN_DWELL = 90.0
DITHER_HYSTERESIS = 0.15
DITHER_STALE_AFTER = CHARGE_SHADOW_STALE_AFTER
DITHER_BACKOFF_BASE = 60.0
DITHER_BACKOFF_MAX = 300.0
WORK_STATE_CODE = "x_work_state"
WORK_STATE_CHARGING = 300


def is_charging(shadow: dict[str, Any]) -> bool:
    """Return whether the charger reports an active charge."""
    prop = shadow.get(WORK_STATE_CODE)
    value = getattr(prop, "value", None) if prop is not None else None
    number = coerce_float(value)
    return number is not None and int(number) == WORK_STATE_CHARGING


def neighbours(target: float, levels: list[int]) -> tuple[int, int]:
    """Return the lower and upper allowed level around a target."""
    clamped = min(max(target, levels[0]), levels[-1])
    lower = max(level for level in levels if level <= clamped)
    upper = min(level for level in levels if level >= clamped)
    return lower, upper


@dataclass(slots=True)
class ChargeDither:
    """Pure, clock-injected dithering decision."""

    min_dwell: float = DITHER_MIN_DWELL
    hysteresis: float = DITHER_HYSTERESIS
    credit: float = 0.0
    last_tick: float | None = None
    last_change: float | None = None
    status: str = "idle"

    def reset(self) -> None:
        """Forget accumulated credit, for example after an interruption."""
        self.credit = 0.0
        self.last_tick = None

    def mark_changed(self, now: float) -> None:
        """Record a confirmed level change."""
        self.last_change = now

    def dwell_remaining(self, now: float) -> float:
        """Return the seconds until the next upward change is allowed."""
        if self.last_change is None:
            return 0.0
        return max(0.0, self.min_dwell - (now - self.last_change))

    def decide(
        self,
        *,
        now: float,
        target: float,
        current: int,
        levels: list[int],
        charging: bool,
    ) -> int | None:
        """Return the level to write now, or None to hold the current one."""
        lower, upper = neighbours(target, levels)
        clamped = min(max(target, levels[0]), levels[-1])
        dt = 0.0
        if self.last_tick is not None:
            dt = min(max(now - self.last_tick, 0.0), 2 * DITHER_TICK)
        self.last_tick = now

        if not charging:
            # No energy flows, so credit would only wind up.
            self.credit = 0.0
            self.status = "waiting_for_charge"
            return None

        span = upper - lower
        if span > 0:
            limit = span * self.min_dwell * 1.5
            self.credit = max(
                -limit, min(limit, self.credit + (clamped - current) * dt)
            )

        if current > upper:
            # Target was lowered: stepping down is always allowed at once.
            self.status = "stepping_down"
            return upper
        if span == 0:
            self.credit = 0.0
            if current == lower:
                self.status = "on_level"
                return None
            return self._guarded(now, lower)
        if clamped - lower <= self.hysteresis:
            self.status = "on_level"
            return None if current == lower else self._guarded(now, lower)
        if upper - clamped <= self.hysteresis:
            self.status = "on_level"
            return None if current == upper else self._guarded(now, upper)

        threshold = span * self.min_dwell / 2
        if current <= lower and self.credit >= threshold:
            return self._guarded(now, upper)
        if current >= upper and self.credit <= -threshold:
            return self._guarded(now, lower)
        if current < lower:
            return self._guarded(now, lower)
        self.status = "averaging"
        return None

    def _guarded(self, now: float, want: int) -> int | None:
        """Apply the minimum dwell to a level change."""
        if self.dwell_remaining(now) > 0:
            self.status = "dwelling"
            return None
        self.status = "averaging"
        return want


@dataclass(slots=True)
class _DeviceState:
    """Controller state of one charger."""

    target: float | None = None
    enabled: bool = False
    dither: ChargeDither = field(default_factory=ChargeDither)
    failures: int = 0
    backoff_until: float = 0.0
    last_error: str | None = None
    status: str = "off"


class ChargeController:
    """Owns the averaged target and enabled flag of every charger."""

    def __init__(self, coordinator: _CoordinatorProtocol) -> None:
        """Initialize with no active device."""
        self.coordinator = coordinator
        self._states: dict[str, _DeviceState] = {}

    def _state(self, device_id: str) -> _DeviceState:
        return self._states.setdefault(device_id, _DeviceState())

    def target(self, device_id: str) -> float | None:
        """Return the stored target current."""
        return self._state(device_id).target

    def enabled(self, device_id: str) -> bool:
        """Return whether averaging is on for this charger."""
        return self._state(device_id).enabled

    def set_target(self, device_id: str, value: float | None) -> None:
        """Store a target; it never writes by itself."""
        self._state(device_id).target = value

    def set_enabled(self, device_id: str, enabled: bool) -> None:
        """Turn averaging on or off and reset its accumulated credit."""
        state = self._state(device_id)
        state.enabled = enabled
        state.dither.reset()
        state.failures = 0
        state.backoff_until = 0.0
        state.status = "starting" if enabled else "off"
        if enabled and state.target is None:
            device = (self.coordinator.data or {}).get(device_id)
            state.target = (
                float(current_setpoint(device.shadow) or 0) if device else None
            ) or None

    def snapshot(self, device_id: str) -> dict[str, Any]:
        """Return transparent, non-secret controller attributes."""
        state = self._state(device_id)
        now = time.monotonic()
        device = (self.coordinator.data or {}).get(device_id)
        levels = allowed_levels(device.shadow) if device else []
        current = current_setpoint(device.shadow) if device else None
        data: dict[str, Any] = {
            "averaging": state.enabled,
            "controller_state": state.dither.status if state.enabled else "off",
            "credit_as": round(state.dither.credit, 1),
            "dwell_remaining_s": round(state.dither.dwell_remaining(now)),
            "failures": state.failures,
        }
        if state.last_error:
            data["last_error"] = state.last_error
        if levels and state.target is not None:
            lower, upper = neighbours(state.target, levels)
            data["lower_level"] = lower
            data["upper_level"] = upper
            data["upper_share"] = (
                round(
                    (min(max(state.target, lower), upper) - lower) / (upper - lower), 2
                )
                if upper > lower
                else 0.0
            )
        if current is not None:
            data["current_level"] = current
        return data

    async def async_tick(self, _now: Any = None) -> None:
        """Run one control step for every charger with averaging enabled."""
        for device_id, state in list(self._states.items()):
            if state.enabled and state.target is not None:
                await self._async_step(device_id, state)

    async def _async_step(self, device_id: str, state: _DeviceState) -> None:
        coordinator = self.coordinator
        device = (coordinator.data or {}).get(device_id)
        age = coordinator.shadow_age(device_id)
        if (
            device is None
            or not device.online
            or not device.shadow_last_update_success
            or not supports_charge_control(device.shadow)
            or age is None
            or age > DITHER_STALE_AFTER
        ):
            state.dither.reset()
            state.dither.status = "holding_stale"
            return
        if coordinator.charge_lock_busy:
            return
        current = current_setpoint(device.shadow)
        if current is None:
            return
        now = time.monotonic()
        want = state.dither.decide(
            now=now,
            target=state.target,
            current=current,
            levels=allowed_levels(device.shadow),
            charging=is_charging(device.shadow),
        )
        if want is None or want == current or now < state.backoff_until:
            return
        try:
            await coordinator.async_set_charge_current(device_id, float(want))
        except HomeAssistantError as err:
            state.failures += 1
            delay = min(
                DITHER_BACKOFF_MAX, DITHER_BACKOFF_BASE * 2 ** (state.failures - 1)
            )
            state.backoff_until = time.monotonic() + delay
            state.last_error = type(err).__name__
            state.dither.status = "backoff"
            _LOGGER.debug(
                "Averaged charge step failed for %s (%s), backing off %.0f s",
                redact_identifier(device_id),
                state.last_error,
                delay,
            )
            return
        state.failures = 0
        state.last_error = None
        state.dither.mark_changed(time.monotonic())
        _LOGGER.debug(
            "Averaged charge step for %s: %s A -> %s A (credit %.0f As)",
            redact_identifier(device_id),
            current,
            want,
            state.dither.credit,
        )
