"""Switch platform for Tuya Project Cloud."""

from __future__ import annotations

import dataclasses
from typing import Any

from homeassistant.components.switch import SwitchEntity, SwitchEntityDescription
from homeassistant.const import EntityCategory
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback
from homeassistant.helpers.restore_state import RestoreEntity
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .charger_control import supports_charge_control
from .const import (
    CONF_ENABLE_CHARGE_CONTROL,
    CONF_USE_ENTITY_CATEGORIES,
    DEFAULT_ENABLE_CHARGE_CONTROL,
    DEFAULT_USE_ENTITY_CATEGORIES,
    LIGHT_CODES,
)
from .coordinator import TuyaProjectCloudCoordinator
from .discovery import DynamicEntityAdder
from .dps import (
    CONFIG_SWITCH_CODES,
    DIAGNOSTIC_SWITCH_CODES,
    SWITCH_DESCRIPTIONS,
)
from .entity import TuyaProjectCloudEntity, tuya_device_info

PARALLEL_UPDATES = 1

SWITCH_HINTS = ("switch", "onoff", "power", "enable", "pir_switch", "doorbell_active")


def _collect_entities(entry: Any) -> list[TuyaSwitch | TuyaChargeAveragingSwitch]:
    """Collect switches from writable function codes."""
    coordinator = entry.runtime_data
    entities: list[TuyaSwitch | TuyaChargeAveragingSwitch] = []
    use_categories = bool(
        entry.options.get(CONF_USE_ENTITY_CATEGORIES, DEFAULT_USE_ENTITY_CATEGORIES)
    )
    charge_control = entry.options.get(
        CONF_ENABLE_CHARGE_CONTROL, DEFAULT_ENABLE_CHARGE_CONTROL
    )
    for device in (coordinator.data or {}).values():
        if charge_control and supports_charge_control(device.shadow):
            entities.append(TuyaChargeAveragingSwitch(coordinator, device))
        for code, function in device.functions.items():
            # Keep the established type/name heuristic for backwards
            # compatibility: live devices use Boolean, Enum, Integer and String
            # codes here. Only light codes are excluded to avoid a duplicate
            # control next to the light entity.
            if function.type != "Boolean" and not any(
                hint in code.lower() for hint in SWITCH_HINTS
            ):
                continue
            if code in LIGHT_CODES:
                continue
            if code in {"fan_switch", "fan_speed", "fan_mode", "windspeed"}:
                continue
            description = SWITCH_DESCRIPTIONS.get(code) or SwitchEntityDescription(
                key=code,
                translation_key="dps_unknown_switch",
                translation_placeholders={"code": code},
            )
            if use_categories:
                category = None
                if code in CONFIG_SWITCH_CODES:
                    category = EntityCategory.CONFIG
                elif code in DIAGNOSTIC_SWITCH_CODES:
                    category = EntityCategory.DIAGNOSTIC
                if category is not None:
                    description = dataclasses.replace(
                        description, entity_category=category
                    )
            entities.append(TuyaSwitch(coordinator, device, description, code))
    return entities


async def async_setup_entry(
    hass: HomeAssistant,
    entry: Any,
    async_add_entities: AddEntitiesCallback,
) -> None:
    """Set up switches and add new ones when devices appear later."""
    adder = DynamicEntityAdder(async_add_entities)
    adder.add(_collect_entities(entry))
    adder.register(entry, lambda: _collect_entities(entry))


class TuyaSwitch(TuyaProjectCloudEntity, SwitchEntity):
    """A switch backed by a boolean DPS code."""

    @property
    def is_on(self) -> bool:
        """Return the current state."""
        return bool(self.dps_value)

    async def async_turn_on(self, **kwargs: Any) -> None:
        """Turn the switch on."""
        await self._async_send(True)

    async def async_turn_off(self, **kwargs: Any) -> None:
        """Turn the switch off."""
        await self._async_send(False)


class TuyaChargeAveragingSwitch(
    CoordinatorEntity[TuyaProjectCloudCoordinator], RestoreEntity, SwitchEntity
):
    """Turns time-weighted averaging between charger levels on or off.

    Off by default. It restores its last state but never writes to the charger
    by itself at start-up: the controller waits for fresh, confirmed data.
    """

    _attr_has_entity_name = True
    _attr_translation_key = "charge_averaging"
    entity_description = SwitchEntityDescription(
        key="charge_averaging", translation_key="charge_averaging"
    )

    def __init__(self, coordinator: TuyaProjectCloudCoordinator, device: Any) -> None:
        """Initialize the switch with its own, additive unique ID."""
        super().__init__(coordinator)
        self._device_id = device.id
        self._attr_unique_id = f"{device.id}_shadow_charge_averaging"
        self._attr_device_info = tuya_device_info(device)

    async def async_added_to_hass(self) -> None:
        """Restore the last state without sending anything."""
        await super().async_added_to_hass()
        last = await self.async_get_last_state()
        if last is not None and last.state == "on":
            self.coordinator.charge_controller.set_enabled(self._device_id, True)

    @property
    def is_on(self) -> bool:
        """Return whether averaging is active."""
        return self.coordinator.charge_controller.enabled(self._device_id)

    @property
    def available(self) -> bool:
        """Require an online charger that reports its levels."""
        device = (self.coordinator.data or {}).get(self._device_id)
        return super().available and bool(
            device and device.online and supports_charge_control(device.shadow)
        )

    async def async_turn_on(self, **kwargs: Any) -> None:
        """Start averaging."""
        self.coordinator.charge_controller.set_enabled(self._device_id, True)
        self.async_write_ha_state()

    async def async_turn_off(self, **kwargs: Any) -> None:
        """Stop averaging and hold the last confirmed level."""
        self.coordinator.charge_controller.set_enabled(self._device_id, False)
        self.async_write_ha_state()
