"""Tests for the dé EV Charger charge-current control."""

from __future__ import annotations

import time
from unittest.mock import AsyncMock, MagicMock, patch

import pytest
from homeassistant.exceptions import HomeAssistantError, ServiceValidationError

from custom_components.tuya_project_cloud.api import (
    TuyaApiError,
    TuyaDevice,
    TuyaShadowProperty,
)
from custom_components.tuya_project_cloud.charger_control import (
    allowed_levels,
    current_setpoint,
    pick_level,
    supports_charge_control,
)
from custom_components.tuya_project_cloud.coordinator import (
    TuyaProjectCloudCoordinator,
)
from custom_components.tuya_project_cloud.number import (
    TuyaChargeCurrentNumber,
    _collect_entities,
)


def _shadow(
    current: object = 16,
    levels: object = "[6, 8, 10, 13, 16]",
    limit: object = 16,
    time: int = 100,
) -> dict[str, TuyaShadowProperty]:
    """Return a charger shadow with the three relevant codes."""
    return {
        "x_charge_current": TuyaShadowProperty("x_charge_current", current, 150, time),
        "x_adjust_current": TuyaShadowProperty("x_adjust_current", levels, 107, time),
        "x_max_current_cfg": TuyaShadowProperty("x_max_current_cfg", limit, 152, time),
    }


def _device(shadow: dict | None = None, online: bool = True) -> TuyaDevice:
    return TuyaDevice(
        id="chg1",
        name="Charger",
        category="dj",
        product_id="p",
        online=online,
        last_update_success=False,
        shadow=_shadow() if shadow is None else shadow,
        shadow_last_update_success=True,
    )


def _coordinator(hass, entry, device: TuyaDevice) -> TuyaProjectCloudCoordinator:
    client = MagicMock()
    client.async_issue_shadow_property = AsyncMock()
    client.async_get_thing_shadow = AsyncMock(return_value=_shadow(13, time=200))
    coordinator = TuyaProjectCloudCoordinator(hass, entry, client)
    coordinator.data = {device.id: device}
    coordinator._last_shadow_refresh[device.id] = time.monotonic()
    return coordinator


def test_levels_are_parsed_sorted_and_capped_by_the_installation_limit() -> None:
    assert allowed_levels(_shadow()) == [6, 8, 10, 13, 16]
    assert allowed_levels(_shadow(levels=[16, 6, 10], limit=10)) == [6, 10]
    assert allowed_levels(_shadow(levels="not json")) == []
    assert allowed_levels(_shadow(levels=["x", 0, -4, 8.5])) == []
    assert current_setpoint(_shadow(current="13")) == 13
    assert current_setpoint(_shadow(current=12.5)) is None


def test_support_needs_a_setpoint_and_two_levels() -> None:
    assert supports_charge_control(_shadow()) is True
    assert supports_charge_control(_shadow(levels="[16]")) is False
    assert supports_charge_control({}) is False


def test_requests_round_down_and_never_exceed_the_request() -> None:
    levels = [6, 8, 10, 13, 16]
    assert pick_level(12, levels) == 10
    assert pick_level(16, levels) == 16
    assert pick_level(99, levels) == 16
    assert pick_level(5.9, levels) is None


@pytest.mark.asyncio
async def test_write_is_confirmed_by_readback_and_touches_only_the_setpoint(
    hass, mock_config_entry
) -> None:
    device = _device()
    coordinator = _coordinator(hass, mock_config_entry, device)
    with patch("custom_components.tuya_project_cloud.coordinator.asyncio.sleep"):
        assert await coordinator.async_set_charge_current("chg1", 13.4) == 13
    coordinator.client.async_issue_shadow_property.assert_awaited_once_with(
        "chg1", "x_charge_current", 13
    )
    assert current_setpoint(device.shadow) == 13


@pytest.mark.asyncio
async def test_unchanged_setpoint_sends_nothing(hass, mock_config_entry) -> None:
    coordinator = _coordinator(hass, mock_config_entry, _device())
    assert await coordinator.async_set_charge_current("chg1", 16) == 16
    coordinator.client.async_issue_shadow_property.assert_not_awaited()


@pytest.mark.asyncio
async def test_value_below_the_lowest_level_is_rejected_before_any_write(
    hass, mock_config_entry
) -> None:
    coordinator = _coordinator(hass, mock_config_entry, _device())
    with pytest.raises(ServiceValidationError):
        await coordinator.async_set_charge_current("chg1", 3)
    coordinator.client.async_issue_shadow_property.assert_not_awaited()


@pytest.mark.asyncio
@pytest.mark.parametrize("online", [True, False])
async def test_offline_or_unsupported_device_is_refused(
    hass, mock_config_entry, online
) -> None:
    device = _device(shadow={} if online else None, online=online)
    coordinator = _coordinator(hass, mock_config_entry, device)
    with pytest.raises(HomeAssistantError):
        await coordinator.async_set_charge_current("chg1", 10)
    coordinator.client.async_issue_shadow_property.assert_not_awaited()


@pytest.mark.asyncio
async def test_stale_shadow_is_refused(hass, mock_config_entry) -> None:
    device = _device()
    coordinator = _coordinator(hass, mock_config_entry, device)
    coordinator._last_shadow_refresh[device.id] = time.monotonic() - 121
    with pytest.raises(HomeAssistantError):
        await coordinator.async_set_charge_current("chg1", 10)
    coordinator.client.async_issue_shadow_property.assert_not_awaited()


@pytest.mark.asyncio
async def test_unconfirmed_write_fails_loudly(hass, mock_config_entry) -> None:
    device = _device()
    coordinator = _coordinator(hass, mock_config_entry, device)
    coordinator.client.async_get_thing_shadow = AsyncMock(
        return_value=_shadow(16, time=100)
    )
    with (
        patch("custom_components.tuya_project_cloud.coordinator.asyncio.sleep"),
        pytest.raises(HomeAssistantError),
    ):
        await coordinator.async_set_charge_current("chg1", 10)
    assert current_setpoint(device.shadow) == 16


@pytest.mark.asyncio
async def test_api_error_while_writing_is_reported(hass, mock_config_entry) -> None:
    coordinator = _coordinator(hass, mock_config_entry, _device())
    coordinator.client.async_issue_shadow_property = AsyncMock(
        side_effect=TuyaApiError("boom")
    )
    with pytest.raises(HomeAssistantError):
        await coordinator.async_set_charge_current("chg1", 10)


def _entry(device: TuyaDevice, **options: object) -> MagicMock:
    entry = MagicMock()
    entry.runtime_data.data = {device.id: device}
    entry.options = options
    return entry


def test_number_entity_is_additive_and_follows_the_option() -> None:
    device = _device()
    entities = [
        e
        for e in _collect_entities(_entry(device))
        if isinstance(e, TuyaChargeCurrentNumber)
    ]
    assert len(entities) == 1
    entity = entities[0]
    assert entity.unique_id == "chg1_shadow_charge_current_control"
    assert (entity.native_min_value, entity.native_max_value) == (6.0, 16.0)
    assert entity.native_value == 16.0
    assert entity.extra_state_attributes == {"allowed_levels": [6, 8, 10, 13, 16]}

    disabled = _collect_entities(_entry(device, enable_charge_control=False))
    assert not any(isinstance(e, TuyaChargeCurrentNumber) for e in disabled)


def test_other_devices_do_not_get_a_charge_current_entity() -> None:
    device = _device(shadow={})
    assert not any(
        isinstance(e, TuyaChargeCurrentNumber)
        for e in _collect_entities(_entry(device))
    )


@pytest.mark.parametrize(
    ("code", "raw", "expected"),
    [
        ("x_plug_charge", False, "off"),
        ("x_plug_charge", True, "on"),
        ("x_nfc_cfg", False, "off"),
        ("x_earch_free_cfg", True, "on"),
        ("x_socket_cfg", 0, "prompt"),
        ("x_socket_cfg", 1, "charge_directly"),
        ("x_socket_cfg", 2, "cancel_charging"),
        ("x_product_varient", 1, "without_nfc"),
        ("x_product_varient", 0, "default"),
        ("x_socket_cfg", 9, None),
    ],
)
def test_charger_configuration_sensors_are_read_only_views(code, raw, expected) -> None:
    """The configuration datapoints map to labelled states; unknown values stay empty."""
    from custom_components.tuya_project_cloud.shadow import (
        CHARGER_SHADOW_SENSORS,
        shadow_value,
    )

    description = next(item for item in CHARGER_SHADOW_SENSORS if item.code == code)
    shadow = {code: TuyaShadowProperty(code, raw, 1, 1)}
    value = shadow_value(shadow, description)
    assert value == expected or (expected is None and value not in description.options)
