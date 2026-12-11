"""Local HLS reverse proxy for short-lived Tuya stream URLs.

Home Assistant and go2rtc get one stable local URL per camera. The proxy keeps
the signed Tuya URLs and encryption keys in memory, renews them transparently
and never writes them to logs, entity attributes or diagnostics.
"""

from __future__ import annotations

import asyncio
import hashlib
import ipaddress
import logging
import re
import secrets
import time
from collections import Counter
from dataclasses import dataclass, field, replace
from typing import TYPE_CHECKING, ClassVar
from urllib.parse import urljoin, urlsplit

from aiohttp import ClientError, ClientTimeout, StreamReader, web
from homeassistant.components.http import HomeAssistantView
from homeassistant.core import HomeAssistant
from homeassistant.helpers.aiohttp_client import async_get_clientsession
from homeassistant.helpers.network import NoURLAvailableError, get_url

from .api import TuyaApiError
from .const import DOMAIN
from .hls_ts import (
    continue_counters,
    decrypt_segment,
    encrypt_segment,
    is_later,
    pes_timestamps,
    shift,
    strip_audio,
    timestamps,
    video_config,
)
from .utils import redact_identifier

if TYPE_CHECKING:
    from .coordinator import TuyaProjectCloudCoordinator

_LOGGER = logging.getLogger(__name__)

PLAYLIST_PATH = f"/api/{DOMAIN}/stream"


def _token_hash(token: str) -> str:
    """Return a short non-reversible proxy-token label for debug logs."""
    return hashlib.sha256(token.encode()).hexdigest()[:8]


def _hash8(value: bytes) -> str:
    """Return a short non-reversible label for a video fingerprint."""
    return hashlib.sha256(value).hexdigest()[:8]


def _segment_key(url: str) -> str:
    """Return the stable segment name without its per-session signature.

    Tuya signs every allocation anew. Comparing the full URL would treat a
    replayed segment as fresh; comparing only its path detects it while still
    allowing genuinely new segments of a renewed session.
    """
    return urlsplit(url).path


# Tuya's signed HLS session stopped producing new segments after roughly
# 40 s in live probes, so renew before that even if the URL still responds.
ALLOCATION_TTL = 30.0
RESOURCE_TTL = 600.0
# Rebasing copies a whole segment into memory. Keep bodies only as long as a
# client may replay the last few chunks; URLs stay available for RESOURCE_TTL.
BODY_TTL = 60.0
ALLOCATION_FAILURE_COOLDOWN = 10.0
FETCH_TIMEOUT = ClientTimeout(total=15)

# Upstream hardening: the signed URLs come from Tuya, but a playlist is remote
# input. Never let it steer this server at internal addresses, never follow an
# unchecked redirect and never buffer an unbounded response.
MAX_REDIRECTS = 3
REDIRECT_STATUSES = frozenset({301, 302, 303, 307, 308})
MAX_PLAYLIST_BYTES = 2 * 1024 * 1024
MAX_KEY_BYTES = 4096
MAX_SEGMENT_BYTES = 32 * 1024 * 1024
_PLAYLIST_PREFIX = b"\xef\xbb\xbf \t\r\n"
_NUMERIC_HOST = re.compile(r"(0x[0-9a-f]+|\d+)(\.(0x[0-9a-f]+|\d+))*", re.IGNORECASE)
_BLOCKED_HOST_SUFFIXES = (".localhost", ".local", ".internal", ".lan", ".home.arpa")


def is_allowed_upstream(url: str) -> bool:
    """Return whether a URL may be fetched on behalf of a playlist.

    Only http(s) URLs to public hosts are allowed. Host names that are clearly
    local and IP literals in private, loopback, link-local or reserved ranges
    are refused. Resolved DNS names are not re-checked.
    """
    try:
        parts = urlsplit(url)
        host = (parts.hostname or "").lower().rstrip(".")
    except ValueError:
        return False
    if parts.scheme not in ("http", "https") or not host:
        return False
    if host == "localhost" or host.endswith(_BLOCKED_HOST_SUFFIXES):
        return False
    try:
        address = ipaddress.ip_address(host)
    except ValueError:
        # Short, numeric or hex IPv4 forms such as 127.1, 2130706433 or 0x7f.1
        # are resolved to real addresses by the system resolver. Refuse every
        # host made only of such parts instead of trusting it as a name.
        if _NUMERIC_HOST.fullmatch(host) is not None:
            return False
        # A single-label name such as "nas" only resolves through the local
        # search domain. Public upstreams always carry a dotted name.
        return "." in host
    # An IPv4-mapped IPv6 literal must be judged by the IPv4 address inside it.
    mapped = getattr(address, "ipv4_mapped", None)
    if mapped is not None:
        address = mapped
    return address.is_global


async def _read_limited(response: object, limit: int) -> bytes | None:
    """Read a response body, returning None when it exceeds ``limit`` bytes."""
    declared = getattr(response, "content_length", None)
    if isinstance(declared, int) and declared > limit:
        return None
    content = getattr(response, "content", None)
    if isinstance(content, StreamReader):
        body = bytearray()
        async for chunk in content.iter_chunked(65536):
            body.extend(chunk)
            if len(body) > limit:
                return None
        return bytes(body)
    data = await response.read()  # type: ignore[attr-defined]
    return data if len(data) <= limit else None


FALLBACK_BASE_URL = "http://localhost:8123"
# Tuya's playlist keeps every segment while its MEDIA-SEQUENCE stays at 0.
# FFmpeg treats the repeated segments as new on each reload, which produces
# corrupt packets and ends the worker. Serve a conventional sliding window.
PLAYLIST_WINDOW = 4
# Tuya can leave a signed playlist reachable but frozen when its session
# expires. Without a fetch error the worker would simply run out of segments.
# Live sessions publish one 2 s segment every few seconds, so a shorter timeout
# renews on almost every poll and each new session restarts the window.
PLAYLIST_STALE_TIMEOUT = 8.0
# A frozen session that keeps yielding no new segment must not trigger an
# allocation on every playlist poll. This bounds the retry rate without
# delaying the first renewal after real playback progress.
RENEWAL_RETRY_INTERVAL = 2.0
# Keep segment identities of the previous Tuya session so a renewed playlist
# cannot replay already advertised media under a fresh signature. Older names
# expire deliberately: Tuya reuses segment names across longer sessions, and
# suppressing those would starve the live window.
KNOWN_GENERATIONS = 1
# FFmpeg pins the first video stream object it sees. A lone 1080p fragment at
# the start of a new allocation would become that object even though the rest
# of the window is the 640x360 sub-stream. Wait briefly for a decisive format
# before advertising the first segment; fall back after this timeout so a
# provider with a permanently tiny window cannot stall the stream forever.
FORMAT_WAIT_TIMEOUT = 10.0
# One video frame at 25 fps, used to connect consecutive segments.
FRAME_TICKS = 3003  # one frame of Tuya's 29.97 fps main stream (90000 * 1001 / 30000)
# A freshly allocated segment can be fetched before its first video PES
# packet exists. Retry briefly instead of caching a PCR-only fragment.
SEGMENT_RETRIES = 6
SEGMENT_RETRY_DELAY = 0.4
_KEY_URI_RE = re.compile(r'(URI=")([^"]+)(")')
_KEY_METHOD_RE = re.compile(r"(?:^|[:,])METHOD=([A-Z0-9-]+)")
_KEY_IV_RE = re.compile(r"(?:^|,)IV=(0[xX][0-9A-Fa-f]+)")


def _is_mpeg_ts(data: bytes) -> bool:
    """Return True when every 188-byte packet starts with a sync byte.

    The first byte of an AES-CBC segment can also be 0x47 when the IV starts
    with 0x00, so checking that byte alone misclassifies encrypted segments as
    clear ones and skips audio removal.
    """
    return (
        len(data) >= 188
        and len(data) % 188 == 0
        and all(data[offset] == 0x47 for offset in range(0, len(data), 188))
    )


_MEDIA_TYPE_RE = re.compile(r"[A-Za-z0-9!#$&^_.+-]+/[A-Za-z0-9!#$&^_.+-]+")


def _media_type(value: str | None, default: str) -> str:
    """Return a bare MIME type; aiohttp rejects parameters in ``content_type``.

    Tuya has answered segment and key requests with values such as
    ``video/mp2t; charset=binary``. Passing that through to ``web.Response``
    raises ``ValueError`` and the HA stream worker never receives the chunk,
    even though the proxy fetched it successfully (0.4.6).
    """
    media_type = (value or "").partition(";")[0].strip().lower()
    return media_type if _MEDIA_TYPE_RE.fullmatch(media_type) else default


@dataclass(frozen=True)
class _Segment:
    """One advertised HLS segment with its stable local identity."""

    generation: int
    url: str
    resource_id: str
    key_line: str
    duration: str
    discontinuity: bool = False
    # DTS of the preceding segment in the advertised window. Home Assistant
    # may skip segments before fetching the next one, so a global "next dts"
    # counter can lag behind the playlist. Rebase against the visible window
    # instead to keep timestamps monotonically increasing.
    rebase_reference: int | None = None
    first_dts: int | None = None
    last_dts: int | None = None
    # Continuity counter per PID after this segment, for the next segment.
    cc_end: dict[int, int] | None = None


@dataclass
class _PlaylistState:
    """Track the live segment window and its media sequence."""

    segments: list[_Segment] = field(default_factory=list)
    sequence: int = 0
    # Number of DISCONTINUITY tags that have left the window. RFC 8216 requires
    # this exact count; the allocation generation also advances on renewals
    # that add no segment and therefore cannot stand in for it.
    discontinuity_sequence: int = 0
    last_new: float = 0.0
    last_renewal: float = 0.0
    generation: int = 0
    target_duration: int = 3
    next_id: int = 0
    # Segment name -> generation in which it was first advertised. Kept across
    # allocation boundaries to suppress replays of already played media.
    known: dict[str, int] = field(default_factory=dict)
    text: str = ""
    pending_discontinuity: bool = False
    next_dts: int | None = None
    rebased_generation: int = 0
    # PMT video entry of the stream the worker started with. Tuya mixes a
    # 1080p main-stream fragment into each new allocation; FFmpeg would create
    # a second video stream for it and HA would keep demuxing the stale one.
    video_config: bytes | None = None
    created: float = field(default_factory=time.monotonic)


@dataclass(frozen=True)
class _SegmentMeta:
    """Decryption details kept in memory for one advertised segment."""

    generation: int
    key_url: str
    iv: bytes


@dataclass(frozen=True)
class _Allocation:
    """A cached signed playlist URL for one camera."""

    url: str
    created: float
    device_id: str
    coordinator: TuyaProjectCloudCoordinator
    generation: int


@dataclass(frozen=True)
class _Resource:
    """A signed segment or key URL reachable through the proxy."""

    url: str
    created: float
    content_type: str = "video/mp2t"
    body: bytes | None = None
    body_created: float | None = None


class TuyaStreamProxy:
    """Serve a stable local HLS endpoint backed by renewable Tuya URLs."""

    def __init__(self, hass: HomeAssistant) -> None:
        """Initialize the proxy."""
        self.hass = hass
        self._routes: dict[str, tuple[str, TuyaProjectCloudCoordinator]] = {}
        # A worker can outlive a config-entry reload. Keep one opaque token per
        # device for the lifetime of the proxy so its old URL becomes valid
        # again as soon as the reloaded entity registers with fresh credentials.
        self._device_tokens: dict[str, str] = {}
        self._allocations: dict[str, _Allocation] = {}
        self._resources: dict[str, _Resource] = {}
        self._locks: dict[str, asyncio.Lock] = {}
        self._failures: dict[str, float] = {}
        self._playlist_state: dict[str, _PlaylistState] = {}
        self._generations: dict[str, int] = {}
        self._segment_meta: dict[str, _SegmentMeta] = {}
        self._video_configs: dict[str, tuple[float, bytes | None]] = {}
        self._rebase_locks: dict[str, asyncio.Lock] = {}
        self._base_url: str | None = None

    def register(self, device_id: str, coordinator: TuyaProjectCloudCoordinator) -> str:
        """Register a camera and return its stable opaque proxy token."""
        token = self._device_tokens.get(device_id)
        if token is None:
            token = secrets.token_urlsafe(18)
            self._device_tokens[device_id] = token
        self._routes[token] = (device_id, coordinator)
        return token

    def restore(
        self,
        token: str,
        device_id: str,
        coordinator: TuyaProjectCloudCoordinator,
    ) -> None:
        """Re-register a token that a reload retired but a stream still uses."""
        current = self._routes.get(token)
        if current is None:
            _LOGGER.debug(
                "Restoring HLS route %s after a config-entry reload",
                _token_hash(token),
            )
            self._routes[token] = (device_id, coordinator)
        elif current[0] != device_id:
            _LOGGER.debug(
                "Repairing HLS route %s with a different camera", _token_hash(token)
            )
            self._routes[token] = (device_id, coordinator)

    def _forget(self, token: str) -> None:
        """Remove every piece of state belonging to one proxy token."""
        self._routes.pop(token, None)
        self._allocations.pop(token, None)
        if (state := self._playlist_state.get(token)) is not None:
            state.last_new = 0.0
        self._locks.pop(token, None)
        self._failures.pop(token, None)
        self._playlist_state.pop(token, None)
        self._generations.pop(token, None)
        self._segment_meta = {
            key: value
            for key, value in self._segment_meta.items()
            if not key.startswith(f"{token}:segment:")
        }
        self._video_configs = {
            url: value
            for url, value in self._video_configs.items()
            if f"{token}:" not in url
        }
        self._rebase_locks.pop(token, None)
        self._resources = {
            key: value
            for key, value in self._resources.items()
            if not key.startswith(f"{token}:")
        }

    def unregister(self, device_id: str) -> None:
        """Forget a camera when its platform is unloaded."""
        for token, route in list(self._routes.items()):
            if route[0] == device_id:
                self._forget(token)

    def unregister_coordinator(self, coordinator: TuyaProjectCloudCoordinator) -> None:
        """Forget all cameras of one config entry, including vanished devices."""
        for token, route in list(self._routes.items()):
            if route[1] is coordinator:
                self._forget(token)

    def invalidate(self, token: str) -> None:
        """Force the next playlist request to allocate a fresh Tuya URL.

        Segment and key resources stay available so a client that is still
        reading an older playlist does not receive 404s mid-playback.
        """
        self._allocations.pop(token, None)
        if (state := self._playlist_state.get(token)) is not None:
            state.last_new = 0.0
            state.last_renewal = 0.0

    def _base(self) -> str:
        """Return a stable base URL reachable from inside Home Assistant."""
        if self._base_url is None:
            try:
                base = get_url(
                    self.hass,
                    allow_external=False,
                    allow_cloud=False,
                    prefer_external=False,
                )
            except (NoURLAvailableError, TypeError, ValueError):
                base = None
            if isinstance(base, str) and base:
                self._base_url = base
            else:
                return FALLBACK_BASE_URL
        return self._base_url

    def source_url(self, token: str) -> str:
        """Return the local playlist URL exposed to HA and go2rtc."""
        return f"{self._base()}{PLAYLIST_PATH}/{token}/index.m3u8"

    def _resource_url(self, token: str, kind: str, resource_id: str) -> str:
        """Return an opaque URL with the extension HLS clients expect."""
        suffix = ".ts" if kind == "segment" else ".key"
        return f"{self._base()}{PLAYLIST_PATH}/{token}/{kind}/{resource_id}{suffix}"

    async def _allocation(
        self, token: str, *, force: bool = False
    ) -> _Allocation | None:
        """Return a cached allocation or allocate a fresh signed URL."""
        route = self._routes.get(token)
        if route is None:
            return None
        device_id, coordinator = route
        cached = self._allocations.get(token)
        if (
            not force
            and cached is not None
            and time.monotonic() - cached.created < ALLOCATION_TTL
        ):
            return cached
        failed = self._failures.get(token)
        if (
            failed is not None
            and time.monotonic() - failed < ALLOCATION_FAILURE_COOLDOWN
        ):
            return None
        lock = self._locks.setdefault(token, asyncio.Lock())
        async with lock:
            cached = self._allocations.get(token)
            if (
                not force
                and cached is not None
                and time.monotonic() - cached.created < ALLOCATION_TTL
            ):
                return cached
            try:
                url = await coordinator.client.async_allocate_stream(device_id, "hls")
            except TuyaApiError as err:
                self._failures[token] = time.monotonic()
                _LOGGER.debug(
                    "Cannot allocate a stream for camera %s (%s)",
                    redact_identifier(device_id),
                    type(err).__name__,
                )
                return None
            generation = self._generations.get(token, -1) + 1
            self._generations[token] = generation
            allocation = _Allocation(
                url, time.monotonic(), device_id, coordinator, generation
            )
            self._allocations[token] = allocation
            self._failures.pop(token, None)
            return allocation

    async def _fetch(
        self, url: str, *, limit: int = MAX_SEGMENT_BYTES
    ) -> tuple[bytes, dict[str, str]] | None:
        """Fetch an upstream resource without ever logging its URL.

        Every hop is checked with :func:`is_allowed_upstream`, redirects are
        followed manually (at most ``MAX_REDIRECTS``) so a redirect can never
        lead to an internal address, and the body is capped at ``limit`` bytes.
        """
        session = async_get_clientsession(self.hass)
        try:
            for _ in range(MAX_REDIRECTS + 1):
                if not is_allowed_upstream(url):
                    _LOGGER.debug("Refusing an upstream HLS resource outside Tuya")
                    return None
                async with session.get(
                    url, timeout=FETCH_TIMEOUT, allow_redirects=False
                ) as response:
                    status = response.status
                    if status in REDIRECT_STATUSES:
                        location = response.headers.get("Location")
                        if not location:
                            return None
                        url = urljoin(url, location)
                        continue
                    if status != 200:
                        return None
                    body = await _read_limited(response, limit)
                    if body is None:
                        _LOGGER.debug("Upstream HLS resource exceeds %d bytes", limit)
                        return None
                    return body, dict(response.headers)
        except (ClientError, OSError, TimeoutError):
            _LOGGER.debug("Cannot fetch an upstream HLS resource")
        return None

    async def _fetch_playlist(self, url: str) -> tuple[bytes, dict[str, str]] | None:
        """Fetch a media playlist and reject an HTTP 200 body that is not one.

        Tuya can answer HTTP 200 with a plain-text error such as "session not
        found". Parsing that body as a playlist would keep a dead allocation.
        """
        fetched = await self._fetch(url, limit=MAX_PLAYLIST_BYTES)
        if fetched is None or not fetched[0].lstrip(_PLAYLIST_PREFIX).startswith(
            b"#EXTM3U"
        ):
            if fetched is not None:
                _LOGGER.debug("HLS upstream answer is not a playlist")
            return None
        return fetched

    def _store(self, token: str, kind: str, url: str, salt: str = "") -> str:
        """Store a signed URL under a stable, opaque identifier."""
        digest = hashlib.sha256(f"{token}:{salt}:{url}".encode()).hexdigest()[:20]
        content_type = "video/mp2t" if kind == "segment" else "application/octet-stream"
        self._resources[f"{token}:{kind}:{digest}"] = _Resource(
            url, time.monotonic(), content_type
        )
        return digest

    def _prune(self) -> None:
        """Drop expired allocations and resources."""
        now = time.monotonic()
        self._allocations = {
            token: allocation
            for token, allocation in self._allocations.items()
            if now - allocation.created < ALLOCATION_TTL
        }
        self._resources = {
            key: (
                replace(resource, body=None, body_created=None)
                if resource.body is not None
                and resource.body_created is not None
                and now - resource.body_created >= BODY_TTL
                else resource
            )
            for key, resource in self._resources.items()
            if now - resource.created < RESOURCE_TTL
        }
        valid_resources = set(self._resources)
        self._segment_meta = {
            key: meta
            for key, meta in self._segment_meta.items()
            if key in valid_resources
        }
        self._failures = {
            token: failed
            for token, failed in self._failures.items()
            if now - failed < ALLOCATION_FAILURE_COOLDOWN
        }
        self._video_configs = {
            url: value
            for url, value in self._video_configs.items()
            if now - value[0] < RESOURCE_TTL
        }

    async def _video_config(
        self, token: str, url: str, key_url: str, iv: bytes | None
    ) -> bytes | None:
        """Return one upstream segment's PMT video fingerprint.

        The result is cached per signed URL because a client polls the playlist
        far more often than Tuya publishes a segment. Incomplete fragments have
        no usable PMT yet and are retried on the next poll.
        """
        cache_key = f"{token}:{url}"
        cached = self._video_configs.get(cache_key)
        if cached is not None:
            return cached[1]
        fetched = await self._fetch(url)
        if fetched is None:
            return None
        body = fetched[0]
        if _is_mpeg_ts(body):
            clear = body
        elif key_url and iv is not None:
            key_resource = await self._fetch(key_url, limit=MAX_KEY_BYTES)
            if key_resource is None:
                return None
            decrypted = decrypt_segment(body, key_resource[0], iv)
            if decrypted is None:
                return None
            padding = len(decrypted) % 188
            clear = decrypted[:-padding] if padding else decrypted
        else:
            return None
        clear = strip_audio(clear)
        first_dts, _ = pes_timestamps(clear)
        config = video_config(clear) if first_dts is not None else None
        if config is not None:
            self._video_configs[cache_key] = (time.monotonic(), config)
        return config

    async def playlist(self, token: str) -> str | None:
        """Return a local playlist with all signed upstream URLs hidden."""
        label = _token_hash(token)
        if token not in self._routes:
            _LOGGER.debug("HLS playlist requested for retired route %s", label)
            return None
        state = self._playlist_state.setdefault(token, _PlaylistState())
        allocation = await self._allocation(token)
        if allocation is None:
            _LOGGER.debug(
                "HLS playlist has no allocation %s (failure_cooldown=%s)",
                label,
                token in self._failures,
            )
            return None
        fetched = await self._fetch_playlist(allocation.url)
        forced = False
        if fetched is None:
            _LOGGER.debug("HLS playlist upstream fetch failed for route %s", label)
            forced = True
            allocation = await self._allocation(token, force=True)
            if allocation is None:
                _LOGGER.debug(
                    "HLS playlist forced allocation failed for route %s", label
                )
                return None
            fetched = await self._fetch_playlist(allocation.url)
        if fetched is None:
            _LOGGER.debug("HLS playlist forced fetch failed for route %s", label)
            return None
        # A reachable but frozen playlist has no new segments. Renew before
        # FFmpeg consumes the remaining window and declares the stream ended.
        now = time.monotonic()
        if (
            not forced
            and state.last_new
            and now - state.last_new > PLAYLIST_STALE_TIMEOUT
            and now - state.last_renewal > RENEWAL_RETRY_INTERVAL
        ):
            allocation = await self._allocation(token, force=True)
            if allocation is None:
                return None
            refreshed = await self._fetch_playlist(allocation.url)
            if refreshed is None:
                return None
            fetched = refreshed
            # Only a segment that actually enters the window counts as
            # progress. Remember the attempt separately to bound the API rate.
            state.last_renewal = now

        # A slower concurrent request must not rewind the window with its older
        # allocation. It gets the last valid playlist instead.
        if token not in self._routes or allocation.generation < state.generation:
            return state.text or None

        # Parse Tuya's media playlist into logical segments. Each segment keeps
        # the local URL it was first advertised with, even when a later renewal
        # replaces the signed upstream URL. That keeps FFmpeg's playlist cache
        # consistent and avoids reloading already-played segments.
        text = fetched[0].decode("utf-8", "replace")
        target_duration = 3
        key_line = ""
        upstream_key_url = ""
        key_method = ""
        key_iv = ""
        duration = "2"
        discontinuity = False
        candidates: list[tuple[str, str, str, bool]] = []
        for raw in text.splitlines():
            line = raw.strip()
            if not line:
                continue
            if line.startswith("#EXT-X-TARGETDURATION:"):
                try:
                    target_duration = int(line.split(":", 1)[1])
                except ValueError:
                    target_duration = 3
            elif line.startswith("#EXT-X-KEY:"):

                def rewrite(match: re.Match[str]) -> str:
                    nonlocal upstream_key_url
                    upstream_key_url = urljoin(allocation.url, match.group(2))
                    # Stable per upstream key URL: an unchanged key must not
                    # get a new local URI on every playlist poll.
                    key_id = self._store(token, "key", upstream_key_url)
                    return (
                        f"{match.group(1)}"
                        f"{self._resource_url(token, 'key', key_id)}"
                        f"{match.group(3)}"
                    )

                key_line = _KEY_URI_RE.sub(rewrite, line)
                method = _KEY_METHOD_RE.search(line)
                key_method = method.group(1).upper() if method else ""
                iv = _KEY_IV_RE.search(line)
                key_iv = iv.group(1) if iv else ""
            elif line == "#EXT-X-DISCONTINUITY":
                discontinuity = True
            elif line.startswith("#EXTINF:"):
                duration = line.split(":", 1)[1].split(",", 1)[0] or "2"
            elif not line.startswith("#"):
                candidates.append(
                    (urljoin(allocation.url, line), duration, key_line, discontinuity)
                )
                duration = "2"
                discontinuity = False

        generation_changed = state.generation != allocation.generation
        if generation_changed:
            state.pending_discontinuity = True
        segment_iv: bytes | None = None
        if upstream_key_url and key_method in {"AES-128", "AES-128-CBC"} and key_iv:
            # HLS short IVs are left-padded with zeroes. Without an explicit
            # IV we must not guess one: the local window changes MEDIA-SEQUENCE.
            iv_hex = key_iv[2:].rjust(32, "0")
            try:
                segment_iv = bytes.fromhex(iv_hex)
            except ValueError:
                segment_iv = None
        configs: dict[str, bytes | None] = {}
        for url, _, _, _ in candidates:
            configs[url] = await self._video_config(
                token, url, upstream_key_url, segment_iv
            )
        if state.video_config is None:
            known = [config for config in configs.values() if config is not None]
            if known:
                counts = Counter(known)
                best, best_count = counts.most_common(1)[0]
                second = counts.most_common(2)[1][1] if len(counts) > 1 else 0
                # Two equal fragments are not decisive: Tuya can start an
                # allocation with two main-stream fragments before the sub
                # stream appears. Wait until one format clearly dominates;
                # otherwise FFmpeg pins a main-stream video object and Home
                # Assistant keeps demuxing it while sub-stream packets arrive.
                latest = next(
                    (config for config in reversed(configs.values()) if config), None
                )
                # Resolve only when the dominant format is also the newest one.
                # Tuya starts a session with one or two main-stream fragments;
                # a bare 2:1 majority would pin that transient format forever.
                decisive = (len(counts) == 1 and best_count >= 2) or (
                    best_count >= 3 and best_count > second and best == latest
                )
                timed_out = time.monotonic() - state.created >= FORMAT_WAIT_TIMEOUT
                if decisive or timed_out:
                    # On a timeout the most recent readable format is the safer
                    # choice: Tuya emits the transient main stream first and the
                    # live sub stream afterwards.
                    state.video_config = best if decisive else latest or best
                    _LOGGER.debug(
                        "HLS video format resolved for route %s: %s "
                        "(candidates=%s, best=%s, next=%s, latest=%s, timeout=%s)",
                        label,
                        _hash8(state.video_config),
                        len(known),
                        best_count,
                        second,
                        _hash8(latest) if latest else "none",
                        timed_out,
                    )
                elif not state.segments:
                    # Publish an empty live playlist until the format is clear.
                    _LOGGER.debug("HLS playlist waits for video format %s", label)
                    state.generation = allocation.generation
                    state.pending_discontinuity = True
                    state.target_duration = target_duration
                    state.text = (
                        "#EXTM3U\n"
                        "#EXT-X-VERSION:6\n"
                        f"#EXT-X-TARGETDURATION:{target_duration}\n"
                        f"#EXT-X-MEDIA-SEQUENCE:{state.sequence}\n"
                        f"#EXT-X-DISCONTINUITY-SEQUENCE:{state.discontinuity_sequence}\n"
                    )
                    self._prune()
                    return state.text
        # A main-stream fragment can slip into the window while the format is
        # still undecided. Drop it once the target is known instead of leaving
        # a segment in the playlist that FFmpeg cannot demux with the pinned
        # video stream object.
        if state.video_config is not None and state.segments:
            kept: list[_Segment] = []
            for item in state.segments:
                cached = self._video_configs.get(f"{token}:{item.url}")
                if (
                    cached is not None
                    and cached[1] is not None
                    and cached[1] != state.video_config
                ):
                    state.sequence += 1
                    if item.discontinuity:
                        state.discontinuity_sequence += 1
                    continue
                kept.append(item)
            state.segments = kept
        fresh: list[tuple[str, _Segment]] = []
        for url, item_duration, item_key_line, item_discontinuity in candidates:
            # A main-stream fragment at the start of a new Tuya allocation has
            # a different PMT video entry. Advertising it makes FFmpeg replace
            # the video stream object that HA's worker still demuxes.
            if (
                state.video_config is not None
                and configs.get(url) != state.video_config
            ):
                continue
            identity = _segment_key(url)
            # Tuya keeps old segments in the growing list and signs every
            # allocation anew. Compare the stable segment name across sessions
            # so a replay cannot be advertised as new media.
            if identity in state.known:
                continue
            state.next_id += 1
            resource_id = self._store(token, "segment", url, f"segment:{state.next_id}")
            if segment_iv is not None:
                self._segment_meta[f"{token}:segment:{resource_id}"] = _SegmentMeta(
                    allocation.generation, upstream_key_url, segment_iv
                )
            segment = _Segment(
                generation=allocation.generation,
                url=url,
                resource_id=resource_id,
                key_line=item_key_line,
                duration=item_duration,
                discontinuity=item_discontinuity,
            )
            fresh.append((identity, segment))

        # Mark the first segment of a new session even when the first playlist
        # of that session was still empty.
        if state.pending_discontinuity and fresh:
            identity, segment = fresh[0]
            fresh[0] = (identity, replace(segment, discontinuity=True))
            state.pending_discontinuity = False

        # Every allocation boundary needs its own tag, even when the first
        # playlist of the new session was still empty or the pending flag was
        # consumed earlier. Without it, FFmpeg keeps demuxing the old session.
        previous_generation = state.segments[-1].generation if state.segments else None
        if (
            fresh
            and previous_generation is not None
            and previous_generation != allocation.generation
        ):
            identity, segment = fresh[0]
            if not segment.discontinuity:
                fresh[0] = (identity, replace(segment, discontinuity=True))

        # A renewed session may publish several segments in one playlist poll.
        # Advertise all of them instead of throttling the window to a single new
        # segment per allocation. The sliding window still bounds the playlist
        # and the continuity tag plus DTS rebasing keep the timeline monotonic.
        combined = state.segments + [segment for _, segment in fresh]
        dropped = max(0, len(combined) - PLAYLIST_WINDOW)
        state.sequence += dropped
        state.discontinuity_sequence += sum(
            1 for item in combined[:dropped] if item.discontinuity
        )
        state.segments = combined[dropped:]
        state.known.update((identity, allocation.generation) for identity, _ in fresh)
        if generation_changed:
            state.known = {
                identity: seen
                for identity, seen in state.known.items()
                if seen >= allocation.generation - KNOWN_GENERATIONS
            }

        # A client may skip segments before requesting the next one, so the
        # fetch counter can lag behind the advertised window. Derive each
        # segment's rebase reference from the previous playlist position:
        # measured DTS where available, advertised duration otherwise. The
        # extra frame avoids an exact lower bound at a generation boundary;
        # a small gap is harmless while a backwards jump is not.
        running = state.next_dts
        predicted: list[_Segment] = []
        for item in state.segments:
            predicted.append(replace(item, rebase_reference=running))
            if item.last_dts is not None:
                running = (item.last_dts + FRAME_TICKS) % (1 << 33)
            elif running is not None:
                try:
                    ticks = round(float(item.duration) * 90000)
                except ValueError:
                    ticks = 0
                running = (running + ticks + FRAME_TICKS) % (1 << 33)
        state.segments = predicted

        state.target_duration = target_duration
        state.generation = allocation.generation
        advertised = {item.resource_id for item in state.segments}
        if any(segment.resource_id in advertised for _, segment in fresh):
            state.last_new = time.monotonic()

        lines = [
            "#EXTM3U",
            "#EXT-X-VERSION:6",
            f"#EXT-X-TARGETDURATION:{state.target_duration}",
            f"#EXT-X-MEDIA-SEQUENCE:{state.sequence}",
            f"#EXT-X-DISCONTINUITY-SEQUENCE:{state.discontinuity_sequence}",
        ]
        current_key = ""
        for segment in state.segments:
            if segment.key_line and segment.key_line != current_key:
                lines.append(segment.key_line)
                current_key = segment.key_line
            # The tag marks the allocation boundary for HLS clients. FFmpeg
            # does not shift timestamps for it, so the proxy rebases the
            # segment DTS values while serving the segment instead.
            if segment.discontinuity:
                lines.append("#EXT-X-DISCONTINUITY")
            lines.append(f"#EXTINF:{segment.duration},")
            lines.append(self._resource_url(token, "segment", segment.resource_id))
        self._prune()
        state.text = "\n".join(lines) + "\n"
        return state.text

    async def _without_audio(
        self, token: str, cache_key: str, encrypted: bytes, meta: _SegmentMeta | None
    ) -> bytes:
        """Remove audio from an encrypted segment without changing its length.

        Audio removal used to live inside `_rebase_segment`. Segments from an
        older allocation are deliberately skipped there, which also skipped
        audio removal and left HA's `aac_adtstoasc` filter with broken ADTS
        frames. Keeping the two steps independent makes every served segment
        video-only. AES-CBC alignment stays intact because packets are only
        replaced by null packets of the same size.
        """
        key: bytes | None = None
        iv: bytes | None = None
        # The key line in the playlist belongs to the exact window the client
        # is reading. Allocation metadata can reference a key URL from an
        # older signed session, so prefer the local line and use the metadata
        # only when that line cannot be resolved.
        state = self._playlist_state.get(token)
        segment = next(
            (
                item
                for item in (state.segments if state is not None else ())
                if f"{token}:segment:{item.resource_id}" == cache_key
            ),
            None,
        )
        if segment is not None:
            key_match = _KEY_URI_RE.search(segment.key_line)
            iv_match = _KEY_IV_RE.search(segment.key_line)
            if key_match is not None and iv_match is not None:
                key_id = key_match.group(2).rsplit("/", 1)[-1].removesuffix(".key")
                key_resource = await self.resource(token, "key", key_id)
                if key_resource is not None:
                    key = key_resource[0]
                    try:
                        iv = bytes.fromhex(iv_match.group(1)[2:].rjust(32, "0"))
                    except ValueError:
                        iv = None
        if key is None or iv is None:
            if meta is None:
                _LOGGER.debug("HLS audio cleanup: no key for segment")
                return encrypted
            key_resource = await self._fetch(meta.key_url, limit=MAX_KEY_BYTES)
            if key_resource is None:
                _LOGGER.debug("HLS audio cleanup: cannot fetch metadata key")
                return encrypted
            key, iv = key_resource[0], meta.iv
        clear = decrypt_segment(encrypted, key, iv)
        if clear is None:
            _LOGGER.debug("HLS audio cleanup: decryption failed")
            return encrypted
        # Tuya pads the ciphertext to a 16-byte boundary. MPEG-TS packets are
        # 188 bytes, so the surplus 4, 8 or 12 bytes are PKCS7 padding that
        # FFmpeg drops after decryption. Leaving them in place made
        # strip_audio() reject the whole segment as misaligned.
        padding = len(clear) % 188
        payload = clear[:-padding] if padding else clear
        stripped = strip_audio(payload)
        if stripped == payload:
            _LOGGER.debug("HLS audio cleanup: no audio found")
            return encrypted
        padded = stripped + clear[-padding:] if padding else stripped
        rewritten = encrypt_segment(padded, key, iv)
        if rewritten is None:
            _LOGGER.debug("HLS audio cleanup: re-encryption failed")
            return encrypted
        _LOGGER.debug("HLS audio cleanup: audio removed")
        return rewritten

    async def _rebase_segment(
        self, token: str, encrypted: bytes, meta: _SegmentMeta, cache_key: str
    ) -> tuple[bytes, bool, bool]:
        """Shift a segment onto the previous timeline.

        Returns the body, whether it may be cached and whether it contains
        usable video timestamps. An incomplete segment must be retried so a
        PCR-only fragment cannot define the offset for the whole allocation.
        """
        state = self._playlist_state.get(token)
        if state is None:
            return encrypted, False, True
        key_resource = await self._fetch(meta.key_url, limit=MAX_KEY_BYTES)
        if key_resource is None:
            _LOGGER.debug("Cannot fetch HLS key for timestamp rebasing")
            return encrypted, False, True
        key = key_resource[0]
        clear = decrypt_segment(encrypted, key, meta.iv)
        if clear is None:
            _LOGGER.debug("Cannot decrypt HLS segment for timestamp rebasing")
            return encrypted, False, True
        # Tuya's mains-powered camera sends ADTS audio that HA's
        # `aac_adtstoasc` filter cannot parse. Drop it before rebasing so the
        # worker muxes video only; null packets preserve AES-CBC alignment.
        clear = strip_audio(clear)
        # Only PES DTS values may define the timeline. A PCR-only fragment
        # from a still-growing segment would shift the completed video by
        # the PCR-to-DTS gap and poison every following segment.
        pes_first, _ = pes_timestamps(clear)
        if pes_first is None:
            _LOGGER.debug("HLS segment has no video timestamps yet; retrying")
            return encrypted, False, False
        # `timestamps()` may take the first value from PCR when a segment
        # starts with a PCR-only packet. Rebase from the first video DTS so a
        # later completed segment cannot inherit a too-small shift.
        first = pes_first
        lock = self._rebase_locks.setdefault(token, asyncio.Lock())
        async with lock:
            state = self._playlist_state.get(token)
            if state is None:
                return encrypted, False, True
            position = next(
                (
                    index
                    for index, item in enumerate(state.segments)
                    if f"{token}:segment:{item.resource_id}" == cache_key
                ),
                None,
            )
            segment = state.segments[position] if position is not None else None
            reference = segment.rebase_reference if segment is not None else None
            if position is not None and position > 0:
                previous = state.segments[position - 1]
                if previous.last_dts is not None:
                    reference = (previous.last_dts + FRAME_TICKS) % (1 << 33)
            if reference is None:
                reference = state.next_dts
            # Tuya can serve segments of one allocation with different raw DTS
            # bases (for example 137520 and 0). A single cached offset would
            # therefore shift the second segment 137520 ticks below the first.
            # Compute the shift per segment against a monotonic target instead.
            # The reference from playlist order can trail DTS already served
            # from other window positions, so clamp against the highest DTS
            # measured anywhere in the window or from the global counter.
            highest = state.next_dts
            for item in state.segments:
                # A measured last DTS is one frame behind the next expected DTS.
                candidates = (
                    item.first_dts,
                    None
                    if item.last_dts is None
                    else (item.last_dts + FRAME_TICKS) % (1 << 33),
                )
                for value in candidates:
                    if value is not None and (
                        highest is None or is_later(value, highest)
                    ):
                        highest = value
            if reference is not None and (
                highest is None or is_later(reference, highest)
            ):
                highest = reference
            # `highest` already is the next expected DTS; adding a frame here
            # again made every segment boundary 2 frames long.
            target = highest
            offset = (
                (target - first) % (1 << 33)
                if target is not None and not is_later(first, target)
                else 0
            )
            _LOGGER.debug(
                "HLS rebase: gen=%s position=%s reference=%s next_dts=%s highest=%s first=%s target=%s offset=%s",
                meta.generation,
                position,
                reference,
                state.next_dts,
                highest,
                first,
                target,
                offset,
            )
            patched = shift(clear, offset)
            previous_cc = (
                state.segments[position - 1].cc_end
                if position is not None and position > 0
                else None
            )
            patched, cc_end = continue_counters(patched, previous_cc or {})
            state.rebased_generation = max(meta.generation, state.rebased_generation)
            patched_first, patched_last = timestamps(patched)
            if patched_last is not None:
                advanced = (patched_last + FRAME_TICKS) % (1 << 33)
                if state.next_dts is None or is_later(advanced, state.next_dts):
                    state.next_dts = advanced
            if segment is not None and position is not None:
                state.segments[position] = replace(
                    segment,
                    first_dts=patched_first,
                    last_dts=patched_last,
                    cc_end=cc_end,
                )
        rewritten = encrypt_segment(patched, key, meta.iv)
        if rewritten is None:
            return encrypted, False, True
        return rewritten, True, True

    async def resource(
        self, token: str, kind: str, resource_id: str
    ) -> tuple[bytes, dict[str, str]] | None:
        """Return a fetched segment or key by its opaque identifier."""
        cache_key = f"{token}:{kind}:{resource_id}"
        resource = self._resources.get(cache_key)
        now = time.monotonic()
        if resource is None or now - resource.created >= RESOURCE_TTL:
            return None
        if (
            resource.body is not None
            and resource.body_created is not None
            and now - resource.body_created < BODY_TTL
        ):
            return resource.body, {"Content-Type": resource.content_type}
        limit = MAX_KEY_BYTES if kind == "key" else MAX_SEGMENT_BYTES
        fetched = await self._fetch(resource.url, limit=limit)
        if fetched is None:
            return None
        body, headers = fetched
        cacheable = True
        meta = self._segment_meta.get(cache_key) if kind == "segment" else None
        if kind == "segment":
            _LOGGER.debug(
                "HLS segment received: %d bytes, ts_sync=%s, meta=%s",
                len(body),
                _is_mpeg_ts(body),
                meta is not None,
            )
        if kind == "segment" and len(body) >= 188 * 2:
            if _is_mpeg_ts(body):
                # Clear segments have no rebase pass; still remove broken audio.
                body = strip_audio(body)
            else:
                # Encrypted segments must be stripped even when the rebase
                # skips them because they belong to an older allocation.
                body = await self._without_audio(token, cache_key, body, meta)
        # A real encrypted TS segment has many packets; tiny fixtures are left
        # untouched so the proxy keeps working with opaque test data.
        if kind == "segment" and meta is not None and len(body) >= 188 * 2:
            cacheable = False
            complete = True
            for attempt in range(SEGMENT_RETRIES):
                body, cacheable, complete = await self._rebase_segment(
                    token, body, meta, cache_key
                )
                if complete or attempt == SEGMENT_RETRIES - 1:
                    break
                await asyncio.sleep(SEGMENT_RETRY_DELAY)
                retry = await self._fetch(resource.url)
                if retry is None:
                    break
                body, headers = retry
                if _is_mpeg_ts(body):
                    body = strip_audio(body)
                else:
                    body = await self._without_audio(token, cache_key, body, meta)
            if not complete:
                _LOGGER.debug("HLS segment still has no video timestamps")
        # A concurrent unload or invalidation must not resurrect old state.
        if token not in self._routes or cache_key not in self._resources:
            return None
        if cacheable:
            self._resources[cache_key] = replace(
                resource,
                body=body,
                body_created=time.monotonic(),
                content_type=_media_type(
                    headers.get("Content-Type"), resource.content_type
                ),
            )
        return body, headers


class _BaseView(HomeAssistantView):
    """Common behaviour for proxy views."""

    requires_auth = False

    # The tokenised URLs are bearer credentials: never cache them, never let a
    # browser sniff the type and never leak the URL through a referrer.
    SECURITY_HEADERS: ClassVar[dict[str, str]] = {
        "Cache-Control": "no-store",
        "X-Content-Type-Options": "nosniff",
        "Referrer-Policy": "no-referrer",
    }

    def __init__(self, proxy: TuyaStreamProxy) -> None:
        """Store the proxy instance."""
        self.proxy = proxy

    @staticmethod
    def _missing() -> web.Response:
        """Return a response that reveals nothing about the upstream URL."""
        return web.Response(
            status=404, text="not found", headers=_BaseView.SECURITY_HEADERS
        )


class TuyaPlaylistView(_BaseView):
    """Serve the stable local HLS playlist."""

    url = f"{PLAYLIST_PATH}/{{token}}/index.m3u8"
    name = "api:tuya_project_cloud:stream:playlist"

    async def get(self, request: web.Request, token: str) -> web.Response:
        """Return a rewritten playlist."""
        playlist = await self.proxy.playlist(token)
        if playlist is None:
            return self._missing()
        return web.Response(
            text=playlist,
            content_type="application/vnd.apple.mpegurl",
            headers=self.SECURITY_HEADERS,
        )


class TuyaSegmentView(_BaseView):
    """Serve rewritten media segments."""

    url = f"{PLAYLIST_PATH}/{{token}}/segment/{{resource_id}}"
    name = "api:tuya_project_cloud:stream:segment"

    async def get(
        self, request: web.Request, token: str, resource_id: str
    ) -> web.Response:
        """Return one media segment."""
        fetched = await self.proxy.resource(
            token, "segment", resource_id.removesuffix(".ts")
        )
        if fetched is None:
            return self._missing()
        body, headers = fetched
        return web.Response(
            body=body,
            content_type=_media_type(headers.get("Content-Type"), "video/mp2t"),
            headers=self.SECURITY_HEADERS,
        )


class TuyaKeyView(_BaseView):
    """Serve rewritten HLS encryption keys."""

    url = f"{PLAYLIST_PATH}/{{token}}/key/{{resource_id}}"
    name = "api:tuya_project_cloud:stream:key"

    async def get(
        self, request: web.Request, token: str, resource_id: str
    ) -> web.Response:
        """Return one encryption key."""
        fetched = await self.proxy.resource(
            token, "key", resource_id.removesuffix(".key")
        )
        if fetched is None:
            return self._missing()
        body, headers = fetched
        return web.Response(
            body=body,
            content_type=_media_type(
                headers.get("Content-Type"), "application/octet-stream"
            ),
            headers=self.SECURITY_HEADERS,
        )


def async_register_stream_proxy(hass: HomeAssistant) -> TuyaStreamProxy:
    """Register the proxy views once and return the shared instance."""
    data = hass.data.setdefault(DOMAIN, {})
    if not isinstance(data, dict):
        data = {}
        hass.data[DOMAIN] = data
    proxy = data.get("stream_proxy")
    if not isinstance(proxy, TuyaStreamProxy):
        proxy = TuyaStreamProxy(hass)
        data["stream_proxy"] = proxy
        hass.http.register_view(TuyaPlaylistView(proxy))
        hass.http.register_view(TuyaSegmentView(proxy))
        hass.http.register_view(TuyaKeyView(proxy))
    return proxy
