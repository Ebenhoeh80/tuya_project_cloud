"""Event platform for alarm messages that announce a detection."""

from __future__ import annotations

import base64
import binascii
import hashlib
import json
import logging
from typing import Any

from homeassistant.components.event import EventEntity, EventEntityDescription
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from .discovery import DynamicEntityAdder
from .entity import TuyaProjectCloudEntity

_LOGGER = logging.getLogger(__name__)
PARALLEL_UPDATES = 0

ALARM_MESSAGE_CODE = "alarm_message"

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


def _collect_entities(entry: Any) -> list[TuyaAlarmEvent]:
    """Create one alarm event entity for each device whose shadow reports it.

    Events need the shadow value, because only the shadow carries stable image
    paths. Devices without that value get no entity.
    """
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
        if ALARM_MESSAGE_CODE in device.shadow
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

    @property
    def dps_value(self) -> Any:
        """Return the shadow value of the alarm message."""
        device = self._tuya_device
        prop = device.shadow.get(self._dps_code) if device else None
        return prop.value if prop is not None else None

    @callback
    def _handle_coordinator_update(self) -> None:
        """Fire an event for a new detection, then refresh the state."""
        previous = self._last_digest
        raw = self.dps_value
        self._last_digest, event_type = next_alarm_state(previous, raw)
        if self._last_digest != previous:
            device = self._tuya_device
            prop = device.shadow.get(self._dps_code) if device else None
            _LOGGER.warning(
                "alarm trace obj=%s prev=%s now=%s shadow_time=%s event=%s",
                id(self),
                previous[:8] if previous else None,
                self._last_digest[:8] if self._last_digest else None,
                getattr(prop, "time", None),
                event_type,
            )
        if event_type:
            self._trigger_event(event_type)
        super()._handle_coordinator_update()
