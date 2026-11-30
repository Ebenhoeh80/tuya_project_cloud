"""Select platform for writable Tuya enum datapoints."""

from __future__ import annotations

import json
from typing import Any

from homeassistant.components.select import SelectEntity, SelectEntityDescription
from homeassistant.const import EntityCategory
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from .discovery import DynamicEntityAdder
from .entity import TuyaProjectCloudEntity

PARALLEL_UPDATES = 1

# Writable enum datapoints found by the 2026-11-30 API scan. Only codes the
# device itself advertises as an Enum function become entities; the options
# always come from the device, never from this table.
SELECT_DESCRIPTIONS: dict[str, SelectEntityDescription] = {
    code: SelectEntityDescription(
        key=code,
        translation_key=translation_key,
        entity_category=EntityCategory.CONFIG,
    )
    for code, translation_key in (
        ("relay_status", "power_on_behavior"),
        ("light_mode", "light_mode"),
        ("record_mode", "record_mode"),
        ("motion_sensitivity", "motion_sensitivity"),
        ("basic_nightvision", "night_vision"),
        ("cruise_mode", "cruise_mode"),
        ("chime_ring_tune", "chime_tune"),
    )
}


def enum_options(values: Any) -> list[str]:
    """Return the option list of an enum specification, tolerating JSON text."""
    if isinstance(values, str):
        try:
            values = json.loads(values)
        except ValueError:
            return []
    if not isinstance(values, dict):
        return []
    options = values.get("range")
    if not isinstance(options, list):
        return []
    return [str(option) for option in options if isinstance(option, (str, int))]


def _collect_entities(entry: Any) -> list[TuyaSelect]:
    """Collect selects for advertised enum functions with at least two options."""
    coordinator = entry.runtime_data
    entities: list[TuyaSelect] = []
    for device in (coordinator.data or {}).values():
        for code, description in SELECT_DESCRIPTIONS.items():
            function = device.functions.get(code)
            if function is None or function.type.lower() != "enum":
                continue
            if len(enum_options(function.values)) < 2:
                continue
            entities.append(TuyaSelect(coordinator, device, description, code))
    return entities


async def async_setup_entry(
    hass: HomeAssistant,
    entry: Any,
    async_add_entities: AddEntitiesCallback,
) -> None:
    """Set up selects and add new ones when devices appear later."""
    adder = DynamicEntityAdder(async_add_entities)
    adder.add(_collect_entities(entry))
    adder.register(entry, lambda: _collect_entities(entry))


class TuyaSelect(TuyaProjectCloudEntity, SelectEntity):
    """A select backed by a writable enum datapoint."""

    @property
    def options(self) -> list[str]:
        """Return the options the device currently advertises."""
        device = self._tuya_device
        function = device.functions.get(self._dps_code) if device else None
        return enum_options(function.values) if function else []

    @property
    def current_option(self) -> str | None:
        """Return the reported option, or None for an unknown value."""
        value = self.dps_value
        if value is None or isinstance(value, bool):
            return None
        option = str(value)
        return option if option in self.options else None

    async def async_select_option(self, option: str) -> None:
        """Send the chosen option; the device only ever gets an advertised one."""
        if option not in self.options:
            raise ValueError(f"Option {option} is not offered by the device")
        await self._async_send(option)
