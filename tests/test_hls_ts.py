"""Tests for MPEG-TS timestamp and audio handling in the local HLS proxy."""

from __future__ import annotations

import zlib

import pytest

from custom_components.tuya_project_cloud.hls_ts import (
    _write_pcr,
    _write_timestamp,
    decrypt,
    decrypt_segment,
    encrypt,
    encrypt_segment,
    pes_timestamps,
    shift,
    strip_audio,
    timestamps,
    video_config,
)

_KEY = bytes(range(16))
_IV = bytes(range(16, 32))
_TICK = 90000


def _packet(*, pcr: int | None, dts: int | None, pusi: bool = True) -> bytearray:
    """Build one 188-byte TS packet with optional PCR and PES timestamps."""
    packet = bytearray(188)
    packet[0] = 0x47
    packet[1] = 0x40 if pusi else 0x00
    packet[2] = 0x00
    packet[3] = 0x30
    if pcr is not None:
        packet[4] = 7
        packet[5] = 0x10
        _write_pcr(packet, 6, pcr)
    payload = 12 if pcr is not None else 5
    if pusi and dts is not None:
        packet[payload : payload + 3] = b"\x00\x00\x01"
        packet[payload + 3] = 0xE0
        packet[payload + 6] = 0x80
        packet[payload + 7] = 0xC0
        packet[payload + 8] = 10
        packet[payload + 9] = 0x31
        packet[payload + 11] = 0x01
        packet[payload + 13] = 0x01
        packet[payload + 14] = 0x11
        packet[payload + 16] = 0x01
        packet[payload + 18] = 0x01
        _write_timestamp(packet, payload + 9, dts)
        _write_timestamp(packet, payload + 14, dts)
    return packet


def test_timestamps_reads_first_and_last_dts() -> None:
    data = bytes(_packet(pcr=1 * _TICK, dts=1 * _TICK)) + bytes(
        _packet(pcr=2 * _TICK, dts=2 * _TICK, pusi=False)
    )
    assert timestamps(data) == (1 * _TICK, 2 * _TICK)


def test_pes_timestamps_ignores_pcr_only_fragments() -> None:
    data = bytes(_packet(pcr=137520, dts=None))
    assert pes_timestamps(data) == (None, None)
    assert timestamps(data) == (137520, 137520)

    complete = data + bytes(_packet(pcr=0, dts=0))
    assert pes_timestamps(complete) == (0, 0)


def test_shift_updates_timestamps_without_packet_changes() -> None:
    data = bytes(_packet(pcr=1 * _TICK, dts=1 * _TICK))
    result = shift(data, 30 * _TICK)
    assert timestamps(result) == (31 * _TICK, 31 * _TICK)
    assert len(result) == len(data)
    assert result[0] == data[0] == 0x47
    assert result[3] == data[3]


def test_shift_handles_33_bit_wraparound() -> None:
    data = bytes(_packet(pcr=(1 << 33) - _TICK, dts=(1 << 33) - _TICK))
    assert timestamps(shift(data, 2 * _TICK)) == (_TICK, _TICK)


def test_encrypt_decrypt_roundtrip() -> None:
    data = bytes(_packet(pcr=_TICK, dts=_TICK)) * 8
    encrypted = encrypt(data, _KEY, _IV)
    assert encrypted is not None
    assert encrypted != data
    assert decrypt(encrypted, _KEY, _IV) == data


def test_shift_preserves_pts_dts_prefixes_and_markers() -> None:
    data = bytes(_packet(pcr=_TICK, dts=_TICK))
    result = shift(data, 30 * _TICK)
    # PTS prefix 0011, DTS prefix 0001; all marker bits stay set.
    assert result[21] == data[21] == 0x31
    assert result[26] == data[26] == 0x11
    assert all(result[index] & 1 for index in (23, 25, 28, 30))
    assert timestamps(result) == (31 * _TICK, 31 * _TICK)


def test_padding_packets_without_pes_header_are_ignored() -> None:
    packet = _packet(pcr=None, dts=_TICK)
    packet[8] = 0xBE
    data = bytes(packet)
    assert timestamps(data) == (None, None)
    assert shift(data, _TICK) == data


def test_shift_preserves_pcr_reserved_bits() -> None:
    data = bytes(_packet(pcr=_TICK, dts=_TICK))
    result = shift(data, 30 * _TICK)
    assert data[10] & 0x7E == 0x7E
    assert result[10] & 0x7E == 0x7E
    assert timestamps(result) == (31 * _TICK, 31 * _TICK)


def test_last_timestamp_compares_across_wraparound() -> None:
    data = bytes(_packet(pcr=(1 << 33) - _TICK, dts=(1 << 33) - 10 * _TICK))
    first, last = timestamps(shift(data, 2 * _TICK))
    assert last == _TICK
    assert first != last


def test_encrypt_decrypt_roundtrip_with_pkcs7_padding() -> None:
    data = bytes(_packet(pcr=_TICK, dts=_TICK)) * 8 + b"\x10" * 16
    encrypted = encrypt(data, _KEY, _IV)
    assert encrypted is not None
    assert decrypt(encrypted, _KEY, _IV) == data
    assert timestamps(decrypt(encrypted, _KEY, _IV) or b"") == (_TICK, _TICK)


def test_invalid_key_material_is_rejected() -> None:
    assert decrypt(b"not-aligned", _KEY, _IV) is None
    assert encrypt(b"not-aligned", _KEY, _IV) is None


def _psi_packet(pid: int, section: bytes) -> bytearray:
    """Build one TS packet carrying a complete PSI section."""
    packet = bytearray(188)
    packet[0] = 0x47
    packet[1] = 0x40 | ((pid >> 8) & 0x1F)
    packet[2] = pid & 0xFF
    packet[3] = 0x10
    packet[4] = 0x00  # pointer_field
    packet[5 : 5 + len(section)] = section
    return packet


def _pat_section(pmt_pid: int) -> bytes:
    """Build a PAT like Tuya's: structurally valid, but with a broken CRC."""
    section = bytearray(
        [
            0x00,
            0xB0,
            0x0D,
            0x00,
            0x01,
            0xC1,
            0x00,
            0x00,
            0x00,
            0x01,
            0xE0 | ((pmt_pid >> 8) & 0x1F),
            pmt_pid & 0xFF,
        ]
    )
    section.extend(b"\x2a\xb1\x04\xb2")  # deliberately invalid CRC
    return bytes(section)


def _pmt_section(*, audio: bool) -> bytes:
    # Video PID 0x100, optional ADTS AAC audio PID 0x101.
    section = bytearray(
        [0x02, 0x00, 0x00, 0x00, 0x01, 0xC1, 0x00, 0x00, 0xE1, 0x00, 0xF0, 0x00]
    )
    section.extend([0x1B, 0xE1, 0x00, 0xF0, 0x00])
    if audio:
        section.extend([0x0F, 0xE1, 0x01, 0xF0, 0x00])
    length = len(section) + 1
    section[1] = (length >> 8) & 0x0F
    section[2] = length & 0xFF
    section.extend((zlib.crc32(section) & 0xFFFFFFFF).to_bytes(4, "big"))
    return bytes(section)


def _video_packet() -> bytearray:
    packet = _packet(pcr=_TICK, dts=_TICK)
    packet[1] = 0x41
    packet[2] = 0x00
    return packet


def test_video_config_fingerprints_pmt_video_entry() -> None:
    """A main-stream PMT entry must be distinguishable from the sub-stream."""
    sub = bytearray(_pmt_section(audio=False))
    main = bytearray(_pmt_section(audio=False))
    # Real Tuya main-stream entries carry a different elementary PID.
    main[13] = 0x02
    sub[13] = 0x00
    sub_config = video_config(bytes(_psi_packet(0x1000, bytes(sub))))
    main_config = video_config(bytes(_psi_packet(0x1000, bytes(main))))
    assert sub_config is not None
    assert main_config is not None
    assert sub_config != main_config
    assert video_config(b"\x47" + b"\xff" * 187) is None


def test_strip_audio_nulls_audio_packets_and_rewrites_pmt() -> None:
    # No PAT is needed: the PMT is identified by its table ID and valid CRC.
    data = (
        bytes(_psi_packet(0x1000, _pmt_section(audio=True)))
        + bytes(_video_packet())
        + b"\x47\x41\x01\x10"
        + b"\xff" * 184
    )
    result = strip_audio(data)
    assert len(result) == len(data)
    assert result[188 : 188 * 2] == data[188 : 188 * 2]
    assert result[188 * 2 : 188 * 3] == b"\x47\x1f\xff\x10" + b"\xff" * 184
    pmt = result[:188]
    assert bytes([0x0F, 0xE1, 0x01]) not in pmt
    length = ((pmt[6] & 0x0F) << 8) | pmt[7]
    section = pmt[5 : 5 + 3 + length]
    assert (zlib.crc32(section[:-4]) & 0xFFFFFFFF) == int.from_bytes(
        section[-4:], "big"
    )


def test_strip_audio_leaves_video_only_segments_unchanged() -> None:
    data = (
        bytes(_psi_packet(0x0000, _pat_section(0x1000)))
        + bytes(_psi_packet(0x1000, _pmt_section(audio=False)))
        + bytes(_video_packet())
    )
    assert strip_audio(data) == data


def test_strip_audio_ignores_sections_with_invalid_crc() -> None:
    section = bytearray(_pmt_section(audio=True))
    section[-1] ^= 0xFF
    data = bytes(_psi_packet(0x1000, bytes(section))) + bytes(_video_packet())
    assert strip_audio(data) == data


def test_strip_audio_handles_tuya_pat_and_pmt_with_broken_crc() -> None:
    # Real Tuya segments declare the PMT in the PAT but ship invalid CRCs.
    pmt = bytearray(_pmt_section(audio=True))
    pmt[-1] ^= 0xFF
    data = (
        bytes(_psi_packet(0x0000, _pat_section(0x1000)))
        + bytes(_psi_packet(0x1000, bytes(pmt)))
        + bytes(_video_packet())
        + b"\x47\x41\x01\x10"
        + b"\xff" * 184
    )
    result = strip_audio(data)
    assert len(result) == len(data)
    assert result[188 * 3 : 188 * 4] == b"\x47\x1f\xff\x10" + b"\xff" * 184
    rewritten = result[188 : 188 * 2]
    assert bytes([0x0F, 0xE1, 0x01]) not in rewritten
    length = ((rewritten[6] & 0x0F) << 8) | rewritten[7]
    section = rewritten[5 : 5 + 3 + length]
    assert (zlib.crc32(section[:-4]) & 0xFFFFFFFF) == int.from_bytes(
        section[-4:], "big"
    )


@pytest.mark.parametrize("packets", [5, 829, 840, 862])
def test_partial_aes_blocks_roundtrip(packets: int) -> None:
    """Segments whose packet count is not divisible by four survive a rewrite."""
    clear = bytes(_video_packet()) * packets
    encrypted = encrypt_segment(clear, _KEY, _IV)
    assert encrypted is not None
    assert len(encrypted) == len(clear)
    assert decrypt_segment(encrypted, _KEY, _IV) == clear


def test_strip_audio_preserves_partially_decrypted_tail() -> None:
    """A cipher tail without sync bytes must stay byte-for-byte unchanged."""
    head = (
        bytes(_psi_packet(0x1000, _pmt_section(audio=True)))
        + bytes(_video_packet())
        + b"\x47\x41\x01\x10"
        + b"\xff" * 184
    )
    tail = b"\x3a" + b"\xff" * 187
    result = strip_audio(head + tail)
    assert len(result) == len(head) + len(tail)
    assert result[-188:] == tail
    assert result[188 * 2 : 188 * 3] == b"\x47\x1f\xff\x10" + b"\xff" * 184
