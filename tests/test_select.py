"""Tests for the select platform of writable enum datapoints."""

from __future__ import annotations

from unittest.mock import AsyncMock, MagicMock

import pytest
from homeassistant.const import EntityCategory

from custom_components.tuya_project_cloud.api import TuyaDevice, TuyaFunction
from custom_components.tuya_project_cloud.select import (
    SELECT_DESCRIPTIONS,
    enum_options,
)
from custom_components.tuya_project_cloud.select import (
    async_setup_entry as select_setup,
)


def _enum(code: str, *options: str) -> TuyaFunction:
    return TuyaFunction(code, "Enum", {"range": list(options)})


def _device(functions: dict, status: dict) -> TuyaDevice:
    return TuyaDevice(
        id="dev1",
        name="Device",
        category="cz",
        product_id="p1",
        online=True,
        last_update_success=True,
        functions=functions,
        status=status,
    )


async def _selects(device: TuyaDevice) -> tuple[dict, MagicMock]:
    entry = MagicMock()
    entry.runtime_data.data = {device.id: device}
    entry.runtime_data.async_send_command = AsyncMock()
    entry.options = {}
    added: list = []
    await select_setup(MagicMock(), entry, lambda entities: added.extend(entities))
    return {entity.entity_description.key: entity for entity in added}, entry


def test_enum_options_accept_lists_and_json_text() -> None:
    assert enum_options({"range": ["a", 1]}) == ["a", "1"]
    assert enum_options('{"range": ["x", "y"]}') == ["x", "y"]
    assert enum_options("not json") == []
    assert enum_options({"range": "a"}) == []
    assert enum_options(None) == []


@pytest.mark.asyncio
async def test_selects_follow_the_device_advertised_options() -> None:
    device = _device(
        {
            "relay_status": _enum("relay_status", "off", "on", "last"),
            "light_mode": _enum("light_mode", "relay", "pos", "none"),
            "record_mode": _enum("record_mode", "1", "2"),
            "motion_sensitivity": _enum("motion_sensitivity", "0", "1", "2"),
            "basic_nightvision": _enum("basic_nightvision", "0", "1", "2"),
            "cruise_mode": _enum("cruise_mode", "0", "1"),
            "chime_ring_tune": _enum("chime_ring_tune", "1", "2", "3"),
            "unrelated_enum": _enum("unrelated_enum", "a", "b"),
        },
        {"relay_status": "last", "record_mode": 2, "light_mode": "bogus"},
    )
    selects, _ = await _selects(device)

    assert set(selects) == set(SELECT_DESCRIPTIONS)
    relay = selects["relay_status"]
    assert relay.options == ["off", "on", "last"]
    assert relay.current_option == "last"
    assert relay.unique_id == "dev1_relay_status"
    assert relay.entity_description.entity_category is EntityCategory.CONFIG
    assert selects["record_mode"].current_option == "2"
    assert selects["light_mode"].current_option is None


@pytest.mark.asyncio
async def test_codes_that_are_not_two_option_enums_are_skipped() -> None:
    device = _device(
        {
            "relay_status": _enum("relay_status", "only"),
            "light_mode": TuyaFunction("light_mode", "Boolean"),
            "record_mode": TuyaFunction("record_mode", "Enum", {}),
        },
        {},
    )
    selects, _ = await _selects(device)
    assert selects == {}


@pytest.mark.asyncio
async def test_selecting_sends_only_an_advertised_option() -> None:
    device = _device(
        {"record_mode": _enum("record_mode", "1", "2")}, {"record_mode": "1"}
    )
    selects, entry = await _selects(device)
    record = selects["record_mode"]

    await record.async_select_option("2")
    entry.runtime_data.async_send_command.assert_awaited_once_with(
        "dev1", "record_mode", "2"
    )
    with pytest.raises(ValueError):
        await record.async_select_option("9")
    assert entry.runtime_data.async_send_command.await_count == 1
