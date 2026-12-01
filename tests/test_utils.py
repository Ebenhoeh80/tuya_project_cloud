"""Tests for shared helpers."""

from __future__ import annotations

from custom_components.tuya_project_cloud.utils import (
    coerce_float,
    coerce_int,
    has_unreadable_text,
    normalize_unit,
    readable_label,
    redact_identifier,
    redact_value,
)


def test_redact_identifier_is_stable_and_irreversible() -> None:
    """Device IDs never appear verbatim in logs or diagnostics."""
    label = redact_identifier("dev-secret-123")
    assert label == redact_identifier("dev-secret-123")
    assert label != redact_identifier("dev-secret-124")
    assert "dev-secret-123" not in label
    assert len(label) == 12


def test_redact_value_is_case_insensitive_and_handles_tuples() -> None:
    """Nested sensitive keys are redacted regardless of case."""
    result = redact_value(
        {
            "AccessToken": "x",
            "items": ({"M3U8": "y"}, "ok"),
            "note": "see https://example.invalid/live.m3u8",
        }
    )
    assert result == {
        "AccessToken": "**REDACTED**",
        "items": [{"M3U8": "**REDACTED**"}, "ok"],
        "note": "**REDACTED**",
    }


def test_redact_value_removes_location_fields() -> None:
    """Diagnostics and the status service never expose location data."""
    result = redact_value(
        {
            "latitude": 51.0,
            "longitude": 8.0,
            "HomeAddress": "hidden",
            "GPS": {"lat": 51.0},
            "ip_address": "192.0.2.1",
            "temperature": 20,
        }
    )
    assert result["latitude"] == "**REDACTED**"
    assert result["longitude"] == "**REDACTED**"
    assert result["HomeAddress"] == "**REDACTED**"
    assert result["GPS"] == "**REDACTED**"
    assert result["ip_address"] == "192.0.2.1"
    assert result["temperature"] == 20


def test_coerce_helpers_tolerate_unexpected_dps_values() -> None:
    """Malformed Tuya payloads return None instead of raising."""
    assert coerce_float("12.5") == 12.5
    assert coerce_float("nope") is None
    assert coerce_float(True) is None
    assert coerce_int("7") == 7
    assert coerce_int("nope") is None


def test_readable_label_removes_cjk_and_full_width_characters() -> None:
    """Device labels stay readable in German and English interfaces."""
    mixed = "Socket \u667a\u80fd\uff01"
    assert has_unreadable_text(mixed) is True
    assert readable_label(mixed, "Fallback") == "Socket"
    assert readable_label("\u6e29\u5ea6", "Temperature") == "Temperature"
    assert readable_label("  Plug  ", "Fallback") == "Plug"


def test_normalize_unit_maps_common_tuya_aliases() -> None:
    """Unit aliases resolve to canonical Home Assistant units."""
    assert normalize_unit("℃") == "°C"
    assert normalize_unit(" kwh ") == "kWh"
    assert normalize_unit("ug/m3") == "µg/m³"
    assert normalize_unit("dBm") == "dBm"
    assert normalize_unit("") is None
