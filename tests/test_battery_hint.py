"""Tests for the sleeping-battery hint and the doorbell picture transitions."""

from __future__ import annotations

import pytest

from custom_components.tuya_project_cloud.api import TuyaShadowProperty
from custom_components.tuya_project_cloud.coordinator import battery_asleep
from custom_components.tuya_project_cloud.event import next_picture_state


def _shadow(value: object) -> dict:
    return {"wireless_awake": TuyaShadowProperty("wireless_awake", value, 1, 1)}


def test_sleeping_battery_is_detected() -> None:
    assert battery_asleep(_shadow(False)) is True
    assert battery_asleep(_shadow("false")) is True


def test_awake_or_missing_wireless_flag_is_not_asleep() -> None:
    assert battery_asleep(_shadow(True)) is False
    assert battery_asleep({}) is False


def test_picture_baseline_without_picture_is_not_an_event() -> None:
    state, event = next_picture_state(None, None)
    assert state == ""
    assert event is None


def test_new_picture_after_empty_baseline_fires() -> None:
    state, _ = next_picture_state(None, None)
    state, event = next_picture_state(state, {"path": "/a/pic-1.jpg?sig=1"})
    assert event == "doorbell_picture"
    assert state not in ("", None)


def test_picture_present_at_start_is_only_baseline() -> None:
    state, event = next_picture_state(None, {"path": "/a/pic-1.jpg"})
    assert state is not None
    assert event is None


@pytest.mark.parametrize("sig", ["sig=2", "sig=3"])
def test_resigned_picture_is_not_a_new_event(sig: str) -> None:
    first, _ = next_picture_state(None, {"path": "/a/pic-1.jpg?sig=1"})
    state, event = next_picture_state(first, {"path": f"/a/pic-1.jpg?{sig}"})
    assert state == first
    assert event is None


def test_different_picture_fires() -> None:
    first, _ = next_picture_state(None, {"path": "/a/pic-1.jpg"})
    state, event = next_picture_state(first, {"path": "/a/pic-2.jpg"})
    assert state != first
    assert event == "doorbell_picture"


def test_cleared_picture_keeps_previous_state() -> None:
    first, _ = next_picture_state(None, {"path": "/a/pic-1.jpg"})
    assert next_picture_state(first, None) == (first, None)
