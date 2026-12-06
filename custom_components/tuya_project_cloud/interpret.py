"""Interpret verified Tuya integer DPS values.

Home Assistant's Tuya integration divides integer datapoints by ``10**scale``.
This module takes the scale from the device specification and keeps units and
classes fixed for the few codes verified in this project. The interpretation is
captured when the entity is set up so that metadata and values cannot drift
apart if specifications change later.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from homeassistant.components.sensor import SensorDeviceClass, SensorStateClass

from .api import TuyaFunction
from .utils import coerce_float, normalize_unit


@dataclass(frozen=True, slots=True)
class DpsSensorInterpretation:
    """Verified metadata for one interpreted DPS code."""

    translation_key: str
    device_class: SensorDeviceClass | None = None
    native_unit: str | None = None
    suggested_unit: str | None = None
    state_class: SensorStateClass | None = None
    precision: int | None = None


# These four codes are verified against Home Assistant Core's Tuya sensor
# definitions and the live product specifications in this project. Units and
# classes are fixed; only the scale comes from the device. Nothing else is
# guessed.
INTERPRETATIONS: dict[str, DpsSensorInterpretation] = {
    "cur_power": DpsSensorInterpretation(
        translation_key="dps_power_value",
        device_class=SensorDeviceClass.POWER,
        native_unit="W",
        state_class=SensorStateClass.MEASUREMENT,
        precision=1,
    ),
    "cur_voltage": DpsSensorInterpretation(
        translation_key="dps_voltage_value",
        device_class=SensorDeviceClass.VOLTAGE,
        native_unit="V",
        state_class=SensorStateClass.MEASUREMENT,
        precision=1,
    ),
    "cur_current": DpsSensorInterpretation(
        translation_key="dps_current_value",
        device_class=SensorDeviceClass.CURRENT,
        native_unit="mA",
        suggested_unit="A",
        state_class=SensorStateClass.MEASUREMENT,
        precision=1,
    ),
    # add_ele reports a single energy value, not a verified running counter: a
    # plug that ran nine wash cycles shows 0.001 kWh. It is therefore a plain
    # measurement without a total state class, so statistics do not read each
    # change as a meter reading.
    "add_ele": DpsSensorInterpretation(
        translation_key="dps_energy_value",
        native_unit="kWh",
        suggested_unit="kWh",
        state_class=SensorStateClass.MEASUREMENT,
        precision=3,
    ),
    # Room sensors such as a TH06 temperature/humidity sensor. Verified on
    # 2026-11-30: the raw readings 161 and 55 match the 16.1 degC and 55 % that
    # the original Tuya integration shows for the same device (scale 1 and 0).
    "humidity_value": DpsSensorInterpretation(
        translation_key="dps_humidity_value_2",
        device_class=SensorDeviceClass.HUMIDITY,
        native_unit="%",
        state_class=SensorStateClass.MEASUREMENT,
        precision=1,
    ),
    "va_temperature": DpsSensorInterpretation(
        translation_key="dps_temperature_value_2",
        device_class=SensorDeviceClass.TEMPERATURE,
        native_unit="°C",
        state_class=SensorStateClass.MEASUREMENT,
        precision=1,
    ),
    "temp_current": DpsSensorInterpretation(
        translation_key="dps_temperature_value_3",
        device_class=SensorDeviceClass.TEMPERATURE,
        native_unit="°C",
        state_class=SensorStateClass.MEASUREMENT,
        precision=1,
    ),
}

# Measurement sensors are primary entities in the original Tuya integration;
# only battery and technical values are diagnostics.
PRIMARY_MEASUREMENT_CLASSES = frozenset(
    {SensorDeviceClass.TEMPERATURE, SensorDeviceClass.HUMIDITY}
)

# Opt-in extensions. Their units are well known from the Tuya standard, but
# applying them changes displayed values on existing installations. They are
# therefore only used when "normalize_units" is enabled in the options.
EXTENDED_INTERPRETATIONS: dict[str, DpsSensorInterpretation] = {
    "battery": DpsSensorInterpretation(
        translation_key="dps_battery_value",
        device_class=SensorDeviceClass.BATTERY,
        native_unit="%",
        state_class=SensorStateClass.MEASUREMENT,
        precision=0,
    ),
    "humidity": DpsSensorInterpretation(
        translation_key="dps_humidity_value",
        device_class=SensorDeviceClass.HUMIDITY,
        native_unit="%",
        state_class=SensorStateClass.MEASUREMENT,
        precision=1,
    ),
    "temperature": DpsSensorInterpretation(
        translation_key="dps_temperature_value",
        device_class=SensorDeviceClass.TEMPERATURE,
        native_unit="°C",
        state_class=SensorStateClass.MEASUREMENT,
        precision=1,
    ),
    "pm25": DpsSensorInterpretation(
        translation_key="dps_pm25_value",
        device_class=SensorDeviceClass.PM25,
        native_unit="µg/m³",
        state_class=SensorStateClass.MEASUREMENT,
        precision=0,
    ),
    "pm25_value": DpsSensorInterpretation(
        translation_key="dps_pm25_value_2",
        device_class=SensorDeviceClass.PM25,
        native_unit="µg/m³",
        state_class=SensorStateClass.MEASUREMENT,
        precision=0,
    ),
    "pm10": DpsSensorInterpretation(
        translation_key="dps_pm10_value",
        device_class=SensorDeviceClass.PM10,
        native_unit="µg/m³",
        state_class=SensorStateClass.MEASUREMENT,
        precision=0,
    ),
    "co2": DpsSensorInterpretation(
        translation_key="dps_co2_value",
        device_class=SensorDeviceClass.CO2,
        native_unit="ppm",
        state_class=SensorStateClass.MEASUREMENT,
        precision=0,
    ),
    "co2_value": DpsSensorInterpretation(
        translation_key="dps_co2_value_2",
        device_class=SensorDeviceClass.CO2,
        native_unit="ppm",
        state_class=SensorStateClass.MEASUREMENT,
        precision=0,
    ),
    "signal": DpsSensorInterpretation(
        translation_key="dps_signal_value",
        device_class=SensorDeviceClass.SIGNAL_STRENGTH,
        native_unit="dBm",
        state_class=SensorStateClass.MEASUREMENT,
        precision=0,
    ),
}


def _has_valid_scale(definition: TuyaFunction | None) -> bool:
    """Return whether the definition carries a usable integer scale."""
    if definition is None:
        return False
    scale = definition.values.get("scale")
    if isinstance(scale, bool):
        return False
    if isinstance(scale, str) and scale.strip().isdigit():
        scale = int(scale)
    return isinstance(scale, int) and 0 <= scale <= 6


def interpretation_for(
    code: str, definition: TuyaFunction | None, *, extended: bool = False
) -> DpsSensorInterpretation | None:
    """Return metadata for an integer DP with a usable scale.

    Extended mappings are opt-in. If the device specification states a unit that
    normalizes to something else, no interpretation is returned so that a wrong
    device class or unit is never attached to a reading.
    """
    if definition is None:
        return None
    if definition.type.lower() != "integer":
        return None
    if not _has_valid_scale(definition):
        return None
    table = (
        {**INTERPRETATIONS, **EXTENDED_INTERPRETATIONS} if extended else INTERPRETATIONS
    )
    interpretation = table.get(code)
    if interpretation is None:
        return None
    raw_unit = normalize_unit(definition.values.get("unit"))
    if (
        raw_unit
        and interpretation.native_unit
        and raw_unit != interpretation.native_unit
    ):
        return None
    return interpretation


def interpreted_value(
    value: Any,
    definition: TuyaFunction | None,
    interpretation: DpsSensorInterpretation | None,
) -> Any:
    """Apply the setup-time ``value / 10**scale`` decision to a new reading.

    The interpretation and definition are captured when the entity is created.
    Without both, the original value is returned unchanged. Out-of-range and
    non-numeric readings become ``None`` for integer datapoints, matching Home
    Assistant's Tuya type information.
    """
    if interpretation is None:
        return value
    if definition is None or definition.type.lower() != "integer":
        return value
    if value is None or isinstance(value, bool):
        return value

    number = coerce_float(value)
    if number is None:
        return None

    minimum = definition.values.get("min")
    maximum = definition.values.get("max")
    if (
        isinstance(minimum, (int, float))
        and not isinstance(minimum, bool)
        and number < minimum
    ):
        return None
    if (
        isinstance(maximum, (int, float))
        and not isinstance(maximum, bool)
        and number > maximum
    ):
        return None

    if not _has_valid_scale(definition):
        return value
    scale = definition.values.get("scale")
    if isinstance(scale, str):
        scale = int(scale)
    return round(number / (10**scale), 6)
