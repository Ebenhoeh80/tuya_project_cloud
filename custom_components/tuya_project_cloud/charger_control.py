"""Safe charge-current control for the dé EV Charger.

The charger publishes its allowed currents in ``x_adjust_current`` (a read-only
list such as ``[6, 8, 10, 13, 16]``) and its installation limit in
``x_max_current_cfg``. Only ``x_charge_current`` is ever written, and only to a
value from that list that does not exceed the installation limit.
"""

from __future__ import annotations

import json
from typing import Any

from .api import TuyaShadowProperty
from .const import CHARGE_CURRENT_CODE, CHARGE_LEVELS_CODE, CHARGE_MAX_CODE
from .utils import coerce_float


def _raw_value(prop: TuyaShadowProperty | dict[str, Any] | None) -> Any:
    """Return the raw value of a shadow property."""
    if prop is None:
        return None
    return prop.value if hasattr(prop, "value") else prop.get("value")


def current_setpoint(shadow: dict[str, TuyaShadowProperty]) -> int | None:
    """Return the charge-current setpoint reported by the device, in amperes."""
    value = coerce_float(_raw_value(shadow.get(CHARGE_CURRENT_CODE)))
    return int(value) if value is not None and value.is_integer() else None


def installation_limit(shadow: dict[str, TuyaShadowProperty]) -> int | None:
    """Return the configured installation maximum, in amperes."""
    value = coerce_float(_raw_value(shadow.get(CHARGE_MAX_CODE)))
    return int(value) if value is not None and value > 0 else None


def allowed_levels(shadow: dict[str, TuyaShadowProperty]) -> list[int]:
    """Return the sorted currents the device allows, capped by the limit."""
    raw = _raw_value(shadow.get(CHARGE_LEVELS_CODE))
    if isinstance(raw, str):
        try:
            raw = json.loads(raw)
        except ValueError:
            return []
    if not isinstance(raw, list):
        return []
    limit = installation_limit(shadow)
    levels: set[int] = set()
    for item in raw:
        value = coerce_float(item)
        if value is None or not value.is_integer() or value <= 0:
            continue
        if limit is not None and value > limit:
            continue
        levels.add(int(value))
    return sorted(levels)


def supports_charge_control(shadow: dict[str, TuyaShadowProperty]) -> bool:
    """Return whether the shadow offers a setpoint and at least two levels."""
    return CHARGE_CURRENT_CODE in shadow and len(allowed_levels(shadow)) >= 2


def pick_level(requested: float, levels: list[int]) -> int | None:
    """Round a request down to the next allowed level.

    Rounding down never exceeds what the user asked for. A request below the
    lowest level is rejected instead of being raised to it.
    """
    candidates = [level for level in levels if level <= requested]
    return max(candidates) if candidates else None
