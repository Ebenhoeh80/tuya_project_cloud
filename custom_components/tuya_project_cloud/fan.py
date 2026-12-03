"""Fan platform for unambiguous Tuya fan specifications."""

from __future__ import annotations

from typing import Any

from homeassistant.components.fan import FanEntity, FanEntityFeature
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from .discovery import DynamicEntityAdder
from .dps import enum_options, validated_integer_range
from .entity import TuyaProjectCloudEntity

PARALLEL_UPDATES = 1

FAN_CODES = ("fan_switch", "fan_speed", "fan_mode", "windspeed")
FAN_CATEGORIES = {"fs"}


def _collect_entities(entry: Any) -> list[TuyaFan]:
    """Collect fans only from a fan category or explicit fan DPS codes."""
    coordinator = entry.runtime_data
    entities: list[TuyaFan] = []
    for device in (coordinator.data or {}).values():
        advertised = (
            set(device.functions) | set(device.specifications) | set(device.status)
        )
        if device.category not in FAN_CATEGORIES and not advertised.intersection(
            FAN_CODES
        ):
            continue
        switch_code = "fan_switch" if "fan_switch" in advertised else None
        speed_code = next(
            (code for code in ("fan_speed", "windspeed") if code in advertised),
            None,
        )
        mode_code = next(
            (code for code in ("fan_mode", "windspeed") if code in advertised),
            None,
        )
        if not switch_code and not speed_code and not mode_code:
            continue
        entities.append(
            TuyaFan(
                coordinator,
                device,
                switch_code,
                speed_code,
                mode_code,
            )
        )
    return entities


async def async_setup_entry(
    hass: HomeAssistant,
    entry: Any,
    async_add_entities: AddEntitiesCallback,
) -> None:
    """Set up additive fan entities."""
    adder = DynamicEntityAdder(async_add_entities)
    adder.add(_collect_entities(entry))
    adder.register(entry, lambda: _collect_entities(entry))


class TuyaFan(TuyaProjectCloudEntity, FanEntity):
    """A fan backed only by advertised fan specifications."""

    _attr_has_entity_name = True

    def __init__(
        self,
        coordinator: Any,
        device: Any,
        switch_code: str | None,
        speed_code: str | None,
        mode_code: str | None,
    ) -> None:
        from homeassistant.components.fan import FanEntityDescription

        control = switch_code or speed_code or mode_code or "fan"
        super().__init__(
            coordinator,
            device,
            FanEntityDescription(key=control, translation_key="dps_fan"),
            control,
        )
        self._attr_unique_id = f"{device.id}_fan_{control}"
        self._switch_code = switch_code
        self._speed_code = speed_code
        self._mode_code = mode_code
        features = FanEntityFeature(0)
        if speed_code:
            features |= FanEntityFeature.SET_SPEED
        if mode_code:
            features |= FanEntityFeature.PRESET_MODE
        if switch_code:
            features |= FanEntityFeature.TURN_ON | FanEntityFeature.TURN_OFF
        self._attr_supported_features = features

    @property
    def is_on(self) -> bool | None:
        if not self._switch_code:
            return None
        value = (
            self._tuya_device.status.get(self._switch_code)
            if self._tuya_device
            else None
        )
        if isinstance(value, bool):
            return value
        return str(value).lower() in ("true", "on", "1") if value is not None else None

    @property
    def percentage(self) -> int | None:
        if not self._speed_code or not self._tuya_device:
            return None
        raw = self._tuya_device.status.get(self._speed_code)
        try:
            value = float(raw)
        except (TypeError, ValueError):
            return None
        specification = self._tuya_device.specifications.get(self._speed_code)
        result = validated_integer_range(
            specification.values if specification else None
        )
        if result is None:
            return None
        minimum, maximum, _step = result
        if not minimum <= value <= maximum:
            return None
        if minimum <= 1 and maximum == 100:
            return round(max(0, min(100, value)))
        if maximum == minimum:
            return None
        return round((value - minimum) / (maximum - minimum) * 100)

    @property
    def preset_modes(self) -> list[str] | None:
        if not self._mode_code or not self._tuya_device:
            return None
        specification = self._tuya_device.specifications.get(self._mode_code)
        if specification is None or specification.type.lower() != "enum":
            return None
        options = enum_options(specification.values)
        return options or None

    @property
    def preset_mode(self) -> str | None:
        if not self._mode_code or not self._tuya_device:
            return None
        value = str(self._tuya_device.status.get(self._mode_code, ""))
        return value if value in (self.preset_modes or []) else None

    async def async_turn_on(
        self,
        percentage: int | None = None,
        preset_mode: str | None = None,
        **kwargs: Any,
    ) -> None:
        if preset_mode is not None and self._mode_code:
            await self.coordinator.async_send_command(
                self._device_id, self._mode_code, preset_mode
            )
            return
        if percentage is not None and self._speed_code:
            await self.async_set_percentage(percentage)
        if self._switch_code:
            await self.coordinator.async_send_command(
                self._device_id, self._switch_code, True
            )

    async def async_turn_off(self, **kwargs: Any) -> None:
        if self._switch_code:
            await self.coordinator.async_send_command(
                self._device_id, self._switch_code, False
            )

    async def async_set_percentage(self, percentage: int) -> None:
        if not self._speed_code or not self._tuya_device:
            return
        specification = self._tuya_device.specifications.get(self._speed_code)
        result = validated_integer_range(
            specification.values if specification else None
        )
        if result is None:
            return
        minimum, maximum, step = result
        if minimum <= 1 and maximum == 100:
            value = float(round(percentage / step) * step)
        else:
            value = minimum + (maximum - minimum) * percentage / 100
            value = minimum + round((value - minimum) / step) * step
        value = min(maximum, max(minimum, value))
        await self.coordinator.async_send_command(
            self._device_id, self._speed_code, int(value)
        )

    async def async_set_preset_mode(self, preset_mode: str) -> None:
        if self._mode_code and self.preset_modes and preset_mode in self.preset_modes:
            await self.coordinator.async_send_command(
                self._device_id, self._mode_code, preset_mode
            )
