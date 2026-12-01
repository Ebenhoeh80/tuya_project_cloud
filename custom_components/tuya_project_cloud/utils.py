"""Small shared helpers for the Tuya Project Cloud integration."""

from __future__ import annotations

import hashlib
import re
from typing import Any

# Fragments are checked after removing separators and case, so variants such as
# "AccessToken", "M3U8" or "hls_url_signed" are redacted as well.
SENSITIVE_FRAGMENTS = (
    "token",
    "secret",
    "credential",
    "password",
    "signature",
    "stream",
    "url",
    "m3u8",
    "localkey",
    "ownerid",
    "uid",
    "latitude",
    "longitude",
    "location",
    "gps",
)
# Location-like keys are matched exactly: a generic "address" fragment would
# also redact unrelated fields such as ip_address.
_SENSITIVE_EXACT_KEYS = frozenset({"address", "homeaddress", "postaladdress"})
_URL_PATTERN = re.compile(r"https?://\S+", re.IGNORECASE)
# Tuya device and product names may arrive as CJK text or contain full-width
# punctuation. Neither is readable in a German or English Home Assistant UI, so
# those characters are replaced with a separator and the remaining ASCII/Latin
# part is used. An exclusively CJK name falls back to the localized category
# label supplied by the caller.
_UNREADABLE_CHARACTERS = re.compile(
    r"[\u1100-\u11ff\u3040-\u30ff\u3400-\u9fff\uf900-\ufaff\uff00-\uffef]"
)


def has_unreadable_text(value: object) -> bool:
    """Return whether a label contains CJK or full-width characters."""
    return bool(_UNREADABLE_CHARACTERS.search("" if value is None else str(value)))


def readable_label(value: object, fallback: str = "") -> str:
    """Return a UI-safe label without CJK or full-width characters."""
    text = "" if value is None else str(value)
    cleaned = _UNREADABLE_CHARACTERS.sub(" ", text)
    cleaned = re.sub(r"\s+", " ", cleaned).strip(" \t\r\n-_/:;,.|")
    return cleaned or fallback


_UNIT_ALIASES = {
    "c": "°C",
    "℃": "°C",
    "°c": "°C",
    "f": "°F",
    "℉": "°F",
    "°f": "°F",
    "%": "%",
    "percent": "%",
    "v": "V",
    "a": "A",
    "ma": "mA",
    "w": "W",
    "kw": "kW",
    "kwh": "kWh",
    "ug/m3": "µg/m³",
    "μg/m3": "µg/m³",
    "µg/m3": "µg/m³",
    "ug/m³": "µg/m³",
    "ppm": "ppm",
    "dbm": "dBm",
    "s": "s",
    "min": "min",
    "h": "h",
}


def normalize_unit(value: object) -> str | None:
    """Return a canonical unit for common Tuya aliases, if known."""
    text = "" if value is None else str(value).strip()
    if not text:
        return None
    return _UNIT_ALIASES.get(re.sub(r"\s+", "", text).casefold(), text)


def redact_identifier(value: Any) -> str:
    """Return a stable pseudonym for an ID used in logs or diagnostics.

    The original Tuya device ID is never exposed. The prefix is stable enough to
    correlate repeated messages for the same device without printing the ID.
    """
    text = "" if value is None else str(value)
    return hashlib.sha256(text.encode("utf-8")).hexdigest()[:12]


def _is_sensitive_key(key: Any) -> bool:
    """Return True when a diagnostics key may carry a secret or a stream URL."""
    normalized = re.sub(r"[^a-z0-9]", "", str(key).lower())
    return normalized in _SENSITIVE_EXACT_KEYS or any(
        fragment in normalized for fragment in SENSITIVE_FRAGMENTS
    )


def redact_value(value: Any) -> Any:
    """Recursively redact secrets and URLs from diagnostics payloads."""
    if isinstance(value, dict):
        return {
            key: "**REDACTED**" if _is_sensitive_key(key) else redact_value(item)
            for key, item in value.items()
        }
    if isinstance(value, (list, tuple)):
        return [redact_value(item) for item in value]
    if isinstance(value, str) and _URL_PATTERN.search(value):
        return "**REDACTED**"
    return value


def error_label(err: BaseException) -> str:
    """Describe an error for debug logs without echoing its raw message."""
    name = type(err).__name__
    code = getattr(err, "code", None)
    return f"{name}(code={code})" if isinstance(code, int) else name


def coerce_float(value: Any) -> float | None:
    """Convert a DPS value to float without raising on unexpected Tuya data."""
    if value is None or isinstance(value, bool):
        return None
    try:
        return float(value)
    except (TypeError, ValueError):
        return None


def coerce_int(value: Any) -> int | None:
    """Convert a DPS value to int without raising on unexpected Tuya data."""
    number = coerce_float(value)
    return int(number) if number is not None else None
