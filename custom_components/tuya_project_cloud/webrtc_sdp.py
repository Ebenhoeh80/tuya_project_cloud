"""Pure SDP helpers for Tuya's WebRTC signalling.

Tuya's IPC stack is picky about SDP formatting: it rejects ``a=extmap`` lines,
expects uppercase DTLS fingerprints and mirrors the send/receive direction of
the browser offer. Codec parameters must also match the offer. All helpers in
this module work on plain strings and have no Home Assistant dependencies so
they can be unit tested without a running event loop.
"""

from __future__ import annotations

from dataclasses import dataclass, field

ENDLINE = "\r\n"
MODES = ("a=sendrecv", "a=recvonly", "a=sendonly")
MIRRORED_MODE = {
    "a=sendrecv": "a=sendrecv",
    "a=recvonly": "a=sendonly",
    "a=sendonly": "a=recvonly",
}


def _lines(sdp: str) -> list[str]:
    """Split SDP into lines independent of the line ending style."""
    return sdp.replace("\r\n", "\n").split("\n")


def _join(lines: list[str]) -> str:
    """Rebuild SDP with the line ending Tuya expects."""
    return ENDLINE.join(line for line in lines if line) + ENDLINE


def strip_candidates(sdp: str) -> tuple[str, list[str]]:
    """Remove inline candidates from an offer and return them separately."""
    lines = _lines(sdp)
    candidates = [line for line in lines if line.startswith("a=candidate:")]
    kept = [line for line in lines if not line.startswith("a=candidate:")]
    return _join(kept), candidates


def strip_extmap(sdp: str) -> str:
    """Remove extension-map lines that Tuya's IPC stack does not understand."""
    return _join([line for line in _lines(sdp) if not line.startswith("a=extmap:")])


def section_modes(sdp: str) -> dict[str, str]:
    """Return the first send/receive mode of every media section."""
    modes: dict[str, str] = {}
    current: str | None = None
    for line in _lines(sdp):
        if line.startswith("m="):
            parts = line.split(" ", 1)
            current = parts[0][2:] if len(parts) > 1 else None
            continue
        if current is not None and line in MODES and current not in modes:
            modes[current] = line
    return modes


def uppercase_fingerprints(sdp: str) -> str:
    """Uppercase DTLS fingerprints as required by Tuya's SDP answer parser."""
    lines: list[str] = []
    for line in _lines(sdp):
        if line.startswith("a=fingerprint:"):
            prefix, _, value = line.partition(" ")
            lines.append(f"{prefix} {value.upper()}" if value else line)
        else:
            lines.append(line)
    return _join(lines)


def mirror_modes(sdp: str, offer_modes: dict[str, str]) -> str:
    """Align an answer's media directions with the browser offer."""
    modes: dict[str, str] = {}
    current: str | None = None
    for line in _lines(sdp):
        if line.startswith("m="):
            parts = line.split(" ", 1)
            current = parts[0][2:] if len(parts) > 1 else None
            continue
        if current is not None and line in MODES and current not in modes:
            modes[current] = line

    result: list[str] = []
    current = None
    replaced: set[str] = set()
    for line in _lines(sdp):
        if line.startswith("m="):
            parts = line.split(" ", 1)
            current = parts[0][2:] if len(parts) > 1 else None
            result.append(line)
            continue
        if (
            line in MODES
            and current is not None
            and current not in replaced
            and current in offer_modes
        ):
            result.append(MIRRORED_MODE[offer_modes[current]])
            replaced.add(current)
        else:
            result.append(line)
    return _join(result)


@dataclass
class _ALineGroup:
    """All ``a=fmtp``/``a=rtcp-fb`` lines belonging to one payload type."""

    tokens: dict[str, str | None] = field(default_factory=dict)
    raw_lines: list[str] = field(default_factory=list)

    def add(self, line: str) -> None:
        if line not in self.raw_lines:
            self.raw_lines.append(line)
        _, _, values = line.partition(" ")
        for item in values.split(";") if values else ():
            key, sep, value = item.partition("=")
            key = key.strip()
            if not key:
                continue
            self.tokens[key] = value.strip() if sep else None

    def score(self, other: _ALineGroup | None) -> tuple[int, int]:
        """Return (total attributes, matching attributes)."""
        total = 0
        matching = 0
        if other is None:
            for value in self.tokens.values():
                total += 2 if value is not None else 1
            return total, matching
        for key, value in self.tokens.items():
            total += 1
            if key in other.tokens:
                matching += 1
                total += 1
                if value == other.tokens[key]:
                    matching += 1
        for key, value in other.tokens.items():
            if key not in self.tokens:
                total += 2 if value is not None else 1
        return total, matching


@dataclass
class _RTPMap:
    """One ``a=rtpmap`` line and its codec parameters."""

    line: str
    m_line: str
    a_lines: dict[str, _ALineGroup] = field(default_factory=dict)

    @staticmethod
    def payload_id(line: str) -> int | None:
        """Return the payload type from an rtpmap/fmtp/rtcp-fb line."""
        head = line.split(" ", 1)[0]
        _, sep, value = head.partition(":")
        if sep and value.isdigit():
            return int(value)
        return None

    @property
    def section(self) -> str:
        """Return the media kind (audio/video) of this codec."""
        parts = self.m_line.split(" ", 1)
        return parts[0][2:] if len(parts) > 1 else self.m_line

    @property
    def codec(self) -> str | None:
        """Return the codec name including its clock rate."""
        _, _, value = self.line.partition(" ")
        return value or None

    def add_a_line(self, line: str) -> None:
        tag = line.split(":", 1)[0]
        if tag not in self.a_lines:
            self.a_lines[tag] = _ALineGroup()
        self.a_lines[tag].add(line)

    def score(self, other: _RTPMap) -> tuple[int, int]:
        """Compare all codec parameter groups with another rtpmap entry."""
        total = 0
        matching = 0
        for tag in set(self.a_lines) | set(other.a_lines):
            own = self.a_lines.get(tag)
            theirs = other.a_lines.get(tag)
            if own is not None and theirs is not None:
                group_total, group_matching = own.score(theirs)
            elif own is not None:
                group_total, group_matching = own.score(None)
            elif theirs is not None:
                group_total, group_matching = theirs.score(None)
            else:
                continue
            total += group_total
            matching += group_matching
        return total, matching

    def replacement_lines(self, other: _RTPMap) -> list[str]:
        """Return offer parameter lines rewritten to this answer's payload id."""
        payload_id = _RTPMap.payload_id(self.line)
        if payload_id is None:
            return []
        result: list[str] = []
        for tag in set(self.a_lines) | set(other.a_lines):
            theirs = other.a_lines.get(tag)
            if theirs is None:
                continue
            for line in theirs.raw_lines:
                _, sep, values = line.partition(" ")
                result.append(
                    f"{tag}:{payload_id} {values}" if sep else f"{tag}:{payload_id}"
                )
        return result


class _CodecManager:
    """Parse codec payload types and parameters from an SDP document."""

    def __init__(self, sdp: str) -> None:
        self.rtpmap: dict[str, dict[str, list[_RTPMap]]] = {}
        self._by_id: dict[int, _RTPMap] = {}
        m_line: str | None = None
        lines = _lines(sdp)
        for line in lines:
            if line.startswith("m="):
                m_line = line
            if not line.startswith("a=rtpmap:") or m_line is None:
                continue
            entry = _RTPMap(line, m_line)
            codec = entry.codec
            payload_id = _RTPMap.payload_id(line)
            if codec is None or payload_id is None:
                continue
            self.rtpmap.setdefault(entry.section, {}).setdefault(codec, []).append(
                entry
            )
            self._by_id[payload_id] = entry
        for line in lines:
            if not line.startswith(("a=fmtp:", "a=rtcp-fb:")):
                continue
            payload_id = _RTPMap.payload_id(line)
            if payload_id is not None and payload_id in self._by_id:
                self._by_id[payload_id].add_a_line(line)

    def closest(
        self, other: _CodecManager, section: str
    ) -> tuple[bool, _RTPMap, _RTPMap] | None:
        """Find the best matching codec pair for one media section."""
        own_map = self.rtpmap.get(section, {})
        other_map = other.rtpmap.get(section, {})
        best_score = -1.0
        best: tuple[_RTPMap, _RTPMap] | None = None
        for codec, own_entries in own_map.items():
            for other_codec, other_entries in other_map.items():
                # Tuya may rename codecs only by capitalization; compare the
                # normalized name so equivalent entries still match.
                if codec.split("/")[0].lower() != other_codec.split("/")[0].lower():
                    continue
                for own in own_entries:
                    for theirs in other_entries:
                        total, matching = own.score(theirs)
                        if total and total == matching:
                            return True, own, theirs
                        if not total:
                            continue
                        score = matching / total
                        if score > best_score:
                            best_score = score
                            best = (own, theirs)
        if best is not None:
            return False, best[0], best[1]
        return None


def align_codecs(answer: str, offer: str) -> str:
    """Replace answer codec parameters with the browser offer's parameters."""
    answer_manager = _CodecManager(answer)
    offer_manager = _CodecManager(offer)
    result = answer
    for section in answer_manager.rtpmap:
        match = answer_manager.closest(offer_manager, section)
        if match is None or match[0]:
            continue
        answer_codec, offer_codec = match[1], match[2]
        payload_id = _RTPMap.payload_id(answer_codec.line)
        replacement = answer_codec.replacement_lines(offer_codec)
        lines: list[str] = []
        inserted = False
        for line in _lines(result):
            line_id = (
                _RTPMap.payload_id(line)
                if line.startswith(("a=fmtp:", "a=rtcp-fb:"))
                else None
            )
            if payload_id is not None and line_id == payload_id:
                continue
            lines.append(line)
            if line == answer_codec.line and not inserted:
                lines.extend(replacement)
                inserted = True
        if not inserted:
            lines.extend(replacement)
        result = _join(lines)
    return result


def fix_answer(answer: str, offer: str) -> str:
    """Normalize Tuya's SDP answer for Home Assistant's WebRTC stack."""
    result = align_codecs(answer, offer)
    result = uppercase_fingerprints(result)
    return mirror_modes(result, section_modes(offer))
