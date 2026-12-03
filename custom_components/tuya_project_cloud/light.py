"""Light platform for Tuya Project Cloud."""

from __future__ import annotations

from typing import Any

from homeassistant.components.light import (
    ATTR_BRIGHTNESS,
    ColorMode,
    LightEntity,
    LightEntityDescription,
)
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from .const import LIGHT_CODES
from .discovery import DynamicEntityAdder
from .dps import validated_integer_range
from .entity import TuyaProjectCloudEntity
from .utils import coerce_float

PARALLEL_UPDATES = 1


def _collect_entities(entry: Any) -> list[TuyaLight]:
    """Collect lights from DPS codes."""
    coordinator = entry.runtime_data
    entities: list[TuyaLight] = []
    for device in (coordinator.data or {}).values():
        codes = set(device.functions) | set(device.status)
        if not any(code in codes for code in LIGHT_CODES):
            continue
        switch_code = next((code for code in LIGHT_CODES if code in codes), None)
        brightness_code = next(
            (code for code in ("bright_value", "bright_value_v2") if code in codes),
            None,
        )
        color_mode = ColorMode.BRIGHTNESS if brightness_code else ColorMode.ONOFF
        entities.append(
            TuyaLight(
                coordinator,
                device,
                # Main entity: HA prepends the device name automatically.
                LightEntityDescription(key=switch_code),
                switch_code,
                brightness_code,
                color_mode,
            )
        )
    return entities


async def async_setup_entry(
    hass: HomeAssistant,
    entry: Any,
    async_add_entities: AddEntitiesCallback,
) -> None:
    """Set up lights and add new ones when devices appear later."""
    adder = DynamicEntityAdder(async_add_entities)
    adder.add(_collect_entities(entry))
    adder.register(entry, lambda: _collect_entities(entry))


class TuyaLight(TuyaProjectCloudEntity, LightEntity):
    """A light backed by switch and brightness DPS codes."""

    def __init__(
        self, coordinator, device, description, switch_code, brightness_code, color_mode
    ):
        """Initialize the light."""
        super().__init__(coordinator, device, description, switch_code)
        self._brightness_code = brightness_code
        self._attr_supported_color_modes = {color_mode}
        self._attr_color_mode = color_mode

    @property
    def is_on(self) -> bool:
        """Return the current state."""
        return bool(self.dps_value)

    @property
    def brightness(self) -> int | None:
        """Return brightness as 0-255, using a validated spec range when present."""
        if not self._brightness_code or not self._tuya_device:
            return None
        value = coerce_float(self._tuya_device.status.get(self._brightness_code))
        if value is None:
            return None
        specification = self._tuya_device.specifications.get(self._brightness_code)
        if specification is None:
            specification = self._tuya_device.functions.get(self._brightness_code)
        if specification is not None:
            range_value = validated_integer_range(specification.values)
            if range_value is not None:
                minimum, maximum, _step = range_value
                if maximum > minimum:
                    return round((value - minimum) / (maximum - minimum) * 255)
        # Preserve the established 0-100 behaviour without an unambiguous range.
        return round(value / 100 * 255)

    async def async_turn_on(self, **kwargs: Any) -> None:
        """Turn the light on, optionally setting brightness."""
        if ATTR_BRIGHTNESS in kwargs and self._brightness_code:
            value = round(kwargs[ATTR_BRIGHTNESS] / 255 * 100)
            if self._tuya_device:
                specification = self._tuya_device.specifications.get(
                    self._brightness_code
                )
                if specification is not None:
                    range_value = validated_integer_range(specification.values)
                    if range_value is not None:
                        minimum, maximum, step = range_value
                        raw = minimum + kwargs[ATTR_BRIGHTNESS] / 255 * (
                            maximum - minimum
                        )
                        value = round((raw - minimum) / step) * step + minimum
                        value = min(maximum, max(minimum, value))
            await self.coordinator.async_send_command(
                self._device_id, self._brightness_code, int(value)
            )
        else:
            await self._async_send(True)

    async def async_turn_off(self, **kwargs: Any) -> None:
        """Turn the light off."""
        await self._async_send(False)
