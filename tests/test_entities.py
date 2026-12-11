"""Tests for dynamic entity creation."""

from __future__ import annotations

from datetime import UTC, datetime
from unittest.mock import AsyncMock, MagicMock

import pytest
from homeassistant.components.binary_sensor import BinarySensorDeviceClass
from homeassistant.components.climate import HVACMode
from homeassistant.const import EntityCategory
from homeassistant.helpers.typing import UNDEFINED

from custom_components.tuya_project_cloud import (
    camera,
    climate,
    cover,
    light,
    number,
    select,
    sensor,
    switch,
)
from custom_components.tuya_project_cloud.api import (
    TuyaDevice,
    TuyaFunction,
    TuyaShadowProperty,
)
from custom_components.tuya_project_cloud.binary_sensor import (
    async_setup_entry as binary_sensor_setup,
)
from custom_components.tuya_project_cloud.climate import (
    async_setup_entry as climate_setup,
)
from custom_components.tuya_project_cloud.const import (
    CONF_USE_ENTITY_CATEGORIES,
    DOMAIN,
    TUYA_DEVICE_DOMAIN,
)
from custom_components.tuya_project_cloud.cover import async_setup_entry as cover_setup
from custom_components.tuya_project_cloud.entity import (
    TuyaShadowEntity,
    tuya_device_info,
)
from custom_components.tuya_project_cloud.fan import async_setup_entry as fan_setup
from custom_components.tuya_project_cloud.light import async_setup_entry as light_setup
from custom_components.tuya_project_cloud.number import (
    async_setup_entry as number_setup,
)
from custom_components.tuya_project_cloud.sensor import (
    async_setup_entry as sensor_setup,
)
from custom_components.tuya_project_cloud.switch import (
    async_setup_entry as switch_setup,
)


def _device() -> TuyaDevice:
    """Return a device with a broad DPS vocabulary."""
    return TuyaDevice(
        id="dev1",
        name="Test",
        category="cz",
        product_id="p1",
        online=True,
        status={
            "switch": True,
            "battery": 88,
            "temperature": 21,
            "bright_value": 50,
            "temp_set": 22,
            "temp_current": 20,
            "mode": "cool",
            "power": True,
            "percent_control": 40,
            "control": "open",
            "switch_led": True,
        },
        functions={
            "switch": TuyaFunction("switch", "Boolean"),
            "volume": TuyaFunction(
                "volume", "Integer", {"min": 0, "max": 10, "step": 1}
            ),
            "bright_value": TuyaFunction("bright_value", "Integer"),
            "temp_set": TuyaFunction("temp_set", "Integer"),
            "mode": TuyaFunction("mode", "Enum"),
            "control": TuyaFunction("control", "Enum"),
            "percent_control": TuyaFunction("percent_control", "Integer"),
        },
    )


def _entry(device: TuyaDevice) -> MagicMock:
    """Return a config entry with a coordinator holding one device."""
    coordinator = MagicMock()
    coordinator.data = {device.id: device}
    entry = MagicMock()
    entry.runtime_data = coordinator
    entry.options = {}
    entry.listeners = []

    def _listen(callback: object) -> MagicMock:
        entry.listeners.append(callback)
        return MagicMock()

    coordinator.async_add_listener.side_effect = _listen
    return entry


def _shadow_device() -> TuyaDevice:
    """Return a charger with a realistic IoT Core thing shadow."""
    return TuyaDevice(
        id="dev2",
        name="Charger",
        category="dj",
        product_id="p2",
        online=True,
        shadow={
            "x_work_state": TuyaShadowProperty("x_work_state", "300", 101, 1),
            "x_work_st_debug": TuyaShadowProperty("x_work_st_debug", "WORKING", 109, 1),
            "x_metrics": TuyaShadowProperty(
                "x_metrics",
                '{"L1":[2210,15,0],"L2":[2210,0,0],"L3":[2210,0,0],"p":100,"e":5}',
                102,
                1,
            ),
            "x_charge_current": TuyaShadowProperty("x_charge_current", "16", 150, 1),
            "x_charger_info": TuyaShadowProperty(
                "x_charger_info", '{"fv":"2.9.3","e":"20435","r":"Type B"}', 106, 1
            ),
            "x_heartbeat": TuyaShadowProperty("x_heartbeat", False, 153, 1),
        },
    )


@pytest.mark.asyncio
@pytest.mark.parametrize(
    ("setup", "expected_count"),
    [
        (switch_setup, 1),
        (sensor_setup, 5),
        (number_setup, 1),
        (light_setup, 1),
        (climate_setup, 1),
        (cover_setup, 1),
    ],
)
async def test_platform_creation(setup, expected_count: int) -> None:
    """Each platform creates the expected number of entities."""
    added = []
    await setup(MagicMock(), _entry(_device()), lambda entities: added.extend(entities))
    assert len(added) == expected_count


@pytest.mark.asyncio
async def test_binary_status_boolean_is_additive_and_read_only() -> None:
    """Only status Boolean specs create binary sensors, and no command methods exist."""
    device = _device()
    device.status["presence"] = True
    device.specifications["presence"] = TuyaFunction(
        "presence", "Boolean", {}, is_status_spec=True
    )
    device.status["switch_writable"] = True
    device.specifications["switch_writable"] = TuyaFunction(
        "switch_writable", "Boolean", {}, is_status_spec=True
    )
    device.functions["switch_writable"] = TuyaFunction("switch_writable", "Boolean")
    added = []
    await binary_sensor_setup(MagicMock(), _entry(device), lambda e: added.extend(e))
    assert [entity.unique_id for entity in added] == [
        "dev1_connectivity",
        "dev1_presence",
    ]
    assert added[1].is_on is True


@pytest.mark.asyncio
async def test_connectivity_sensor_follows_online_flag() -> None:
    """The connectivity sensor stays available and reflects the cloud flag."""
    device = _device()
    entry = _entry(device)
    added = []
    await binary_sensor_setup(MagicMock(), entry, lambda e: added.extend(e))
    entity = added[0]
    assert entity.unique_id == "dev1_connectivity"
    assert (
        entity.entity_description.device_class is BinarySensorDeviceClass.CONNECTIVITY
    )
    assert entity.is_on is True

    offline = _device()
    offline.online = False
    entry.runtime_data.data = {offline.id: offline}
    assert entity.available is True
    assert entity.is_on is False


@pytest.mark.asyncio
async def test_fan_platform_uses_only_unique_fan_specs() -> None:
    """A fan appears only for fan category or explicit fan DPS codes."""
    device = _device()
    device.category = "fs"
    device.status.update({"fan_switch": True, "fan_speed": 50, "fan_mode": "sleep"})
    device.specifications.update(
        {
            "fan_switch": TuyaFunction("fan_switch", "Boolean"),
            "fan_speed": TuyaFunction(
                "fan_speed", "Integer", {"min": 1, "max": 100, "step": 1}
            ),
            "fan_mode": TuyaFunction(
                "fan_mode", "Enum", {"range": ["normal", "sleep"]}
            ),
        }
    )
    added = []
    await fan_setup(MagicMock(), _entry(device), lambda e: added.extend(e))
    assert len(added) == 1
    entity = added[0]
    assert entity.unique_id == "dev1_fan_fan_switch"
    assert entity.is_on is True
    assert entity.percentage == 50
    assert entity.preset_modes == ["normal", "sleep"]


@pytest.mark.asyncio
async def test_range_normalization_is_spec_only() -> None:
    """Light and cover normalize from valid specs; missing specs keep old ranges."""
    device = _device()
    device.status["bright_value"] = 50
    device.specifications["bright_value"] = TuyaFunction(
        "bright_value", "Integer", {"min": 10, "max": 110, "step": 10}
    )
    device.status["percent_control"] = 60
    device.specifications["percent_control"] = TuyaFunction(
        "percent_control", "Integer", {"min": 0, "max": 200, "step": 10}
    )
    light_added = []
    cover_added = []
    await light_setup(MagicMock(), _entry(device), lambda e: light_added.extend(e))
    await cover_setup(MagicMock(), _entry(device), lambda e: cover_added.extend(e))
    assert light_added[0].brightness == round((50 - 10) / 100 * 255)
    assert cover_added[0].current_cover_position == 30


@pytest.mark.asyncio
async def test_climate_modes_use_real_enum_specs_only() -> None:
    """HVAC, fan and preset modes come exclusively from Enum specs."""
    device = _device()
    device.specifications["mode"] = TuyaFunction(
        "mode", "Enum", {"range": ["cool", "heat"]}
    )
    device.status["fan_mode"] = "low"
    device.specifications["fan_mode"] = TuyaFunction(
        "fan_mode", "Enum", {"range": ["low", "high"]}
    )
    device.status["swing"] = "horizontal"
    device.specifications["swing"] = TuyaFunction(
        "swing", "Enum", {"range": ["horizontal", "vertical"]}
    )
    added = []
    await climate_setup(MagicMock(), _entry(device), lambda e: added.extend(e))
    entity = added[0]
    assert entity._attr_hvac_modes == [
        HVACMode.AUTO,
        HVACMode.COOL,
        HVACMode.HEAT,
        HVACMode.DRY,
        HVACMode.FAN_ONLY,
        HVACMode.OFF,
    ]
    assert entity.fan_modes == ["low", "high"]
    assert entity.preset_modes == ["horizontal", "vertical"]


@pytest.mark.asyncio
async def test_switch_state_and_command() -> None:
    """Switch reflects DPS and sends commands."""
    added = []
    await switch_setup(MagicMock(), _entry(_device()), lambda e: added.extend(e))
    entity = added[0]
    assert entity.is_on is True
    entity.coordinator.async_send_command = AsyncMock()
    await entity.async_turn_off()
    entity.coordinator.async_send_command.assert_called_once_with(
        "dev1", "switch", False
    )


@pytest.mark.asyncio
async def test_sensor_value_and_category() -> None:
    """Sensor exposes the DPS value with a readable name and verified metadata."""
    added = []
    await sensor_setup(MagicMock(), _entry(_device()), lambda e: added.extend(e))
    sensors = {entity.entity_description.key: entity for entity in added}
    battery = sensors["battery"]
    assert battery.native_value == 88
    assert battery.entity_category is EntityCategory.DIAGNOSTIC
    assert battery.entity_description.translation_key == "dps_battery"
    assert battery.device_class is None
    assert battery.native_unit_of_measurement is None
    assert sensors["temperature"].entity_description.translation_key == (
        "dps_temperature"
    )
    assert sensors["temperature"].native_unit_of_measurement is None


@pytest.mark.asyncio
async def test_number_value() -> None:
    """Number exposes range and value."""
    added = []
    await number_setup(MagicMock(), _entry(_device()), lambda e: added.extend(e))
    entity = added[0]
    assert entity.entity_description.key == "volume"
    assert entity.native_min_value == 0.0
    assert entity.native_max_value == 10.0


@pytest.mark.asyncio
async def test_number_skips_malformed_values() -> None:
    """Malformed Tuya function values must not break platform setup."""
    device = _device()
    device.functions["malformed"] = TuyaFunction("malformed", "Integer", "not json")
    device.functions["bad_range"] = TuyaFunction(
        "bad_range", "Integer", {"min": "x", "max": 10}
    )
    added = []
    await number_setup(MagicMock(), _entry(device), lambda e: added.extend(e))
    assert [entity.entity_description.key for entity in added] == ["volume"]


@pytest.mark.asyncio
async def test_light_brightness() -> None:
    """Light maps 0-100 DPS brightness to 0-255."""
    added = []
    await light_setup(MagicMock(), _entry(_device()), lambda e: added.extend(e))
    entity = added[0]
    assert entity.brightness == 128


@pytest.mark.asyncio
async def test_climate_modes() -> None:
    """Climate maps Tuya mode strings to HVAC modes."""
    added = []
    await climate_setup(MagicMock(), _entry(_device()), lambda e: added.extend(e))
    entity = added[0]
    assert entity.hvac_mode is HVACMode.COOL
    assert entity.native_current_temperature == 20.0
    assert entity.native_target_temperature == 22.0


@pytest.mark.asyncio
async def test_cover_position() -> None:
    """Cover exposes the DPS position."""
    added = []
    await cover_setup(MagicMock(), _entry(_device()), lambda e: added.extend(e))
    entity = added[0]
    assert entity.current_cover_position == 40


@pytest.mark.asyncio
async def test_shadow_sensors() -> None:
    """Shadow values are flattened, scaled and translated into sensors."""
    added = []
    await sensor_setup(MagicMock(), _entry(_shadow_device()), lambda e: added.extend(e))
    sensors = {
        entity.entity_description.key: entity
        for entity in added
        if entity.entity_description.key.startswith(
            (
                "work_",
                "voltage_",
                "current_",
                "charge_",
                "power",
                "energy_",
                "firmware",
                "heartbeat",
            )
        )
    }
    assert sensors["work_state_debug"].native_value == "working"
    assert sensors["work_state_debug"].entity_category is EntityCategory.DIAGNOSTIC
    assert sensors["voltage_l1"].native_value == 221.0
    assert sensors["current_l1"].native_value == 1.5
    assert sensors["power"].native_value == 10.0
    assert sensors["energy_total"].native_value == 2043.5
    assert sensors["firmware"].native_value == "2.9.3"
    assert sensors["charge_current"].native_value == 16.0
    assert sensors["heartbeat"].native_value is False
    assert all(
        entity.unique_id.startswith(("dev2_shadow_", "dev2_device_type"))
        for entity in added
    )


@pytest.mark.asyncio
async def test_number_invalid_value_and_setter() -> None:
    """Invalid number payloads do not raise and setter keeps integer DPS."""
    device = _device()
    device.status["volume"] = "abc"
    added = []
    await number_setup(MagicMock(), _entry(device), lambda e: added.extend(e))
    entity = added[0]
    assert entity.native_value is None
    entity.coordinator.async_send_command = AsyncMock()
    await entity.async_set_native_value(7.4)
    entity.coordinator.async_send_command.assert_called_once_with("dev1", "volume", 7)


@pytest.mark.asyncio
async def test_climate_invalid_values_and_setters() -> None:
    """Invalid climate payloads are ignored and commands stay integer-valued."""
    device = _device()
    device.status["temp_current"] = "abc"
    device.status["temp_set"] = "abc"
    added = []
    await climate_setup(MagicMock(), _entry(device), lambda e: added.extend(e))
    entity = added[0]
    assert entity.native_current_temperature is None
    assert entity.native_target_temperature is None
    entity.coordinator.async_send_command = AsyncMock()
    await entity.async_set_temperature(temperature=21.8)
    entity.coordinator.async_send_command.assert_called_once_with(
        "dev1", "temp_set", 21
    )


@pytest.mark.asyncio
async def test_cover_and_light_invalid_values() -> None:
    """Malformed DPS values leave cover and light state unknown, not broken."""
    device = _device()
    device.status["percent_control"] = "abc"
    device.status["bright_value"] = "abc"
    cover_added = []
    light_added = []
    await cover_setup(MagicMock(), _entry(device), lambda e: cover_added.extend(e))
    await light_setup(MagicMock(), _entry(device), lambda e: light_added.extend(e))
    assert cover_added[0].current_cover_position is None
    assert cover_added[0].is_closed is None
    assert light_added[0].brightness is None


@pytest.mark.asyncio
async def test_main_entities_do_not_duplicate_device_name() -> None:
    """Light, climate and cover rely on Home Assistant's device-name prefix."""
    device = _device()
    for setup in (light_setup, climate_setup, cover_setup):
        added = []
        await setup(MagicMock(), _entry(device), lambda e, a=added: a.extend(e))
        assert added[0].entity_description.name in (None, UNDEFINED)


@pytest.mark.asyncio
async def test_shadow_sensors_appear_when_shadow_arrives() -> None:
    """A charger that came online after startup gets its sensors dynamically."""
    device = TuyaDevice(
        id="dev2",
        name="Charger",
        category="dj",
        product_id="p2",
        online=True,
    )
    entry = _entry(device)
    added: list = []
    await sensor_setup(MagicMock(), entry, lambda e: added.extend(e))
    assert [entity.unique_id for entity in added] == ["dev2_device_type"]
    device.shadow = {"x_work_state": TuyaShadowProperty("x_work_state", "300", 101, 1)}
    entry.listeners[0]()
    assert [entity.unique_id for entity in added] == [
        "dev2_device_type",
        "dev2_shadow_work_state",
    ]
    entry.listeners[0]()
    assert len(added) == 2


@pytest.mark.asyncio
async def test_light_code_selection_is_stable() -> None:
    """Several matching DPS codes always resolve to the same priority code."""
    device = _device()
    device.status["light"] = True
    for _ in range(3):
        added: list = []
        await light_setup(MagicMock(), _entry(device), lambda e, a=added: a.extend(e))
        assert added[0].entity_description.key == "switch_led"


@pytest.mark.asyncio
async def test_switch_keeps_legacy_codes_and_excludes_light_codes() -> None:
    """Existing non-Boolean switches stay; only light duplicates are skipped."""
    device = _device()
    device.functions["switch_led"] = TuyaFunction("switch_led", "Boolean")
    device.functions["pir_switch"] = TuyaFunction("pir_switch", "Enum")
    added: list = []
    await switch_setup(MagicMock(), _entry(device), lambda e: added.extend(e))
    keys = {entity.entity_description.key for entity in added}
    assert "switch" in keys
    assert "pir_switch" in keys
    assert "switch_led" not in keys


@pytest.mark.asyncio
async def test_shadow_sensors_available_without_legacy_status() -> None:
    """Shadow sensors follow the shadow, not the unsupported legacy status."""
    device = _shadow_device()
    device.last_update_success = False
    added: list = []
    await sensor_setup(MagicMock(), _entry(device), lambda e: added.extend(e))
    assert added
    assert all(entity.available for entity in added)


@pytest.mark.asyncio
async def test_shadow_sensors_unavailable_without_fresh_shadow() -> None:
    """Shadow sensors need fresh shadow data and an online device."""
    device = _shadow_device()
    added: list = []
    await sensor_setup(MagicMock(), _entry(device), lambda e: added.extend(e))
    entity = next(
        entity for entity in added if entity.unique_id == "dev2_shadow_work_state"
    )
    assert entity.available is True

    device.shadow = {}
    assert entity.available is False

    device.shadow = _shadow_device().shadow
    device.shadow_last_update_success = False
    assert entity.available is False

    device.shadow_last_update_success = True
    device.online = False
    assert entity.available is False


@pytest.mark.asyncio
async def test_stale_device_is_unavailable() -> None:
    """A failed status read marks DPS entities unavailable."""
    device = _device()
    device.last_update_success = False
    added: list = []
    await switch_setup(MagicMock(), _entry(device), lambda e: added.extend(e))
    assert added[0].available is False


def test_shadow_value_edge_cases() -> None:
    """Malformed shadow payloads return None instead of crashing."""
    from custom_components.tuya_project_cloud.shadow import (
        ShadowSensorDescription,
        shadow_value,
    )

    description = ShadowSensorDescription(
        key="voltage_l1",
        translation_key="voltage_l1",
        code="x_metrics",
        json_path=("L1", 0),
        device_class="voltage",
    )
    assert (
        shadow_value(
            {"x_metrics": TuyaShadowProperty("x_metrics", "{broken", 1, 1)},
            description,
        )
        is None
    )
    assert (
        shadow_value(
            {"x_metrics": TuyaShadowProperty("x_metrics", '{"L1":[]}', 1, 1)},
            description,
        )
        is None
    )
    assert (
        shadow_value(
            {"x_metrics": TuyaShadowProperty("x_metrics", '{"L1":["hot"]}', 1, 1)},
            description,
        )
        is None
    )
    assert shadow_value({}, description) is None


def test_shadow_enum_returns_option_string_for_numeric_code() -> None:
    """Tuya sends enum codes as integers; the sensor must report the option string."""
    from homeassistant.components.sensor import SensorDeviceClass

    from custom_components.tuya_project_cloud.shadow import (
        ShadowSensorDescription,
        shadow_value,
    )

    description = ShadowSensorDescription(
        key="work_state",
        translation_key="work_state",
        code="x_work_state",
        device_class=SensorDeviceClass.ENUM,
        options=("100", "200", "300"),
    )
    shadow = {"x_work_state": TuyaShadowProperty("x_work_state", 300, 1, 1)}
    assert shadow_value(shadow, description) == "300"
    unknown = {"x_work_state": TuyaShadowProperty("x_work_state", 999, 1, 1)}
    assert shadow_value(unknown, description) is None


@pytest.mark.asyncio
async def test_dps_entities_use_readable_translation_keys() -> None:
    """Known and unknown DPS codes get localized names without changing IDs."""
    device = _device()
    device.status["humidity_value"] = 55
    device.status["status_unknown"] = 1
    device.functions["child_lock"] = TuyaFunction("child_lock", "Boolean")
    device.functions["mystery_switch"] = TuyaFunction("mystery_switch", "Boolean")
    device.functions["bright_value_v2"] = TuyaFunction(
        "bright_value_v2", "Integer", {"min": 0, "max": 100, "step": 1}
    )
    device.status["bright_value_v2"] = 50

    sensors: list = []
    switches: list = []
    numbers: list = []
    await sensor_setup(MagicMock(), _entry(device), lambda e: sensors.extend(e))
    await switch_setup(MagicMock(), _entry(device), lambda e: switches.extend(e))
    await number_setup(MagicMock(), _entry(device), lambda e: numbers.extend(e))

    sensor_by_code = {entity.entity_description.key: entity for entity in sensors}
    switch_by_code = {entity.entity_description.key: entity for entity in switches}
    number_by_code = {entity.entity_description.key: entity for entity in numbers}

    assert sensor_by_code["humidity_value"].entity_description.translation_key == (
        "dps_humidity_2"
    )
    assert sensor_by_code["status_unknown"].entity_description.translation_key == (
        "dps_unknown_sensor"
    )
    assert sensor_by_code[
        "status_unknown"
    ].entity_description.translation_placeholders == {"code": "status_unknown"}
    assert switch_by_code["child_lock"].entity_category is None
    assert switch_by_code["mystery_switch"].entity_description.translation_key == (
        "dps_unknown_switch"
    )
    assert number_by_code["volume"].entity_description.translation_key == "dps_volume"
    # The light uses bright_value, so the v2 DPS must stay available as a number.
    assert "bright_value_v2" in number_by_code
    assert "bright_value" not in number_by_code
    assert {entity.unique_id for entity in sensors} >= {
        "dev1_humidity_value",
        "dev1_status_unknown",
    }
    assert {entity.unique_id for entity in switches} >= {
        "dev1_child_lock",
        "dev1_mystery_switch",
    }
    assert "dev1_volume" in {entity.unique_id for entity in numbers}


def test_device_info_shares_identifier_with_tuya_integrations() -> None:
    """The device registry links this device to tuya and Xtend Tuya."""
    info = tuya_device_info(_device())
    assert (DOMAIN, "dev1") in info["identifiers"]
    assert (TUYA_DEVICE_DOMAIN, "dev1") in info["identifiers"]


def test_device_info_contains_firmware_from_shadow() -> None:
    """Device registry shows a readable firmware value when the shadow has one."""
    device = _device()
    device.shadow["x_charger_info"] = TuyaShadowProperty(
        "x_charger_info", {"fv": "1.2.3"}
    )
    info = tuya_device_info(device)
    values = info.as_dict() if hasattr(info, "as_dict") else info
    assert values["sw_version"] == "1.2.3"
    assert info["name"] == "Test"
    assert info["model"] == "p1"


def test_device_info_without_firmware_has_no_placeholder() -> None:
    """Missing firmware is not shown as an internal code or blank value."""
    info = tuya_device_info(_device())
    assert "sw_version" not in info


@pytest.mark.asyncio
async def test_brightness_v2_number_remains_without_light_entity() -> None:
    """A brightness number is not lost when the device has no light entity."""
    device = _device()
    for code in ("switch_led", "led_switch", "light", "switch_light"):
        device.functions.pop(code, None)
        device.status.pop(code, None)
    device.functions["bright_value_v2"] = TuyaFunction(
        "bright_value_v2", "Integer", {"min": 0, "max": 100, "step": 1}
    )
    device.status["bright_value_v2"] = 50

    numbers: list = []
    await number_setup(MagicMock(), _entry(device), lambda e: numbers.extend(e))
    by_code = {entity.entity_description.key: entity for entity in numbers}
    assert "bright_value_v2" in by_code
    assert "bright_value" not in by_code


@pytest.mark.asyncio
async def test_brightness_v2_number_is_skipped_when_light_uses_it() -> None:
    """The v2 brightness is not duplicated when a light exposes the same DPS."""
    device = _device()
    device.functions.pop("bright_value", None)
    device.status.pop("bright_value", None)
    device.functions["bright_value_v2"] = TuyaFunction(
        "bright_value_v2", "Integer", {"min": 0, "max": 100, "step": 1}
    )
    device.status["bright_value_v2"] = 50

    numbers: list = []
    await number_setup(MagicMock(), _entry(device), lambda e: numbers.extend(e))
    assert "bright_value_v2" not in {
        entity.entity_description.key for entity in numbers
    }


@pytest.mark.asyncio
async def test_number_keeps_translation_and_placeholders_after_range() -> None:
    """Injecting the numeric range does not drop the localized metadata."""
    device = _device()
    device.functions["mystery_number"] = TuyaFunction(
        "mystery_number", "Integer", {"min": 0, "max": 9, "step": 1}
    )
    device.status["mystery_number"] = 3
    numbers: list = []
    await number_setup(MagicMock(), _entry(device), lambda e: numbers.extend(e))
    by_code = {entity.entity_description.key: entity for entity in numbers}
    description = by_code["mystery_number"].entity_description
    assert description.translation_key == "dps_unknown_number"
    assert description.translation_placeholders == {"code": "mystery_number"}
    assert description.native_min_value == 0
    assert description.native_max_value == 9


@pytest.mark.asyncio
async def test_countdown_2_to_8_get_indexed_names() -> None:
    """Additional countdown channels stay readable without changing unique IDs."""
    device = _device()
    for channel in (1, 2, 7):
        code = f"countdown_{channel}"
        device.functions[code] = TuyaFunction(
            code, "Integer", {"min": 0, "max": 999, "step": 1}
        )
        device.status[code] = channel
    added: list = []
    await number_setup(MagicMock(), _entry(device), lambda e: added.extend(e))
    countdowns = {
        entity.entity_description.key: entity
        for entity in added
        if entity.entity_description.key.startswith("countdown_")
    }
    assert countdowns["countdown_1"].entity_description.translation_key == (
        "dps_countdown_1"
    )
    assert countdowns["countdown_2"].entity_description.translation_key == (
        "dps_countdown"
    )
    assert countdowns["countdown_2"].entity_description.translation_placeholders == {
        "index": "2"
    }
    assert countdowns["countdown_7"].unique_id == "dev1_countdown_7"


@pytest.mark.asyncio
async def test_entity_categories_are_opt_in() -> None:
    """Category moves never change a fresh or existing installation by default."""
    device = _device()
    device.functions["child_lock"] = TuyaFunction("child_lock", "Boolean")
    device.status["child_lock"] = False
    entry = _entry(device)
    added: list = []
    await switch_setup(MagicMock(), entry, lambda e: added.extend(e))
    child_lock = next(
        entity for entity in added if entity.entity_description.key == "child_lock"
    )
    assert child_lock.entity_category is None

    entry.options[CONF_USE_ENTITY_CATEGORIES] = True
    categorized: list = []
    await switch_setup(MagicMock(), entry, lambda e: categorized.extend(e))
    child_lock = next(
        entity
        for entity in categorized
        if entity.entity_description.key == "child_lock"
    )
    assert child_lock.entity_category is EntityCategory.CONFIG


@pytest.mark.asyncio
@pytest.mark.parametrize(
    "setup",
    [switch_setup, sensor_setup, number_setup, light_setup, climate_setup, cover_setup],
)
async def test_platforms_add_devices_discovered_later(setup) -> None:
    """Every platform picks up devices that appear after Home Assistant started."""
    device = _device()
    entry = _entry(device)
    coordinator = entry.runtime_data
    coordinator.data = {}
    initial: list = []
    await setup(MagicMock(), entry, lambda e: initial.extend(e))
    assert initial == []

    coordinator.data[device.id] = device
    entry.listeners[0]()
    assert len(initial) >= 1
    first_count = len(initial)
    entry.listeners[0]()
    assert len(initial) == first_count


@pytest.mark.asyncio
async def test_extended_shadow_sensors_are_additive() -> None:
    """Additional charger fields become new sensors, never new writable controls."""
    device = TuyaDevice(
        id="dev3",
        name="Charger",
        category="dj",
        product_id="p3",
        online=True,
        shadow={
            "x_metrics": TuyaShadowProperty(
                "x_metrics",
                '{"L1":[2210,15,12],"L2":[2210,0,0],"L3":[2210,0,0],'
                '"p":100,"e":5,"t":235,"d":600}',
            ),
            "x_charger_info": TuyaShadowProperty("x_charger_info", '{"cp":"12.8"}'),
            "x_charge_history": TuyaShadowProperty(
                "x_charge_history",
                '{"t":"2026-11-30 10:00:00","d":6708,"c":176}',
            ),
            "x_alarm": TuyaShadowProperty(
                "x_alarm", '{"t":"2026-11-30 09:00:00","v":400}'
            ),
            "x_charge_mode": TuyaShadowProperty("x_charge_mode", '{"m":1}'),
        },
    )
    added: list = []
    await sensor_setup(MagicMock(), _entry(device), lambda e: added.extend(e))
    sensors = {
        entity.entity_description.key: entity
        for entity in added
        if isinstance(entity, TuyaShadowEntity)
    }
    assert sensors["phase_power_l1"].native_value == 1.2
    assert sensors["temperature"].native_value == 23.5
    assert sensors["session_duration"].native_value == 60.0
    assert sensors["cp_voltage"].native_value == 12.8
    assert sensors["last_session_start"].native_value == datetime(
        2026, 11, 30, 10, 0, 0, tzinfo=UTC
    )
    assert sensors["last_alarm"].native_value == "overcurrent"
    assert sensors["charge_mode"].native_value == "delayed"
    assert all(
        entity.unique_id.startswith("dev3_shadow_") for entity in sensors.values()
    )


@pytest.mark.asyncio
async def test_unknown_switch_uses_code_only_as_placeholder() -> None:
    """The internal DPS code is available for diagnosis, not a hard-coded name."""
    device = _device()
    device.functions["mystery_switch"] = TuyaFunction("mystery_switch", "Boolean")
    switches: list = []
    await switch_setup(MagicMock(), _entry(device), lambda e: switches.extend(e))
    by_code = {entity.entity_description.key: entity for entity in switches}
    description = by_code["mystery_switch"].entity_description
    assert description.translation_key == "dps_unknown_switch"
    assert description.translation_placeholders == {"code": "mystery_switch"}
    assert description.name is UNDEFINED


def test_all_platforms_declare_parallel_updates() -> None:
    """Cloud platforms avoid unbounded concurrent writes to one coordinator."""
    for module in (camera, climate, cover, light, number, select, sensor, switch):
        assert hasattr(module, "PARALLEL_UPDATES"), module.__name__
        assert isinstance(module.PARALLEL_UPDATES, int)
