"""Tests for the averaged charge-current controller (simulated clock)."""

from __future__ import annotations

import itertools
from unittest.mock import AsyncMock, MagicMock

import pytest
from homeassistant.exceptions import HomeAssistantError

from custom_components.tuya_project_cloud.api import TuyaDevice, TuyaShadowProperty
from custom_components.tuya_project_cloud.charge_controller import (
    DITHER_TICK,
    ChargeController,
    ChargeDither,
    is_charging,
    neighbours,
)

LEVELS = [6, 8, 10, 13, 16]


def _simulate(
    target: float,
    *,
    seconds: int,
    start: int = 6,
    charging: bool = True,
    dither: ChargeDither | None = None,
) -> tuple[list[tuple[float, int]], ChargeDither]:
    """Run the pure controller on a fake clock and return (time, level) steps."""
    dither = dither or ChargeDither()
    current = start
    history: list[tuple[float, int]] = []
    now = 1000.0
    for _ in range(int(seconds / DITHER_TICK)):
        want = dither.decide(
            now=now, target=target, current=current, levels=LEVELS, charging=charging
        )
        if want is not None and want != current:
            current = want
            dither.mark_changed(now)
        history.append((now, current))
        now += DITHER_TICK
    return history, dither


def _mean(history: list[tuple[float, int]]) -> float:
    return sum(level for _, level in history) / len(history)


def test_neighbours_and_clamping() -> None:
    assert neighbours(11.5, LEVELS) == (10, 13)
    assert neighbours(10, LEVELS) == (10, 10)
    assert neighbours(3, LEVELS) == (6, 6)
    assert neighbours(40, LEVELS) == (16, 16)


@pytest.mark.parametrize("target", [6.9, 9.0, 11.5, 14.5])
def test_time_weighted_mean_follows_the_target(target: float) -> None:
    history, _ = _simulate(target, seconds=3 * 3600)
    assert abs(_mean(history[40:]) - target) < 0.25
    assert {level for _, level in history[40:]} <= set(neighbours(target, LEVELS))


def test_levels_change_no_faster_than_the_minimum_dwell() -> None:
    history, dither = _simulate(11.5, seconds=2 * 3600)
    changes = [
        t
        for (t, level), (_, prev) in zip(history[1:], history, strict=False)
        if level != prev
    ]
    gaps = [b - a for a, b in itertools.pairwise(changes)]
    assert gaps
    assert min(gaps) >= dither.min_dwell


def test_target_on_a_level_stays_there_without_switching() -> None:
    history, _ = _simulate(10.0, seconds=1800, start=10)
    assert {level for _, level in history} == {10}


def test_dead_band_near_a_level_never_flaps() -> None:
    history, _ = _simulate(10.1, seconds=3600, start=10)
    assert {level for _, level in history} == {10}


def test_lowering_the_target_steps_down_immediately() -> None:
    dither = ChargeDither()
    dither.mark_changed(1000.0)
    want = dither.decide(
        now=1001.0, target=7.0, current=16, levels=LEVELS, charging=True
    )
    assert want == 8


def test_no_credit_and_no_write_while_not_charging() -> None:
    history, dither = _simulate(11.5, seconds=900, charging=False)
    assert {level for _, level in history} == {6}
    assert dither.credit == 0.0
    assert dither.status == "waiting_for_charge"


def test_target_below_the_lowest_level_is_clamped_to_it() -> None:
    history, _ = _simulate(2.0, seconds=900, start=6)
    assert {level for _, level in history} == {6}


def test_credit_is_bounded() -> None:
    _, dither = _simulate(15.9, seconds=3600, start=6)
    assert abs(dither.credit) <= (16 - 13) * dither.min_dwell * 1.5 + 1e-6


def test_is_charging_reads_the_work_state() -> None:
    def shadow(value):
        return {"x_work_state": TuyaShadowProperty("x_work_state", value, 101, 1)}

    assert is_charging(shadow(300)) is True
    assert is_charging(shadow("300")) is True
    assert is_charging(shadow(101)) is False
    assert is_charging({}) is False


def _shadow(current: int = 6, state: int = 300) -> dict:
    return {
        "x_charge_current": TuyaShadowProperty("x_charge_current", current, 150, 1),
        "x_adjust_current": TuyaShadowProperty(
            "x_adjust_current", "[6, 8, 10, 13, 16]", 107, 1
        ),
        "x_max_current_cfg": TuyaShadowProperty("x_max_current_cfg", 16, 152, 1),
        "x_work_state": TuyaShadowProperty("x_work_state", state, 101, 1),
    }


def _controller(shadow: dict, *, online: bool = True, age: float | None = 5.0):
    device = TuyaDevice(
        id="chg1",
        name="Charger",
        category="dj",
        product_id="p",
        online=online,
        last_update_success=False,
        shadow=shadow,
        shadow_last_update_success=True,
    )
    coordinator = MagicMock()
    coordinator.data = {"chg1": device}
    coordinator.shadow_age.return_value = age
    coordinator.charge_lock_busy = False
    coordinator.async_set_charge_current = AsyncMock()
    return ChargeController(coordinator), coordinator


@pytest.mark.asyncio
async def test_controller_writes_only_levels_through_the_safe_path() -> None:
    controller, coordinator = _controller(_shadow(6))
    controller.set_target("chg1", 7.9)
    controller.set_enabled("chg1", True)
    for _ in range(40):
        await controller.async_tick()
        if coordinator.async_set_charge_current.await_count:
            break
        controller._states["chg1"].dither.last_tick -= DITHER_TICK
        controller._states["chg1"].dither.credit += 80
    calls = coordinator.async_set_charge_current.await_args_list
    assert calls
    assert all(call.args[1] in (6.0, 8.0) for call in calls)


@pytest.mark.asyncio
@pytest.mark.parametrize(("online", "age"), [(False, 5.0), (True, None), (True, 999.0)])
async def test_controller_holds_when_offline_or_stale(online, age) -> None:
    controller, coordinator = _controller(_shadow(6), online=online, age=age)
    controller.set_target("chg1", 11.5)
    controller.set_enabled("chg1", True)
    await controller.async_tick()
    coordinator.async_set_charge_current.assert_not_awaited()


@pytest.mark.asyncio
async def test_controller_skips_a_busy_lock_and_a_disabled_state() -> None:
    controller, coordinator = _controller(_shadow(6))
    controller.set_target("chg1", 11.5)
    await controller.async_tick()
    coordinator.async_set_charge_current.assert_not_awaited()
    controller.set_enabled("chg1", True)
    coordinator.charge_lock_busy = True
    await controller.async_tick()
    coordinator.async_set_charge_current.assert_not_awaited()


@pytest.mark.asyncio
async def test_failures_back_off_instead_of_retrying() -> None:
    controller, coordinator = _controller(_shadow(16, state=300))
    coordinator.async_set_charge_current = AsyncMock(
        side_effect=HomeAssistantError("boom")
    )
    controller.set_target("chg1", 7.0)
    controller.set_enabled("chg1", True)
    await controller.async_tick()
    await controller.async_tick()
    assert coordinator.async_set_charge_current.await_count == 1
    snapshot = controller.snapshot("chg1")
    assert snapshot["failures"] == 1
    assert snapshot["last_error"] == "HomeAssistantError"


def test_enabling_adopts_the_current_setpoint_and_snapshot_is_transparent() -> None:
    controller, _ = _controller(_shadow(10))
    controller.set_enabled("chg1", True)
    assert controller.target("chg1") == 10.0
    controller.set_target("chg1", 11.5)
    snapshot = controller.snapshot("chg1")
    assert snapshot["lower_level"] == 10
    assert snapshot["upper_level"] == 13
    assert snapshot["upper_share"] == 0.5
    assert snapshot["current_level"] == 10
    assert snapshot["averaging"] is True


@pytest.mark.asyncio
async def test_target_entity_rounds_down_when_averaging_is_off() -> None:
    from custom_components.tuya_project_cloud.number import TuyaChargeTargetNumber

    controller, coordinator = _controller(_shadow(16))
    coordinator.charge_controller = controller
    entity = TuyaChargeTargetNumber(coordinator, coordinator.data["chg1"])
    entity.async_write_ha_state = MagicMock()
    assert entity.unique_id == "chg1_shadow_charge_current_target"
    assert entity.native_step == 0.1
    assert entity.native_value == 16.0

    await entity.async_set_native_value(11.5)
    coordinator.async_set_charge_current.assert_awaited_once_with("chg1", 11.5)
    assert entity.native_value == 11.5


@pytest.mark.asyncio
async def test_target_entity_only_stores_the_target_while_averaging() -> None:
    from custom_components.tuya_project_cloud.number import TuyaChargeTargetNumber

    controller, coordinator = _controller(_shadow(16))
    coordinator.charge_controller = controller
    controller.set_enabled("chg1", True)
    entity = TuyaChargeTargetNumber(coordinator, coordinator.data["chg1"])
    entity.async_write_ha_state = MagicMock()
    await entity.async_set_native_value(11.5)
    coordinator.async_set_charge_current.assert_not_awaited()
    assert controller.target("chg1") == 11.5
    assert entity.extra_state_attributes["averaging"] is True


@pytest.mark.asyncio
async def test_averaging_switch_is_additive_and_defaults_to_off() -> None:
    from custom_components.tuya_project_cloud.switch import (
        TuyaChargeAveragingSwitch,
    )

    controller, coordinator = _controller(_shadow(16))
    coordinator.charge_controller = controller
    switch = TuyaChargeAveragingSwitch(coordinator, coordinator.data["chg1"])
    switch.async_write_ha_state = MagicMock()
    assert switch.unique_id == "chg1_shadow_charge_averaging"
    assert switch.is_on is False
    await switch.async_turn_on()
    assert switch.is_on is True
    coordinator.async_set_charge_current.assert_not_awaited()
    await switch.async_turn_off()
    assert switch.is_on is False
