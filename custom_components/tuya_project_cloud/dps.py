"""User-facing metadata for Tuya DPS codes.

The codes come from the cloud API and are internal identifiers. They are mapped
to readable, localized entity names here. Verified integer measurement codes
are additionally interpreted in :mod:`interpret.py`; all other values stay raw.
"""

from __future__ import annotations

import json

from homeassistant.components.number import NumberEntityDescription
from homeassistant.components.sensor import (
    SensorDeviceClass,
    SensorEntityDescription,
    SensorStateClass,
)
from homeassistant.components.switch import SwitchEntityDescription
from homeassistant.const import PERCENTAGE, EntityCategory


def enum_options(values: object) -> list[str]:
    """Return a real enum range only when it is a list of scalar options."""
    if isinstance(values, str):
        try:
            values = json.loads(values)
        except (TypeError, ValueError, json.JSONDecodeError):
            return []
    if not isinstance(values, dict):
        return []
    options = values.get("range")
    if not isinstance(options, list):
        return []
    return [str(option) for option in options if isinstance(option, (str, int, float))]


def unique_specification(device: object, code: str):
    """Prefer a full DPS specification over a writable-function fallback."""
    specifications = getattr(device, "specifications", {})
    specification = (
        specifications.get(code) if isinstance(specifications, dict) else None
    )
    if specification is not None:
        return specification
    functions = getattr(device, "functions", {})
    return functions.get(code) if isinstance(functions, dict) else None


def validated_integer_range(values: object) -> tuple[float, float, float] | None:
    """Return a validated (min, max, step) tuple from an integer specification."""
    if isinstance(values, str):
        try:
            values = json.loads(values)
        except (TypeError, ValueError, json.JSONDecodeError):
            return None
    if not isinstance(values, dict):
        return None
    try:
        minimum = float(values["min"])
        maximum = float(values["max"])
        step = float(values.get("step", 1))
    except (KeyError, TypeError, ValueError):
        return None
    if minimum >= maximum or step <= 0:
        return None
    return minimum, maximum, step


SENSOR_DESCRIPTIONS: dict[str, SensorEntityDescription] = {
    code: SensorEntityDescription(
        key=code,
        translation_key=translation_key,
        entity_category=EntityCategory.DIAGNOSTIC,
    )
    for code, translation_key in (
        ("battery", "dps_battery"),
        ("humidity", "dps_humidity"),
        ("humidity_value", "dps_humidity_2"),
        ("pm25", "dps_pm25"),
        ("pm25_value", "dps_pm25_2"),
        ("pm10", "dps_pm10"),
        ("co2", "dps_co2"),
        ("co2_value", "dps_co2_2"),
        ("temperature", "dps_temperature"),
        ("va_temperature", "dps_temperature_2"),
        ("temp_current", "dps_temperature_3"),
        ("cur_power", "dps_power"),
        ("power_coe", "dps_power_calibration"),
        ("add_ele", "dps_energy_2"),
        ("energy", "dps_energy"),
        ("voltage", "dps_voltage"),
        ("cur_voltage", "dps_voltage_2"),
        ("current", "dps_current"),
        ("cur_current", "dps_current_2"),
        ("signal", "dps_signal"),
        ("status", "dps_status"),
        ("sd_status", "dps_sd_status"),
        ("wireless_powermode", "dps_power_mode"),
    )
}

# Read-only datapoints found by scanning every device through the cloud API on
# 2026-11-30. The battery level is enabled by default; the technical ones start
# disabled so that existing dashboards do not fill up with diagnostics.
SENSOR_DESCRIPTIONS["wireless_electricity"] = SensorEntityDescription(
    key="wireless_electricity",
    translation_key="dps_battery_level",
    device_class=SensorDeviceClass.BATTERY,
    native_unit_of_measurement=PERCENTAGE,
    state_class=SensorStateClass.MEASUREMENT,
    entity_category=EntityCategory.DIAGNOSTIC,
)
for _code, _key in (
    ("fault", "dps_fault"),
    ("temp_unit_convert", "dps_temperature_unit"),
    ("sd_format_state", "dps_sd_format_state"),
):
    SENSOR_DESCRIPTIONS[_code] = SensorEntityDescription(
        key=_code,
        translation_key=_key,
        entity_category=EntityCategory.DIAGNOSTIC,
        entity_registry_enabled_default=False,
    )

# No EntityCategory is assigned deliberately: moving existing switches into
# HA's "Configuration" section would change dashboards and Assist exposure.
SWITCH_DESCRIPTIONS: dict[str, SwitchEntityDescription] = {
    code: SwitchEntityDescription(key=code, translation_key=translation_key)
    for code, translation_key in (
        ("switch", "dps_switch"),
        ("switch_1", "dps_switch_1"),
        ("onoff", "dps_onoff"),
        ("enable", "dps_enable"),
        ("overcharge_switch", "dps_overcharge"),
        ("child_lock", "dps_child_lock"),
        ("switch_inching", "dps_inching"),
        ("basic_indicator", "dps_indicator"),
        ("basic_flip", "dps_flip"),
        ("basic_osd", "dps_osd"),
        ("basic_private", "dps_privacy"),
        ("sd_format", "dps_sd_format"),
        ("motion_record", "dps_motion_record"),
        ("record_switch", "dps_record"),
        ("wireless_lowpower", "dps_power_saving"),
        ("wireless_awake", "dps_wake"),
        ("pir_switch", "dps_motion_sensor"),
        ("doorbell_active", "dps_doorbell"),
        ("motion_switch", "dps_motion_detection"),
        ("motion_tracking", "dps_motion_tracking"),
        ("humanoid_filter", "dps_human_filter"),
        ("cruise_switch", "dps_cruise"),
        ("ptz_stop", "dps_ptz_stop"),
        ("ptz_calibration", "dps_ptz_calibration"),
    )
}

# Formatting the SD card deletes all recordings. Keep the switch available for
# existing installations, but hide it by default so neither Assist nor an
# automation can trigger it accidentally on a fresh setup.
SWITCH_DESCRIPTIONS["sd_format"] = SwitchEntityDescription(
    key="sd_format",
    translation_key="dps_sd_format",
    entity_registry_enabled_default=False,
)

# Optional classification follows the original Tuya integration. It is applied
# only when the user opts in, because moving entities into HA's Configuration or
# Diagnostics sections changes dashboards and Assist exposure.
CONFIG_SWITCH_CODES: frozenset[str] = frozenset(
    {
        "child_lock",
        "basic_private",
        "basic_indicator",
        "basic_osd",
        "basic_flip",
        "ptz_stop",
        "ptz_calibration",
        "motion_tracking",
        "cruise_switch",
    }
)
DIAGNOSTIC_SWITCH_CODES: frozenset[str] = frozenset(
    {"wireless_awake", "wireless_lowpower", "sd_format"}
)

NUMBER_DESCRIPTIONS: dict[str, NumberEntityDescription] = {
    code: NumberEntityDescription(key=code, translation_key=translation_key)
    for code, translation_key in (
        ("countdown_1", "dps_countdown_1"),
        ("basic_device_volume", "dps_volume_basic"),
        ("volume", "dps_volume"),
        ("wireless_lowpower", "dps_power_saving_value"),
    )
}
