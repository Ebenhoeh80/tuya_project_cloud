"""Tests for human-readable Tuya device descriptions."""

from __future__ import annotations

from unittest.mock import MagicMock

import pytest
from homeassistant.const import EntityCategory
from homeassistant.helpers.typing import UNDEFINED

from custom_components.tuya_project_cloud.api import TuyaDevice
from custom_components.tuya_project_cloud.device_description import (
    category_description,
    describe_device,
    device_attributes,
)
from custom_components.tuya_project_cloud.entity import tuya_device_info
from custom_components.tuya_project_cloud.sensor import TuyaDeviceTypeSensor


def _device() -> TuyaDevice:
    """Return a device with product metadata but no credentials."""
    return TuyaDevice(
        id="dev1",
        name="Steckdose Küche",
        category="cz",
        product_id="p1",
        product_name="Smart Plug Mini",
        online=False,
    )


def _coordinator(device: TuyaDevice, language: str = "de") -> MagicMock:
    """Return a coordinator whose data contains the device."""
    coordinator = MagicMock()
    coordinator.data = {device.id: device}
    coordinator.hass.config.language = language
    return coordinator


def test_category_description_is_localized() -> None:
    """Known Tuya categories get readable DE and EN labels."""
    assert category_description("CZ", "de") == "Steckdose"
    assert category_description("sp", "en") == "Smart camera"
    assert category_description("unknown-code", "de") == "Tuya-Gerät"
    assert category_description(None, "en") == "Tuya device"


def test_description_uses_product_name_and_category() -> None:
    """The description identifies the product without a raw device ID."""
    device = _device()
    assert describe_device(device, "de") == "Smart Plug Mini (Steckdose)"
    assert describe_device(device, "en") == "Smart Plug Mini (Socket)"
    device.product_name = "Steckdose"
    assert describe_device(device, "de") == "Steckdose"


def test_device_attributes_contain_only_public_metadata() -> None:
    """Attributes help identify the type without exposing secrets."""
    attributes = device_attributes(_device(), "de")
    assert attributes == {
        "category": "cz",
        "category_description": "Steckdose",
        "description": "Smart Plug Mini (Steckdose)",
        "product_name": "Smart Plug Mini",
        "product_id": "p1",
    }


def test_device_info_follows_official_tuya_model_fields() -> None:
    """Product name and product ID map to model and model_id."""
    info = tuya_device_info(_device())
    assert info["model"] == "Smart Plug Mini"
    assert info["model_id"] == "p1"
    assert info["name"] == "Steckdose Küche"
    assert (  # Existing identifiers stay untouched.
        "tuya_project_cloud",
        "dev1",
    ) in info["identifiers"]


@pytest.mark.asyncio
async def test_device_type_sensor_is_diagnostic_and_stays_available() -> None:
    """The new sensor shows the device type even while the device is offline."""
    device = _device()
    sensor = TuyaDeviceTypeSensor(_coordinator(device), device)
    assert sensor.unique_id == "dev1_device_type"
    assert sensor.entity_category is EntityCategory.DIAGNOSTIC
    assert sensor.entity_description.translation_key == "device_type"
    assert sensor.entity_description.name in (None, UNDEFINED)
    assert sensor.available is True
    assert sensor.native_value == "Smart Plug Mini (Steckdose)"
    assert sensor.extra_state_attributes["category"] == "cz"

    device.product_name = "Smart Plug Mini"
    sensor = TuyaDeviceTypeSensor(_coordinator(device, "en"), device)
    assert sensor.native_value == "Smart Plug Mini (Socket)"
