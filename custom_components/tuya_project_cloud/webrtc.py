"""Native WebRTC signalling for Tuya IPC cameras.

Xtend Tuya showed that Tuya cameras can stream continuously when Home
Assistant negotiates WebRTC directly instead of asking its HLS worker to
follow short-lived signed playlists. This module keeps the same access-id and
secret login as the rest of the integration: the WebRTC configuration and the
IPC MQTT hub credentials are both fetched with the project token.
"""

from __future__ import annotations

import asyncio
import base64
import binascii
import json
import logging
import re
import time
from dataclasses import dataclass, field
from typing import Any
from urllib.parse import urlsplit

from cryptography.exceptions import InvalidTag
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from homeassistant.components.camera.webrtc import (
    WebRTCAnswer,
    WebRTCCandidate,
    WebRTCClientConfiguration,
    WebRTCError,
    WebRTCSendMessage,
)
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import HomeAssistantError
from paho.mqtt import client as mqtt
from paho.mqtt.enums import CallbackAPIVersion
from webrtc_models import (
    RTCConfiguration,
    RTCIceCandidateInit,
    RTCIceServer,
)

from .api import TuyaApiError, TuyaOpenApi
from .const import (
    WEBRTC_ANSWER_WAIT,
    WEBRTC_CONFIG_TTL,
    WEBRTC_MODE,
    WEBRTC_MQTT_CONNECT_TIMEOUT,
    WEBRTC_MQTT_KEEPALIVE,
    WEBRTC_MQTT_STALL_TIMEOUT,
    WEBRTC_MQTT_TOPICS,
    WEBRTC_PROTOCOL,
    WEBRTC_PUBLISH_TIMEOUT,
    WEBRTC_RESOLUTION_PROTOCOL,
    WEBRTC_SESSION_TTL,
)
from .utils import redact_identifier
from .webrtc_sdp import (
    ENDLINE,
    fix_answer,
    section_modes,
    strip_candidates,
    strip_extmap,
)

_LOGGER = logging.getLogger(__name__)


def _mqtt_config_ttl(raw: dict[str, Any]) -> float:
    """Return the IPC hub config lifetime from Tuya's ``expire_time``.

    Xtend Tuya renews the MQTT configuration from the server-provided expiry
    instead of assuming a fixed lifetime. A 30 s guard covers clock skew and a
    renewal in flight; missing or malformed values fall back to the validated
    default and are bounded to a sane range.
    """
    try:
        expires_in = int(raw.get("expire_time", 0))
    except (TypeError, ValueError):
        expires_in = 0
    if expires_in <= 0:
        return float(WEBRTC_CONFIG_TTL)
    return float(min(max(expires_in - 30, 60), 3600))


@dataclass(slots=True)
class _CameraConfig:
    """Validated, memory-only WebRTC configuration for one camera."""

    raw: dict[str, Any]
    auth: str
    moto_id: str
    protocol: str
    valid_until: float

    @property
    def ices(self) -> list[dict[str, Any]]:
        """Return ICE server definitions from the cloud configuration."""
        p2p = self.raw.get("p2p_config")
        if not isinstance(p2p, dict):
            return []
        ices = p2p.get("ices")
        if isinstance(ices, str):
            try:
                ices = json.loads(ices)
            except ValueError:
                return []
        return (
            [item for item in ices if isinstance(item, dict)]
            if isinstance(ices, list)
            else []
        )

    @property
    def videos(self) -> list[dict[str, Any]]:
        """Return the camera's advertised video streams, if any."""
        skill = self.raw.get("skill")
        if isinstance(skill, str):
            try:
                skill = json.loads(skill)
            except ValueError:
                return []
        videos = skill.get("videos") if isinstance(skill, dict) else None
        return (
            [video for video in videos if isinstance(video, dict)]
            if isinstance(videos, list)
            else []
        )

    @property
    def stream_type(self) -> int:
        """Return the highest-resolution stream type advertised by the camera."""
        best_type = 1
        best_size = -1
        for video in self.videos:
            stream_type = video.get("streamType")
            try:
                size = int(video.get("width", 0)) * int(video.get("height", 0))
            except (TypeError, ValueError):
                continue
            if isinstance(stream_type, int) and size > best_size:
                best_size = size
                best_type = stream_type
        return best_type

    @property
    def has_multiple_streams(self) -> bool:
        """Return whether the camera advertises more than one video stream."""
        return len(self.videos) > 1

    @property
    def is_valid(self) -> bool:
        """Return whether the cached configuration can still be used."""
        return time.monotonic() < self.valid_until


@dataclass(slots=True)
class _Session:
    """One WebRTC offer/answer exchange."""

    session_id: str
    device_id: str
    config: _CameraConfig
    send_message: WebRTCSendMessage
    offer_sdp: str
    offer_modes: dict[str, str] = field(default_factory=dict)
    # Browser candidates wait here until Tuya answers; camera candidates wait
    # separately so neither direction is echoed back to its sender.
    local_candidates: list[str] = field(default_factory=list)
    remote_candidates: list[str] = field(default_factory=list)
    answer_sent: bool = False
    created: float = field(default_factory=time.monotonic)
    timers: list[Any] = field(default_factory=list)

    @property
    def expired(self) -> bool:
        """Return whether the session exceeded its useful lifetime."""
        return time.monotonic() - self.created > WEBRTC_SESSION_TTL


class TuyaWebRTCManager:
    """Own Tuya WebRTC configuration, IPC MQTT and active sessions."""

    def __init__(self, hass: HomeAssistant, client: TuyaOpenApi) -> None:
        """Initialize the manager; MQTT is only started when a camera needs it."""
        self.hass = hass
        self.client = client
        self._configs: dict[str, _CameraConfig] = {}
        self._config_lock = asyncio.Lock()
        self._connect_lock = asyncio.Lock()
        self._mqtt_config: dict[str, Any] | None = None
        self._mqtt_valid_until = 0.0
        self._mqtt_client: mqtt.Client | None = None
        self._connected = asyncio.Event()
        self._last_connect_rc: Any = None
        self._last_message = 0.0
        self._sessions: dict[str, _Session] = {}
        self._closed = False

    async def async_close(self) -> None:
        """Stop MQTT and drop all sessions on config-entry unload."""
        self._closed = True
        self._connected.clear()
        self._sessions.clear()
        client = self._mqtt_client
        self._mqtt_client = None
        if client is not None:
            try:
                await self.hass.async_add_executor_job(self._stop_client, client)
            except (OSError, RuntimeError):
                _LOGGER.debug("Could not cleanly stop the Tuya IPC MQTT client")

    def _raise_if_closed(self) -> None:
        """Abort a connection attempt that started before the entry unloaded."""
        if self._closed:
            raise HomeAssistantError("Tuya WebRTC is not available")

    @staticmethod
    def _stop_client(client: mqtt.Client) -> None:
        """Stop a paho client without blocking the event loop."""
        client.loop_stop()
        client.disconnect()

    @staticmethod
    def _mask_topic(topic: str) -> str:
        """Keep topic structure visible without exposing identifiers."""
        return re.sub(r"[A-Za-z0-9]{4,}", "X", topic)

    async def async_prepare(self, device_id: str) -> bool:
        """Return whether WebRTC signalling is usable for a camera."""
        if self._closed:
            return False
        try:
            config = await self._async_get_config(device_id)
        except (TuyaApiError, OSError):
            _LOGGER.debug(
                "No Tuya WebRTC configuration for camera %s",
                redact_identifier(device_id),
            )
            return False
        if config is None:
            return False
        try:
            if not self._connected.is_set():
                await self._async_ensure_mqtt()
        except (TuyaApiError, OSError, TimeoutError, ValueError) as err:
            _LOGGER.debug(
                "Tuya IPC MQTT is unavailable for WebRTC: %s: %s",
                type(err).__name__,
                err,
            )
            return False
        return True

    async def _async_get_config(self, device_id: str) -> _CameraConfig | None:
        """Fetch and validate the cloud WebRTC config, cached for five minutes."""
        cached = self._configs.get(device_id)
        if cached is not None and cached.is_valid:
            return cached
        async with self._config_lock:
            cached = self._configs.get(device_id)
            if cached is not None and cached.is_valid:
                return cached
            raw = await self.client.async_get_webrtc_config(device_id)
            p2p = raw.get("p2p_config")
            ices = p2p.get("ices") if isinstance(p2p, dict) else None
            if isinstance(ices, str):
                try:
                    ices = json.loads(ices)
                except ValueError:
                    ices = None
            _LOGGER.debug(
                "WebRTC config for camera %s: keys=%s, p2p=%s, ice=%s, skill=%s, auth=%s, moto=%s, supports_webrtc=%s",
                redact_identifier(device_id),
                sorted(raw),
                isinstance(p2p, dict),
                len(ices) if isinstance(ices, list) else 0,
                isinstance(raw.get("skill"), (dict, str)),
                bool(raw.get("auth")),
                bool(raw.get("moto_id")),
                raw.get("supports_webrtc"),
            )
            auth = raw.get("auth")
            moto_id = raw.get("moto_id")
            if (
                not isinstance(auth, str)
                or not auth
                or not isinstance(moto_id, str)
                or not moto_id
            ):
                self._configs.pop(device_id, None)
                return None
            protocol = raw.get("protocol_version")
            config = _CameraConfig(
                raw=raw,
                auth=auth,
                moto_id=moto_id,
                protocol=str(protocol) if protocol is not None else "2.2",
                valid_until=time.monotonic() + WEBRTC_CONFIG_TTL,
            )
            _LOGGER.debug(
                "WebRTC streams for camera %s: entries=%s, chosen=%d",
                redact_identifier(device_id),
                [
                    (
                        video.get("streamType"),
                        video.get("width"),
                        video.get("height"),
                    )
                    for video in config.videos
                ],
                config.stream_type,
            )
            self._configs[device_id] = config
            return config

    def get_client_configuration(self, device_id: str) -> WebRTCClientConfiguration:
        """Return ICE servers from Tuya's cloud configuration for the frontend."""
        config = self._configs.get(device_id)
        servers = []
        for ice in config.ices if config is not None else ():
            urls = ice.get("urls")
            if not urls:
                continue
            username = ice.get("username")
            credential = ice.get("credential")
            servers.append(
                RTCIceServer(
                    urls=urls,
                    username=str(username) if username is not None else None,
                    credential=str(credential) if credential is not None else None,
                )
            )
        return WebRTCClientConfiguration(
            configuration=RTCConfiguration(ice_servers=servers)
        )

    def _stalled(self) -> bool:
        """Return whether an active session has waited too long for MQTT traffic."""
        if not self._connected.is_set():
            return False
        session_starts = [s.created for s in self._sessions.values() if not s.expired]
        if not session_starts:
            return False
        baseline = max(self._last_message, *session_starts)
        return time.monotonic() - baseline > WEBRTC_MQTT_STALL_TIMEOUT

    async def _async_ensure_mqtt(self) -> None:
        """Connect once to the project's IPC MQTT hub, and again after a stall."""
        if (
            self._connected.is_set()
            and self._mqtt_client is not None
            and not self._stalled()
        ):
            return
        async with self._connect_lock:
            if (
                self._connected.is_set()
                and self._mqtt_client is not None
                and not self._stalled()
            ):
                return
            self._raise_if_closed()
            if self._stalled():
                # The old connection may hold revoked credentials; fetch new ones.
                _LOGGER.debug("Tuya IPC MQTT stalled during an active session")
                self._mqtt_valid_until = 0.0
            raw = self._mqtt_config
            if raw is None or time.monotonic() >= self._mqtt_valid_until:
                raw = await self.client.async_get_mqtt_config(WEBRTC_MQTT_TOPICS)
                self._mqtt_config = raw
                self._mqtt_valid_until = time.monotonic() + _mqtt_config_ttl(raw)
            self._raise_if_closed()
            _LOGGER.debug(
                "Tuya IPC MQTT config: keys=%s, source_patterns=%s, sink_patterns=%s, scheme=%s, host=%s, port=%s, credentials=%s, client_id=%s",
                sorted(raw),
                [self._mask_topic(str(t)) for t in raw["source_topic"].values()]
                if isinstance(raw.get("source_topic"), dict)
                else [],
                [self._mask_topic(str(t)) for t in raw["sink_topic"].values()]
                if isinstance(raw.get("sink_topic"), dict)
                else [],
                urlsplit(str(raw.get("url", ""))).scheme,
                bool(urlsplit(str(raw.get("url", ""))).hostname),
                bool(urlsplit(str(raw.get("url", ""))).port),
                bool(raw.get("username")) and bool(raw.get("password")),
                bool(raw.get("client_id")),
            )
            url = urlsplit(str(raw.get("url", "")))
            if not url.hostname or not url.port:
                raise ValueError("Tuya IPC MQTT configuration has no host")
            username = str(raw.get("username", ""))
            password = str(raw.get("password", ""))
            source_identity = ""
            source_topics = raw.get("source_topic")
            if isinstance(source_topics, dict):
                for topic in source_topics.values():
                    parts = str(topic).split("/")
                    if len(parts) > 3:
                        source_identity = parts[3]
                        break
            username_identity = (
                username.split("cloud_", 1)[1] if "cloud_" in username else username
            )
            _LOGGER.debug(
                "Tuya IPC MQTT identity check: username_prefix=%s, username_len=%d, source_len=%d, equal=%s",
                "cloud_" in username,
                len(username_identity),
                len(source_identity),
                bool(username_identity) and username_identity == source_identity,
            )
            previous = self._mqtt_client
            if previous is not None:
                # An old loop with auto-reconnect would fight the new client
                # for the same broker identity.
                try:
                    await self.hass.async_add_executor_job(self._stop_client, previous)
                except (OSError, RuntimeError):
                    _LOGGER.debug("Could not stop the previous Tuya IPC MQTT client")
            self._raise_if_closed()
            client = mqtt.Client(
                callback_api_version=CallbackAPIVersion.VERSION2,
                client_id=str(raw.get("client_id", "")),
            )
            client.username_pw_set(username, password)
            client.on_connect = self._on_connect
            client.on_disconnect = self._on_disconnect
            client.on_message = self._on_message
            client.on_subscribe = self._on_subscribe
            if url.scheme in ("ssl", "mqtts", "wss"):
                await self.hass.async_add_executor_job(client.tls_set)
            # No await between this check and the assignment: an unload either
            # sees the client in async_close() or this attempt stops before it.
            self._raise_if_closed()
            self._mqtt_client = client
            self._connected.clear()
            rc = await self.hass.async_add_executor_job(
                client.connect_async, url.hostname, url.port, WEBRTC_MQTT_KEEPALIVE
            )
            _LOGGER.debug("Tuya IPC MQTT connect_async rc=%s", rc)
            await self.hass.async_add_executor_job(client.loop_start)
            try:
                async with asyncio.timeout(WEBRTC_MQTT_CONNECT_TIMEOUT):
                    await self._connected.wait()
            except TimeoutError as err:
                raise OSError(
                    f"Tuya IPC MQTT did not connect (rc={self._last_connect_rc})"
                ) from err

    def _on_connect(
        self,
        client: mqtt.Client,
        _userdata: Any,
        _flags: Any,
        reason_code: Any,
        *_: Any,
    ) -> None:
        """Subscribe to IPC topics after a successful MQTT connection."""
        self._last_connect_rc = reason_code
        if getattr(reason_code, "value", reason_code) != 0:
            _LOGGER.debug("Tuya IPC MQTT connect rejected: rc=%s", reason_code)
            return
        self._last_message = time.monotonic()
        _LOGGER.debug(
            "Tuya IPC MQTT connected, topic count=%d",
            len(self._mqtt_config.get("source_topic", {}))
            if isinstance(self._mqtt_config, dict)
            and isinstance(self._mqtt_config.get("source_topic"), dict)
            else 0,
        )
        if self._mqtt_config is None:
            return
        topics = self._mqtt_config.get("source_topic", {})
        for topic in topics.values() if isinstance(topics, dict) else ():
            client.subscribe(str(topic))
        self.hass.loop.call_soon_threadsafe(self._connected.set)

    def _on_subscribe(
        self,
        _client: mqtt.Client,
        _userdata: Any,
        _mid: int,
        reason_codes: Any,
        *_: Any,
    ) -> None:
        """Log subscription results without exposing topic identifiers."""
        codes = list(reason_codes) if isinstance(reason_codes, (list, tuple)) else []
        _LOGGER.debug(
            "Tuya IPC MQTT subscribed: count=%d, failures=%d",
            len(codes),
            sum(1 for code in codes if getattr(code, "value", code) not in (0, 1, 2)),
        )

    def _on_disconnect(self, client: mqtt.Client, *_: Any) -> None:
        """Mark MQTT as disconnected so the next offer reconnects."""
        if client is not self._mqtt_client:
            return
        self.hass.loop.call_soon_threadsafe(self._connected.clear)

    def _decode_ipc_message(self, raw_payload: bytes) -> dict[str, Any] | None:
        """Decode a plain or AES-GCM encrypted Tuya IPC envelope."""
        try:
            envelope = json.loads(raw_payload.decode("utf-8"))
        except (ValueError, UnicodeDecodeError, AttributeError):
            return None
        if not isinstance(envelope, dict):
            return None
        if "protocol" in envelope:
            return envelope
        data = envelope.get("data")
        password = (
            str(self._mqtt_config.get("password", "")) if self._mqtt_config else ""
        )
        key = password[8:24].encode("utf-8")
        if not isinstance(data, str) or len(key) != 16:
            return None
        try:
            buffer = base64.b64decode(data)
            iv_length = int.from_bytes(buffer[0:4], byteorder="big")
            iv = buffer[4 : 4 + iv_length]
            ciphertext = buffer[4 + iv_length : -16]
            aad = str(envelope.get("t", "")).encode("utf-8")
            decoded = json.loads(
                AESGCM(key).decrypt(iv, ciphertext + buffer[-16:], aad).decode("utf-8")
            )
        except (
            ValueError,
            TypeError,
            binascii.Error,
            InvalidTag,
            UnicodeDecodeError,
        ):
            return None
        return decoded if isinstance(decoded, dict) else None

    def _on_message(self, _client: mqtt.Client, _userdata: Any, message: Any) -> None:
        """Parse IPC signalling messages without logging their contents."""
        # Any traffic counts as proof of life, even when it is not WebRTC.
        self._last_message = time.monotonic()
        raw_payload = getattr(message, "payload", b"")
        _LOGGER.debug(
            "Tuya IPC MQTT message received: bytes=%d, topic_kind=%s",
            len(raw_payload),
            "moto" if "moto" in str(getattr(message, "topic", "")) else "other",
        )
        payload = self._decode_ipc_message(raw_payload)
        if payload is None:
            return
        _LOGGER.debug(
            "Tuya IPC MQTT raw message: topic_kind=%s, keys=%s, protocol=%s",
            "moto" if "moto" in str(getattr(message, "topic", "")) else "other",
            sorted(payload),
            payload.get("protocol"),
        )
        try:
            if payload.get("protocol") not in (302, 312):
                return
            header = payload["data"]["header"]
            body = payload["data"].get("msg", {})
        except (ValueError, KeyError, TypeError, AttributeError):
            return
        session_id = header.get("sessionid")
        kind = header.get("type")
        _LOGGER.debug(
            "Tuya WebRTC IPC message: protocol=%s, type=%s, known_session=%s",
            payload.get("protocol"),
            kind,
            isinstance(session_id, str) and session_id in self._sessions,
        )
        if not isinstance(session_id, str) or session_id not in self._sessions:
            return
        if kind == "answer":
            answer = body.get("sdp")
            if isinstance(answer, str) and answer:
                self.hass.loop.call_soon_threadsafe(
                    self._async_deliver_answer, session_id, answer
                )
        elif kind == "candidate" and "candidate" in body:
            candidate = body.get("candidate")
            if isinstance(candidate, str):
                # Tuya sends SDP-style lines; HA's WebRTC API expects the bare
                # candidate value, as Xtend Tuya does.
                candidate = candidate.removeprefix("a=").rstrip("\r\n")
                self.hass.loop.call_soon_threadsafe(
                    self._async_deliver_candidate, session_id, candidate
                )

    def _async_deliver_answer(self, session_id: str, answer: str) -> None:
        """Normalize and forward Tuya's SDP answer to Home Assistant."""
        session = self._sessions.get(session_id)
        if session is None or session.answer_sent:
            return
        session.send_message(WebRTCAnswer(answer=fix_answer(answer, session.offer_sdp)))
        session.answer_sent = True
        self._cancel_timers(session)
        remote, session.remote_candidates = session.remote_candidates, []
        for candidate in remote:
            self._send_candidate(session, candidate)
        local, session.local_candidates = session.local_candidates, []
        for candidate in local:
            self.hass.async_create_task(
                self._async_send_candidate_payload_for(session, candidate)
            )

    def _async_deliver_candidate(self, session_id: str, candidate: str) -> None:
        """Forward an ICE candidate, buffering it until the SDP answer arrives."""
        session = self._sessions.get(session_id)
        if session is None:
            return
        if not session.answer_sent:
            session.remote_candidates.append(candidate)
            return
        self._send_candidate(session, candidate)

    @staticmethod
    def _send_candidate(session: _Session, candidate: str) -> None:
        """Send one candidate through HA's WebRTC message callback."""
        session.send_message(
            WebRTCCandidate(candidate=RTCIceCandidateInit(candidate=candidate))
        )

    def _prune_sessions(self) -> None:
        """Remove stale sessions from the cache."""
        for session_id in [
            key for key, value in self._sessions.items() if value.expired
        ]:
            self._sessions.pop(session_id, None)

    def _topics(self, config: _CameraConfig, device_id: str) -> list[str]:
        """Resolve sink topics for one camera session."""
        if self._mqtt_config is None:
            return []
        raw_topics = self._mqtt_config.get("sink_topic", {})
        if not isinstance(raw_topics, dict):
            return []
        return [
            str(topic)
            .replace("{device_id}", device_id)
            .replace("moto_id", config.moto_id)
            for topic in raw_topics.values()
        ]

    @property
    def _from(self) -> str | None:
        """Return the MQTT client identity Tuya expects in signalling headers."""
        if self._mqtt_config is None:
            return None
        username = str(self._mqtt_config.get("username", ""))
        return (
            username.split("cloud_", 1)[1] if "cloud_" in username else username or None
        )

    def _payload(
        self,
        config: _CameraConfig,
        device_id: str,
        session_id: str,
        kind: str,
        msg: dict[str, Any],
        protocol: int = WEBRTC_PROTOCOL,
    ) -> dict[str, Any]:
        """Build a Tuya IPC signalling envelope."""
        header: dict[str, Any] = {
            "type": kind,
            "from": self._from,
            "to": device_id,
            "sub_dev_id": "",
            "sessionid": session_id,
            "moto_id": config.moto_id,
            "tid": "",
        }
        return {
            "protocol": protocol,
            "pv": config.protocol,
            "t": int(time.time()),
            "data": {"header": header, "msg": {"mode": WEBRTC_MODE, **msg}},
        }

    async def _async_publish(self, topic: str, payload: dict[str, Any]) -> None:
        """Publish one signalling message through paho's own thread."""
        client = self._mqtt_client
        if client is None or not self._connected.is_set():
            raise HomeAssistantError("Tuya IPC MQTT is not connected")
        await self.hass.async_add_executor_job(
            self._publish_sync, client, topic, json.dumps(payload)
        )

    @staticmethod
    def _publish_sync(client: mqtt.Client, topic: str, payload: str) -> None:
        """Publish and wait for paho to flush the message."""
        info = client.publish(topic=topic, payload=payload)
        info.wait_for_publish(WEBRTC_PUBLISH_TIMEOUT)
        _LOGGER.debug(
            "Tuya WebRTC signalling published: topic_kind=%s, rc=%s, payload_bytes=%d",
            "moto" if "moto" in topic else "other",
            info.rc,
            len(payload),
        )

    async def async_handle_offer(
        self,
        device_id: str,
        offer_sdp: str,
        session_id: str,
        send_message: WebRTCSendMessage,
    ) -> None:
        """Send a browser SDP offer to the camera over Tuya IPC MQTT."""
        if self._closed:
            raise HomeAssistantError("Tuya WebRTC is not available")
        self._prune_sessions()
        config = await self._async_get_config(device_id)
        if config is None:
            raise HomeAssistantError("Camera does not support Tuya WebRTC")
        await self._async_ensure_mqtt()
        offer, candidates = strip_candidates(offer_sdp)
        offer = strip_extmap(offer)
        # Xtend Tuya sends offer candidates as complete SDP lines. The browser
        # candidates were removed from the SDP body, so restore the line form
        # and the trailing line break before forwarding them over IPC MQTT.
        candidate_lines = [
            candidate if candidate.startswith("a=") else f"a={candidate}"
            for candidate in candidates
        ]
        candidate_lines = [
            line if line.endswith(ENDLINE) else f"{line}{ENDLINE}"
            for line in candidate_lines
        ]
        session = _Session(
            session_id=session_id,
            device_id=device_id,
            config=config,
            send_message=send_message,
            offer_sdp=offer,
            offer_modes=section_modes(offer_sdp),
        )
        self._sessions[session_id] = session
        topics = self._topics(config, device_id)
        _LOGGER.debug(
            "Sending Tuya WebRTC offer for camera %s: topics=%d, sdp_bytes=%d, "
            "candidates=%d, stream_type=%d, protocol=%s",
            redact_identifier(device_id),
            len(topics),
            len(offer),
            len(candidates),
            config.stream_type,
            config.protocol,
        )
        _LOGGER.debug(
            "Tuya WebRTC sink topics: patterns=%s",
            [self._mask_topic(topic) for topic in topics],
        )
        if not topics:
            self._sessions.pop(session_id, None)
            raise HomeAssistantError("Tuya IPC MQTT has no signalling topic")
        offer_payload = self._payload(
            config,
            device_id,
            session_id,
            "offer",
            {"sdp": offer, "auth": config.auth, "stream_type": config.stream_type},
        )
        # Xtend's asynchronous IPC offer leaves the empty sub-device and task
        # fields out; its candidate messages keep them. Mirror that shape only
        # for the offer, so a parser that rejects empty fields cannot drop it.
        offer_header = offer_payload["data"]["header"]
        offer_header.pop("sub_dev_id", None)
        offer_header.pop("tid", None)
        for topic in topics:
            await self._async_publish(topic, offer_payload)
        for candidate in candidate_lines:
            payload = self._payload(
                config, device_id, session_id, "candidate", {"candidate": candidate}
            )
            for topic in topics:
                await self._async_publish(topic, payload)
        # Xtend Tuya closes the local candidate list after trickle ICE has had
        # time to arrive, and selects the resolution separately for cameras
        # that advertise more than one stream. Tuya does not answer an offer
        # that omits those follow-up messages.
        closing = self.hass.loop.call_later(
            1.0,
            self._schedule_session_task,
            session_id,
            self._async_send_closing_candidate,
        )
        session.timers.append(closing)
        if config.has_multiple_streams:
            resolution = self.hass.loop.call_later(
                5.0,
                self._schedule_session_task,
                session_id,
                self._async_send_resolution,
            )
            session.timers.append(resolution)
        # The answer may arrive before the offer publish returns; do not drop it.
        if session_id in self._sessions and not self._sessions[session_id].answer_sent:
            self.hass.async_create_task(self._async_close_answer_wait(session_id))

    async def _async_close_answer_wait(self, session_id: str) -> None:
        """Close a session when Tuya never sends an SDP answer."""
        try:
            async with asyncio.timeout(WEBRTC_ANSWER_WAIT):
                while (
                    session_id in self._sessions
                    and not self._sessions[session_id].answer_sent
                ):
                    await asyncio.sleep(0.01)
        except TimeoutError:
            session = self._sessions.pop(session_id, None)
            if session is not None and not session.answer_sent:
                # Without an error HA keeps waiting on WebRTC and never starts
                # the working HLS provider.
                session.send_message(
                    WebRTCError(code="webrtc/timeout", message="Tuya did not answer")
                )
                self._cancel_timers(session)

    def _schedule_session_task(self, session_id: str, action: Any) -> None:
        """Run a delayed signalling step only while its session is active."""
        if session_id not in self._sessions:
            return
        task = self.hass.async_create_task(action(session_id))
        session = self._sessions[session_id]
        timers = getattr(session, "timers", None)
        if timers is not None:
            timers.append(task)

    async def _async_send_closing_candidate(self, session_id: str) -> None:
        """Tell the camera that local ICE candidate gathering has finished."""
        session = self._sessions.get(session_id)
        if session is None or session.answer_sent:
            return
        await self._async_send_candidate_payload(session, "")

    async def _async_send_resolution(self, session_id: str) -> None:
        """Select the advertised high stream after the offer has settled."""
        session = self._sessions.get(session_id)
        if session is None or session.answer_sent:
            return
        payload = self._payload(
            session.config,
            session.device_id,
            session_id,
            "resolution",
            {"cmdValue": 0},
            protocol=WEBRTC_RESOLUTION_PROTOCOL,
        )
        for topic in self._topics(session.config, session.device_id):
            await self._async_publish(topic, payload)

    async def _async_send_candidate_payload_for(
        self, session: _Session, candidate: str
    ) -> None:
        """Publish one buffered browser candidate to Tuya after the answer."""
        try:
            await self._async_send_candidate_payload(session, candidate)
        except (HomeAssistantError, OSError) as err:
            _LOGGER.debug(
                "Could not forward a buffered WebRTC candidate: %s",
                type(err).__name__,
            )

    async def _async_send_candidate_payload(
        self, session: _Session, candidate: str
    ) -> None:
        """Publish one outgoing candidate for an active session."""
        payload = self._payload(
            session.config,
            session.device_id,
            session.session_id,
            "candidate",
            {"candidate": candidate},
        )
        for topic in self._topics(session.config, session.device_id):
            await self._async_publish(topic, payload)

    @staticmethod
    def _cancel_timers(session: _Session) -> None:
        """Cancel delayed signalling steps once an answer or close arrives."""
        for timer in getattr(session, "timers", ()):
            timer.cancel()

    async def async_on_candidate(
        self, session_id: str, candidate: RTCIceCandidateInit
    ) -> None:
        """Forward a trickle ICE candidate to Tuya."""
        self._prune_sessions()
        session = self._sessions.get(session_id)
        if session is None:
            return
        candidate_str = candidate.candidate or ""
        if candidate_str and not candidate_str.startswith("a="):
            candidate_str = f"a={candidate_str}"
        if not session.answer_sent:
            session.local_candidates.append(candidate_str)
            return
        payload = self._payload(
            session.config,
            session.device_id,
            session_id,
            "candidate",
            {"candidate": candidate_str},
        )
        for topic in self._topics(session.config, session.device_id):
            await self._async_publish(topic, payload)

    def close_session(self, session_id: str) -> None:
        """Tell the camera to close a WebRTC session."""
        session = self._sessions.pop(session_id, None)
        if session is None:
            return
        self._cancel_timers(session)
        payload = self._payload(
            session.config, session.device_id, session_id, "disconnect", {}
        )
        self.hass.async_create_task(self._async_close_session(session, payload))

    async def _async_close_session(
        self, session: _Session, payload: dict[str, Any]
    ) -> None:
        """Publish a disconnect message in the background."""
        for topic in self._topics(session.config, session.device_id):
            try:
                await self._async_publish(topic, payload)
            except (HomeAssistantError, OSError):
                _LOGGER.debug("Could not close a Tuya WebRTC session")
                return
