"""Mapping of IoT Core thing shadow properties to Home Assistant sensors.

Only codes that were observed in a live shadow response are mapped. Values whose
scaling or unit could not be verified are deliberately left out.
"""

from __future__ import annotations

import json
from dataclasses import dataclass
from datetime import UTC
from typing import TYPE_CHECKING, Any

from homeassistant.components.sensor import (
    SensorDeviceClass,
    SensorEntityDescription,
    SensorStateClass,
)
from homeassistant.const import (
    EntityCategory,
    UnitOfElectricCurrent,
    UnitOfElectricPotential,
    UnitOfEnergy,
    UnitOfPower,
    UnitOfTemperature,
    UnitOfTime,
)
from homeassistant.util import dt as dt_util

if TYPE_CHECKING:
    from .api import TuyaDevice, TuyaShadowProperty


@dataclass(frozen=True, kw_only=True)
class ShadowSensorDescription(SensorEntityDescription):
    """Describe one sensor derived from a shadow property."""

    code: str
    json_path: tuple[str | int, ...] = ()
    scale: float = 1.0
    value_map: dict[str, str] | None = None


WORK_STATE_LABELS: dict[str, str] = {
    "100": "offline",
    "101": "not_connected",
    "200": "connected",
    "201": "charge_complete",
    "202": "waiting_scheduled",
    "203": "waiting_delayed",
    "204": "paused",
    "300": "charging",
    "400": "overcurrent",
    "401": "overvoltage",
    "402": "undervoltage",
    "403": "overtemperature",
    "500": "selftest_failed",
    "501": "residual_current",
    "502": "relay_welded",
    "503": "residual_current_selftest_failed",
    "504": "cp_error",
    "505": "other_error",
    "506": "diode_failure",
    "507": "earth_fault",
}
WORK_STATE_CODES: tuple[str, ...] = tuple(WORK_STATE_LABELS)
DEBUG_STATES: tuple[str, ...] = (
    "sleep",
    "idle",
    "idleins",
    "working",
    "wait",
    "errorpause",
    "pause",
    "stop",
    "empty",
)
CHARGE_MODES: tuple[str, ...] = ("immediate", "delayed", "scheduled")
ON_OFF_STATES: tuple[str, ...] = ("off", "on")
ON_OFF_MAP: dict[str, str] = {"false": "off", "true": "on", "0": "off", "1": "on"}
EARTHING_ACTIONS: tuple[str, ...] = ("prompt", "charge_directly", "cancel_charging")
PRODUCT_VARIANTS: tuple[str, ...] = ("default", "without_nfc")

_NUMERIC_SHADOW_CLASSES: frozenset[SensorDeviceClass] = frozenset(
    {
        SensorDeviceClass.BATTERY,
        SensorDeviceClass.CO2,
        SensorDeviceClass.CURRENT,
        SensorDeviceClass.DURATION,
        SensorDeviceClass.ENERGY,
        SensorDeviceClass.HUMIDITY,
        SensorDeviceClass.PM10,
        SensorDeviceClass.PM25,
        SensorDeviceClass.POWER,
        SensorDeviceClass.SIGNAL_STRENGTH,
        SensorDeviceClass.TEMPERATURE,
        SensorDeviceClass.VOLTAGE,
    }
)

CHARGER_SHADOW_SENSORS: tuple[ShadowSensorDescription, ...] = (
    ShadowSensorDescription(
        key="work_state",
        translation_key="work_state",
        code="x_work_state",
        device_class=SensorDeviceClass.ENUM,
        options=WORK_STATE_CODES,
        entity_category=EntityCategory.DIAGNOSTIC,
    ),
    ShadowSensorDescription(
        key="work_state_debug",
        translation_key="work_state_debug",
        code="x_work_st_debug",
        device_class=SensorDeviceClass.ENUM,
        options=DEBUG_STATES,
        value_map={state.upper(): state for state in DEBUG_STATES},
        entity_category=EntityCategory.DIAGNOSTIC,
    ),
    ShadowSensorDescription(
        key="voltage_l1",
        translation_key="voltage_l1",
        code="x_metrics",
        json_path=("L1", 0),
        scale=0.1,
        device_class=SensorDeviceClass.VOLTAGE,
        native_unit_of_measurement=UnitOfElectricPotential.VOLT,
        state_class=SensorStateClass.MEASUREMENT,
        suggested_display_precision=1,
    ),
    ShadowSensorDescription(
        key="voltage_l2",
        translation_key="voltage_l2",
        code="x_metrics",
        json_path=("L2", 0),
        scale=0.1,
        device_class=SensorDeviceClass.VOLTAGE,
        native_unit_of_measurement=UnitOfElectricPotential.VOLT,
        state_class=SensorStateClass.MEASUREMENT,
        suggested_display_precision=1,
    ),
    ShadowSensorDescription(
        key="voltage_l3",
        translation_key="voltage_l3",
        code="x_metrics",
        json_path=("L3", 0),
        scale=0.1,
        device_class=SensorDeviceClass.VOLTAGE,
        native_unit_of_measurement=UnitOfElectricPotential.VOLT,
        state_class=SensorStateClass.MEASUREMENT,
        suggested_display_precision=1,
    ),
    ShadowSensorDescription(
        key="current_l1",
        translation_key="current_l1",
        code="x_metrics",
        json_path=("L1", 1),
        scale=0.1,
        device_class=SensorDeviceClass.CURRENT,
        native_unit_of_measurement=UnitOfElectricCurrent.AMPERE,
        state_class=SensorStateClass.MEASUREMENT,
        suggested_display_precision=1,
    ),
    ShadowSensorDescription(
        key="current_l2",
        translation_key="current_l2",
        code="x_metrics",
        json_path=("L2", 1),
        scale=0.1,
        device_class=SensorDeviceClass.CURRENT,
        native_unit_of_measurement=UnitOfElectricCurrent.AMPERE,
        state_class=SensorStateClass.MEASUREMENT,
        suggested_display_precision=1,
    ),
    ShadowSensorDescription(
        key="current_l3",
        translation_key="current_l3",
        code="x_metrics",
        json_path=("L3", 1),
        scale=0.1,
        device_class=SensorDeviceClass.CURRENT,
        native_unit_of_measurement=UnitOfElectricCurrent.AMPERE,
        state_class=SensorStateClass.MEASUREMENT,
        suggested_display_precision=1,
    ),
    ShadowSensorDescription(
        key="power",
        translation_key="power",
        code="x_metrics",
        json_path=("p",),
        scale=0.1,
        device_class=SensorDeviceClass.POWER,
        native_unit_of_measurement=UnitOfPower.KILO_WATT,
        state_class=SensorStateClass.MEASUREMENT,
        suggested_display_precision=1,
    ),
    ShadowSensorDescription(
        key="energy_session",
        translation_key="energy_session",
        code="x_metrics",
        json_path=("e",),
        scale=0.1,
        device_class=SensorDeviceClass.ENERGY,
        native_unit_of_measurement=UnitOfEnergy.KILO_WATT_HOUR,
        state_class=SensorStateClass.TOTAL_INCREASING,
        suggested_display_precision=1,
    ),
    ShadowSensorDescription(
        key="charge_current",
        translation_key="charge_current",
        code="x_charge_current",
        device_class=SensorDeviceClass.CURRENT,
        native_unit_of_measurement=UnitOfElectricCurrent.AMPERE,
        state_class=SensorStateClass.MEASUREMENT,
        suggested_display_precision=0,
    ),
    ShadowSensorDescription(
        key="max_current_cfg",
        translation_key="max_current_cfg",
        code="x_max_current_cfg",
        device_class=SensorDeviceClass.CURRENT,
        native_unit_of_measurement=UnitOfElectricCurrent.AMPERE,
        state_class=SensorStateClass.MEASUREMENT,
        suggested_display_precision=0,
    ),
    ShadowSensorDescription(
        key="energy_total",
        translation_key="energy_total",
        code="x_charger_info",
        json_path=("e",),
        scale=0.1,
        device_class=SensorDeviceClass.ENERGY,
        native_unit_of_measurement=UnitOfEnergy.KILO_WATT_HOUR,
        state_class=SensorStateClass.TOTAL_INCREASING,
        suggested_display_precision=1,
    ),
    ShadowSensorDescription(
        key="firmware",
        translation_key="firmware",
        code="x_charger_info",
        json_path=("fv",),
        entity_category=EntityCategory.DIAGNOSTIC,
    ),
    ShadowSensorDescription(
        key="rcd_type",
        translation_key="rcd_type",
        code="x_charger_info",
        json_path=("r",),
        entity_category=EntityCategory.DIAGNOSTIC,
    ),
    ShadowSensorDescription(
        key="heartbeat",
        translation_key="heartbeat",
        code="x_heartbeat",
        entity_category=EntityCategory.DIAGNOSTIC,
    ),
    # Additive sensors from the Xtend charger mapping. They only appear when the
    # device actually reports the underlying shadow property or JSON field.
    ShadowSensorDescription(
        key="phase_power_l1",
        translation_key="phase_power_l1",
        code="x_metrics",
        json_path=("L1", 2),
        scale=0.1,
        device_class=SensorDeviceClass.POWER,
        native_unit_of_measurement=UnitOfPower.KILO_WATT,
        state_class=SensorStateClass.MEASUREMENT,
        suggested_display_precision=1,
    ),
    ShadowSensorDescription(
        key="phase_power_l2",
        translation_key="phase_power_l2",
        code="x_metrics",
        json_path=("L2", 2),
        scale=0.1,
        device_class=SensorDeviceClass.POWER,
        native_unit_of_measurement=UnitOfPower.KILO_WATT,
        state_class=SensorStateClass.MEASUREMENT,
        suggested_display_precision=1,
    ),
    ShadowSensorDescription(
        key="phase_power_l3",
        translation_key="phase_power_l3",
        code="x_metrics",
        json_path=("L3", 2),
        scale=0.1,
        device_class=SensorDeviceClass.POWER,
        native_unit_of_measurement=UnitOfPower.KILO_WATT,
        state_class=SensorStateClass.MEASUREMENT,
        suggested_display_precision=1,
    ),
    ShadowSensorDescription(
        key="temperature",
        translation_key="temperature",
        code="x_metrics",
        json_path=("t",),
        scale=0.1,
        device_class=SensorDeviceClass.TEMPERATURE,
        native_unit_of_measurement=UnitOfTemperature.CELSIUS,
        state_class=SensorStateClass.MEASUREMENT,
        entity_category=EntityCategory.DIAGNOSTIC,
        suggested_display_precision=1,
    ),
    ShadowSensorDescription(
        key="session_duration",
        translation_key="session_duration",
        code="x_metrics",
        json_path=("d",),
        scale=0.1,
        device_class=SensorDeviceClass.DURATION,
        native_unit_of_measurement=UnitOfTime.SECONDS,
        suggested_unit_of_measurement=UnitOfTime.MINUTES,
        state_class=SensorStateClass.MEASUREMENT,
        suggested_display_precision=0,
    ),
    ShadowSensorDescription(
        key="cp_voltage",
        translation_key="cp_voltage",
        code="x_charger_info",
        json_path=("cp",),
        device_class=SensorDeviceClass.VOLTAGE,
        native_unit_of_measurement=UnitOfElectricPotential.VOLT,
        state_class=SensorStateClass.MEASUREMENT,
        entity_category=EntityCategory.DIAGNOSTIC,
        entity_registry_enabled_default=False,
        suggested_display_precision=1,
    ),
    ShadowSensorDescription(
        key="last_session_start",
        translation_key="last_session_start",
        code="x_charge_history",
        json_path=("t",),
        device_class=SensorDeviceClass.TIMESTAMP,
    ),
    ShadowSensorDescription(
        key="last_session_duration",
        translation_key="last_session_duration",
        code="x_charge_history",
        json_path=("d",),
        device_class=SensorDeviceClass.DURATION,
        native_unit_of_measurement=UnitOfTime.SECONDS,
        suggested_unit_of_measurement=UnitOfTime.MINUTES,
        suggested_display_precision=0,
    ),
    ShadowSensorDescription(
        key="last_session_energy",
        translation_key="last_session_energy",
        code="x_charge_history",
        json_path=("c",),
        scale=0.1,
        device_class=SensorDeviceClass.ENERGY,
        native_unit_of_measurement=UnitOfEnergy.KILO_WATT_HOUR,
        suggested_display_precision=1,
    ),
    ShadowSensorDescription(
        key="last_alarm",
        translation_key="last_alarm",
        code="x_alarm",
        json_path=("v",),
        device_class=SensorDeviceClass.ENUM,
        options=tuple(WORK_STATE_LABELS.values()),
        value_map=WORK_STATE_LABELS,
        entity_category=EntityCategory.DIAGNOSTIC,
    ),
    ShadowSensorDescription(
        key="last_alarm_time",
        translation_key="last_alarm_time",
        code="x_alarm",
        json_path=("t",),
        device_class=SensorDeviceClass.TIMESTAMP,
        entity_category=EntityCategory.DIAGNOSTIC,
    ),
    ShadowSensorDescription(
        key="charge_mode",
        translation_key="charge_mode",
        code="x_charge_mode",
        json_path=("m",),
        device_class=SensorDeviceClass.ENUM,
        options=CHARGE_MODES,
        value_map={str(index): state for index, state in enumerate(CHARGE_MODES)},
    ),
    # Read-only views of the charger's configuration datapoints (meaning from the
    # evcc and tuya-local references). They are deliberately sensors: these
    # settings gate charging and earthing and are never written by this project.
    ShadowSensorDescription(
        key="plug_and_charge",
        translation_key="plug_and_charge",
        code="x_plug_charge",
        device_class=SensorDeviceClass.ENUM,
        options=ON_OFF_STATES,
        value_map=ON_OFF_MAP,
        entity_category=EntityCategory.DIAGNOSTIC,
    ),
    ShadowSensorDescription(
        key="nfc_authorization",
        translation_key="nfc_authorization",
        code="x_nfc_cfg",
        device_class=SensorDeviceClass.ENUM,
        options=ON_OFF_STATES,
        value_map=ON_OFF_MAP,
        entity_category=EntityCategory.DIAGNOSTIC,
    ),
    ShadowSensorDescription(
        key="earth_free_option",
        translation_key="earth_free_option",
        code="x_earch_free_cfg",
        device_class=SensorDeviceClass.ENUM,
        options=ON_OFF_STATES,
        value_map=ON_OFF_MAP,
        entity_category=EntityCategory.DIAGNOSTIC,
    ),
    ShadowSensorDescription(
        key="earthing_action",
        translation_key="earthing_action",
        code="x_socket_cfg",
        device_class=SensorDeviceClass.ENUM,
        options=EARTHING_ACTIONS,
        value_map={str(index): state for index, state in enumerate(EARTHING_ACTIONS)},
        entity_category=EntityCategory.DIAGNOSTIC,
    ),
    ShadowSensorDescription(
        key="product_variant",
        translation_key="product_variant",
        code="x_product_varient",
        device_class=SensorDeviceClass.ENUM,
        options=PRODUCT_VARIANTS,
        value_map={str(index): state for index, state in enumerate(PRODUCT_VARIANTS)},
        entity_category=EntityCategory.DIAGNOSTIC,
    ),
)


def has_shadow_sensors(device: TuyaDevice) -> bool:
    """Return True when at least one mapped shadow code is present."""
    return any(
        description.code in device.shadow for description in CHARGER_SHADOW_SENSORS
    )


def shadow_firmware(device: TuyaDevice) -> str | None:
    """Return the verified firmware value for the device registry, if present."""
    description = next(
        item for item in CHARGER_SHADOW_SENSORS if item.key == "firmware"
    )
    value = shadow_value(device.shadow, description)
    return str(value) if value not in (None, "") else None


def shadow_value(
    shadow: dict[str, TuyaShadowProperty], description: ShadowSensorDescription
) -> Any:
    """Extract, scale and normalize the value for one shadow sensor."""
    prop = shadow.get(description.code)
    if prop is None:
        return None
    value = prop.value if hasattr(prop, "value") else prop.get("value")
    # Tuya returns structured shadow properties as JSON strings.
    if isinstance(value, str) and value[:1] in ("{", "["):
        try:
            value = json.loads(value)
        except ValueError:
            return None
    for part in description.json_path:
        if isinstance(value, dict):
            value = value.get(str(part))
        elif isinstance(value, (list, tuple)) and isinstance(part, int):
            if part >= len(value):
                return None
            value = value[part]
        else:
            return None
        if value is None:
            return None
    if description.value_map is not None:
        key = str(value)
        if (
            isinstance(value, (int, float))
            and not isinstance(value, bool)
            and float(value).is_integer()
        ):
            key = str(int(value))
        mapped = (
            description.value_map.get(key)
            or description.value_map.get(key.casefold())
            or description.value_map.get(key.upper())
        )
        if mapped is not None:
            return mapped
    # An enum sensor reports its option as a string. Tuya sends numeric codes
    # such as 300 as integers, and Home Assistant rejects any state that is not
    # one of the declared option strings.
    if description.device_class is SensorDeviceClass.ENUM:
        state = str(value)
        if description.options and state not in description.options:
            return None
        return state
    if description.device_class is SensorDeviceClass.TIMESTAMP and isinstance(
        value, str
    ):
        parsed = dt_util.parse_datetime(value)
        if parsed is None:
            return None
        # Tuya does not send a timezone; treat naive device timestamps as UTC
        # instead of silently reinterpreting them in the HA host's timezone.
        return (
            parsed.replace(tzinfo=UTC)
            if parsed.tzinfo is None
            else dt_util.as_utc(parsed)
        )
    if description.device_class in _NUMERIC_SHADOW_CLASSES and isinstance(value, str):
        try:
            value = float(value)
        except ValueError:
            return None
    if description.scale != 1.0:
        try:
            return round(float(value) * description.scale, 3)
        except (TypeError, ValueError):
            return None
    return value
