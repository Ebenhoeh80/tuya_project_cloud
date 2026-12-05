"""Minimal MPEG-TS timestamp handling for the local HLS stream proxy.

Tuya starts a fresh HLS session roughly every 30 s. Its new segments restart
their MPEG-TS timestamps near zero while FFmpeg does not apply an HLS
discontinuity offset. Home Assistant's stream validator therefore sees a jump
of about 30 s. The proxy rebases each new session to the previous timeline.

Only PCR, PTS, DTS fields, continuity counters and broken audio packets are
touched; packet boundaries stay unchanged.
"""

from __future__ import annotations

import zlib

from cryptography.hazmat.primitives.ciphers import Cipher, algorithms, modes

_PTS_MODULO = 1 << 33
_PACKET_SIZE = 188
# These PES stream IDs have no optional header and therefore no PTS/DTS.
_PES_WITHOUT_TIMESTAMPS = frozenset({0xBC, 0xBE, 0xBF})
# Audio elementary stream types in a PMT. Tuya's mains-powered camera sends
# ADTS AAC frames that FFmpeg's `aac_adtstoasc` filter cannot parse, which
# aborts Home Assistant's stream muxer. Video is the only payload we need.
_AUDIO_STREAM_TYPES = frozenset({0x03, 0x04, 0x0F, 0x11, 0x1C})
_NULL_PID = 0x1FFF
_NULL_PACKET = b"\x47\x1f\xff\x10" + b"\xff" * (_PACKET_SIZE - 4)


def decrypt(data: bytes, key: bytes, iv: bytes) -> bytes | None:
    """Decrypt an AES-128 HLS segment with the playlist's key and IV."""
    if len(key) != 16 or len(iv) != 16 or len(data) % 16:
        return None
    decryptor = Cipher(algorithms.AES(key), modes.CBC(iv)).decryptor()
    return decryptor.update(data) + decryptor.finalize()


def encrypt(data: bytes, key: bytes, iv: bytes) -> bytes | None:
    """Re-encrypt a rewritten segment so the playlist's key tag stays valid."""
    if len(key) != 16 or len(iv) != 16 or len(data) % 16:
        return None
    encryptor = Cipher(algorithms.AES(key), modes.CBC(iv)).encryptor()
    return encryptor.update(data) + encryptor.finalize()


def decrypt_segment(data: bytes, key: bytes, iv: bytes) -> bytes | None:
    """Decrypt complete AES blocks and leave an incomplete tail untouched.

    MPEG-TS packets are 188 bytes, so a segment only has a 16-byte aligned
    length when its packet count is divisible by four. Tuya emits other lengths
    too; a strict `decrypt()` returned None for those segments and silently
    skipped audio removal. Keeping the last 4, 8 or 12 ciphertext bytes as-is
    preserves length and lets the caller rewrite all aligned packets.
    """
    if len(key) != 16 or len(iv) != 16 or len(data) < 16:
        return None
    aligned = len(data) - len(data) % 16
    decryptor = Cipher(algorithms.AES(key), modes.CBC(iv)).decryptor()
    return decryptor.update(data[:aligned]) + data[aligned:]


def encrypt_segment(data: bytes, key: bytes, iv: bytes) -> bytes | None:
    """Re-encrypt aligned packets, preserving the untouched ciphertext tail."""
    if len(key) != 16 or len(iv) != 16 or len(data) < 16:
        return None
    aligned = len(data) - len(data) % 16
    encryptor = Cipher(algorithms.AES(key), modes.CBC(iv)).encryptor()
    return encryptor.update(data[:aligned]) + data[aligned:]


def _read_timestamp(data: bytes, offset: int) -> int | None:
    """Decode a 33-bit MPEG-TS PTS/DTS field."""
    if offset + 5 > len(data):
        return None
    return (
        ((data[offset] >> 1) & 0x07) << 30
        | data[offset + 1] << 22
        | ((data[offset + 2] >> 1) & 0x7F) << 15
        | data[offset + 3] << 7
        | (data[offset + 4] >> 1)
    )


def _write_timestamp(data: bytearray, offset: int, value: int) -> None:
    """Encode a 33-bit PTS/DTS field, preserving its prefix and marker bits."""
    value %= _PTS_MODULO
    data[offset] = (data[offset] & 0xF0) | (((value >> 30) & 0x07) << 1) | 0x01
    data[offset + 1] = (value >> 22) & 0xFF
    data[offset + 2] = (data[offset + 2] & 0x01) | (((value >> 15) & 0x7F) << 1)
    data[offset + 3] = (value >> 7) & 0xFF
    data[offset + 4] = (data[offset + 4] & 0x01) | ((value & 0x7F) << 1)


def _read_pcr(data: bytes, offset: int) -> int | None:
    """Decode the 33-bit PCR base of an adaptation field."""
    if offset + 6 > len(data):
        return None
    return (
        data[offset] << 25
        | data[offset + 1] << 17
        | data[offset + 2] << 9
        | data[offset + 3] << 1
        | (data[offset + 4] >> 7)
    )


def _write_pcr(data: bytearray, offset: int, value: int) -> None:
    """Encode a PCR base without changing its extension."""
    value %= _PTS_MODULO
    data[offset] = (value >> 25) & 0xFF
    data[offset + 1] = (value >> 17) & 0xFF
    data[offset + 2] = (value >> 9) & 0xFF
    data[offset + 3] = (value >> 1) & 0xFF
    # Bits 6..1 are reserved and must stay set; bit 0 carries the extension flag.
    data[offset + 4] = (data[offset + 4] & 0x01) | 0x7E | ((value & 0x01) << 7)


def _pes_timestamp_positions(packet: bytes, index: int) -> tuple[int, ...]:
    """Return in-packet offsets of PTS/DTS fields when a PES header fits."""
    if index + 9 > _PACKET_SIZE or packet[index : index + 3] != b"\x00\x00\x01":
        return ()
    if packet[index + 3] in _PES_WITHOUT_TIMESTAMPS:
        return ()
    if packet[index + 6] & 0xC0 != 0x80:
        return ()
    flags = packet[index + 7]
    field = index + 9
    if flags & 0xC0 == 0xC0:
        return (field, field + 5) if field + 10 <= _PACKET_SIZE else ()
    if flags & 0x80:
        return (field,) if field + 5 <= _PACKET_SIZE else ()
    return ()


def video_config(data: bytes) -> bytes | None:
    """Return the PMT video entry as a fingerprint of the video format.

    Tuya starts each new HLS allocation with a 1920x1080/29.97 fps main-stream
    segment and continues with 640x360/15 fps sub-stream segments. FFmpeg treats
    that change as a new video stream, while Home Assistant keeps demuxing the
    object it captured when the worker started and then sees no packets at all.
    The H.264 SPS is carried in the PMT descriptor rather than in-band, so the
    video stream entry (type, PID and descriptors) is the reliable fingerprint.
    """
    for start in range(0, len(data) - _PACKET_SIZE + 1, _PACKET_SIZE):
        parsed = _packet_section(data[start : start + _PACKET_SIZE])
        if parsed is None or parsed[1][0] != 0x02:
            continue
        section = parsed[1]
        end = len(section) - 4
        index = 12 + (((section[10] & 0x0F) << 8) | section[11])
        while index + 5 <= end:
            stream_type = section[index]
            pid = ((section[index + 1] & 0x1F) << 8) | section[index + 2]
            length = ((section[index + 3] & 0x0F) << 8) | section[index + 4]
            entry_end = index + 5 + length
            if entry_end > end:
                break
            if stream_type == 0x1B:
                return bytes(section[index:entry_end]) + pid.to_bytes(2, "big")
            index = entry_end
    return None


def is_later(value: int, previous: int) -> bool:
    """Compare 33-bit timestamps across the wraparound boundary."""
    return ((value - previous) % _PTS_MODULO) < (_PTS_MODULO // 2)


def continue_counters(
    data: bytes, previous: dict[int, int]
) -> tuple[bytes, dict[int, int]]:
    """Continue each PID's continuity counter from the preceding segment.

    Tuya muxes every HLS segment on its own, so the counters restart at 0.
    FFmpeg marks the PES packet before such a jump as corrupt, which costs a
    frame at each segment boundary. PIDs without a known predecessor keep their
    original counters. Packets without payload and null packets are untouched.
    """
    output = bytearray(data)
    counters = dict(previous)
    for start in range(0, len(output) - _PACKET_SIZE + 1, _PACKET_SIZE):
        if output[start] != 0x47 or not output[start + 3] & 0x10:
            continue
        pid = ((output[start + 1] & 0x1F) << 8) | output[start + 2]
        if pid == _NULL_PID:
            continue
        if pid in counters:
            expected = (counters[pid] + 1) & 0x0F
            output[start + 3] = (output[start + 3] & 0xF0) | expected
        else:
            expected = output[start + 3] & 0x0F
        counters[pid] = expected
    return bytes(output), counters


def _scan_timestamps(
    data: bytes,
) -> tuple[int | None, int | None, int | None, int | None]:
    """Collect PES DTS and PCR bounds from a clear MPEG-TS segment."""
    first_dts: int | None = None
    last_dts: int | None = None
    first_pcr: int | None = None
    last_pcr: int | None = None
    for start in range(0, len(data) - _PACKET_SIZE + 1, _PACKET_SIZE):
        packet = data[start : start + _PACKET_SIZE]
        if packet[0] != 0x47:
            return None, None, None, None
        has_adaptation = bool(packet[3] & 0x20)
        has_payload = bool(packet[3] & 0x10)
        index = 4
        if has_adaptation:
            length = packet[4]
            if 5 + length > _PACKET_SIZE:
                return None, None, None, None
            if length >= 7 and packet[5] & 0x10:
                value = _read_pcr(packet, 6)
                if value is not None:
                    if first_pcr is None:
                        first_pcr = value
                    last_pcr = value
            index = 5 + length
        if not has_payload or not (packet[1] & 0x40):
            continue
        positions = _pes_timestamp_positions(packet, index)
        if not positions:
            continue
        # Prefer DTS over PTS for PTS+DTS packets: rebasing uses presentation
        # order, and HA validates DTS continuity.
        value = _read_timestamp(packet, positions[-1])
        if value is None:
            continue
        if first_dts is None:
            first_dts = value
        last_dts = value
    return first_dts, last_dts, first_pcr, last_pcr


def pes_timestamps(data: bytes) -> tuple[int | None, int | None]:
    """Return PES DTS bounds only, without falling back to PCR values.

    Tuya sometimes serves the first part of a freshly allocated segment with
    PCR but before any video PES packet exists. A PCR fallback would make the
    rebasing code shift that incomplete segment by a small offset and cache
    it; the completed segment then starts at raw DTS zero and regresses.
    """
    first_dts, last_dts, _, _ = _scan_timestamps(data)
    return first_dts, last_dts


def timestamps(data: bytes) -> tuple[int | None, int | None]:
    """Return the first DTS and the last timestamp of a clear segment."""
    first_dts, last_dts, first_pcr, last_pcr = _scan_timestamps(data)
    first = first_dts if first_dts is not None else first_pcr
    last = last_dts
    if last_pcr is not None and (last is None or is_later(last_pcr, last)):
        last = last_pcr
    return first, last


def shift(data: bytes, offset: int) -> bytes:
    """Add an offset (in 90 kHz ticks) to every PCR, PTS and DTS field."""
    if not offset:
        return data
    output = bytearray(data)
    delta = offset % _PTS_MODULO
    for start in range(0, len(output) - _PACKET_SIZE + 1, _PACKET_SIZE):
        packet = output[start : start + _PACKET_SIZE]
        if packet[0] != 0x47:
            continue
        has_adaptation = bool(packet[3] & 0x20)
        has_payload = bool(packet[3] & 0x10)
        index = 4
        if has_adaptation:
            length = packet[4]
            if 5 + length > _PACKET_SIZE:
                continue
            if length >= 7 and packet[5] & 0x10:
                value = _read_pcr(packet, 6)
                if value is not None:
                    _write_pcr(output, start + 6, value + delta)
            index = 5 + length
        if not has_payload or not (packet[1] & 0x40):
            continue
        for position in _pes_timestamp_positions(packet, index):
            value = _read_timestamp(packet, position)
            if value is not None:
                _write_timestamp(output, start + position, value + delta)
    return bytes(output)


def _packet_pid(packet: bytes | bytearray) -> int:
    """Return the PID of a 188-byte MPEG-TS packet."""
    return ((packet[1] & 0x1F) << 8) | packet[2]


def _packet_section(packet: bytes | bytearray) -> tuple[int, bytes] | None:
    """Return a complete PSI section that starts in this packet."""
    if packet[0] != 0x47 or not packet[1] & 0x40:
        return None
    index = 4
    if packet[3] & 0x20:
        length = packet[4]
        if 5 + length >= _PACKET_SIZE:
            return None
        index = 5 + length
    if not packet[3] & 0x10 or index + 2 >= _PACKET_SIZE:
        return None
    start = index + 1 + packet[index]
    if start + 3 > _PACKET_SIZE:
        return None
    length = ((packet[start + 1] & 0x0F) << 8) | packet[start + 2]
    end = start + 3 + length
    if end > _PACKET_SIZE:
        return None
    return _packet_pid(packet), bytes(packet[start:end])


def _pat_program_pids(section: bytes) -> set[int]:
    """Return PMT PIDs announced by a PAT, tolerating Tuya's broken CRC."""
    if len(section) < 16 or section[0] != 0x00:
        return set()
    length = ((section[1] & 0x0F) << 8) | section[2]
    if 3 + length != len(section):
        return set()
    end = len(section) - 4
    pids: set[int] = set()
    for index in range(8, end - 3, 4):
        program = (section[index] << 8) | section[index + 1]
        if program:
            pids.add(((section[index + 2] & 0x1F) << 8) | section[index + 3])
    return pids


def _pmt_without_audio(
    section: bytes, *, require_crc: bool = True
) -> tuple[set[int], bytes]:
    """Remove audio entries from a PMT and rebuild its CRC."""
    if len(section) < 16 or section[0] != 0x02:
        return set(), section
    length = ((section[1] & 0x0F) << 8) | section[2]
    if 3 + length != len(section):
        return set(), section
    if require_crc and (
        zlib.crc32(section[:-4]) & 0xFFFFFFFF != int.from_bytes(section[-4:], "big")
    ):
        return set(), section
    end = len(section) - 4
    start = 12 + (((section[10] & 0x0F) << 8) | section[11])
    if start > end:
        return set(), section
    audio: set[int] = set()
    kept = bytearray(section[:start])
    index = start
    while index + 5 <= end:
        stream_type = section[index]
        pid = ((section[index + 1] & 0x1F) << 8) | section[index + 2]
        info_length = ((section[index + 3] & 0x0F) << 8) | section[index + 4]
        entry_end = index + 5 + info_length
        if entry_end > end:
            break
        if stream_type in _AUDIO_STREAM_TYPES:
            audio.add(pid)
        else:
            kept.extend(section[index:entry_end])
        index = entry_end
    if not audio:
        return set(), section
    new_length = len(kept) + 1  # section_length covers the body plus CRC - 3
    kept[1] = (kept[1] & 0xF0) | ((new_length >> 8) & 0x0F)
    kept[2] = new_length & 0xFF
    crc = zlib.crc32(kept) & 0xFFFFFFFF
    kept.extend(crc.to_bytes(4, "big"))
    return audio, bytes(kept)


def _replace_packet_section(packet: bytearray, section: bytes) -> None:
    """Write a shorter PSI section into a packet and stuff the rest with 0xFF."""
    index = 4
    if packet[3] & 0x20:
        length = packet[4]
        if 5 + length >= _PACKET_SIZE:
            return
        index = 5 + length
    if not packet[3] & 0x10 or index + 1 >= _PACKET_SIZE:
        return
    start = index + 1 + packet[index]
    available = _PACKET_SIZE - start
    if len(section) > available:
        return
    packet[start:] = b"\xff" * available
    packet[start : start + len(section)] = section


def strip_audio(data: bytes) -> bytes:
    """Replace audio in an MPEG-TS segment with null packets.

    Audio packets become null packets and their PMT entries are removed. The
    packet count stays identical, so AES-CBC segments keep their 16-byte
    alignment and timestamp rebasing still works. Tuya's PAT/PMT CRC values are
    unreliable, so PMT PIDs are taken from the PAT and the rewritten PMT gets a
    fresh CRC. Segments without a readable PAT or PMT are returned untouched.
    """
    if not data or len(data) % _PACKET_SIZE or data[0] != 0x47:
        return data
    packets = [
        bytearray(data[i : i + _PACKET_SIZE]) for i in range(0, len(data), _PACKET_SIZE)
    ]
    # A partially decrypted segment has an aligned clear prefix and a cipher
    # tail without sync bytes. Rewrite only the aligned prefix and keep the
    # tail byte-for-byte so AES-CBC stays consistent on re-encryption.
    valid = next(
        (index for index, packet in enumerate(packets) if packet[0] != 0x47),
        len(packets),
    )
    if valid == 0:
        return data
    pmt_pids: set[int] = set()
    for packet in packets[:valid]:
        parsed = _packet_section(packet)
        if parsed is None:
            continue
        pid, section = parsed
        if pid == 0:
            pmt_pids.update(_pat_program_pids(section))
    audio_pids: set[int] = set()
    rewritten: dict[int, bytes] = {}
    for index, packet in enumerate(packets[:valid]):
        parsed = _packet_section(packet)
        if parsed is None:
            continue
        pid, section = parsed
        if section[0] != 0x02:
            continue
        trusted = pid in pmt_pids
        audio, new_section = _pmt_without_audio(section, require_crc=not trusted)
        if not audio:
            continue
        audio_pids.update(audio)
        rewritten[index] = new_section
    if not audio_pids:
        return data
    for index, section in rewritten.items():
        _replace_packet_section(packets[index], section)
    for index, packet in enumerate(packets[:valid]):
        if _packet_pid(packet) in audio_pids:
            packets[index] = bytearray(_NULL_PACKET)
    return b"".join(bytes(packet) for packet in packets[:valid]) + b"".join(
        bytes(packet) for packet in packets[valid:]
    )
