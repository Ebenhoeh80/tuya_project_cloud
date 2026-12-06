"""Tests for continuity counter continuation across HLS segment boundaries."""

from __future__ import annotations

from custom_components.tuya_project_cloud.hls_ts import continue_counters

_VIDEO = 256
_NULL = 0x1FFF


def _packet(pid: int, cc: int, *, payload: bool = True, flags: int = 0) -> bytes:
    """Build a 188-byte TS packet with the given PID and continuity counter."""
    packet = bytearray(188)
    packet[0] = 0x47
    packet[1] = (pid >> 8) & 0x1F
    packet[2] = pid & 0xFF
    packet[3] = (0x10 if payload else 0x20) | flags | (cc & 0x0F)
    return bytes(packet)


def _counters(data: bytes, pid: int) -> list[int]:
    return [
        data[i + 3] & 0x0F
        for i in range(0, len(data), 188)
        if ((data[i + 1] & 0x1F) << 8) | data[i + 2] == pid and data[i + 3] & 0x10
    ]


def test_counters_continue_from_previous_segment() -> None:
    previous = b"".join(_packet(_VIDEO, cc) for cc in range(4))
    _, end = continue_counters(previous, {})
    current = b"".join(_packet(_VIDEO, cc) for cc in range(3))

    rewritten, next_end = continue_counters(current, end)

    assert _counters(rewritten, _VIDEO) == [4, 5, 6]
    assert next_end == {_VIDEO: 6}


def test_adaptation_only_packets_do_not_advance_counter() -> None:
    current = (
        _packet(_VIDEO, 0) + _packet(_VIDEO, 0, payload=False) + _packet(_VIDEO, 1)
    )

    rewritten, _ = continue_counters(current, {_VIDEO: 3})

    assert _counters(rewritten, _VIDEO) == [4, 5]
    assert rewritten[188 + 3] & 0x0F == 0


def test_null_packets_are_left_alone() -> None:
    current = _packet(_NULL, 0) + _packet(_VIDEO, 0)

    rewritten, end = continue_counters(current, {_VIDEO: 9})

    assert rewritten[3] & 0x0F == 0
    assert _counters(rewritten, _VIDEO) == [10]
    assert _NULL not in end


def test_unknown_pid_keeps_original_counters() -> None:
    current = _packet(300, 7) + _packet(300, 8)

    rewritten, end = continue_counters(current, {_VIDEO: 2})

    assert _counters(rewritten, 300) == [7, 8]
    assert end == {_VIDEO: 2, 300: 8}


def test_upper_header_bits_are_preserved() -> None:
    current = _packet(_VIDEO, 0) + _packet(_VIDEO, 0, flags=0xC0)

    rewritten, _ = continue_counters(current, {_VIDEO: 14})

    assert rewritten[3] & 0xF0 == 0x10
    assert rewritten[188 + 3] & 0xF0 == 0xD0
    assert _counters(rewritten, _VIDEO) == [15, 0]
