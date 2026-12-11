"""Tests for the local HLS stream proxy."""

from __future__ import annotations

import logging
import re
import time
import zlib
from dataclasses import replace
from unittest.mock import AsyncMock, MagicMock, patch

import pytest
from aiohttp import web

from custom_components.tuya_project_cloud.api import TuyaApiError, TuyaDevice
from custom_components.tuya_project_cloud.hls_ts import (
    _write_pcr,
    _write_timestamp,
    decrypt,
    decrypt_segment,
    encrypt,
    encrypt_segment,
    pes_timestamps,
    timestamps,
)
from custom_components.tuya_project_cloud.hls_ts import (
    video_config as _video_config,
)
from custom_components.tuya_project_cloud.stream_proxy import (
    BODY_TTL,
    FORMAT_WAIT_TIMEOUT,
    FRAME_TICKS,
    RESOURCE_TTL,
    TuyaKeyView,
    TuyaPlaylistView,
    TuyaSegmentView,
    TuyaStreamProxy,
    _PlaylistState,
    _SegmentMeta,
    async_register_stream_proxy,
)

UPSTREAM = "https://upstream.invalid/live/index.m3u8?signInfo=TOPSECRET"
PLAYLIST = (
    "#EXTM3U\n"
    "#EXT-X-VERSION:4\n"
    '#EXT-X-KEY:METHOD=AES-128,URI="key.bin?token=KEYTOKEN",IV=0x1234\n'
    "#EXT-X-MEDIA-SEQUENCE:1\n"
    "#EXT-X-TARGETDURATION:4\n"
    "#EXTINF:4.0,\n"
    "segment1.ts?token=SEGTOKEN\n"
    "#EXTINF:4.0,\n"
    "segment2.ts?token=SEGTOKEN2\n"
)


def _proxy() -> tuple[TuyaStreamProxy, str, AsyncMock]:
    """Return a proxy with one registered camera."""
    hass = MagicMock()
    coordinator = MagicMock()
    device = TuyaDevice(
        id="cam1",
        name="Door viewer",
        category="sp",
        product_id="p1",
        online=True,
        last_update_success=True,
    )
    coordinator.client.async_allocate_stream = AsyncMock(return_value=UPSTREAM)
    proxy = TuyaStreamProxy(hass)
    token = proxy.register(device.id, coordinator)
    return proxy, token, coordinator.client.async_allocate_stream


def _response(
    body: bytes, *, status: int = 200, headers: dict[str, str] | None = None
) -> MagicMock:
    """Return a mock aiohttp response usable as an async context manager."""
    response = MagicMock()
    response.status = status
    response.headers = headers or {}
    response.read = AsyncMock(return_value=body)
    response.__aenter__ = AsyncMock(return_value=response)
    response.__aexit__ = AsyncMock(return_value=False)
    return response


def _growing_playlist(segments: int, prefix: str = "segment") -> str:
    """Return a Tuya-style playlist whose segment list only grows."""
    lines = [
        "#EXTM3U",
        "#EXT-X-VERSION:4",
        '#EXT-X-KEY:METHOD=AES-128,URI="key.bin?token=KEYTOKEN",IV=0x1234',
        "#EXT-X-MEDIA-SEQUENCE:0",
        "#EXT-X-TARGETDURATION:3",
        "#EXT-X-DISCONTINUITY",
    ]
    for index in range(segments):
        lines.extend(("#EXTINF:2.0,", f"{prefix}{index}.ts?token=SEGTOKEN"))
    return "\n".join(lines) + "\n"


def _segment_body(*, video_pid: int = 0x0100) -> bytes:
    """Return a clear TS segment with a PMT and a video PES timestamp."""
    section = bytearray(
        [0x02, 0x00, 0x12, 0x00, 0x01, 0xC1, 0x00, 0x00, 0xE1, 0x00, 0xF0, 0x00]
    )
    section.extend([0x1B, 0xE0 | (video_pid >> 8), video_pid & 0xFF, 0xF0, 0x00])
    section.extend((zlib.crc32(section) & 0xFFFFFFFF).to_bytes(4, "big"))
    packet = bytearray(188)
    packet[0] = 0x47
    packet[1] = 0x40
    packet[2] = 0x00
    packet[3] = 0x10
    packet[4] = 0x00
    packet[5 : 5 + len(section)] = section
    return bytes(packet) + _ts_packet(90000, 90000)


def _session(
    *responses: bytes | str | MagicMock,
    segment_body: bytes | None = None,
    key_body: bytes = b"key-bytes",
    segment_headers: dict[str, str] | None = None,
    key_headers: dict[str, str] | None = None,
) -> MagicMock:
    """Return a session that answers by resource type instead of call order."""
    queue = list(responses)
    position = 0

    def get(url: str, **_kwargs: object) -> MagicMock:
        nonlocal position
        if ".m3u8" in url:
            item = queue[min(position, len(queue) - 1)] if queue else b""
            position += 1
            if isinstance(item, MagicMock):
                return item
            body = item.encode() if isinstance(item, str) else item
            return _response(body)
        if "key.bin" in url:
            return _response(key_body, headers=key_headers)
        if ".ts" in url:
            return _response(
                segment_body if segment_body is not None else _segment_body(),
                headers=segment_headers,
            )
        return _response(b"", status=404)

    return MagicMock(get=MagicMock(side_effect=get))


def _segment_paths(playlist: str | None) -> list[str]:
    """Return only the segment URLs of a rewritten playlist."""
    assert playlist is not None
    return [line for line in playlist.splitlines() if line and not line.startswith("#")]


def _media_sequence(playlist: str | None) -> int:
    """Return the advertised MEDIA-SEQUENCE of a rewritten playlist."""
    assert playlist is not None
    match = re.search(r"#EXT-X-MEDIA-SEQUENCE:(\d+)", playlist)
    assert match is not None
    return int(match.group(1))


@pytest.mark.asyncio
async def test_playlist_hides_all_signed_upstream_urls() -> None:
    """The rewritten playlist contains only opaque local URLs."""
    proxy, token, allocate = _proxy()
    session = _session(
        PLAYLIST,
        segment_headers={"Content-Type": "video/mp2ts"},
        key_headers={"Content-Type": "application/octet-stream"},
    )
    with (
        patch(
            "custom_components.tuya_project_cloud.stream_proxy.async_get_clientsession",
            return_value=session,
        ),
        patch(
            "custom_components.tuya_project_cloud.stream_proxy.get_url",
            return_value="http://ha.invalid:8123",
        ),
    ):
        playlist = await proxy.playlist(token)
        assert playlist is not None
        assert "upstream.invalid" not in playlist
        assert "signInfo" not in playlist
        assert "KEYTOKEN" not in playlist
        assert "SEGTOKEN" not in playlist
        assert "#EXT-X-KEY" in playlist
        key_path = re.search(r'URI="([^"]+)"', playlist).group(1)
        segment_path = next(
            line for line in playlist.splitlines() if line and not line.startswith("#")
        )
        segment = await proxy.resource(
            token, "segment", segment_path.rsplit("/", 1)[-1].removesuffix(".ts")
        )
        key = await proxy.resource(
            token, "key", key_path.rsplit("/", 1)[-1].removesuffix(".key")
        )
    assert segment is not None and segment[0] == _segment_body()
    assert key is not None and key[0] == b"key-bytes"
    allocate.assert_awaited_once_with("cam1", "hls")


@pytest.mark.asyncio
async def test_allocation_is_cached_until_invalidated() -> None:
    """A playlist refresh reuses one signed URL until renewal is requested."""
    proxy, token, allocate = _proxy()
    with patch(
        "custom_components.tuya_project_cloud.stream_proxy.async_get_clientsession",
        return_value=MagicMock(
            get=MagicMock(return_value=_response(PLAYLIST.encode()))
        ),
    ):
        first = await proxy.playlist(token)
        second = await proxy.playlist(token)
        proxy.invalidate(token)
        third = await proxy.playlist(token)
    assert first == second
    assert third is not None
    assert allocate.await_count == 2


@pytest.mark.asyncio
async def test_failed_playlist_forces_one_fresh_allocation() -> None:
    """An upstream error triggers exactly one re-allocation."""
    proxy, token, allocate = _proxy()
    session = _session(_response(b"", status=503), PLAYLIST)
    with patch(
        "custom_components.tuya_project_cloud.stream_proxy.async_get_clientsession",
        return_value=session,
    ):
        playlist = await proxy.playlist(token)
    assert playlist is not None
    assert allocate.await_count == 2


@pytest.mark.asyncio
async def test_error_text_with_http_200_forces_fresh_allocation() -> None:
    """HTTP 200 with a plain error text is not a playlist and triggers renewal."""
    proxy, token, allocate = _proxy()
    session = _session(b"session not found", PLAYLIST)
    with patch(
        "custom_components.tuya_project_cloud.stream_proxy.async_get_clientsession",
        return_value=session,
    ):
        playlist = await proxy.playlist(token)
    assert playlist is not None
    assert playlist.startswith("#EXTM3U")
    assert allocate.await_count == 2


@pytest.mark.asyncio
async def test_unknown_token_has_no_playlist_or_resource() -> None:
    """An unknown token cannot be used to reach any upstream URL."""
    proxy, _, _ = _proxy()
    assert await proxy.playlist("unknown") is None
    assert await proxy.resource("unknown", "segment", "x") is None
    assert "unknown" not in proxy._playlist_state
    assert "unknown" not in proxy._locks
    proxy.unregister("cam1")
    assert await proxy.playlist("unknown") is None


@pytest.mark.asyncio
async def test_views_return_404_without_revealing_upstream() -> None:
    """The HTTP views fail closed for unknown tokens."""
    proxy, _, _ = _proxy()
    views = (
        TuyaPlaylistView(proxy),
        TuyaSegmentView(proxy),
        TuyaKeyView(proxy),
    )
    for view in views:
        if isinstance(view, TuyaPlaylistView):
            response = await view.get(MagicMock(), "unknown")
        else:
            response = await view.get(MagicMock(), "unknown", "x")
        assert isinstance(response, web.Response)
        assert response.status == 404
        assert "upstream.invalid" not in response.text


@pytest.mark.asyncio
async def test_source_url_is_stable_and_opaque() -> None:
    """The source URL stays identical across calls and hides the device ID."""
    proxy, token, _ = _proxy()
    with patch(
        "custom_components.tuya_project_cloud.stream_proxy.get_url",
        return_value="http://ha.invalid:8123",
    ):
        first = proxy.source_url(token)
        second = proxy.source_url(token)
    assert first == second
    assert "cam1" not in first
    assert first.endswith(f"{token}/index.m3u8")


@pytest.mark.asyncio
async def test_invalidation_keeps_inflight_resources() -> None:
    """A renewal does not break clients still reading the previous playlist."""
    proxy, token, allocate = _proxy()
    session = _session(PLAYLIST, PLAYLIST)
    with (
        patch(
            "custom_components.tuya_project_cloud.stream_proxy.get_url",
            return_value="http://ha.invalid:8123",
        ),
        patch(
            "custom_components.tuya_project_cloud.stream_proxy.async_get_clientsession",
            return_value=session,
        ),
    ):
        playlist = await proxy.playlist(token)
        segment_path = next(
            line for line in playlist.splitlines() if line and not line.startswith("#")
        )
        resource_id = segment_path.rsplit("/", 1)[-1].removesuffix(".ts")
        proxy.invalidate(token)
        resource = await proxy.resource(token, "segment", resource_id)
        assert await proxy.playlist(token) is not None
    assert resource is not None and resource[0] == _segment_body()
    assert allocate.await_count == 2


@pytest.mark.asyncio
async def test_ttl_prunes_allocations_and_resources() -> None:
    """Expired allocations and resources are dropped automatically."""
    proxy, token, allocate = _proxy()
    session = _session(PLAYLIST, PLAYLIST)
    with (
        patch("custom_components.tuya_project_cloud.stream_proxy.ALLOCATION_TTL", 0.0),
        patch("custom_components.tuya_project_cloud.stream_proxy.RESOURCE_TTL", 0.0),
        patch(
            "custom_components.tuya_project_cloud.stream_proxy.async_get_clientsession",
            return_value=session,
        ),
    ):
        first = await proxy.playlist(token)
        segment_path = next(
            line for line in first.splitlines() if line and not line.startswith("#")
        )
        resource_id = segment_path.rsplit("/", 1)[-1].removesuffix(".ts")
        assert await proxy.resource(token, "segment", resource_id) is None
        assert await proxy.playlist(token) is not None
    assert allocate.await_count == 2


@pytest.mark.asyncio
async def test_views_serve_rewritten_playlist_segments_and_keys() -> None:
    """The registered views return 200 responses without upstream URLs."""
    proxy, token, _ = _proxy()
    session = _session(
        PLAYLIST,
        segment_headers={"Content-Type": "video/mp2ts"},
        key_headers={"Content-Type": "application/octet-stream"},
    )
    with (
        patch(
            "custom_components.tuya_project_cloud.stream_proxy.get_url",
            return_value="http://ha.invalid:8123",
        ),
        patch(
            "custom_components.tuya_project_cloud.stream_proxy.async_get_clientsession",
            return_value=session,
        ),
    ):
        playlist_response = await TuyaPlaylistView(proxy).get(MagicMock(), token)
        playlist = playlist_response.text
        segment_path = next(
            line for line in playlist.splitlines() if line and not line.startswith("#")
        )
        key_path = re.search(r'URI="([^"]+)"', playlist).group(1)
        segment_response = await TuyaSegmentView(proxy).get(
            MagicMock(), token, segment_path.rsplit("/", 1)[-1]
        )
        key_response = await TuyaKeyView(proxy).get(
            MagicMock(), token, key_path.rsplit("/", 1)[-1]
        )
    assert playlist_response.status == 200
    assert segment_response.status == 200 and segment_response.body == _segment_body()
    assert key_response.status == 200 and key_response.body == b"key-bytes"
    assert "upstream.invalid" not in playlist


@pytest.mark.asyncio
async def test_views_strip_charset_from_upstream_content_types() -> None:
    """Parameterised upstream MIME types must not break aiohttp responses."""
    proxy, token, _ = _proxy()
    session = _session(
        PLAYLIST,
        segment_headers={"Content-Type": "video/mp2t; charset=binary"},
        key_headers={"Content-Type": "application/octet-stream; charset=binary"},
    )
    with (
        patch(
            "custom_components.tuya_project_cloud.stream_proxy.get_url",
            return_value="http://ha.invalid:8123",
        ),
        patch(
            "custom_components.tuya_project_cloud.stream_proxy.async_get_clientsession",
            return_value=session,
        ),
    ):
        playlist_response = await TuyaPlaylistView(proxy).get(MagicMock(), token)
        playlist = playlist_response.text
        segment_path = next(
            line for line in playlist.splitlines() if line and not line.startswith("#")
        )
        key_path = re.search(r'URI="([^"]+)"', playlist).group(1)
        segment_response = await TuyaSegmentView(proxy).get(
            MagicMock(), token, segment_path.rsplit("/", 1)[-1]
        )
        key_response = await TuyaKeyView(proxy).get(
            MagicMock(), token, key_path.rsplit("/", 1)[-1]
        )
    assert segment_response.status == 200 and segment_response.body == _segment_body()
    assert segment_response.content_type == "video/mp2t"
    assert key_response.status == 200 and key_response.body == b"key-bytes"
    assert key_response.content_type == "application/octet-stream"


def test_registration_is_idempotent_and_needs_no_user_token() -> None:
    """Proxy views are registered once and are reachable by HA's stream worker."""
    hass = MagicMock()
    hass.data = {}
    first = async_register_stream_proxy(hass)
    second = async_register_stream_proxy(hass)
    views = [call.args[0] for call in hass.http.register_view.call_args_list]
    assert first is second
    assert len(views) == 3
    assert all(view.requires_auth is False for view in views)


@pytest.mark.asyncio
async def test_resources_are_bound_to_their_proxy_token() -> None:
    """A resource registered for one camera cannot be read with another token."""
    proxy, token, _ = _proxy()
    coordinator = proxy._routes[token][1]
    other_token = proxy.register("cam2", coordinator)
    session = MagicMock()
    session.get = MagicMock(return_value=_response(PLAYLIST.encode()))
    with (
        patch(
            "custom_components.tuya_project_cloud.stream_proxy.get_url",
            return_value="http://ha.invalid:8123",
        ),
        patch(
            "custom_components.tuya_project_cloud.stream_proxy.async_get_clientsession",
            return_value=session,
        ),
    ):
        playlist = await proxy.playlist(token)
        segment_path = next(
            line for line in playlist.splitlines() if line and not line.startswith("#")
        )
        resource_id = segment_path.rsplit("/", 1)[-1].removesuffix(".ts")
        assert await proxy.resource(other_token, "segment", resource_id) is None


@pytest.mark.asyncio
async def test_unregister_coordinator_forgets_all_cameras() -> None:
    """Unloading a config entry removes all of its proxy routes."""
    proxy, token, _ = _proxy()
    coordinator = proxy._routes[token][1]
    other_token = proxy.register("cam2", coordinator)
    proxy.unregister_coordinator(coordinator)
    assert await proxy.playlist(token) is None
    assert await proxy.playlist(other_token) is None


@pytest.mark.asyncio
async def test_register_reuses_token_after_reload() -> None:
    """A reloaded entity must revive the URL an old worker still holds."""
    proxy, token, _ = _proxy()
    old_coordinator = proxy._routes[token][1]
    proxy.unregister_coordinator(old_coordinator)

    new_coordinator = MagicMock()
    new_coordinator.client.async_allocate_stream = AsyncMock(return_value=UPSTREAM)

    assert proxy.register("cam1", new_coordinator) == token
    assert proxy._routes[token] == ("cam1", new_coordinator)


@pytest.mark.asyncio
async def test_proxy_never_logs_upstream_urls_or_keys(caplog) -> None:
    """Debug logging does not leak signed URLs or AES key values."""
    proxy, token, _ = _proxy()
    session = MagicMock()
    session.get = MagicMock(return_value=_response(PLAYLIST.encode()))
    caplog.set_level(
        logging.DEBUG, logger="custom_components.tuya_project_cloud.stream_proxy"
    )
    with (
        patch(
            "custom_components.tuya_project_cloud.stream_proxy.async_get_clientsession",
            return_value=session,
        ),
        patch(
            "custom_components.tuya_project_cloud.stream_proxy.get_url",
            return_value="http://ha.invalid:8123",
        ),
    ):
        assert await proxy.playlist(token) is not None
    assert "upstream.invalid" not in caplog.text
    assert "KEYTOKEN" not in caplog.text
    assert "SEGTOKEN" not in caplog.text
    assert token not in caplog.text


@pytest.mark.asyncio
async def test_playlist_uses_sliding_window_with_advancing_sequence() -> None:
    """Tuya's growing segment list becomes a bounded live HLS window."""
    proxy, token, allocate = _proxy()
    session = _session(_growing_playlist(2), _growing_playlist(5), _growing_playlist(7))
    with (
        patch(
            "custom_components.tuya_project_cloud.stream_proxy.async_get_clientsession",
            return_value=session,
        ),
        patch(
            "custom_components.tuya_project_cloud.stream_proxy.get_url",
            return_value="http://ha.invalid:8123",
        ),
    ):
        first = await proxy.playlist(token)
        second = await proxy.playlist(token)
        third = await proxy.playlist(token)

    def segments(playlist: str | None) -> list[str]:
        assert playlist is not None
        return [
            line for line in playlist.splitlines() if line and not line.startswith("#")
        ]

    assert "#EXT-X-VERSION:6" in first
    # The first segment carried the session's DISCONTINUITY tag and has left the
    # window by now, so the discontinuity sequence must have advanced (RFC 8216).
    assert "#EXT-X-DISCONTINUITY-SEQUENCE:1" in third
    assert "#EXT-X-MEDIA-SEQUENCE:0" in first
    assert "#EXT-X-MEDIA-SEQUENCE:1" in second
    assert "#EXT-X-MEDIA-SEQUENCE:3" in third
    assert len(segments(first)) == 2
    assert len(segments(second)) == 4
    assert len(segments(third)) == 4
    assert segments(second)[0] != segments(first)[0]
    assert segments(third)[0] != segments(second)[0]
    assert "#EXT-X-DISCONTINUITY" not in (third or "").splitlines()
    assert "SEGTOKEN" not in third
    assert "KEYTOKEN" not in third
    assert allocate.await_count == 1


@pytest.mark.asyncio
async def test_first_playlist_excludes_main_stream_before_worker_starts() -> None:
    """The first advertised window must already contain only the sub-stream."""
    proxy, token, _ = _proxy()
    playlist = _growing_playlist(4)
    main_stream = _segment_body(video_pid=0x0102)
    sub_stream = _segment_body()

    async def fake_fetch(
        url: str, **_kwargs: object
    ) -> tuple[bytes, dict[str, str]] | None:
        if ".m3u8" in url:
            return playlist.encode(), {}
        if "key.bin" in url:
            return b"key-bytes", {}
        if "segment0.ts" in url:
            return main_stream, {}
        if "segment" in url:
            return sub_stream, {}
        return None

    with (
        patch.object(proxy, "_fetch", side_effect=fake_fetch),
        patch(
            "custom_components.tuya_project_cloud.stream_proxy.get_url",
            return_value="http://ha.invalid:8123",
        ),
    ):
        text = await proxy.playlist(token)

    assert text is not None
    paths = _segment_paths(text)
    assert len(paths) == 3
    assert "segment0" not in text
    assert proxy._playlist_state[token].video_config is not None


@pytest.mark.asyncio
async def test_first_playlist_waits_for_clear_video_format() -> None:
    """A lone 1080p fragment must not become FFmpeg's pinned video stream."""
    proxy, token, _ = _proxy()
    session = _session(_growing_playlist(1), _growing_playlist(4))
    main_url = f"{token}:https://upstream.invalid/live/segment0.ts?token=SEGTOKEN"
    proxy._video_configs[main_url] = (time.monotonic(), b"main-stream")
    with (
        patch(
            "custom_components.tuya_project_cloud.stream_proxy.async_get_clientsession",
            return_value=session,
        ),
        patch(
            "custom_components.tuya_project_cloud.stream_proxy.get_url",
            return_value="http://ha.invalid:8123",
        ),
    ):
        waiting = await proxy.playlist(token)
        state = proxy._playlist_state[token]
        assert waiting is not None
        assert _segment_paths(waiting) == []
        assert state.video_config is None
        assert state.pending_discontinuity is True
        advertised = await proxy.playlist(token)

    assert advertised is not None
    assert state.video_config != b"main-stream"
    assert len(_segment_paths(advertised)) == 3
    assert "#EXT-X-DISCONTINUITY" in advertised.splitlines()
    assert sum(line == "#EXT-X-DISCONTINUITY" for line in advertised.splitlines()) == 1


@pytest.mark.asyncio
async def test_two_main_stream_fragments_do_not_pin_video_format() -> None:
    """A 2:1 early majority must not pin the transient 1080p main stream."""
    proxy, token, _ = _proxy()
    main_stream = _segment_body(video_pid=0x0102)
    sub_stream = _segment_body()

    async def fake_fetch(
        url: str, **_kwargs: object
    ) -> tuple[bytes, dict[str, str]] | None:
        if ".m3u8" in url:
            return _growing_playlist(3).encode(), {}
        if "key.bin" in url:
            return b"key-bytes", {}
        if "segment0.ts" in url or "segment1.ts" in url:
            return main_stream, {}
        if "segment" in url:
            return sub_stream, {}
        return None

    with (
        patch.object(proxy, "_fetch", side_effect=fake_fetch),
        patch(
            "custom_components.tuya_project_cloud.stream_proxy.get_url",
            return_value="http://ha.invalid:8123",
        ),
    ):
        waiting = await proxy.playlist(token)
        state = proxy._playlist_state[token]
        assert _segment_paths(waiting) == []
        assert state.video_config is None

        async def growing_fetch(
            url: str, **_kwargs: object
        ) -> tuple[bytes, dict[str, str]] | None:
            if ".m3u8" in url:
                return _growing_playlist(6).encode(), {}
            return await fake_fetch(url)

        with patch.object(proxy, "_fetch", side_effect=growing_fetch):
            resolved = await proxy.playlist(token)

    assert resolved is not None
    assert state.video_config == _video_config(sub_stream)
    assert len(_segment_paths(resolved)) == 4
    assert "segment0" not in resolved
    assert "segment1" not in resolved
    assert "#EXT-X-DISCONTINUITY" in resolved.splitlines()


@pytest.mark.asyncio
async def test_format_timeout_resolves_to_latest_readable_segment() -> None:
    """When no format dominates, the newest fragment decides after timeout."""
    proxy, token, _ = _proxy()
    sub_stream = _segment_body()

    async def fake_fetch(
        url: str, **_kwargs: object
    ) -> tuple[bytes, dict[str, str]] | None:
        if ".m3u8" in url:
            return _growing_playlist(2).encode(), {}
        if "key.bin" in url:
            return b"key-bytes", {}
        if "segment0.ts" in url:
            return _segment_body(video_pid=0x0102), {}
        if "segment" in url:
            return sub_stream, {}
        return None

    with (
        patch.object(proxy, "_fetch", side_effect=fake_fetch),
        patch(
            "custom_components.tuya_project_cloud.stream_proxy.get_url",
            return_value="http://ha.invalid:8123",
        ),
    ):
        waiting = await proxy.playlist(token)
        state = proxy._playlist_state[token]
        assert _segment_paths(waiting) == []
        state.created -= FORMAT_WAIT_TIMEOUT + 1
        resolved = await proxy.playlist(token)

    assert resolved is not None
    assert state.video_config == _video_config(sub_stream)
    assert len(_segment_paths(resolved)) == 1
    assert "segment0" not in resolved
    assert "#EXT-X-DISCONTINUITY" in resolved.splitlines()


@pytest.mark.asyncio
async def test_unknown_video_config_segment_is_not_advertised() -> None:
    """A fragment without a readable PMT cannot enter a resolved window."""
    proxy, token, _ = _proxy()
    session = _session(_growing_playlist(2), _growing_playlist(3))
    with (
        patch(
            "custom_components.tuya_project_cloud.stream_proxy.async_get_clientsession",
            return_value=session,
        ),
        patch(
            "custom_components.tuya_project_cloud.stream_proxy.get_url",
            return_value="http://ha.invalid:8123",
        ),
    ):
        first = await proxy.playlist(token)
        state = proxy._playlist_state[token]
        assert state.video_config is not None
        proxy._video_configs[
            f"{token}:https://upstream.invalid/live/segment2.ts?token=SEGTOKEN"
        ] = (time.monotonic(), None)
        second = await proxy.playlist(token)

    assert len(_segment_paths(first)) == 2
    assert second == first


@pytest.mark.asyncio
async def test_known_wrong_format_segment_leaves_the_window() -> None:
    """A fragment that slipped in early is removed once the format is known."""
    proxy, token, _ = _proxy()
    session = _session(_growing_playlist(4), _growing_playlist(4))
    with (
        patch(
            "custom_components.tuya_project_cloud.stream_proxy.async_get_clientsession",
            return_value=session,
        ),
        patch(
            "custom_components.tuya_project_cloud.stream_proxy.get_url",
            return_value="http://ha.invalid:8123",
        ),
    ):
        first = await proxy.playlist(token)
        state = proxy._playlist_state[token]
        assert state.video_config is not None
        old_url = state.segments[0].url
        old_resource = state.segments[0].resource_id
        proxy._video_configs[f"{token}:{old_url}"] = (
            time.monotonic(),
            b"main-stream",
        )
        second = await proxy.playlist(token)

    assert old_resource in (first or "")
    assert old_resource not in (second or "")
    assert state.sequence == 1
    assert len(_segment_paths(second)) == 3


@pytest.mark.asyncio
async def test_playlist_excludes_segments_with_a_different_video_config() -> None:
    """A 1080p main-stream fragment must not enter the sub-stream window."""
    proxy, token, _allocate = _proxy()
    session = _session(_growing_playlist(2), _growing_playlist(3))
    with (
        patch(
            "custom_components.tuya_project_cloud.stream_proxy.async_get_clientsession",
            return_value=session,
        ),
        patch(
            "custom_components.tuya_project_cloud.stream_proxy.get_url",
            return_value="http://ha.invalid:8123",
        ),
    ):
        first = await proxy.playlist(token)
        state = proxy._playlist_state[token]
        state.video_config = b"sub-stream"
        for item in state.segments:
            proxy._video_configs[f"{token}:{item.url}"] = (
                time.monotonic(),
                b"sub-stream",
            )
        # The third upstream segment belongs to the 1080p main stream.
        proxy._video_configs[
            f"{token}:https://upstream.invalid/live/segment2.ts?token=SEGTOKEN"
        ] = (time.monotonic(), b"main-stream")
        second = await proxy.playlist(token)

    assert len(_segment_paths(first)) == 2
    assert len(_segment_paths(second)) == 2
    assert second == first


@pytest.mark.asyncio
async def test_allocation_change_bridges_old_and_new_segments() -> None:
    """A renewed Tuya session does not reuse a sequence for a new segment."""
    proxy, token, allocate = _proxy()
    old_source = "https://upstream.invalid/live/old.m3u8?signInfo=OLD"
    new_source = "https://upstream.invalid/live/new.m3u8?signInfo=NEW"
    allocate.side_effect = [old_source, new_source]
    session = _session(
        _growing_playlist(2),
        _growing_playlist(2, prefix="renewed"),
        _growing_playlist(4, prefix="renewed"),
    )
    with (
        patch(
            "custom_components.tuya_project_cloud.stream_proxy.async_get_clientsession",
            return_value=session,
        ),
        patch(
            "custom_components.tuya_project_cloud.stream_proxy.get_url",
            return_value="http://ha.invalid:8123",
        ),
    ):
        first = await proxy.playlist(token)
        proxy.invalidate(token)
        second = await proxy.playlist(token)
        third = await proxy.playlist(token)

    first_paths = _segment_paths(first)
    second_paths = _segment_paths(second)
    assert "#EXT-X-VERSION:6" in first
    assert "#EXT-X-DISCONTINUITY-SEQUENCE:0" in (second or "")
    assert first_paths[0] in second_paths
    assert second is not None
    assert "#EXT-X-DISCONTINUITY" in second.splitlines()
    new_paths = [path for path in second_paths if path not in first_paths]
    assert len(new_paths) == 2
    assert second.index("#EXT-X-DISCONTINUITY") < second.index(new_paths[0])
    assert first_paths[0] not in _segment_paths(third)
    assert "#EXT-X-DISCONTINUITY-SEQUENCE:1" in (third or "")
    assert "#EXT-X-DISCONTINUITY" in (third or "").splitlines()
    assert allocate.await_count == 2


@pytest.mark.asyncio
async def test_renewal_advertises_every_fresh_segment() -> None:
    """A renewed session with a full window advances by all new segments."""
    proxy, token, allocate = _proxy()
    old_source = "https://upstream.invalid/live/old.m3u8?signInfo=OLD"
    new_source = "https://upstream.invalid/live/new.m3u8?signInfo=NEW"
    allocate.side_effect = [old_source, new_source]
    session = _session(
        _growing_playlist(4),
        _growing_playlist(4, prefix="renewed"),
    )
    with (
        patch(
            "custom_components.tuya_project_cloud.stream_proxy.async_get_clientsession",
            return_value=session,
        ),
        patch(
            "custom_components.tuya_project_cloud.stream_proxy.get_url",
            return_value="http://ha.invalid:8123",
        ),
    ):
        first = await proxy.playlist(token)
        proxy.invalidate(token)
        second = await proxy.playlist(token)

    assert _media_sequence(first) == 0
    assert _media_sequence(second) == 4
    assert len(_segment_paths(second)) == 4
    assert not set(_segment_paths(first)) & set(_segment_paths(second))
    assert "#EXT-X-DISCONTINUITY" in (second or "").splitlines()


@pytest.mark.asyncio
async def test_replayed_segment_names_do_not_advance_sequence() -> None:
    """A fresh allocation that only repeats old names is not new media."""
    proxy, token, allocate = _proxy()
    session = _session(_growing_playlist(6), _growing_playlist(6))
    with (
        patch(
            "custom_components.tuya_project_cloud.stream_proxy.async_get_clientsession",
            return_value=session,
        ),
        patch(
            "custom_components.tuya_project_cloud.stream_proxy.get_url",
            return_value="http://ha.invalid:8123",
        ),
        patch(
            "custom_components.tuya_project_cloud.stream_proxy.ALLOCATION_TTL",
            0.0,
        ),
    ):
        first = await proxy.playlist(token)
        second = await proxy.playlist(token)

    assert _media_sequence(first) == 2
    assert second == first
    assert allocate.await_count == 2


@pytest.mark.asyncio
async def test_frozen_renewal_without_fresh_segment_keeps_last_new() -> None:
    """A forced renewal without new media must not count as progress."""
    proxy, token, allocate = _proxy()
    session = _session(PLAYLIST, PLAYLIST)
    with (
        patch(
            "custom_components.tuya_project_cloud.stream_proxy.async_get_clientsession",
            return_value=session,
        ),
        patch(
            "custom_components.tuya_project_cloud.stream_proxy.PLAYLIST_STALE_TIMEOUT",
            0.0,
        ),
    ):
        await proxy.playlist(token)
        state = proxy._playlist_state[token]
        state.last_new = 1.0
        await proxy.playlist(token)

    assert state.last_new == 1.0
    assert allocate.await_count == 2


@pytest.mark.asyncio
async def test_frozen_playlist_forces_fresh_allocation() -> None:
    """A reachable playlist that stops growing is renewed proactively."""
    proxy, token, allocate = _proxy()
    session = _session(PLAYLIST, PLAYLIST, PLAYLIST)
    with (
        patch(
            "custom_components.tuya_project_cloud.stream_proxy.async_get_clientsession",
            return_value=session,
        ),
        patch(
            "custom_components.tuya_project_cloud.stream_proxy.PLAYLIST_STALE_TIMEOUT",
            0.0,
        ),
    ):
        assert await proxy.playlist(token) is not None
        assert await proxy.playlist(token) is not None
    assert allocate.await_count == 2


@pytest.mark.asyncio
async def test_live_playlist_does_not_renew_on_every_poll() -> None:
    """A growing live playlist polled after a few seconds must keep its session."""
    proxy, token, allocate = _proxy()
    session = _session(_growing_playlist(2), _growing_playlist(3))
    with patch(
        "custom_components.tuya_project_cloud.stream_proxy.async_get_clientsession",
        return_value=session,
    ):
        assert await proxy.playlist(token) is not None
        proxy._playlist_state[token].last_new = time.monotonic() - 3.0
        assert await proxy.playlist(token) is not None
    assert allocate.await_count == 1


@pytest.mark.asyncio
async def test_discontinuity_tag_and_sequence_follow_generations() -> None:
    """Each new allocation gets one DISCONTINUITY tag, and the sequence counts removed tags."""
    proxy, token, _ = _proxy()
    session = _session(_growing_playlist(2, "a"), _growing_playlist(3, "b"))
    with patch(
        "custom_components.tuya_project_cloud.stream_proxy.async_get_clientsession",
        return_value=session,
    ):
        await proxy.playlist(token)
        proxy._allocations.pop(token)
        text = await proxy.playlist(token)

    assert text is not None
    assert "#EXT-X-DISCONTINUITY-SEQUENCE:1" in text
    assert text.count("#EXT-X-DISCONTINUITY\n") == 1


@pytest.mark.asyncio
async def test_playlist_keeps_key_rewrite_in_sliding_window() -> None:
    """The AES key stays local even after the window advances."""
    proxy, token, _ = _proxy()
    session = _session(_growing_playlist(2), _growing_playlist(6))
    with (
        patch(
            "custom_components.tuya_project_cloud.stream_proxy.async_get_clientsession",
            return_value=session,
        ),
        patch(
            "custom_components.tuya_project_cloud.stream_proxy.get_url",
            return_value="http://ha.invalid:8123",
        ),
    ):
        await proxy.playlist(token)
        playlist = await proxy.playlist(token)
    assert playlist is not None
    key_path = re.search(r'URI="([^"]+)"', playlist).group(1)
    assert key_path.startswith("http://ha.invalid:8123/api/")
    assert "upstream.invalid" not in playlist


@pytest.mark.asyncio
async def test_allocation_failure_is_cooldown_limited() -> None:
    """Repeated playlist requests do not spam Tuya after an allocation failure."""
    proxy, token, allocate = _proxy()
    allocate.side_effect = TuyaApiError("denied")
    assert await proxy.playlist(token) is None
    assert await proxy.playlist(token) is None
    assert allocate.await_count == 1


@pytest.mark.asyncio
async def test_discontinuity_sequence_header_is_not_a_tag() -> None:
    """An upstream DSEQ header must not mark the next segment as a new session."""
    proxy, token, _ = _proxy()
    upstream = (
        b"#EXTM3U\n"
        b"#EXT-X-VERSION:6\n"
        b"#EXT-X-DISCONTINUITY-SEQUENCE:7\n"
        b"#EXT-X-TARGETDURATION:3\n"
        b"#EXTINF:2.0,\n"
        b"segment0.ts?token=SEGTOKEN\n"
    )
    session = MagicMock()
    session.get = MagicMock(return_value=_response(upstream))
    with patch(
        "custom_components.tuya_project_cloud.stream_proxy.async_get_clientsession",
        return_value=session,
    ):
        playlist = await proxy.playlist(token)
    assert playlist is not None
    assert "#EXT-X-DISCONTINUITY" not in playlist.splitlines()
    assert "#EXT-X-DISCONTINUITY-SEQUENCE:0" in playlist


@pytest.mark.asyncio
async def test_empty_renewed_playlist_keeps_discontinuity_pending() -> None:
    """A new session with no segments yet still gets exactly one discontinuity."""
    proxy, token, allocate = _proxy()
    allocate.side_effect = [
        "https://upstream.invalid/live/old.m3u8?signInfo=OLD",
        "https://upstream.invalid/live/new.m3u8?signInfo=NEW",
    ]
    session = _session(
        _growing_playlist(2),
        b"#EXTM3U\n#EXT-X-TARGETDURATION:3\n",
        _growing_playlist(2, prefix="renewed"),
    )
    with patch(
        "custom_components.tuya_project_cloud.stream_proxy.async_get_clientsession",
        return_value=session,
    ):
        first = await proxy.playlist(token)
        proxy.invalidate(token)
        middle = await proxy.playlist(token)
        third = await proxy.playlist(token)
    assert middle is not None and third is not None

    def tags(playlist: str) -> int:
        return sum(line == "#EXT-X-DISCONTINUITY" for line in playlist.splitlines())

    assert tags(middle) == 1
    assert tags(third) == 2
    assert "#EXT-X-DISCONTINUITY-SEQUENCE:0" in third
    assert _segment_paths(first)[0] in _segment_paths(third)


@pytest.mark.asyncio
async def test_stale_allocation_does_not_rewrite_window() -> None:
    """A late request with an older allocation returns the last valid playlist."""
    proxy, token, allocate = _proxy()
    session = MagicMock()
    session.get = MagicMock(return_value=_response(_growing_playlist(3).encode()))
    with patch(
        "custom_components.tuya_project_cloud.stream_proxy.async_get_clientsession",
        return_value=session,
    ):
        first = await proxy.playlist(token)
        proxy._playlist_state[token].generation += 1
        second = await proxy.playlist(token)
    assert second == first
    assert allocate.await_count == 1


@pytest.mark.asyncio
async def test_key_uri_stays_stable_across_polls() -> None:
    """An unchanged upstream key keeps its local URI between playlist polls."""
    proxy, token, _ = _proxy()
    session = MagicMock()
    session.get = MagicMock(return_value=_response(PLAYLIST.encode()))
    with patch(
        "custom_components.tuya_project_cloud.stream_proxy.async_get_clientsession",
        return_value=session,
    ):
        first = await proxy.playlist(token)
        second = await proxy.playlist(token)
    assert first is not None and second is not None
    key = re.compile(r'URI="([^"]+)"')
    assert key.search(first).group(1) == key.search(second).group(1)


def _ts_packet(pcr: int, dts: int | None) -> bytes:
    """Return one TS packet with PCR and an optional PES DTS."""
    packet = bytearray(188)
    packet[0] = 0x47
    packet[1] = 0x40 if dts is not None else 0x00
    packet[3] = 0x30
    packet[4] = 7
    packet[5] = 0x10
    _write_pcr(packet, 6, pcr)
    if dts is not None:
        packet[12:15] = b"\x00\x00\x01"
        packet[15] = 0xE0
        packet[18] = 0x80
        packet[19] = 0xC0
        packet[20] = 10
        _write_timestamp(packet, 21, dts)
        _write_timestamp(packet, 26, dts)
    return bytes(packet)


def _encrypted_segment(start: float) -> bytes:
    """Build an AES-128 segment whose timestamps restart at ``start``."""
    base = int(start * 90000)
    clear = b"".join(
        _ts_packet(base + index * 3600, base if index == 0 else None)
        for index in range(4)
    )
    encrypted = encrypt(clear, bytes(range(16)), bytes(range(16, 32)))
    assert encrypted is not None
    return encrypted


@pytest.mark.asyncio
async def test_encrypted_segments_get_continuous_timestamps_across_allocations() -> (
    None
):
    """A fresh Tuya allocation must not make HA see a 30 s DTS jump."""
    proxy, token, _ = _proxy()
    rebase_playlist = PLAYLIST.replace(
        "IV=0x1234", "IV=0x101112131415161718191a1b1c1d1e1f"
    )
    first_playlist = rebase_playlist.replace("segment1.ts", "old.ts").replace(
        "segment2.ts?token=SEGTOKEN2", ""
    )
    second_playlist = rebase_playlist.replace("segment1.ts", "new.ts").replace(
        "segment2.ts?token=SEGTOKEN2", ""
    )
    first_segment = _encrypted_segment(31.5)
    second_segment = _encrypted_segment(1.5)
    polls = 0

    async def fake_fetch(
        url: str, **_kwargs: object
    ) -> tuple[bytes, dict[str, str]] | None:
        nonlocal polls
        if url == UPSTREAM:
            polls += 1
            return (first_playlist if polls == 1 else second_playlist).encode(), {}
        if "key.bin" in url:
            return bytes(range(16)), {}
        if "old.ts" in url:
            return first_segment, {}
        if "new.ts" in url:
            return second_segment, {}
        return None

    with (
        patch.object(proxy, "_fetch", side_effect=fake_fetch),
        patch(
            "custom_components.tuya_project_cloud.stream_proxy.get_url",
            return_value="http://ha.invalid:8123",
        ),
    ):
        first_playlist_text = await proxy.playlist(token)
        proxy.invalidate(token)
        second_playlist_text = await proxy.playlist(token)
        assert first_playlist_text is not None and second_playlist_text is not None
        first_resource = _segment_paths(first_playlist_text)[0].rsplit("/", 1)[-1]
        second_resource = _segment_paths(second_playlist_text)[-1].rsplit("/", 1)[-1]
        first_body = await proxy.resource(
            token, "segment", first_resource.removesuffix(".ts")
        )
        second_body = await proxy.resource(
            token, "segment", second_resource.removesuffix(".ts")
        )

    assert first_body is not None and second_body is not None
    first_clear = decrypt(first_body[0], bytes(range(16)), bytes(range(16, 32)))
    second_clear = decrypt(second_body[0], bytes(range(16)), bytes(range(16, 32)))
    assert first_clear is not None and second_clear is not None
    _, first_last = timestamps(first_clear)
    second_first, _ = timestamps(second_clear)
    assert first_last is not None and second_first is not None
    assert second_first > first_last
    assert second_first - first_last < 90000
    assert second_first - first_last == FRAME_TICKS


@pytest.mark.asyncio
async def test_rebase_handles_segments_that_are_not_block_aligned() -> None:
    """Tuya segments with a non-16-byte length must still be rebased, not passed through."""
    proxy, token, _ = _proxy()
    rebase_playlist = PLAYLIST.replace(
        "IV=0x1234", "IV=0x101112131415161718191a1b1c1d1e1f"
    )
    first_playlist = rebase_playlist.replace("segment1.ts", "old.ts").replace(
        "segment2.ts?token=SEGTOKEN2", ""
    )
    second_playlist = rebase_playlist.replace("segment1.ts", "new.ts").replace(
        "segment2.ts?token=SEGTOKEN2", ""
    )
    first_segment = _encrypted_segment(31.5)
    base = int(1.5 * 90000)
    clear = b"".join(
        _ts_packet(base + index * 3600, base if index == 0 else None)
        for index in range(3)
    )
    second_segment = encrypt_segment(clear, bytes(range(16)), bytes(range(16, 32)))
    assert second_segment is not None and len(second_segment) % 16 != 0
    polls = 0

    async def fake_fetch(
        url: str, **_kwargs: object
    ) -> tuple[bytes, dict[str, str]] | None:
        nonlocal polls
        if url == UPSTREAM:
            polls += 1
            return (first_playlist if polls == 1 else second_playlist).encode(), {}
        if "key.bin" in url:
            return bytes(range(16)), {}
        if "old.ts" in url:
            return first_segment, {}
        if "new.ts" in url:
            return second_segment, {}
        return None

    with (
        patch.object(proxy, "_fetch", side_effect=fake_fetch),
        patch(
            "custom_components.tuya_project_cloud.stream_proxy.get_url",
            return_value="http://ha.invalid:8123",
        ),
    ):
        first_playlist_text = await proxy.playlist(token)
        proxy.invalidate(token)
        second_playlist_text = await proxy.playlist(token)
        assert first_playlist_text is not None and second_playlist_text is not None
        first_resource = _segment_paths(first_playlist_text)[0].rsplit("/", 1)[-1]
        second_resource = _segment_paths(second_playlist_text)[-1].rsplit("/", 1)[-1]
        first_body = await proxy.resource(
            token, "segment", first_resource.removesuffix(".ts")
        )
        second_body = await proxy.resource(
            token, "segment", second_resource.removesuffix(".ts")
        )

    assert first_body is not None and second_body is not None
    first_clear = decrypt_segment(first_body[0], bytes(range(16)), bytes(range(16, 32)))
    second_clear = decrypt_segment(
        second_body[0], bytes(range(16)), bytes(range(16, 32))
    )
    assert first_clear is not None and second_clear is not None
    _, first_last = timestamps(first_clear)
    second_first, _ = timestamps(second_clear)
    assert first_last is not None and second_first is not None
    assert second_first - first_last == FRAME_TICKS


@pytest.mark.asyncio
async def test_rebase_uses_visible_playlist_when_client_skips_segments() -> None:
    """A skipped segment must not make the next generation rebase too low."""
    proxy, token, _ = _proxy()
    rebase_playlist = PLAYLIST.replace(
        "IV=0x1234", "IV=0x101112131415161718191a1b1c1d1e1f"
    )
    first_playlist = rebase_playlist.replace("segment1.ts", "old.ts").replace(
        "segment2.ts?token=SEGTOKEN2", ""
    )
    second_playlist = rebase_playlist.replace("segment1.ts", "new.ts").replace(
        "segment2.ts?token=SEGTOKEN2", ""
    )
    first_segment = _encrypted_segment(31.5)
    second_segment = _encrypted_segment(1.5)
    polls = 0

    async def fake_fetch(
        url: str, **_kwargs: object
    ) -> tuple[bytes, dict[str, str]] | None:
        nonlocal polls
        if url == UPSTREAM:
            polls += 1
            return (first_playlist if polls == 1 else second_playlist).encode(), {}
        if "key.bin" in url:
            return bytes(range(16)), {}
        if "old.ts" in url:
            return first_segment, {}
        if "new.ts" in url:
            return second_segment, {}
        return None

    with (
        patch.object(proxy, "_fetch", side_effect=fake_fetch),
        patch(
            "custom_components.tuya_project_cloud.stream_proxy.get_url",
            return_value="http://ha.invalid:8123",
        ),
    ):
        first_text = await proxy.playlist(token)
        assert first_text is not None
        old_id = _segment_paths(first_text)[0].rsplit("/", 1)[-1].removesuffix(".ts")
        old_body = await proxy.resource(token, "segment", old_id)
        assert old_body is not None
        old_clear = decrypt(old_body[0], bytes(range(16)), bytes(range(16, 32)))
        assert old_clear is not None
        _, old_last = timestamps(old_clear)
        assert old_last is not None

        # A client may skip segments before requesting the next one. The
        # counter then lags behind the playlist and must not be used as the
        # rebase reference.
        proxy._playlist_state[token].next_dts = 1000

        proxy.invalidate(token)
        second_text = await proxy.playlist(token)
        assert second_text is not None
        new_id = _segment_paths(second_text)[-1].rsplit("/", 1)[-1].removesuffix(".ts")
        new_body = await proxy.resource(token, "segment", new_id)
        assert new_body is not None
        new_clear = decrypt(new_body[0], bytes(range(16)), bytes(range(16, 32)))
        assert new_clear is not None
        new_first, _ = timestamps(new_clear)

    assert new_first is not None
    assert new_first > old_last
    assert new_first - old_last < 90000


@pytest.mark.asyncio
async def test_rebase_never_drops_below_served_maximum() -> None:
    """A stale playlist reference must not restart the timeline lower."""
    proxy, token, _ = _proxy()
    rebase_playlist = PLAYLIST.replace(
        "IV=0x1234", "IV=0x101112131415161718191a1b1c1d1e1f"
    )
    first_playlist = rebase_playlist.replace("segment1.ts", "old.ts").replace(
        "segment2.ts?token=SEGTOKEN2", ""
    )
    second_playlist = rebase_playlist.replace("segment1.ts", "new.ts").replace(
        "segment2.ts?token=SEGTOKEN2", ""
    )
    polls = 0

    async def fake_fetch(
        url: str, **_kwargs: object
    ) -> tuple[bytes, dict[str, str]] | None:
        nonlocal polls
        if url == UPSTREAM:
            polls += 1
            return (first_playlist if polls == 1 else second_playlist).encode(), {}
        if "key.bin" in url:
            return bytes(range(16)), {}
        if "old.ts" in url:
            return _encrypted_segment(31.5), {}
        if "new.ts" in url:
            return _encrypted_segment(1.5), {}
        return None

    with (
        patch.object(proxy, "_fetch", side_effect=fake_fetch),
        patch(
            "custom_components.tuya_project_cloud.stream_proxy.get_url",
            return_value="http://ha.invalid:8123",
        ),
    ):
        first_text = await proxy.playlist(token)
        assert first_text is not None
        old_id = _segment_paths(first_text)[0].rsplit("/", 1)[-1].removesuffix(".ts")
        old_body = await proxy.resource(token, "segment", old_id)
        assert old_body is not None
        old_clear = decrypt(old_body[0], bytes(range(16)), bytes(range(16, 32)))
        assert old_clear is not None
        _, old_last = timestamps(old_clear)
        assert old_last is not None

        # A later poll advertises a segment whose playlist position points
        # backwards, while the client already received DTS up to old_last + 2 s.
        state = proxy._playlist_state[token]
        floor = old_last + 2 * 90000
        state.next_dts = floor

        proxy.invalidate(token)
        second_text = await proxy.playlist(token)
        assert second_text is not None
        new_id = _segment_paths(second_text)[-1].rsplit("/", 1)[-1].removesuffix(".ts")
        new_body = await proxy.resource(token, "segment", new_id)
        assert new_body is not None
        new_clear = decrypt(new_body[0], bytes(range(16)), bytes(range(16, 32)))
        assert new_clear is not None
        new_first, _ = timestamps(new_clear)

    assert new_first is not None
    assert new_first >= floor
    assert new_first - floor < 90000


@pytest.mark.asyncio
async def test_rebase_uses_sibling_window_dts_not_only_counter() -> None:
    """A measured sibling segment must win over a stale global counter."""
    proxy, token, _ = _proxy()
    rebase_playlist = PLAYLIST.replace(
        "IV=0x1234", "IV=0x101112131415161718191a1b1c1d1e1f"
    )
    first_playlist = rebase_playlist.replace("segment1.ts", "old.ts").replace(
        "segment2.ts?token=SEGTOKEN2", ""
    )
    second_playlist = rebase_playlist.replace("segment1.ts", "a.ts").replace(
        "segment2.ts?token=SEGTOKEN2", "b.ts?token=SEGTOKENB"
    )
    polls = 0

    async def fake_fetch(
        url: str, **_kwargs: object
    ) -> tuple[bytes, dict[str, str]] | None:
        nonlocal polls
        if url == UPSTREAM:
            polls += 1
            return (first_playlist if polls == 1 else second_playlist).encode(), {}
        if "key.bin" in url:
            return bytes(range(16)), {}
        if "old.ts" in url:
            return _encrypted_segment(31.5), {}
        if "a.ts" in url:
            return _encrypted_segment(2.2), {}
        if "b.ts" in url:
            return _encrypted_segment(1.5), {}
        return None

    with (
        patch.object(proxy, "_fetch", side_effect=fake_fetch),
        patch(
            "custom_components.tuya_project_cloud.stream_proxy.get_url",
            return_value="http://ha.invalid:8123",
        ),
    ):
        first_text = await proxy.playlist(token)
        assert first_text is not None
        old_id = _segment_paths(first_text)[0].rsplit("/", 1)[-1].removesuffix(".ts")
        assert await proxy.resource(token, "segment", old_id) is not None
        proxy.invalidate(token)
        assert await proxy.playlist(token) is not None
        state = proxy._playlist_state[token]
        sibling = state.segments[0]
        state.segments[0] = replace(sibling, last_dts=5_000_000)
        state.next_dts = 1000
        second_text = await proxy.playlist(token)
        assert second_text is not None
        new_id = _segment_paths(second_text)[-1].rsplit("/", 1)[-1].removesuffix(".ts")
        new_body = await proxy.resource(token, "segment", new_id)
        assert new_body is not None
        new_clear = decrypt(new_body[0], bytes(range(16)), bytes(range(16, 32)))
        assert new_clear is not None
        new_first, _ = timestamps(new_clear)

    assert new_first is not None
    assert new_first >= 5_000_000


@pytest.mark.asyncio
async def test_rebase_retries_pcr_only_segment_before_setting_offset() -> None:
    """A PCR-only fragment must not define the offset of a whole allocation."""
    proxy, token, _ = _proxy()
    rebase_playlist = PLAYLIST.replace(
        "IV=0x1234", "IV=0x101112131415161718191a1b1c1d1e1f"
    )
    first_playlist = rebase_playlist.replace("segment1.ts", "old.ts").replace(
        "segment2.ts?token=SEGTOKEN2", ""
    )
    second_playlist = rebase_playlist.replace("segment1.ts", "new.ts").replace(
        "segment2.ts?token=SEGTOKEN2", ""
    )
    key = bytes(range(16))
    iv = bytes(range(16, 32))
    polls = 0
    new_fetches = 0

    def encrypted(clear: bytes) -> bytes:
        result = encrypt(clear, key, iv)
        assert result is not None
        return result

    async def fake_fetch(
        url: str, **_kwargs: object
    ) -> tuple[bytes, dict[str, str]] | None:
        nonlocal polls, new_fetches
        if url == UPSTREAM:
            polls += 1
            return (first_playlist if polls == 1 else second_playlist).encode(), {}
        if "key.bin" in url:
            return key, {}
        if "old.ts" in url:
            return _encrypted_segment(31.5), {}
        if "new.ts" in url:
            new_fetches += 1
            if new_fetches == 1:
                clear = b"".join(
                    _ts_packet(137520 + index * 3600, None) for index in range(4)
                )
            else:
                clear = b"".join(
                    _ts_packet(137520 + index * 3600, index * 3600)
                    for index in range(4)
                )
            return encrypted(clear), {}
        return None

    with (
        patch.object(proxy, "_fetch", side_effect=fake_fetch),
        patch(
            "custom_components.tuya_project_cloud.stream_proxy.get_url",
            return_value="http://ha.invalid:8123",
        ),
    ):
        first_text = await proxy.playlist(token)
        assert first_text is not None
        old_id = _segment_paths(first_text)[0].rsplit("/", 1)[-1].removesuffix(".ts")
        old_body = await proxy.resource(token, "segment", old_id)
        assert old_body is not None
        old_clear = decrypt(old_body[0], key, iv)
        assert old_clear is not None
        _, old_last = timestamps(old_clear)
        assert old_last is not None
        floor = old_last + 2 * 90000
        proxy._playlist_state[token].next_dts = floor

        proxy.invalidate(token)
        second_text = await proxy.playlist(token)
        assert second_text is not None
        new_id = _segment_paths(second_text)[-1].rsplit("/", 1)[-1].removesuffix(".ts")
        new_body = await proxy.resource(token, "segment", new_id)
        assert new_body is not None
        new_clear = decrypt_segment(new_body[0], key, iv)
        assert new_clear is not None
        new_first, _ = pes_timestamps(new_clear)

    assert new_fetches == 2
    assert new_first is not None
    assert new_first >= floor
    assert new_first - floor < 90000


@pytest.mark.asyncio
async def test_rebase_uses_per_segment_delta_for_mixed_raw_bases() -> None:
    """Segments of one allocation may start at raw 137520 or raw zero."""
    proxy, token, _ = _proxy()
    rebase_playlist = PLAYLIST.replace(
        "IV=0x1234", "IV=0x101112131415161718191a1b1c1d1e1f"
    )
    key = bytes(range(16))
    iv = bytes(range(16, 32))
    floor = 5_000_000

    def encrypted(raw_first: int) -> bytes:
        clear = b"".join(
            _ts_packet(raw_first + index * 3600, raw_first + index * 3600)
            for index in range(4)
        )
        result = encrypt(clear, key, iv)
        assert result is not None
        return result

    async def fake_fetch(
        url: str, **_kwargs: object
    ) -> tuple[bytes, dict[str, str]] | None:
        if url == UPSTREAM:
            return rebase_playlist.encode(), {}
        if "key.bin" in url:
            return key, {}
        if "segment1.ts" in url:
            return encrypted(137520), {}
        if "segment2.ts" in url:
            return encrypted(0), {}
        return None

    with (
        patch.object(proxy, "_fetch", side_effect=fake_fetch),
        patch(
            "custom_components.tuya_project_cloud.stream_proxy.get_url",
            return_value="http://ha.invalid:8123",
        ),
    ):
        text = await proxy.playlist(token)
        assert text is not None
        proxy._playlist_state[token].next_dts = floor
        paths = _segment_paths(text)

        first_body = await proxy.resource(
            token, "segment", paths[0].rsplit("/", 1)[-1].removesuffix(".ts")
        )
        second_body = await proxy.resource(
            token, "segment", paths[-1].rsplit("/", 1)[-1].removesuffix(".ts")
        )

    assert first_body is not None and second_body is not None
    first_clear = decrypt_segment(first_body[0], key, iv)
    second_clear = decrypt_segment(second_body[0], key, iv)
    assert first_clear is not None and second_clear is not None
    first_first, first_last = timestamps(first_clear)
    second_first, second_last = timestamps(second_clear)
    assert first_first is not None and first_last is not None
    assert second_first is not None and second_last is not None
    assert first_first >= floor
    assert second_first > first_last
    assert second_last > second_first


@pytest.mark.asyncio
async def test_rebase_reference_advances_over_unfetched_segments() -> None:
    """A never-fetched segment must still advance the playlist reference."""
    proxy, token, _ = _proxy()
    rebase_playlist = PLAYLIST.replace(
        "IV=0x1234", "IV=0x101112131415161718191a1b1c1d1e1f"
    )
    first_playlist = rebase_playlist.replace("segment1.ts", "old.ts").replace(
        "segment2.ts?token=SEGTOKEN2", ""
    )
    second_playlist = rebase_playlist.replace("segment1.ts", "a.ts").replace(
        "segment2.ts?token=SEGTOKEN2", "b.ts?token=SEGTOKENB"
    )
    polls = 0

    async def fake_fetch(
        url: str, **_kwargs: object
    ) -> tuple[bytes, dict[str, str]] | None:
        nonlocal polls
        if url == UPSTREAM:
            polls += 1
            return (first_playlist if polls == 1 else second_playlist).encode(), {}
        if "key.bin" in url:
            return bytes(range(16)), {}
        if "old.ts" in url:
            return _encrypted_segment(31.5), {}
        return None

    with (
        patch.object(proxy, "_fetch", side_effect=fake_fetch),
        patch(
            "custom_components.tuya_project_cloud.stream_proxy.get_url",
            return_value="http://ha.invalid:8123",
        ),
    ):
        first_text = await proxy.playlist(token)
        assert first_text is not None
        old_id = _segment_paths(first_text)[0].rsplit("/", 1)[-1].removesuffix(".ts")
        assert await proxy.resource(token, "segment", old_id) is not None
        proxy.invalidate(token)
        assert await proxy.playlist(token) is not None
        state = proxy._playlist_state[token]

    references = [item.rebase_reference for item in state.segments]
    assert all(value is not None for value in references)
    values = [value for value in references if value is not None]
    assert values == sorted(values)
    assert values[-1] > values[0]


@pytest.mark.asyncio
async def test_next_dts_wraps_across_33_bits() -> None:
    """A new allocation after the PTS wrap must not reset to the old high value."""
    proxy, token, _ = _proxy()
    segment = _encrypted_segment(((1 << 33) - 2000) / 90000)
    meta = _SegmentMeta(generation=1, key_url="key.bin", iv=bytes(range(16, 32)))

    async def fake_fetch(
        url: str, **_kwargs: object
    ) -> tuple[bytes, dict[str, str]] | None:
        if url == UPSTREAM:
            return PLAYLIST.encode(), {}
        return bytes(range(16)), {}

    with patch.object(proxy, "_fetch", side_effect=fake_fetch):
        await proxy.playlist(token)
        state = proxy._playlist_state[token]
        state.next_dts = 1000
        state.rebased_generation = 0
        _, cacheable, _ = await proxy._rebase_segment(
            token, segment, meta, f"{token}:segment:test"
        )

    assert cacheable
    assert state.next_dts is not None
    assert 0 <= state.next_dts < 100000


@pytest.mark.asyncio
async def test_rebased_segment_bodies_are_bounded() -> None:
    """Bodies expire quickly; expired resources drop their metadata too."""
    proxy, token, _ = _proxy()
    playlist = PLAYLIST.replace("IV=0x1234", "IV=0x101112131415161718191a1b1c1d1e1f")
    segment = _encrypted_segment(31.5)
    fetches = 0

    async def fake_fetch(
        url: str, **_kwargs: object
    ) -> tuple[bytes, dict[str, str]] | None:
        nonlocal fetches
        if url == UPSTREAM:
            return playlist.encode(), {}
        if "key.bin" in url:
            return bytes(range(16)), {}
        if "segment1.ts" in url:
            fetches += 1
            return segment, {}
        return None

    with (
        patch.object(proxy, "_fetch", side_effect=fake_fetch),
        patch(
            "custom_components.tuya_project_cloud.stream_proxy.get_url",
            return_value="http://ha.invalid:8123",
        ),
    ):
        text = await proxy.playlist(token)
        assert text is not None
        resource_id = _segment_paths(text)[0].rsplit("/", 1)[-1].removesuffix(".ts")
        key = f"{token}:segment:{resource_id}"
        # One upstream read is the PMT fingerprint probe during playlist creation.
        assert fetches == 1
        first = await proxy.resource(token, "segment", resource_id)
        second = await proxy.resource(token, "segment", resource_id)
        assert first is not None and second is not None
        assert fetches == 2
        assert second[0] == first[0]

        proxy._resources[key] = replace(
            proxy._resources[key], body_created=time.monotonic() - BODY_TTL - 1
        )
        proxy._prune()
        assert proxy._resources[key].body is None
        await proxy.resource(token, "segment", resource_id)
        assert fetches == 3

        proxy._resources[key] = replace(
            proxy._resources[key], created=time.monotonic() - RESOURCE_TTL - 1
        )
        proxy._prune()
        assert key not in proxy._resources
        assert key not in proxy._segment_meta


@pytest.mark.asyncio
async def test_failed_rebase_is_not_cached() -> None:
    """A segment that could not be rebased must be retried on the next read."""
    proxy, token, _ = _proxy()
    segment = _encrypted_segment(1.5)

    async def fake_fetch(
        url: str, **_kwargs: object
    ) -> tuple[bytes, dict[str, str]] | None:
        if url == UPSTREAM:
            return PLAYLIST.encode(), {}
        if "segment1.ts" in url:
            return segment, {}
        return None

    with (
        patch.object(proxy, "_fetch", side_effect=fake_fetch),
        patch.object(proxy, "_rebase_segment", return_value=(segment, False, True)),
        patch(
            "custom_components.tuya_project_cloud.stream_proxy.get_url",
            return_value="http://ha.invalid:8123",
        ),
    ):
        text = await proxy.playlist(token)
        assert text is not None
        resource_id = _segment_paths(text)[0].rsplit("/", 1)[-1].removesuffix(".ts")
        body = await proxy.resource(token, "segment", resource_id)

    assert body is not None and body[0] == segment
    assert proxy._resources[f"{token}:segment:{resource_id}"].body is None


@pytest.mark.asyncio
async def test_resource_is_not_stored_after_unload() -> None:
    """An in-flight rebase must not resurrect a forgotten token."""
    proxy, token, _ = _proxy()

    async def fake_fetch(
        url: str, **_kwargs: object
    ) -> tuple[bytes, dict[str, str]] | None:
        if url == UPSTREAM:
            return PLAYLIST.encode(), {}
        if "segment1.ts" in url:
            return _segment_body() * 30, {}
        return None

    async def forget_during_rebase(
        current_token: str,
        encrypted: bytes,
        meta: object,
        current_cache_key: str,
    ) -> tuple[bytes, bool, bool]:
        proxy._forget(current_token)
        return encrypted, True, True

    with (
        patch.object(proxy, "_fetch", side_effect=fake_fetch),
        patch.object(proxy, "_rebase_segment", side_effect=forget_during_rebase),
        patch(
            "custom_components.tuya_project_cloud.stream_proxy.get_url",
            return_value="http://ha.invalid:8123",
        ),
        patch(
            "custom_components.tuya_project_cloud.stream_proxy.FORMAT_WAIT_TIMEOUT",
            0.0,
        ),
    ):
        text = await proxy.playlist(token)
        assert text is not None
        resource_id = _segment_paths(text)[0].rsplit("/", 1)[-1].removesuffix(".ts")
        assert await proxy.resource(token, "segment", resource_id) is None

    assert f"{token}:segment:{resource_id}" not in proxy._resources


def _tuya_audio_segment() -> bytes:
    """Return a short TS segment with Tuya's broken-CRC PAT/PMT and audio."""
    pat = bytes.fromhex("00b00d00_01c10000_0001f000_2ab104b2".replace("_", ""))
    pmt = bytes.fromhex(
        "02b01d00_01c10000_e100f000_1be100f0_"
        "000fe101_f0060a04_756e6400_087de877".replace("_", "")
    )

    def psi(pid: int, section: bytes) -> bytes:
        header = bytes((0x47, 0x40 | ((pid >> 8) & 0x1F), pid & 0xFF, 0x10))
        return (
            header
            + b"\x00"
            + section
            + b"\xff" * (188 - len(header) - 1 - len(section))
        )

    return (
        psi(0x0000, pat)
        + psi(0x1000, pmt)
        + b"\x47\x41\x00\x10"
        + b"\xff" * 184
        + b"\x47\x41\x01\x10"
        + b"\xff" * 184
    )


async def _audio_free_resource(
    proxy,
    token,
    *,
    clear_meta: bool,
    iv: bytes | None = None,
    packets: int = 4,
) -> bytes | None:
    """Fetch one encrypted segment through the proxy and return its plaintext."""
    key = b"0123456789abcdef"
    iv = bytes(range(16)) if iv is None else iv
    clear = _tuya_audio_segment()
    if packets > 4:
        clear += b"\x47\x41\x02\x10" + b"\xff" * 184
    padding = (16 - len(clear) % 16) % 16
    encrypted = encrypt_segment(clear + bytes([padding]) * padding, key, iv)
    assert encrypted is not None
    playlist = PLAYLIST.replace("IV=0x1234", f"IV=0x{iv.hex()}")

    async def fake_fetch(
        url: str, **_kwargs: object
    ) -> tuple[bytes, dict[str, str]] | None:
        if url == UPSTREAM:
            return playlist.encode(), {}
        if "key.bin" in url:
            return key, {}
        if "segment1.ts" in url:
            return encrypted, {}
        return None

    with (
        patch.object(proxy, "_fetch", side_effect=fake_fetch),
        patch(
            "custom_components.tuya_project_cloud.stream_proxy.get_url",
            return_value="http://ha.invalid:8123",
        ),
    ):
        text = await proxy.playlist(token)
        assert text is not None
        resource_id = _segment_paths(text)[0].rsplit("/", 1)[-1].removesuffix(".ts")
        if clear_meta:
            proxy._segment_meta.clear()
        fetched = await proxy.resource(token, "segment", resource_id)
    if fetched is None:
        return None
    body, _headers = fetched
    assert len(body) == len(encrypted)
    decrypted = decrypt_segment(body, key, iv)
    assert decrypted is not None
    if padding:
        assert decrypted[-padding:] == bytes([padding]) * padding
    return decrypted[: len(clear)]


@pytest.mark.asyncio
async def test_encrypted_segment_loses_audio_when_rebase_skips_it() -> None:
    """Audio removal must not depend on timestamp rebasing."""
    proxy, token, _ = _proxy()
    proxy._playlist_state[token] = _PlaylistState(rebased_generation=99)
    plain = await _audio_free_resource(proxy, token, clear_meta=False)
    assert plain is not None
    assert b"\x0f\xe1\x01" not in plain
    assert plain[188 * 3 : 188 * 4] == b"\x47\x1f\xff\x10" + b"\xff" * 184


@pytest.mark.asyncio
async def test_encrypted_segment_loses_audio_without_segment_metadata() -> None:
    """The local key line still allows stripping after metadata was pruned."""
    proxy, token, _ = _proxy()
    plain = await _audio_free_resource(proxy, token, clear_meta=True)
    assert plain is not None
    assert b"\x0f\xe1\x01" not in plain
    assert plain[188 * 3 : 188 * 4] == b"\x47\x1f\xff\x10" + b"\xff" * 184


@pytest.mark.asyncio
async def test_encrypted_segment_with_zero_iv_is_stripped() -> None:
    """A zero IV makes the ciphertext start with 0x47; sync must detect it."""
    proxy, token, _ = _proxy()
    plain = await _audio_free_resource(proxy, token, clear_meta=False, iv=b"\x00" * 16)
    assert plain is not None
    assert b"\x0f\xe1\x01" not in plain
    assert plain[188 * 3 : 188 * 4] == b"\x47\x1f\xff\x10" + b"\xff" * 184


@pytest.mark.asyncio
async def test_non_block_aligned_encrypted_segment_is_stripped() -> None:
    """Five TS packets are not AES-block aligned but still lose their audio."""
    proxy, token, _ = _proxy()
    plain = await _audio_free_resource(proxy, token, clear_meta=False, packets=5)
    assert plain is not None
    assert len(plain) == 188 * 5
    assert b"\x0f\xe1\x01" not in plain
    assert plain[188 * 3 : 188 * 4] == b"\x47\x1f\xff\x10" + b"\xff" * 184
    assert plain[188 * 4 :] == b"\x47\x41\x02\x10" + b"\xff" * 184


@pytest.mark.asyncio
async def test_playlist_without_explicit_iv_is_not_rebased() -> None:
    """A guessed IV would break decryption, so no metadata is stored."""
    proxy, token, _ = _proxy()
    playlist = PLAYLIST.replace(",IV=0x1234", "")

    async def fake_fetch(
        url: str, **_kwargs: object
    ) -> tuple[bytes, dict[str, str]] | None:
        if url == UPSTREAM:
            return playlist.encode(), {}
        return None

    with (
        patch.object(proxy, "_fetch", side_effect=fake_fetch),
        patch(
            "custom_components.tuya_project_cloud.stream_proxy.get_url",
            return_value="http://ha.invalid:8123",
        ),
    ):
        assert await proxy.playlist(token) is not None

    assert not proxy._segment_meta
