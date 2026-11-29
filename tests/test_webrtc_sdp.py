"""Tests for the dependency-free Tuya WebRTC SDP helpers."""

from __future__ import annotations

from custom_components.tuya_project_cloud.webrtc_sdp import (
    fix_answer,
    mirror_modes,
    section_modes,
    strip_candidates,
    strip_extmap,
    uppercase_fingerprints,
)

OFFER = (
    "v=0\r\n"
    "m=audio 9 UDP/TLS/RTP/SAVPF 111\r\n"
    "a=sendrecv\r\n"
    "a=extmap:1 urn:ietf:params:rtp-hdrext:sdes:mid\r\n"
    "a=rtpmap:111 opus/48000/2\r\n"
    "a=fmtp:111 minptime=10;useinbandfec=1\r\n"
    "m=video 9 UDP/TLS/RTP/SAVPF 96\r\n"
    "a=recvonly\r\n"
    "a=rtpmap:96 VP8/90000\r\n"
    "a=candidate:1 1 udp 1 192.0.2.1 5000 typ host\r\n"
    "a=end-of-candidates\r\n"
)

ANSWER = (
    "v=0\r\n"
    "m=audio 9 UDP/TLS/RTP/SAVPF 111\r\n"
    "a=recvonly\r\n"
    "a=fingerprint:sha-256 aa:bb\r\n"
    "a=rtpmap:111 opus/48000/2\r\n"
    "a=fmtp:111 minptime=20;useinbandfec=0\r\n"
    "m=video 9 UDP/TLS/RTP/SAVPF 96\r\n"
    "a=sendonly\r\n"
    "a=fingerprint:sha-256 cc:dd\r\n"
    "a=rtpmap:96 VP8/90000\r\n"
)


def test_strip_candidates_keeps_end_marker_like_xtends_async_path() -> None:
    """Inline candidates are extracted; the end marker stays in the SDP body.

    Xtend Tuya's successful async WebRTC path keeps ``a=end-of-candidates`` in
    the offer and sends candidate values as separate IPC messages. Removing the
    marker as well did not produce an answer in live tests, so the local path
    mirrors the working reference implementation.
    """
    sdp, candidates = strip_candidates(OFFER)
    assert len(candidates) == 1
    assert candidates[0].startswith("a=candidate:")
    assert "a=candidate:" not in sdp
    assert "a=end-of-candidates" in sdp


def test_strip_extmap_removes_unsupported_extensions() -> None:
    """Extension maps are dropped while media lines are preserved."""
    result = strip_extmap(OFFER)
    assert "a=extmap:" not in result
    assert "m=audio" in result


def test_section_modes_reads_first_mode_per_media() -> None:
    """The browser's direction is remembered per media section."""
    assert section_modes(OFFER) == {"audio": "a=sendrecv", "video": "a=recvonly"}


def test_uppercase_fingerprints() -> None:
    """Tuya expects uppercase DTLS fingerprint values."""
    result = uppercase_fingerprints(ANSWER)
    assert "a=fingerprint:sha-256 AA:BB" in result


def test_mirror_modes_uses_offer_direction() -> None:
    """An answer must mirror the direction requested by the browser."""
    result = mirror_modes(ANSWER, section_modes(OFFER))
    assert "a=sendrecv" in result
    assert "a=sendonly" not in result.split("m=video", 1)[0]
    video = result.split("m=video", 1)[1]
    assert "a=sendonly" in video
    assert "a=recvonly" not in video


def test_fix_answer_aligns_codec_parameters() -> None:
    """Answer codec parameters are replaced with the browser's values."""
    result = fix_answer(ANSWER, OFFER)
    assert "minptime=10;useinbandfec=1" in result
    assert "minptime=20" not in result
    assert "AA:BB" in result
    assert "a=sendrecv" in result.split("m=audio", 1)[1]
