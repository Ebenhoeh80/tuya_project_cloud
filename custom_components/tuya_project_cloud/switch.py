"""Switch platform for Tuya Project Cloud."""

from __future__ import annotations

import dataclasses
from typing import Any

from homeassistant.components.switch import SwitchEntity, SwitchEntityDescription
from homeassistant.const import EntityCategory
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from .const import (
    CONF_USE_ENTITY_CATEGORIES,
    DEFAULT_USE_ENTITY_CATEGORIES,
    LIGHT_CODES,
)
from .discovery import DynamicEntityAdder
from .dps import (
    CONFIG_SWITCH_CODES,
    DIAGNOSTIC_SWITCH_CODES,
    SWITCH_DESCRIPTIONS,
)
from .entity import TuyaProjectCloudEntity

PARALLEL_UPDATES = 1

SWITCH_HINTS = ("switch", "onoff", "power", "enable", "pir_switch", "doorbell_active")


def _collect_entities(entry: Any) -> list[TuyaSwitch]:
    """Collect switches from writable function codes."""
    coordinator = entry.runtime_data
    entities: list[TuyaSwitch] = []
    use_categories = bool(
        entry.options.get(CONF_USE_ENTITY_CATEGORIES, DEFAULT_USE_ENTITY_CATEGORIES)
    )
    for device in (coordinator.data or {}).values():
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
