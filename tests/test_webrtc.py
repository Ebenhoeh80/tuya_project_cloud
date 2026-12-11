"""Tests for Tuya WebRTC signalling without a real MQTT broker."""

from __future__ import annotations

import base64
import json
import logging
import time
from types import SimpleNamespace
from unittest.mock import AsyncMock, MagicMock, patch

import pytest
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from homeassistant.components.camera.webrtc import WebRTCAnswer, WebRTCCandidate
from homeassistant.exceptions import HomeAssistantError

import custom_components.tuya_project_cloud.webrtc as webrtc_module
from custom_components.tuya_project_cloud.const import WEBRTC_MQTT_STALL_TIMEOUT
from custom_components.tuya_project_cloud.webrtc import (
    TuyaWebRTCManager,
    _mqtt_config_ttl,
    _Session,
)

CONFIG = {
    "auth": "stream-auth",
    "moto_id": "moto-1",
    "protocol_version": "2.2",
    "skill": json.dumps(
        {
            "videos": [
                {"streamType": 1, "width": 640, "height": 360},
                {"streamType": 4, "width": 1920, "height": 1080},
            ]
        }
    ),
    "p2p_config": {
        "ices": json.dumps(
            [
                {"urls": ["stun:stun.example.invalid:3478"]},
                {
                    "urls": ["turn:turn.example.invalid:3478"],
                    "username": "user",
                    "credential": "cred",
                },
            ]
        )
    },
}

MQTT_CONFIG = {
    "url": "ssl://broker.example.invalid:8883",
    "username": "cloud_client-1",
    "password": "mqtt-secret",
    "client_id": "client-1",
    "source_topic": {"ipc": "ipc/+/down"},
    "sink_topic": {"ipc": "ipc/{device_id}/moto_id/up"},
}


@pytest.fixture
def manager_factory():
    """Yield a manager factory with an in-memory paho client."""
    managers: list[TuyaWebRTCManager] = []
    patchers: list = []

    def create() -> TuyaWebRTCManager:
        patcher = patch.object(webrtc_module.mqtt, "Client")
        client_class = patcher.start()
        patchers.append(patcher)

        hass = MagicMock()
        hass.async_add_executor_job = AsyncMock(
            side_effect=lambda func, *args: func(*args)
        )
        hass.loop.call_soon_threadsafe = lambda func, *args: func(*args)
        hass.async_create_task = lambda coro: coro.close()

        client = MagicMock()
        client.async_get_webrtc_config = AsyncMock(return_value=CONFIG)
        client.async_get_mqtt_config = AsyncMock(return_value=MQTT_CONFIG)
        manager = TuyaWebRTCManager(hass, client)

        def make_client(*_args, **_kwargs) -> MagicMock:
            mqtt_client = MagicMock()
            mqtt_client.connect_async.side_effect = lambda *_: manager._on_connect(
                mqtt_client, None, None, 0
            )
            mqtt_client.publish.return_value.wait_for_publish = MagicMock()
            return mqtt_client

        client_class.side_effect = make_client
        managers.append(manager)
        return manager

    yield create

    for manager in managers:
        manager._closed = True
    for patcher in reversed(patchers):
        patcher.stop()


@pytest.mark.asyncio
async def test_prepare_fetches_config_once(manager_factory) -> None:
    """Prepare validates both cloud config and IPC MQTT availability."""
    manager = manager_factory()

    async def mark_connected() -> None:
        manager._connected.set()

    manager._async_ensure_mqtt = AsyncMock(side_effect=mark_connected)
    assert await manager.async_prepare("cam1") is True
    assert await manager.async_prepare("cam1") is True
    manager.client.async_get_webrtc_config.assert_awaited_once_with("cam1")
    manager._async_ensure_mqtt.assert_awaited_once()


@pytest.mark.asyncio
async def test_prepare_rejects_config_without_auth(manager_factory) -> None:
    """A camera without WebRTC credentials keeps the HLS fallback."""
    manager = manager_factory()
    manager.client.async_get_webrtc_config = AsyncMock(return_value={"moto_id": "m"})
    assert await manager.async_prepare("cam1") is False


@pytest.mark.asyncio
async def test_client_configuration_contains_cloud_ice_servers(manager_factory) -> None:
    """Tuya ICE servers are handed to the browser without exposing secrets."""
    manager = manager_factory()
    assert await manager.async_prepare("cam1") is True
    config = manager.get_client_configuration("cam1")
    servers = config.configuration.ice_servers
    assert len(servers) == 2
    assert servers[1].username == "user"
    assert servers[1].credential == "cred"


@pytest.mark.asyncio
async def test_offer_uses_highest_stream_type_and_resolved_topic(
    manager_factory,
) -> None:
    """Signalling uses the advertised high stream and the per-camera topic."""
    manager = manager_factory()
    assert await manager.async_prepare("cam1") is True
    manager._async_publish = AsyncMock()
    messages: list = []
    offer = "v=0\r\nm=video 9 UDP/TLS/RTP/SAVPF 96\r\na=sendrecv\r\n"
    await manager.async_handle_offer(
        "cam1", offer, "session-1", lambda message: messages.append(message)
    )
    payloads = [call.args[1] for call in manager._async_publish.await_args_list]
    assert manager._async_publish.await_count == 1
    assert payloads[0]["data"]["msg"]["stream_type"] == 4
    assert payloads[0]["data"]["msg"]["auth"] == "stream-auth"
    assert manager._async_publish.await_args_list[0].args[0] == "ipc/cam1/moto-1/up"
    assert "a=candidate:" not in payloads[0]["data"]["msg"]["sdp"]
    header = payloads[0]["data"]["header"]
    assert "sub_dev_id" not in header
    assert "tid" not in header


@pytest.mark.asyncio
async def test_candidate_messages_keep_the_device_fields(manager_factory) -> None:
    """Only the offer drops the empty fields; candidates keep Xtend's shape."""
    manager = manager_factory()
    manager._mqtt_config = MQTT_CONFIG
    manager._async_publish = AsyncMock()
    manager._sessions["session-1"] = SimpleNamespace(
        session_id="session-1",
        device_id="cam1",
        config=SimpleNamespace(
            moto_id="moto-1", protocol="2.2", stream_type=1, auth="a"
        ),
        send_message=lambda _message: None,
        offer_sdp="",
        offer_modes={},
        local_candidates=[],
        remote_candidates=[],
        answer_sent=True,
        created=0,
        expired=False,
    )
    manager._topics = MagicMock(return_value=["ipc/cam1/moto-1/up"])
    await manager.async_on_candidate(
        "session-1", SimpleNamespace(candidate="candidate:1 udp 1 192.0.2.1 5000")
    )
    header = manager._async_publish.await_args.args[1]["data"]["header"]
    assert header["sub_dev_id"] == ""
    assert header["tid"] == ""


def test_mqtt_config_ttl_uses_server_expiry_with_bounds() -> None:
    """IPC hub renewal follows expire_time with a safety guard and bounds."""
    assert _mqtt_config_ttl({}) == 300.0
    assert _mqtt_config_ttl({"expire_time": "broken"}) == 300.0
    assert _mqtt_config_ttl({"expire_time": 120}) == 90.0
    assert _mqtt_config_ttl({"expire_time": 10}) == 60.0
    assert _mqtt_config_ttl({"expire_time": 7200}) == 3600.0


def test_answer_and_candidates_are_delivered_in_order(manager_factory) -> None:
    """The MQTT callback normalizes the answer before forwarding candidates."""
    manager = manager_factory()
    manager._configs["cam1"] = MagicMock()
    messages: list = []
    manager._sessions["session-1"] = SimpleNamespace(
        session_id="session-1",
        device_id="cam1",
        config=manager._configs["cam1"],
        send_message=lambda message: messages.append(message),
        offer_sdp="v=0\r\nm=video 9 UDP/TLS/RTP/SAVPF 96\r\na=recvonly\r\n",
        offer_modes={},
        local_candidates=[],
        remote_candidates=[],
        answer_sent=False,
        created=0,
    )
    answer = (
        "v=0\r\nm=video 9 UDP/TLS/RTP/SAVPF 96\r\na=sendonly\r\n"
        "a=fingerprint:sha-256 aa:bb\r\n"
    )

    def deliver(kind: str, body: dict) -> None:
        payload = {
            "protocol": 302,
            "data": {
                "header": {"type": kind, "sessionid": "session-1"},
                "msg": body,
            },
        }
        message = SimpleNamespace(payload=json.dumps(payload).encode("utf-8"))
        manager._on_message(None, None, message)

    deliver(
        "candidate", {"candidate": "a=candidate:1 udp 1 192.0.2.1 5000 typ host\r\n"}
    )
    deliver("answer", {"sdp": answer})
    deliver("candidate", {"candidate": ""})
    assert isinstance(messages[0], WebRTCAnswer)
    assert "AA:BB" in messages[0].answer
    assert "a=sendonly" in messages[0].answer
    assert isinstance(messages[1], WebRTCCandidate)
    assert messages[1].candidate.candidate.startswith("candidate:")
    assert messages[1].candidate.candidate.endswith("typ host")
    assert messages[2].candidate.candidate == ""


def test_encrypted_answer_is_decoded_and_delivered(manager_factory) -> None:
    """AES-GCM IPC envelopes are decrypted before signalling is parsed."""
    manager = manager_factory()
    manager._mqtt_config = {
        **MQTT_CONFIG,
        "password": "123456780123456789abcdef-tail",
    }
    messages: list = []
    manager._sessions["session-1"] = SimpleNamespace(
        session_id="session-1",
        device_id="cam1",
        config=MagicMock(),
        send_message=lambda message: messages.append(message),
        offer_sdp="v=0\r\nm=video 9 UDP/TLS/RTP/SAVPF 96\r\na=recvonly\r\n",
        offer_modes={},
        local_candidates=[],
        remote_candidates=[],
        answer_sent=False,
        created=0,
        expired=False,
    )
    answer = "v=0\r\nm=video 9 UDP/TLS/RTP/SAVPF 96\r\na=sendonly\r\n"
    inner = {
        "protocol": 302,
        "data": {
            "header": {"type": "answer", "sessionid": "session-1"},
            "msg": {"sdp": answer},
        },
    }
    key = b"0123456789abcdef"
    iv = b"123456789012"
    timestamp = "1700000000"
    ciphertext = AESGCM(key).encrypt(
        iv, json.dumps(inner).encode("utf-8"), timestamp.encode("utf-8")
    )
    envelope = {
        "t": timestamp,
        "data": base64.b64encode(len(iv).to_bytes(4, "big") + iv + ciphertext).decode(
            "ascii"
        ),
    }
    message = SimpleNamespace(payload=json.dumps(envelope).encode("utf-8"))
    manager._on_message(None, None, message)
    assert len(messages) == 1
    assert isinstance(messages[0], WebRTCAnswer)
    assert "a=sendonly" in messages[0].answer


@pytest.mark.asyncio
async def test_trickle_candidate_gets_sdp_prefix(manager_factory) -> None:
    """Trickle candidates use the SDP line form Tuya's IPC expects."""
    manager = manager_factory()
    manager._mqtt_config = MQTT_CONFIG
    manager._async_publish = AsyncMock()
    manager._sessions["session-1"] = SimpleNamespace(
        session_id="session-1",
        device_id="cam1",
        config=MagicMock(moto_id="moto-1", protocol="2.2", stream_type=1, auth="a"),
        send_message=lambda _message: None,
        offer_sdp="",
        offer_modes={},
        local_candidates=[],
        remote_candidates=[],
        answer_sent=True,
        created=0,
        expired=False,
    )
    manager._topics = MagicMock(return_value=["ipc/cam1/moto-1/up"])
    await manager.async_on_candidate(
        "session-1", SimpleNamespace(candidate="candidate:1 udp 1 192.0.2.1 5000")
    )
    payload = manager._async_publish.await_args.args[1]
    assert payload["data"]["msg"]["candidate"].startswith("a=candidate:")


def _active_session(created_ago: float) -> _Session:
    """Return a session that started ``created_ago`` seconds ago."""
    session = _Session(
        session_id="s1",
        device_id="cam1",
        config=MagicMock(),
        send_message=MagicMock(),
        offer_sdp="",
    )
    session.created = time.monotonic() - created_ago
    return session


@pytest.mark.asyncio
async def test_silent_mqtt_with_active_session_reconnects(manager_factory) -> None:
    """An active session without MQTT traffic for too long forces a reconnect."""
    manager = manager_factory()
    await manager._async_ensure_mqtt()
    manager._last_message = time.monotonic() - WEBRTC_MQTT_STALL_TIMEOUT - 5
    manager._sessions["s1"] = _active_session(created_ago=WEBRTC_MQTT_STALL_TIMEOUT + 5)
    await manager._async_ensure_mqtt()
    assert webrtc_module.mqtt.Client.call_count == 2
    assert manager._connected.is_set()


@pytest.mark.asyncio
async def test_fresh_mqtt_traffic_does_not_reconnect(manager_factory) -> None:
    """Recent traffic keeps the existing connection."""
    manager = manager_factory()
    await manager._async_ensure_mqtt()
    manager._last_message = time.monotonic()
    manager._sessions["s1"] = _active_session(created_ago=WEBRTC_MQTT_STALL_TIMEOUT + 5)
    await manager._async_ensure_mqtt()
    assert webrtc_module.mqtt.Client.call_count == 1


@pytest.mark.asyncio
async def test_silent_mqtt_without_session_does_not_reconnect(manager_factory) -> None:
    """An idle, quiet connection is normal and is left alone."""
    manager = manager_factory()
    await manager._async_ensure_mqtt()
    manager._last_message = time.monotonic() - WEBRTC_MQTT_STALL_TIMEOUT - 5
    await manager._async_ensure_mqtt()
    assert webrtc_module.mqtt.Client.call_count == 1


@pytest.mark.asyncio
async def test_unload_during_config_fetch_starts_no_mqtt_client(
    manager_factory,
) -> None:
    """An unload while the MQTT config is fetched must not start a paho client."""
    manager = manager_factory()

    async def fetch_then_unload(_topics: str) -> dict:
        manager._closed = True
        return MQTT_CONFIG

    manager.client.async_get_mqtt_config = AsyncMock(side_effect=fetch_then_unload)
    with pytest.raises(HomeAssistantError):
        await manager._async_ensure_mqtt()
    assert webrtc_module.mqtt.Client.call_count == 0
    assert manager._mqtt_client is None


@pytest.mark.asyncio
@pytest.mark.parametrize(
    "source_topic",
    [["ipc/cam1/moto-1/down"], "ipc/cam1/moto-1/down"],
)
async def test_non_dict_source_topic_gives_no_identity(
    manager_factory, caplog, source_topic
) -> None:
    """A list or string source_topic neither raises nor yields a source identity."""
    caplog.set_level(logging.DEBUG, logger=webrtc_module.__name__)
    manager = manager_factory()
    manager.client.async_get_mqtt_config = AsyncMock(
        return_value={**MQTT_CONFIG, "source_topic": source_topic}
    )
    await manager._async_ensure_mqtt()
    assert manager._connected.is_set()
    assert "source_len=0" in caplog.text
