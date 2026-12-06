"""Tests for the alarm event platform."""

from __future__ import annotations

import base64
import json

import pytest

from custom_components.tuya_project_cloud.event import next_alarm_state


def _payload(cmd: str, files: str = "a") -> str:
    body = json.dumps({"v": "3.0", "files": [files], "cmd": cmd, "type": "image"})
    return base64.b64encode(body.encode()).decode()


def test_first_value_sets_baseline_without_event() -> None:
    digest, event = next_alarm_state(None, _payload("ipc_human"))
    assert digest is not None
    assert event is None


def _signed_payload(path: str, signature: str) -> str:
    body = json.dumps(
        {
            "v": "3.0",
            "files": [f"https://cdn.example/{path}?sig={signature}"],
            "cmd": "ipc_human",
            "type": "image",
        }
    )
    return base64.b64encode(body.encode()).decode()


def test_resigned_same_image_is_not_a_new_event() -> None:
    first, _ = next_alarm_state(None, _signed_payload("img-1.jpg", "aaa"))
    digest, event = next_alarm_state(first, _signed_payload("img-1.jpg", "bbb"))
    assert digest == first
    assert event is None


def test_new_image_path_is_a_new_event() -> None:
    first, _ = next_alarm_state(None, _signed_payload("img-1.jpg", "aaa"))
    digest, event = next_alarm_state(first, _signed_payload("img-2.jpg", "aaa"))
    assert digest != first
    assert event == "human_detected"


def test_identical_value_is_not_a_new_event() -> None:
    first, _ = next_alarm_state(None, _payload("ipc_human"))
    digest, event = next_alarm_state(first, _payload("ipc_human"))
    assert digest == first
    assert event is None


def test_new_human_detection_fires_human_event() -> None:
    first, _ = next_alarm_state(None, _payload("ipc_human", "a"))
    digest, event = next_alarm_state(first, _payload("ipc_human", "b"))
    assert digest != first
    assert event == "human_detected"


def test_new_doorbell_picture_fires_doorbell_event() -> None:
    first, _ = next_alarm_state(None, _payload("ipc_doorbell", "a"))
    digest, event = next_alarm_state(first, _payload("ipc_doorbell", "b"))
    assert digest != first
    assert event == "doorbell_message"


@pytest.mark.parametrize(
    "raw",
    [
        _payload("ipc_unknown", "b"),
        "not base64!!",
        base64.b64encode(b"not json").decode(),
        base64.b64encode(b"[1, 2]").decode(),
        base64.b64encode(json.dumps({"cmd": 7}).encode()).decode(),
    ],
)
def test_unknown_or_broken_payload_fires_nothing(raw: str) -> None:
    first, _ = next_alarm_state(None, _payload("ipc_human", "a"))
    digest, event = next_alarm_state(first, raw)
    assert event is None
    assert digest is not None


@pytest.mark.parametrize("raw", [None, "", 5])
def test_missing_value_keeps_previous_digest(raw: object) -> None:
    first, _ = next_alarm_state(None, _payload("ipc_human"))
    assert next_alarm_state(first, raw) == (first, None)


def test_digest_does_not_contain_the_payload() -> None:
    raw = _payload("ipc_human", "secret-file-reference")
    digest, _ = next_alarm_state(None, raw)
    assert digest is not None
    assert "secret-file-reference" not in digest
    assert raw not in digest


def _shadow_payload(path: str) -> str:
    body = json.dumps(
        {"v": "3.0", "files": [[path, "name-1"]], "cmd": "ipc_human", "type": "image"}
    )
    return base64.b64encode(body.encode()).decode()


def _encrypted_payload(iv: str) -> str:
    entry = {"data": "c2VjcmV0" + iv, "keyId": "k1", "iv": iv}
    body = json.dumps(
        {"v": "3.0", "files": [entry], "cmd": "ipc_human", "type": "image"}
    )
    return base64.b64encode(body.encode()).decode()


def test_shadow_image_path_identifies_detection() -> None:
    first, _ = next_alarm_state(None, _shadow_payload("/a/img-1.jpg"))
    assert next_alarm_state(first, _shadow_payload("/a/img-1.jpg")) == (first, None)
    digest, event = next_alarm_state(first, _shadow_payload("/a/img-2.jpg"))
    assert digest != first
    assert event == "human_detected"


def test_encrypted_status_entries_never_fire_repeatedly() -> None:
    """Each status read re-encrypts the image with a new IV; no event may follow."""
    first, _ = next_alarm_state(None, _encrypted_payload("iv-1"))
    for iv in ("iv-2", "iv-3", "iv-4"):
        assert next_alarm_state(first, _encrypted_payload(iv)) == (first, None)
