"""Event platform for alarm messages that announce a detection."""

from __future__ import annotations

import base64
import binascii
import hashlib
import json
from typing import Any

from homeassistant.components.event import EventEntity, EventEntityDescription
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from .discovery import DynamicEntityAdder
from .entity import TuyaProjectCloudEntity

PARALLEL_UPDATES = 0

ALARM_MESSAGE_CODE = "alarm_message"

# Event types by the ``cmd`` field of the alarm payload. ``ipc_human`` (pan/tilt
# camera) and ``ipc_doorbell`` (door viewer) are verified on live devices; other
# commands are ignored instead of guessed.
EVENT_TYPES_BY_CMD: dict[str, str] = {
    "ipc_human": "human_detected",
    "ipc_doorbell": "doorbell_message",
}


def _identity(raw: str) -> str:
    """Return what identifies one alarm: its command, type and image paths.

    Tuya signs the image URLs anew on every read, so the query string changes
    while the image stays the same. Only the path identifies an image.
    """
    try:
        payload = json.loads(base64.b64decode(raw, validate=True))
    except (binascii.Error, ValueError, TypeError):
        return raw
    if not isinstance(payload, dict):
        return raw
    files = payload.get("files")
    paths = (
        [str(item).split("?", 1)[0] for item in files]
        if isinstance(files, list)
        else []
    )
    return json.dumps(
        {"cmd": payload.get("cmd"), "type": payload.get("type"), "files": paths},
        sort_keys=True,
    )


def _digest(raw: Any) -> str | None:
    """Return a digest of a non-empty alarm value's identity, or None."""
    if not isinstance(raw, str) or not raw:
        return None
    return hashlib.sha256(_identity(raw).encode()).hexdigest()


def _event_type(raw: str) -> str | None:
    """Return the event type of a base64 JSON alarm payload, if it has one."""
    try:
        payload = json.loads(base64.b64decode(raw, validate=True))
    except (binascii.Error, ValueError, TypeError):
        return None
    if not isinstance(payload, dict):
        return None
    cmd = payload.get("cmd")
    return EVENT_TYPES_BY_CMD.get(cmd) if isinstance(cmd, str) else None


def next_alarm_state(
    previous_digest: str | None, raw: Any
) -> tuple[str | None, str | None]:
    """Return the new digest and the event to fire for an alarm value.

    The first value only sets the baseline, so a restart does not replay the
    last detection. An identical value is not a new event, and a missing value
    keeps the previous digest.
    """
    digest = _digest(raw)
    if digest is None or digest == previous_digest:
        return previous_digest, None
    if previous_digest is None:
        return digest, None
    return digest, _event_type(raw)


def _collect_entities(entry: Any) -> list[TuyaAlarmEvent]:
    """Create one alarm event entity for each device that reports the code."""
    coordinator = entry.runtime_data
    return [
        TuyaAlarmEvent(
            coordinator,
            device,
            EventEntityDescription(
                key=ALARM_MESSAGE_CODE,
                translation_key=ALARM_MESSAGE_CODE,
            ),
            ALARM_MESSAGE_CODE,
        )
        for device in (coordinator.data or {}).values()
        if ALARM_MESSAGE_CODE in device.status
    ]


async def async_setup_entry(
    hass: HomeAssistant,
    entry: Any,
    async_add_entities: AddEntitiesCallback,
) -> None:
    """Set up alarm event entities."""
    adder = DynamicEntityAdder(async_add_entities)
    adder.add(_collect_entities(entry))
    adder.register(entry, lambda: _collect_entities(entry))


class TuyaAlarmEvent(TuyaProjectCloudEntity, EventEntity):
    """Fires when the device reports a new detection."""

    _attr_event_types = sorted(set(EVENT_TYPES_BY_CMD.values()))

    def __init__(
        self,
        coordinator: Any,
        device: Any,
        description: EventEntityDescription,
        dps_code: str,
    ) -> None:
        """Initialize the entity without a baseline digest."""
        super().__init__(coordinator, device, description, dps_code)
        self._last_digest: str | None = None

    @callback
    def _handle_coordinator_update(self) -> None:
        """Fire an event for a new detection, then refresh the state."""
        self._last_digest, event_type = next_alarm_state(
            self._last_digest, self.dps_value
        )
        if event_type:
            self._trigger_event(event_type)
        super()._handle_coordinator_update()
