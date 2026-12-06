"""Security tests for the local HLS proxy."""

from __future__ import annotations

from unittest.mock import AsyncMock, MagicMock, patch

import pytest

from custom_components.tuya_project_cloud.stream_proxy import (
    MAX_REDIRECTS,
    TuyaKeyView,
    TuyaPlaylistView,
    TuyaSegmentView,
    TuyaStreamProxy,
    is_allowed_upstream,
)


@pytest.mark.parametrize(
    "url",
    [
        "https://stream.example.com/live/index.m3u8?signInfo=x",
        "http://cdn.example.com:554/hls/seg.ts",
        "https://8.8.8.8/x",
        "https://upstream.invalid/live",
    ],
)
def test_public_http_urls_are_allowed(url: str) -> None:
    assert is_allowed_upstream(url) is True


@pytest.mark.parametrize(
    "url",
    [
        "file:///etc/passwd",
        "ftp://example.com/x",
        "gopher://example.com/x",
        "javascript:alert(1)",
        "https:///nohost",
        "http://localhost/x",
        "http://LOCALHOST./x",
        "http://printer.local/x",
        "http://router.lan/x",
        "http://nas.home.arpa/x",
        "http://service.internal/x",
        "http://nas/x",
        "https://intranet/live/index.m3u8",
        "http://127.0.0.1:8123/api",
        "http://10.0.0.5/x",
        "http://172.16.1.1/x",
        "http://192.168.1.1/x",
        "http://169.254.169.254/latest/meta-data",
        "http://[::1]/x",
        "http://[fe80::1]/x",
        "http://0.0.0.0/x",
        "http://127.1/x",
        "http://2130706433/x",
        "http://0x7f.1/x",
        "http://0x7f000001/x",
        "http://017700000001/x",
        "http://10.1/x",
        "http://3232235777/x",
        "http://[::ffff:127.0.0.1]/x",
        "http://[::ffff:10.0.0.5]/x",
        "http://[::ffff:169.254.169.254]/x",
        "not a url",
    ],
)
def test_internal_or_non_http_urls_are_refused(url: str) -> None:
    assert is_allowed_upstream(url) is False


def _response(
    body: bytes = b"",
    *,
    status: int = 200,
    headers: dict[str, str] | None = None,
    content_length: int | None = None,
) -> MagicMock:
    response = MagicMock()
    response.status = status
    response.headers = headers or {}
    response.content_length = content_length
    response.read = AsyncMock(return_value=body)
    response.__aenter__ = AsyncMock(return_value=response)
    response.__aexit__ = AsyncMock(return_value=False)
    return response


def _proxy_with(responses: dict[str, MagicMock]) -> tuple[TuyaStreamProxy, list[str]]:
    seen: list[str] = []

    def get(url: str, **kwargs: object) -> MagicMock:
        seen.append(url)
        assert kwargs.get("allow_redirects") is False
        return responses[url]

    session = MagicMock()
    session.get = get
    proxy = TuyaStreamProxy(MagicMock())
    patcher = patch(
        "custom_components.tuya_project_cloud.stream_proxy.async_get_clientsession",
        return_value=session,
    )
    patcher.start()
    return proxy, seen


@pytest.mark.asyncio
async def test_internal_redirect_target_is_never_requested() -> None:
    proxy, seen = _proxy_with(
        {
            "https://cdn.example.com/a": _response(
                status=302, headers={"Location": "http://169.254.169.254/latest"}
            ),
        }
    )
    try:
        assert await proxy._fetch("https://cdn.example.com/a") is None
    finally:
        patch.stopall()
    assert seen == ["https://cdn.example.com/a"]


@pytest.mark.asyncio
async def test_public_redirect_is_followed_and_bounded() -> None:
    responses = {
        "https://cdn.example.com/a": _response(status=302, headers={"Location": "/b"}),
        "https://cdn.example.com/b": _response(b"payload", headers={"X": "1"}),
    }
    proxy, seen = _proxy_with(responses)
    try:
        fetched = await proxy._fetch("https://cdn.example.com/a")
    finally:
        patch.stopall()
    assert fetched is not None and fetched[0] == b"payload"
    assert seen == ["https://cdn.example.com/a", "https://cdn.example.com/b"]

    loop = {
        f"https://cdn.example.com/{i}": _response(
            status=302, headers={"Location": f"/{i + 1}"}
        )
        for i in range(MAX_REDIRECTS + 3)
    }
    proxy, seen = _proxy_with(loop)
    try:
        assert await proxy._fetch("https://cdn.example.com/0") is None
    finally:
        patch.stopall()
    assert len(seen) == MAX_REDIRECTS + 1


@pytest.mark.asyncio
async def test_oversized_bodies_are_refused() -> None:
    proxy, _ = _proxy_with(
        {
            "https://cdn.example.com/declared": _response(b"x", content_length=10_000),
            "https://cdn.example.com/actual": _response(b"y" * 5000),
            "https://cdn.example.com/ok": _response(b"z" * 100),
        }
    )
    try:
        assert (
            await proxy._fetch("https://cdn.example.com/declared", limit=1000) is None
        )
        assert await proxy._fetch("https://cdn.example.com/actual", limit=1000) is None
        ok = await proxy._fetch("https://cdn.example.com/ok", limit=1000)
    finally:
        patch.stopall()
    assert ok is not None and len(ok[0]) == 100


@pytest.mark.asyncio
async def test_internal_upstream_url_is_not_fetched_at_all() -> None:
    proxy, seen = _proxy_with({})
    try:
        assert await proxy._fetch("http://127.0.0.1:8123/api/config") is None
    finally:
        patch.stopall()
    assert seen == []


@pytest.mark.asyncio
async def test_all_proxy_responses_carry_security_headers() -> None:
    proxy = MagicMock()
    proxy.playlist = AsyncMock(return_value="#EXTM3U\n")
    proxy.resource = AsyncMock(side_effect=[(b"seg", {}), (b"key", {}), None])
    expected = {
        "Cache-Control": "no-store",
        "X-Content-Type-Options": "nosniff",
        "Referrer-Policy": "no-referrer",
    }
    playlist = await TuyaPlaylistView(proxy).get(MagicMock(), "tok")
    segment = await TuyaSegmentView(proxy).get(MagicMock(), "tok", "id.ts")
    key = await TuyaKeyView(proxy).get(MagicMock(), "tok", "id.key")
    missing = await TuyaKeyView(proxy).get(MagicMock(), "tok", "id.key")
    for response in (playlist, segment, key, missing):
        for name, value in expected.items():
            assert response.headers[name] == value
    assert missing.status == 404
