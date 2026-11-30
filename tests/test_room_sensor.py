"""Tests for room-sensor display and the sensors found by the 2026-11-30 scan."""

from __future__ import annotations

from unittest.mock import MagicMock

import pytest
from homeassistant.components.sensor import SensorDeviceClass, SensorStateClass
from homeassistant.const import EntityCategory

from custom_components.tuya_project_cloud.api import TuyaDevice, TuyaFunction
from custom_components.tuya_project_cloud.sensor import (
    async_setup_entry as sensor_setup,
)


def _spec(code: str, **values: object) -> TuyaFunction:
    return TuyaFunction(code, "Integer", values)


def _device(status: dict, specs: dict | None = None) -> TuyaDevice:
    return TuyaDevice(
        id="dev1",
        name="Hallway",
        category="wsdcg",
        product_id="p1",
        online=True,
        last_update_success=True,
        status=status,
        specifications=specs or {},
    )


async def _sensors(device: TuyaDevice) -> dict:
    entry = MagicMock()
    entry.runtime_data.data = {device.id: device}
    entry.options = {}
    added: list = []
    await sensor_setup(MagicMock(), entry, lambda entities: added.extend(entities))
    return {entity.entity_description.key: entity for entity in added}


@pytest.mark.asyncio
async def test_room_sensor_is_scaled_and_primary_without_any_option() -> None:
    """A TH06 room sensor shows 16.1 degC and 55 % as normal measurement sensors."""
    device = _device(
        {"va_temperature": 161, "humidity_value": 55, "temp_unit_convert": "c"},
        {
            "va_temperature": _spec("va_temperature", min=-400, max=1000, scale=1),
            "humidity_value": _spec("humidity_value", min=0, max=100, scale=0),
        },
    )
    sensors = await _sensors(device)

    temperature = sensors["va_temperature"]
    assert temperature.native_value == 16.1
    assert temperature.entity_description.device_class is SensorDeviceClass.TEMPERATURE
    assert temperature.entity_description.native_unit_of_measurement == "°C"
    assert temperature.entity_description.state_class is SensorStateClass.MEASUREMENT
    assert temperature.entity_description.entity_category is None
    assert temperature.unique_id == "dev1_va_temperature"

    humidity = sensors["humidity_value"]
    assert humidity.native_value == 55
    assert humidity.entity_description.device_class is SensorDeviceClass.HUMIDITY
    assert humidity.entity_description.entity_category is None
    assert humidity.unique_id == "dev1_humidity_value"


@pytest.mark.asyncio
async def test_fahrenheit_devices_keep_their_unit() -> None:
    device = _device(
        {"va_temperature": 612, "temp_unit_convert": "f"},
        {"va_temperature": _spec("va_temperature", min=-400, max=2000, scale=1)},
    )
    sensors = await _sensors(device)
    assert sensors["va_temperature"].native_value == 61.2
    assert sensors["va_temperature"].entity_description.native_unit_of_measurement == (
        "°F"
    )


@pytest.mark.asyncio
async def test_without_a_specification_the_raw_value_is_never_guessed() -> None:
    sensors = await _sensors(_device({"va_temperature": 161}))
    assert sensors["va_temperature"].native_value == 161
    assert sensors["va_temperature"].entity_description.device_class is None


@pytest.mark.asyncio
async def test_new_read_only_sensors_from_the_api_scan() -> None:
    """Battery is enabled by default; technical codes start disabled."""
    device = _device(
        {
            "wireless_electricity": 83,
            "fault": 0,
            "temp_unit_convert": "c",
            "sd_format_state": 0,
        }
    )
    sensors = await _sensors(device)

    battery = sensors["wireless_electricity"]
    assert battery.native_value == 83
    assert battery.entity_description.device_class is SensorDeviceClass.BATTERY
    assert battery.entity_description.native_unit_of_measurement == "%"
    assert battery.entity_description.entity_category is EntityCategory.DIAGNOSTIC
    assert battery.entity_description.entity_registry_enabled_default is True
    assert battery.unique_id == "dev1_wireless_electricity"

    for code in ("fault", "temp_unit_convert", "sd_format_state"):
        assert sensors[code].entity_description.entity_registry_enabled_default is False
        assert sensors[code].unique_id == f"dev1_{code}"
