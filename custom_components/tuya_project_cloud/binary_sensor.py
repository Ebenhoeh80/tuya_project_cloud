"""Binary sensor platform for Boolean status datapoints."""

from __future__ import annotations

from typing import Any

from homeassistant.components.binary_sensor import (
    BinarySensorDeviceClass,
    BinarySensorEntity,
    BinarySensorEntityDescription,
)
from homeassistant.const import EntityCategory
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .api import TuyaDevice
from .coordinator import TuyaProjectCloudCoordinator
from .discovery import DynamicEntityAdder
from .dps import SENSOR_DESCRIPTIONS
from .entity import TuyaProjectCloudEntity, tuya_device_info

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


def _collect_entities(entry: Any) -> list[BinarySensorEntity]:
    """Collect read-only Boolean status DPs without platform duplicates."""
    coordinator = entry.runtime_data
    entities: list[BinarySensorEntity] = []
    for device in (coordinator.data or {}).values():
        entities.append(TuyaConnectivitySensor(coordinator, device))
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


class TuyaConnectivitySensor(
    CoordinatorEntity[TuyaProjectCloudCoordinator], BinarySensorEntity
):
    """A diagnostic sensor showing whether the cloud reports the device online.

    Unlike the DPS entities this stays available while the device is offline,
    so the registry keeps a state of ``off`` instead of ``unavailable`` and the
    history shows when the device dropped out.
    """

    _attr_has_entity_name = True
    _attr_device_class = BinarySensorDeviceClass.CONNECTIVITY
    _attr_entity_category = EntityCategory.DIAGNOSTIC
    _attr_translation_key = "connectivity"
    _attr_unique_id: str

    def __init__(
        self, coordinator: TuyaProjectCloudCoordinator, device: TuyaDevice
    ) -> None:
        """Initialize the connectivity sensor without touching existing IDs."""
        super().__init__(coordinator)
        self.entity_description = BinarySensorEntityDescription(
            key="connectivity",
            translation_key="connectivity",
            device_class=BinarySensorDeviceClass.CONNECTIVITY,
            entity_category=EntityCategory.DIAGNOSTIC,
        )
        self._device = device
        self._device_id = device.id
        self._attr_unique_id = f"{device.id}_connectivity"
        self._attr_device_info = tuya_device_info(device)

    @property
    def available(self) -> bool:
        """Stay available whenever the coordinator still reports the device."""
        return super().available and self._device_id in (self.coordinator.data or {})

    @property
    def is_on(self) -> bool:
        """Return the cloud's online flag for this device."""
        device = (self.coordinator.data or {}).get(self._device_id, self._device)
        return bool(device.online)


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
