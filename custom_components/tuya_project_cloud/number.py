"""Number platform for Tuya Project Cloud."""

from __future__ import annotations

import dataclasses
import re
from typing import Any

from homeassistant.components.number import (
    NumberDeviceClass,
    NumberEntity,
    NumberEntityDescription,
    NumberMode,
    RestoreNumber,
)
from homeassistant.const import UnitOfElectricCurrent
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .charger_control import (
    allowed_levels,
    current_setpoint,
    supports_charge_control,
)
from .const import (
    CHARGE_SHADOW_STALE_AFTER,
    CONF_ENABLE_CHARGE_CONTROL,
    DEFAULT_ENABLE_CHARGE_CONTROL,
    LIGHT_CODES,
)
from .coordinator import TuyaProjectCloudCoordinator
from .discovery import DynamicEntityAdder
from .dps import NUMBER_DESCRIPTIONS
from .entity import TuyaProjectCloudEntity, tuya_device_info
from .utils import coerce_float

PARALLEL_UPDATES = 1

# "bright_value" was already reserved for the light platform in v0.2.4. The v2
# variant is only skipped when the light actually uses it; otherwise the number
# entity from v0.2.4 must remain available.
EXCLUDED_CODES = {
    "bright_value",
    "temp_value",
    "temp_set",
    "percent_control",
    "position",
    "fan_speed",
    "windspeed",
}


def _collect_entities(
    entry: Any,
) -> list[TuyaNumber | TuyaChargeCurrentNumber | TuyaChargeTargetNumber]:
    """Collect numbers from integer DPS codes with a range."""
    coordinator = entry.runtime_data
    entities: list[TuyaNumber | TuyaChargeCurrentNumber | TuyaChargeTargetNumber] = []
    charge_control = entry.options.get(
        CONF_ENABLE_CHARGE_CONTROL, DEFAULT_ENABLE_CHARGE_CONTROL
    )
    for device in (coordinator.data or {}).values():
        if charge_control and supports_charge_control(device.shadow):
            entities.append(TuyaChargeCurrentNumber(coordinator, device))
            entities.append(TuyaChargeTargetNumber(coordinator, device))
        codes = set(device.functions) | set(device.status)
        has_light = any(code in LIGHT_CODES for code in codes)
        for code, function in device.functions.items():
            if code in EXCLUDED_CODES:
                continue
            if code == "bright_value_v2" and has_light and "bright_value" not in codes:
                continue
            if function.type != "Integer":
                continue
            values = function.values
            if not isinstance(values, dict):
                continue
            try:
                minimum = float(values["min"])
                maximum = float(values["max"])
                step = float(values.get("step", 1))
            except (KeyError, TypeError, ValueError):
                continue
            if minimum >= maximum or step <= 0:
                continue
            description = NUMBER_DESCRIPTIONS.get(code)
            if description is None and (
                match := re.fullmatch(r"countdown_([2-8])", code)
            ):
                # Keep the original countdown_1 entity untouched; newer channels
                # get a readable indexed name without changing their unique ID.
                description = NumberEntityDescription(
                    key=code,
                    translation_key="dps_countdown",
                    translation_placeholders={"index": match.group(1)},
                )
            if description is None:
                description = NumberEntityDescription(
                    key=code,
                    translation_key="dps_unknown_number",
                    translation_placeholders={"code": code},
                )
            description = dataclasses.replace(
                description,
                native_min_value=minimum,
                native_max_value=maximum,
                native_step=step,
            )
            entities.append(TuyaNumber(coordinator, device, description, code))
    return entities


async def async_setup_entry(
    hass: HomeAssistant,
    entry: Any,
    async_add_entities: AddEntitiesCallback,
) -> None:
    """Set up numbers and add new ones when devices appear later."""
    adder = DynamicEntityAdder(async_add_entities)
    adder.add(_collect_entities(entry))
    adder.register(entry, lambda: _collect_entities(entry))


class TuyaNumber(TuyaProjectCloudEntity, NumberEntity):
    """A number backed by an integer DPS code."""

    @property
    def native_value(self) -> float | None:
        """Return the current value, tolerating unexpected Tuya payloads."""
        return coerce_float(self.dps_value)

    async def async_set_native_value(self, value: float) -> None:
        """Set the value."""
        await self._async_send(int(value))


CHARGE_CURRENT_DESCRIPTION = NumberEntityDescription(
    key="charge_current_control",
    translation_key="charge_current_control",
    device_class=NumberDeviceClass.CURRENT,
    native_unit_of_measurement=UnitOfElectricCurrent.AMPERE,
    mode=NumberMode.SLIDER,
    native_step=1,
)


class TuyaChargeCurrentNumber(
    CoordinatorEntity[TuyaProjectCloudCoordinator], NumberEntity
):
    """Charge-current setpoint of the dé EV Charger, confirmed by readback."""

    _attr_has_entity_name = True
    entity_description = CHARGE_CURRENT_DESCRIPTION

    def __init__(self, coordinator: TuyaProjectCloudCoordinator, device: Any) -> None:
        """Initialize the entity with its own, additive unique ID."""
        super().__init__(coordinator)
        self._device_id = device.id
        self._attr_unique_id = f"{device.id}_shadow_charge_current_control"
        self._attr_device_info = tuya_device_info(device)

    @property
    def _tuya_device(self) -> Any:
        """Return the current device data."""
        return (self.coordinator.data or {}).get(self._device_id)

    @property
    def _levels(self) -> list[int]:
        """Return the currently allowed levels."""
        device = self._tuya_device
        return allowed_levels(device.shadow) if device else []

    @property
    def available(self) -> bool:
        """Require an online device with a freshly read shadow and levels."""
        device = self._tuya_device
        age = self.coordinator.shadow_age(self._device_id)
        return super().available and bool(
            device
            and device.online
            and device.shadow_last_update_success
            and age is not None
            and age <= CHARGE_SHADOW_STALE_AFTER
            and supports_charge_control(device.shadow)
        )

    @property
    def native_min_value(self) -> float:
        """Return the lowest allowed current."""
        return float(min(self._levels, default=6))

    @property
    def native_max_value(self) -> float:
        """Return the highest allowed current."""
        return float(max(self._levels, default=16))

    @property
    def native_value(self) -> float | None:
        """Return the setpoint reported by the device."""
        device = self._tuya_device
        value = current_setpoint(device.shadow) if device else None
        return float(value) if value is not None else None

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        """Expose the discrete levels; requests round down to the next one."""
        return {"allowed_levels": self._levels}

    async def async_set_native_value(self, value: float) -> None:
        """Write the setpoint and wait for the device to report it."""
        await self.coordinator.async_set_charge_current(self._device_id, value)


CHARGE_TARGET_DESCRIPTION = NumberEntityDescription(
    key="charge_current_target",
    translation_key="charge_current_target",
    device_class=NumberDeviceClass.CURRENT,
    native_unit_of_measurement=UnitOfElectricCurrent.AMPERE,
    mode=NumberMode.SLIDER,
    native_step=0.1,
)


class TuyaChargeTargetNumber(
    CoordinatorEntity[TuyaProjectCloudCoordinator], RestoreNumber
):
    """Fine charge-current target, mapped onto the charger's coarse levels.

    With averaging off, a new target is rounded down to the next allowed level
    and written once. With averaging on, the controller alternates between the
    two neighbouring levels so that the time-weighted mean follows the target.
    """

    _attr_has_entity_name = True
    entity_description = CHARGE_TARGET_DESCRIPTION

    def __init__(self, coordinator: TuyaProjectCloudCoordinator, device: Any) -> None:
        """Initialize the entity with its own, additive unique ID."""
        super().__init__(coordinator)
        self._device_id = device.id
        self._attr_unique_id = f"{device.id}_shadow_charge_current_target"
        self._attr_device_info = tuya_device_info(device)

    @property
    def _tuya_device(self) -> Any:
        return (self.coordinator.data or {}).get(self._device_id)

    @property
    def _levels(self) -> list[int]:
        device = self._tuya_device
        return allowed_levels(device.shadow) if device else []

    async def async_added_to_hass(self) -> None:
        """Restore the last target; the controller never writes at start-up."""
        await super().async_added_to_hass()
        last = await self.async_get_last_number_data()
        controller = self.coordinator.charge_controller
        if last is not None and last.native_value is not None:
            controller.set_target(self._device_id, float(last.native_value))

    @property
    def available(self) -> bool:
        """Require an online device with a freshly read shadow and levels."""
        device = self._tuya_device
        age = self.coordinator.shadow_age(self._device_id)
        return super().available and bool(
            device
            and device.online
            and device.shadow_last_update_success
            and age is not None
            and age <= CHARGE_SHADOW_STALE_AFTER
            and supports_charge_control(device.shadow)
        )

    @property
    def native_min_value(self) -> float:
        """Return the lowest allowed current."""
        return float(min(self._levels, default=6))

    @property
    def native_max_value(self) -> float:
        """Return the highest allowed current."""
        return float(max(self._levels, default=16))

    @property
    def native_value(self) -> float | None:
        """Return the stored target, falling back to the device's setpoint."""
        target = self.coordinator.charge_controller.target(self._device_id)
        if target is not None:
            return target
        device = self._tuya_device
        value = current_setpoint(device.shadow) if device else None
        return float(value) if value is not None else None

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        """Expose the controller state so the behaviour is transparent."""
        return self.coordinator.charge_controller.snapshot(self._device_id)

    async def async_set_native_value(self, value: float) -> None:
        """Store the target and, unless averaging is on, write the rounded level."""
        controller = self.coordinator.charge_controller
        controller.set_target(self._device_id, float(value))
        if not controller.enabled(self._device_id):
            await self.coordinator.async_set_charge_current(self._device_id, value)
        self.async_write_ha_state()
