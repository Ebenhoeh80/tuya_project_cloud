"""Binary sensor platform for Boolean status datapoints."""

from __future__ import annotations

from typing import Any

from homeassistant.components.binary_sensor import (
    BinarySensorEntity,
    BinarySensorEntityDescription,
)
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from .discovery import DynamicEntityAdder
from .dps import SENSOR_DESCRIPTIONS
from .entity import TuyaProjectCloudEntity

PARALLEL_UPDATES = 0

_SENSOR_HINTS = (
    "battery",
    "temperature",
    "humidity",
    "power",
    "energy",
    "pm25",
    "pm10",
    "co2",
    "signal",
    "status",
)
_SWITCH_HINTS = (
    "switch",
    "onoff",
    "power",
    "enable",
    "pir_switch",
    "doorbell_active",
)


def _collect_entities(entry: Any) -> list[TuyaBooleanStatusSensor]:
    """Collect read-only Boolean status DPs without platform duplicates."""
    coordinator = entry.runtime_data
    entities: list[TuyaBooleanStatusSensor] = []
    for device in (coordinator.data or {}).values():
        for code, specification in device.specifications.items():
            if not specification.is_status_spec:
                continue
            if specification.type.lower() != "boolean":
                continue
            if code not in device.status:
                continue
            if code in device.functions:
                continue
            lower = code.lower()
            if code in SENSOR_DESCRIPTIONS or any(
                hint in lower for hint in _SENSOR_HINTS
            ):
                continue
            if any(hint in lower for hint in _SWITCH_HINTS):
                continue
            entities.append(
                TuyaBooleanStatusSensor(
                    coordinator,
                    device,
                    BinarySensorEntityDescription(
                        key=code,
                        translation_key="dps_unknown_binary",
                        translation_placeholders={"code": code},
                    ),
                    code,
                )
            )
    return entities


async def async_setup_entry(
    hass: HomeAssistant,
    entry: Any,
    async_add_entities: AddEntitiesCallback,
) -> None:
    """Set up read-only Boolean status sensors."""
    adder = DynamicEntityAdder(async_add_entities)
    adder.add(_collect_entities(entry))
    adder.register(entry, lambda: _collect_entities(entry))


class TuyaBooleanStatusSensor(TuyaProjectCloudEntity, BinarySensorEntity):
    """A read-only Boolean DPS status sensor."""

    @property
    def is_on(self) -> bool:
        """Return the Boolean status value."""
        value = self.dps_value
        if isinstance(value, bool):
            return value
        if isinstance(value, str):
            return value.lower() in ("true", "on", "1")
        return value == 1
