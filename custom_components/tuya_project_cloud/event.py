"""Event platform for alarm messages and doorbell pictures."""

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
DOORBELL_PIC_CODE = "doorbell_pic"
DOORBELL_PICTURE_EVENT = "doorbell_picture"

# Event types by the ``cmd`` field of the alarm payload. ``ipc_human`` (pan/tilt
# camera) and ``ipc_doorbell`` (door viewer) are verified on live devices; other
# commands are ignored instead of guessed.
EVENT_TYPES_BY_CMD: dict[str, str] = {
    "ipc_human": "human_detected",
    "ipc_doorbell": "doorbell_message",
}


def _image_path(item: Any) -> str | None:
    """Return the stable path of one image entry in the shadow payload.

    The status payload stores each image as encrypted data with a fresh IV on
    every read, so it cannot identify an image. Such entries return None.
    """
    if isinstance(item, list | tuple) and item and isinstance(item[0], str):
        return item[0].split("?", 1)[0]
    if isinstance(item, str):
        return item.split("?", 1)[0]
    return None


def _identity(raw: str) -> str:
    """Return what identifies one alarm: its command, type and image paths."""
    try:
        payload = json.loads(base64.b64decode(raw, validate=True))
    except (binascii.Error, ValueError, TypeError):
        return raw
    if not isinstance(payload, dict):
        return raw
    files = payload.get("files")
    paths = [_image_path(item) for item in files] if isinstance(files, list) else []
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


def _strip_query(value: Any) -> Any:
    """Remove signed query strings from every string inside a value."""
    if isinstance(value, str):
        return value.split("?", 1)[0]
    if isinstance(value, list | tuple):
        return [_strip_query(item) for item in value]
    if isinstance(value, dict):
        return {key: _strip_query(item) for key, item in value.items()}
    return value


def _picture_digest(raw: Any) -> str:
    """Return a digest of a picture value without its signed query strings."""
    body = json.dumps(_strip_query(raw), sort_keys=True, default=str)
    return hashlib.sha256(body.encode()).hexdigest()


def next_picture_state(previous: str | None, raw: Any) -> tuple[str | None, str | None]:
    """Return the new picture state and the event to fire.

    ``previous`` is None before the first value (no baseline yet), an empty
    string when the baseline has no picture, and a digest otherwise. A picture
    that appears after an empty baseline is a new event; a value that is only
    re-signed is not.
    """
    if raw is None or raw == "" or raw == {} or raw == []:
        return ("" if previous is None else previous), None
    digest = _picture_digest(raw)
    if previous is None:
        return digest, None
    if digest == previous:
        return previous, None
    return digest, DOORBELL_PICTURE_EVENT


def _collect_entities(entry: Any) -> list[EventEntity]:
    """Create the event entities each device's shadow supports.

    Events need the shadow value, because only the shadow carries stable image
    paths. Devices without these values get no entity.
    """
    coordinator = entry.runtime_data
    entities: list[EventEntity] = []
    for device in (coordinator.data or {}).values():
        if ALARM_MESSAGE_CODE in device.shadow:
            entities.append(
                TuyaAlarmEvent(
                    coordinator,
                    device,
                    EventEntityDescription(
                        key=ALARM_MESSAGE_CODE,
                        translation_key=ALARM_MESSAGE_CODE,
                    ),
                    ALARM_MESSAGE_CODE,
                )
            )
        if DOORBELL_PIC_CODE in device.shadow:
            entities.append(
                TuyaDoorbellPicture(
                    coordinator,
                    device,
                    EventEntityDescription(
                        key=DOORBELL_PIC_CODE,
                        translation_key=DOORBELL_PICTURE_EVENT,
                    ),
                    DOORBELL_PIC_CODE,
                )
            )
    return entities


async def async_setup_entry(
    hass: HomeAssistant,
    entry: Any,
    async_add_entities: AddEntitiesCallback,
) -> None:
    """Set up alarm and doorbell picture event entities."""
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

    @property
    def dps_value(self) -> Any:
        """Return the shadow value of the alarm message."""
        device = self._tuya_device
        prop = device.shadow.get(self._dps_code) if device else None
        return prop.value if prop is not None else None

    @callback
    def _handle_coordinator_update(self) -> None:
        """Fire an event for a new detection, then refresh the state."""
        self._last_digest, event_type = next_alarm_state(
            self._last_digest, self.dps_value
        )
        if event_type:
            self._trigger_event(event_type)
        super()._handle_coordinator_update()


class TuyaDoorbellPicture(TuyaProjectCloudEntity, EventEntity):
    """Fires when the door viewer reports a new doorbell picture."""

    def __init__(
        self,
        coordinator: Any,
        device: Any,
        description: EventEntityDescription,
        dps_code: str,
    ) -> None:
        """Initialize the entity without a baseline state."""
        super().__init__(coordinator, device, description, dps_code)
        self._attr_event_types = [DOORBELL_PICTURE_EVENT]
        self._last_state: str | None = None

    @property
    def dps_value(self) -> Any:
        """Return the shadow value of the doorbell picture."""
        device = self._tuya_device
        prop = device.shadow.get(self._dps_code) if device else None
        return prop.value if prop is not None else None

    @callback
    def _handle_coordinator_update(self) -> None:
        """Fire an event for a new picture, then refresh the state."""
        self._last_state, event_type = next_picture_state(
            self._last_state, self.dps_value
        )
        if event_type:
            self._trigger_event(event_type)
        super()._handle_coordinator_update()
