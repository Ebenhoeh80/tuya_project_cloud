"""Climate platform for Tuya Project Cloud."""

from __future__ import annotations

from typing import Any

from homeassistant.components.climate import (
    ClimateEntity,
    ClimateEntityDescription,
    ClimateEntityFeature,
    HVACMode,
)
from homeassistant.const import UnitOfTemperature
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from .discovery import DynamicEntityAdder
from .dps import enum_options, validated_integer_range
from .entity import TuyaProjectCloudEntity
from .utils import coerce_float

PARALLEL_UPDATES = 1

CLIMATE_CATEGORIES = {"kt", "ykq", "hvac"}
MODE_VALUES = {
    "auto": HVACMode.AUTO,
    "cool": HVACMode.COOL,
    "heat": HVACMode.HEAT,
    "dry": HVACMode.DRY,
    "fan": HVACMode.FAN_ONLY,
    "off": HVACMode.OFF,
}


def _collect_entities(entry: Any) -> list[TuyaClimate]:
    """Collect climate entities from DPS codes."""
    coordinator = entry.runtime_data
    entities: list[TuyaClimate] = []
    for device in (coordinator.data or {}).values():
        codes = set(device.functions) | set(device.status)
        if device.category not in CLIMATE_CATEGORIES and "temp_set" not in codes:
            continue
        entities.append(
            TuyaClimate(
                coordinator,
                device,
                # Main entity: HA prepends the device name automatically.
                ClimateEntityDescription(key="temp_set"),
                codes,
            )
        )
    return entities


async def async_setup_entry(
    hass: HomeAssistant,
    entry: Any,
    async_add_entities: AddEntitiesCallback,
) -> None:
    """Set up climate entities and add new ones when devices appear later."""
    adder = DynamicEntityAdder(async_add_entities)
    adder.add(_collect_entities(entry))
    adder.register(entry, lambda: _collect_entities(entry))


class TuyaClimate(TuyaProjectCloudEntity, ClimateEntity):
    """A climate entity backed by Tuya DPS codes."""

    _attr_native_temperature_unit = UnitOfTemperature.CELSIUS

    def __init__(self, coordinator, device, description, codes):
        """Initialize the climate entity."""
        super().__init__(coordinator, device, description, "temp_set")
        self._codes = codes
        # Preserve the established HVAC identity. Only fan/preset mode lists
        # below are derived from unambiguous Enum specifications.
        self._attr_hvac_modes = list(MODE_VALUES.values())
        features = ClimateEntityFeature(0)
        if "temp_set" in device.functions:
            features |= ClimateEntityFeature.TARGET_TEMPERATURE
        if self.fan_modes:
            features |= ClimateEntityFeature.FAN_MODE
        if self.preset_modes:
            features |= ClimateEntityFeature.PRESET_MODE
        self._attr_supported_features = features

    @property
    def native_current_temperature(self) -> float | None:
        """Return the current temperature."""
        device = self._tuya_device
        if not device:
            return None
        for code in ("temp_current", "temperature", "temp_show"):
            if code in device.status:
                return coerce_float(device.status[code])
        return None

    @property
    def native_target_temperature(self) -> float | None:
        """Return the target temperature, tolerating unexpected payloads."""
        return coerce_float(self.dps_value)

    @property
    def fan_modes(self) -> list[str] | None:
        """Return fan modes only from a real Enum specification."""
        device = self._tuya_device
        for code in ("fan_mode", "fan_speed"):
            spec = device.specifications.get(code) if device else None
            if spec is not None and spec.type.lower() == "enum":
                options = enum_options(spec.values)
                return options or None
        return None

    @property
    def fan_mode(self) -> str | None:
        """Return the current advertised fan mode, if available."""
        device = self._tuya_device
        if not device:
            return None
        for code in ("fan_mode", "fan_speed"):
            value = device.status.get(code)
            if value is not None:
                option = str(value)
                if option in (self.fan_modes or []):
                    return option
        return None

    @property
    def preset_modes(self) -> list[str] | None:
        """Return preset modes only from real Enum specifications."""
        device = self._tuya_device
        spec = device.specifications.get("swing") if device else None
        if spec is not None and spec.type.lower() == "enum":
            options = enum_options(spec.values)
            return options or None
        return None

    @property
    def preset_mode(self) -> str | None:
        """Return the current advertised preset mode, if available."""
        device = self._tuya_device
        if not device:
            return None
        value = device.status.get("swing")
        if value is None:
            return None
        option = str(value)
        return option if option in (self.preset_modes or []) else None

    @property
    def hvac_mode(self) -> HVACMode:
        """Return the current HVAC mode."""
        device = self._tuya_device
        if not device or not device.status.get("power", True):
            return HVACMode.OFF
        value = str(device.status.get("mode", "auto")).lower()
        return MODE_VALUES.get(value, HVACMode.AUTO)

    @property
    def native_min_temp(self) -> float:
        """Return a spec minimum or preserve the existing Home Assistant default."""
        device = self._tuya_device
        spec = device.specifications.get("temp_set") if device else None
        if spec is not None:
            range_value = validated_integer_range(spec.values)
            if range_value is not None:
                return range_value[0]
        return super().native_min_temp

    @property
    def native_max_temp(self) -> float:
        """Return a spec maximum or preserve the existing Home Assistant default."""
        device = self._tuya_device
        spec = device.specifications.get("temp_set") if device else None
        if spec is not None:
            range_value = validated_integer_range(spec.values)
            if range_value is not None:
                return range_value[1]
        return super().native_max_temp

    @property
    def target_temperature_step(self) -> float:
        """Return a spec step or preserve the existing default behavior."""
        device = self._tuya_device
        spec = device.specifications.get("temp_set") if device else None
        if spec is not None:
            range_value = validated_integer_range(spec.values)
            if range_value is not None:
                return range_value[2]
        return super().target_temperature_step

    async def async_set_temperature(self, **kwargs: Any) -> None:
        """Set the target temperature within a validated spec range."""
        if (temperature := kwargs.get("temperature")) is not None:
            device = self._tuya_device
            spec = device.specifications.get("temp_set") if device else None
            value = int(temperature)
            if spec is not None:
                range_value = validated_integer_range(spec.values)
                if range_value is not None:
                    minimum, maximum, step = range_value
                    value = round(temperature / step) * step
                    value = int(min(maximum, max(minimum, value)))
            await self._async_send(value)

    async def async_set_fan_mode(self, fan_mode: str) -> None:
        """Set an advertised fan mode only."""
        if fan_mode not in (self.fan_modes or []):
            raise ValueError("Fan mode is not offered by the device")
        device = self._tuya_device
        for code in ("fan_mode", "fan_speed"):
            if device and code in device.status:
                await self.coordinator.async_send_command(
                    self._device_id, code, fan_mode
                )
                return

    async def async_set_preset_mode(self, preset_mode: str) -> None:
        """Set an advertised swing/preset mode only."""
        if preset_mode not in (self.preset_modes or []):
            raise ValueError("Preset mode is not offered by the device")
        await self.coordinator.async_send_command(self._device_id, "swing", preset_mode)

    async def async_set_hvac_mode(self, hvac_mode: HVACMode) -> None:
        """Set the HVAC mode."""
        if "power" in self._codes:
            await self.coordinator.async_send_command(
                self._device_id, "power", hvac_mode != HVACMode.OFF
            )
        reverse = {value: key for key, value in MODE_VALUES.items()}
        if "mode" in self._codes and hvac_mode in reverse:
            await self.coordinator.async_send_command(
                self._device_id, "mode", reverse[hvac_mode]
            )
