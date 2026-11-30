"""Sensor platform for Tuya Project Cloud."""

from __future__ import annotations

from dataclasses import replace
from typing import Any

from homeassistant.components.sensor import (
    SensorDeviceClass,
    SensorEntity,
    SensorEntityDescription,
)
from homeassistant.const import EntityCategory, UnitOfTemperature
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .api import TuyaDevice, TuyaFunction
from .const import CONF_NORMALIZE_UNITS, DEFAULT_NORMALIZE_UNITS
from .coordinator import TuyaProjectCloudCoordinator
from .device_description import describe_device, device_attributes
from .discovery import DynamicEntityAdder
from .dps import SENSOR_DESCRIPTIONS
from .entity import (
    TuyaProjectCloudEntity,
    TuyaShadowEntity,
    tuya_device_info,
)
from .interpret import (
    PRIMARY_MEASUREMENT_CLASSES,
    DpsSensorInterpretation,
    interpretation_for,
    interpreted_value,
)
from .shadow import CHARGER_SHADOW_SENSORS

PARALLEL_UPDATES = 0

SENSOR_HINTS = (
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


def _collect_entities(
    coordinator: TuyaProjectCloudCoordinator, entry: Any
) -> list[SensorEntity]:
    """Collect all sensor entities currently justified by coordinator data."""
    entities: list[SensorEntity] = []
    extended = bool(entry.options.get(CONF_NORMALIZE_UNITS, DEFAULT_NORMALIZE_UNITS))
    for device in (coordinator.data or {}).values():
        entities.append(TuyaDeviceTypeSensor(coordinator, device))
        for code in device.status:
            if code in device.functions:
                continue
            definition = device.specifications.get(code)
            if code not in SENSOR_DESCRIPTIONS and not any(
                hint in code.lower() for hint in SENSOR_HINTS
            ):
                continue
            description = SENSOR_DESCRIPTIONS.get(code) or SensorEntityDescription(
                key=code,
                translation_key="dps_unknown_sensor",
                translation_placeholders={"code": code},
                entity_category=EntityCategory.DIAGNOSTIC,
            )
            interpretation = interpretation_for(code, definition, extended=extended)
            if interpretation is not None:
                native_unit = interpretation.native_unit
                # The device reports its display unit in temp_unit_convert.
                if (
                    interpretation.device_class is SensorDeviceClass.TEMPERATURE
                    and str(device.status.get("temp_unit_convert", "")).lower() == "f"
                ):
                    native_unit = UnitOfTemperature.FAHRENHEIT
                description = replace(
                    description,
                    translation_key=interpretation.translation_key,
                    device_class=interpretation.device_class,
                    native_unit_of_measurement=native_unit,
                    suggested_unit_of_measurement=interpretation.suggested_unit,
                    state_class=interpretation.state_class,
                    suggested_display_precision=interpretation.precision,
                    entity_category=(
                        None
                        if interpretation.device_class in PRIMARY_MEASUREMENT_CLASSES
                        else description.entity_category
                    ),
                )
            entities.append(
                TuyaSensor(
                    coordinator,
                    device,
                    description,
                    code,
                    definition=definition,
                    interpretation=interpretation,
                )
            )
        for description in CHARGER_SHADOW_SENSORS:
            if description.code in device.shadow:
                entities.append(TuyaShadowSensor(coordinator, device, description))
    return entities


async def async_setup_entry(
    hass: HomeAssistant,
    entry: Any,
    async_add_entities: AddEntitiesCallback,
) -> None:
    """Set up sensors and add new ones when devices appear later."""
    coordinator = entry.runtime_data
    adder = DynamicEntityAdder(async_add_entities)
    adder.add(_collect_entities(coordinator, entry))
    adder.register(entry, lambda: _collect_entities(coordinator, entry))


class TuyaDeviceTypeSensor(
    CoordinatorEntity[TuyaProjectCloudCoordinator], SensorEntity
):
    """A diagnostic sensor describing what kind of Tuya device this is."""

    _attr_has_entity_name = True
    _attr_entity_category = EntityCategory.DIAGNOSTIC
    _attr_translation_key = "device_type"

    def __init__(
        self, coordinator: TuyaProjectCloudCoordinator, device: TuyaDevice
    ) -> None:
        """Initialize the device-type sensor without changing existing IDs."""
        super().__init__(coordinator)
        self.entity_description = SensorEntityDescription(
            key="device_type",
            translation_key="device_type",
            entity_category=EntityCategory.DIAGNOSTIC,
        )
        self._device = device
        self._device_id = device.id
        self._attr_unique_id = f"{device.id}_device_type"
        self._attr_device_info = tuya_device_info(device)

    @property
    def _current_device(self) -> TuyaDevice:
        """Return the latest coordinator data for this device."""
        return self.coordinator.data.get(self._device_id, self._device)

    @property
    def available(self) -> bool:
        """Static metadata stays available even when the device is offline."""
        return self._device_id in (self.coordinator.data or {})

    @property
    def native_value(self) -> str:
        """Return a readable device description."""
        language = self.coordinator.hass.config.language
        return describe_device(self._current_device, language)

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        """Expose category and product metadata without credentials or IDs."""
        language = self.coordinator.hass.config.language
        return device_attributes(self._current_device, language)


class TuyaSensor(TuyaProjectCloudEntity, SensorEntity):
    """A sensor backed by a read-only DPS code."""

    def __init__(
        self,
        coordinator: Any,
        device: Any,
        description: SensorEntityDescription,
        dps_code: str,
        *,
        definition: TuyaFunction | None = None,
        interpretation: DpsSensorInterpretation | None = None,
    ) -> None:
        """Initialize a DPS sensor with its setup-time interpretation."""
        super().__init__(coordinator, device, description, dps_code)
        self._definition = definition
        self._interpretation = interpretation

    @property
    def native_value(self) -> Any:
        """Return the value using the interpretation chosen at setup."""
        return interpreted_value(self.dps_value, self._definition, self._interpretation)


class TuyaShadowSensor(TuyaShadowEntity, SensorEntity):
    """A sensor backed by an IoT Core thing shadow property."""

    @property
    def native_value(self) -> Any:
        """Return the scaled shadow value."""
        return self.shadow_sensor_value
