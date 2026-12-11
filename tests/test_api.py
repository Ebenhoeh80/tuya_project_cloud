"""Tests for the Tuya OpenAPI client."""

from __future__ import annotations

import asyncio
import hashlib
import hmac
import logging
import time
from unittest.mock import AsyncMock, MagicMock, patch

import pytest

from custom_components.tuya_project_cloud.api import (
    TuyaApiError,
    TuyaAuthenticationError,
    TuyaAuthorizationError,
    TuyaConnectionError,
    TuyaOpenApi,
    TuyaUnsupportedError,
)


def _session() -> MagicMock:
    """Return a mocked aiohttp session."""
    return MagicMock()


def _client(session: MagicMock) -> TuyaOpenApi:
    """Return a client with deterministic credentials."""
    return TuyaOpenApi(session, "client", "secret", "eu")


def _response(status: int = 200, data: dict | None = None) -> MagicMock:
    """Return a mocked aiohttp response context manager."""
    response = MagicMock()
    response.status = status
    response.json = AsyncMock(return_value=data or {"success": True})
    response.__aenter__ = AsyncMock(return_value=response)
    response.__aexit__ = AsyncMock(return_value=None)
    return response


def test_sign_matches_canonical_form() -> None:
    """The signature follows the documented canonical string."""
    client = _client(_session())
    signature = client._sign(
        "GET", "/v1.0/token?grant_type=1", "", "1000", "n", token=None
    )
    body_hash = hashlib.sha256(b"").hexdigest()
    material = f"client1000nGET\n{body_hash}\n\n/v1.0/token?grant_type=1"
    expected = (
        hmac.new(b"secret", material.encode(), hashlib.sha256).hexdigest().upper()
    )
    assert signature == expected


def test_sign_with_token_includes_token() -> None:
    """Business calls include the token in the signature material."""
    client = _client(_session())
    signature = client._sign("GET", "/path", "", "1000", "n", token="tok")
    body_hash = hashlib.sha256(b"").hexdigest()
    material = f"clienttok1000nGET\n{body_hash}\n\n/path"
    expected = (
        hmac.new(b"secret", material.encode(), hashlib.sha256).hexdigest().upper()
    )
    assert signature == expected


def test_unknown_region_raises() -> None:
    """An unknown region is rejected locally."""
    with pytest.raises(ValueError):
        TuyaOpenApi(_session(), "id", "secret", "mars")


@pytest.mark.asyncio
async def test_get_token_and_cache() -> None:
    """Token is fetched once and cached until expiry."""
    session = _session()
    client = _client(session)
    response = MagicMock()
    response.__aenter__ = AsyncMock(return_value=response)
    response.__aexit__ = AsyncMock(return_value=None)
    response.json = AsyncMock(
        return_value={
            "success": True,
            "result": {"access_token": "abc", "expire_time": 7200},
        }
    )
    session.request = MagicMock(return_value=response)
    await client.async_get_token()
    assert client._valid_token()
    assert client._access_token == "abc"


@pytest.mark.asyncio
async def test_get_token_stores_uid_for_mqtt() -> None:
    """The project token carries the uid required by the IPC MQTT hub."""
    client = _client(_session())
    with patch.object(
        client,
        "_request",
        AsyncMock(
            return_value={
                "success": True,
                "result": {"access_token": "abc", "expire_time": 7200, "uid": "user-1"},
            }
        ),
    ):
        await client.async_get_token()
    assert client.uid == "user-1"


@pytest.mark.asyncio
async def test_mqtt_config_uses_project_token_and_topic() -> None:
    """MQTT hub config uses the custom-project endpoint and IPC topics."""
    client = _client(_session())
    client._uid = "user-1"
    request = AsyncMock(
        return_value={"success": True, "result": {"url": "ssl://broker:8883"}}
    )
    with patch.object(client, "_request", request):
        result = await client.async_get_mqtt_config("ipc")
    assert result == {"url": "ssl://broker:8883"}
    method, path = request.await_args.args
    assert method == "POST"
    assert path == "/v1.0/iot-03/open-hub/access-config"
    body = request.await_args.kwargs["body"]
    assert body["uid"] == "user-1"
    assert body["topics"] == "ipc"
    assert body["msg_encrypted_version"] == "2.0"


@pytest.mark.asyncio
async def test_webrtc_config_uses_device_endpoint() -> None:
    """WebRTC configuration is fetched from the documented device endpoint."""
    client = _client(_session())
    request = AsyncMock(return_value={"success": True, "result": {"auth": "token"}})
    with patch.object(client, "_request", request):
        result = await client.async_get_webrtc_config("cam1")
    assert result == {"auth": "token"}
    assert request.await_args.args == ("GET", "/v1.0/devices/cam1/webrtc-configs")


@pytest.mark.asyncio
async def test_mqtt_config_requires_uid() -> None:
    """A token without uid must not produce a malformed MQTT request."""
    client = _client(_session())
    with pytest.raises(TuyaApiError):
        await client.async_get_mqtt_config("ipc")


@pytest.mark.asyncio
async def test_get_token_error() -> None:
    """Missing token raises authentication error."""
    client = _client(_session())
    with (
        patch.object(client, "_request", AsyncMock(return_value={"success": True})),
        pytest.raises(TuyaAuthenticationError),
    ):
        await client.async_get_token()


def _signed_client(responses: list[MagicMock]) -> tuple[TuyaOpenApi, AsyncMock]:
    """Return a client with a valid token and scripted responses."""
    client = _client(MagicMock(request=MagicMock(side_effect=responses)))
    client._access_token = "stale"
    client._expires_at = time.time() + 3600

    async def fresh_token() -> None:
        client._access_token = "fresh"
        client._expires_at = time.time() + 3600

    token_fetch = AsyncMock(side_effect=fresh_token)
    client.async_get_token = token_fetch
    return client, token_fetch


@pytest.mark.asyncio
async def test_sign_rejected_read_is_retried_once_with_fresh_token() -> None:
    """A rejected signature on a read gets one retry with a fresh token."""
    sign_rejected = _response(
        data={"success": False, "code": 1004, "msg": "sign invalid"}
    )
    client, token_fetch = _signed_client(
        [sign_rejected, _response(data={"success": True, "result": {"ok": True}})]
    )
    result = await client._request("GET", "/v1.0/devices/dev1")
    assert result == {"success": True, "result": {"ok": True}}
    assert client._session.request.call_count == 2
    token_fetch.assert_awaited_once()


@pytest.mark.asyncio
async def test_sign_rejected_read_fails_after_one_retry() -> None:
    """A second rejected signature becomes an authentication error."""
    rejected = {"success": False, "code": 1004, "msg": "sign invalid"}
    client, _ = _signed_client([_response(data=rejected), _response(data=rejected)])
    with pytest.raises(TuyaAuthenticationError):
        await client._request("GET", "/v1.0/devices/dev1")
    assert client._session.request.call_count == 2


@pytest.mark.asyncio
async def test_sign_rejected_write_is_never_retried() -> None:
    """A rejected command is raised at once so it can never run twice."""
    rejected = {"success": False, "code": 1004, "msg": "sign invalid"}
    client, _ = _signed_client([_response(data=rejected)])
    with pytest.raises(TuyaAuthenticationError):
        await client._request(
            "POST", "/v1.0/devices/dev1/commands", body={"commands": []}
        )
    assert client._session.request.call_count == 1


@pytest.mark.asyncio
async def test_authorization_error() -> None:
    """Tuya errno 28841105 maps to TuyaAuthorizationError."""
    client = _client(_session())
    error = MagicMock()
    error.status = 200
    error.json = AsyncMock(
        return_value={"success": False, "code": 28841105, "msg": "not authorized"}
    )
    error.__aenter__ = AsyncMock(return_value=error)
    error.__aexit__ = AsyncMock(return_value=None)
    client._session = MagicMock()
    client._session.request = MagicMock(return_value=error)
    with pytest.raises(TuyaAuthorizationError):
        await client.async_get_devices()


@pytest.mark.asyncio
async def test_status_mapping() -> None:
    """Status list is mapped to code -> value."""
    client = _client(_session())
    with patch.object(
        client,
        "_request",
        AsyncMock(
            return_value={
                "result": [
                    {"code": "switch", "value": True},
                    {"code": "battery", "value": 88},
                ]
            }
        ),
    ):
        result = await client.async_get_status("dev1")
    assert result == {"switch": True, "battery": 88}


@pytest.mark.asyncio
async def test_functions_mapping() -> None:
    """Functions are read from result.functions."""
    client = _client(_session())
    with patch.object(
        client,
        "_request",
        AsyncMock(
            return_value={
                "result": {
                    "category": "cz",
                    "functions": [{"code": "switch", "type": "Boolean", "values": {}}],
                }
            }
        ),
    ):
        result = await client.async_get_functions("dev1")
    assert result["switch"].type == "Boolean"


@pytest.mark.asyncio
async def test_functions_normalize_string_values() -> None:
    """Tuya may return values as a JSON string instead of an object."""
    client = _client(_session())
    with patch.object(
        client,
        "_request",
        AsyncMock(
            return_value={
                "result": {
                    "functions": [
                        {
                            "code": "countdown_1",
                            "type": "Integer",
                            "values": '{"min":0,"max":86400,"step":1}',
                        },
                        {
                            "code": "wireless_lowpower",
                            "type": "Integer",
                            "values": "not json",
                        },
                    ]
                }
            }
        ),
    ):
        result = await client.async_get_functions("dev1")
    assert result["countdown_1"].values == {"min": 0, "max": 86400, "step": 1}
    assert result["wireless_lowpower"].values == {}


@pytest.mark.asyncio
async def test_send_command() -> None:
    """Commands are sent with correct payload."""
    client = _client(_session())
    request = AsyncMock(return_value={"success": True})
    with patch.object(client, "_request", request):
        await client.async_send_command("dev1", "switch", True)
    request.assert_awaited_once_with(
        "POST",
        "/v1.0/devices/dev1/commands",
        body={"commands": [{"code": "switch", "value": True}]},
    )


@pytest.mark.parametrize("code", [2003, 2009])
@pytest.mark.asyncio
async def test_unsupported_endpoint_error(code: int) -> None:
    """Errno 2003/2009 maps to TuyaUnsupportedError for IoT Core-only devices."""
    client = _client(_session())
    response = MagicMock()
    response.status = 200
    response.json = AsyncMock(
        return_value={"success": False, "code": code, "msg": "not supported"}
    )
    response.__aenter__ = AsyncMock(return_value=response)
    response.__aexit__ = AsyncMock(return_value=None)
    client._session = MagicMock()
    client._session.request = MagicMock(return_value=response)
    with pytest.raises(TuyaUnsupportedError) as exc:
        await client.async_get_status("dev1")
    assert exc.value.code == code


@pytest.mark.asyncio
async def test_generic_api_error() -> None:
    """Other errors map to the base API error."""
    client = _client(_session())
    response = MagicMock()
    response.status = 400
    response.json = AsyncMock(
        return_value={"success": False, "code": 1234, "msg": "bad"}
    )
    response.__aenter__ = AsyncMock(return_value=response)
    response.__aexit__ = AsyncMock(return_value=None)
    client._session = MagicMock()
    client._session.request = MagicMock(return_value=response)
    with pytest.raises(TuyaApiError):
        await client.async_get_devices()


@pytest.mark.asyncio
async def test_client_error_becomes_connection_error() -> None:
    """aiohttp client errors map to TuyaConnectionError."""
    from aiohttp import ClientError

    client = _client(_session())
    client._session = MagicMock()
    client._session.request = MagicMock(side_effect=ClientError("offline"))
    with pytest.raises(TuyaConnectionError):
        await client.async_get_devices()


@pytest.mark.asyncio
async def test_shadow_mapping() -> None:
    """Thing shadow properties are mapped by code."""
    client = _client(_session())
    request = AsyncMock(
        return_value={
            "result": {
                "properties": [
                    {"code": "x_work_state", "value": "300", "dp_id": 101, "time": 1},
                    {"code": "x_metrics", "value": "{}", "dp_id": 102, "time": 2},
                ]
            }
        }
    )
    with patch.object(client, "_request", request):
        result = await client.async_get_thing_shadow("dev1")
    request.assert_awaited_once_with("GET", "/v2.0/cloud/thing/dev1/shadow/properties")
    assert result["x_work_state"].value == "300"
    assert result["x_work_state"].dp_id == 101


@pytest.mark.asyncio
async def test_stream_allocation() -> None:
    """A short-lived URL is returned without being stored on the client."""
    client = _client(_session())
    request = AsyncMock(
        return_value={"result": {"url": "https://example.invalid/stream.m3u8"}}
    )
    with patch.object(client, "_request", request):
        url = await client.async_allocate_stream("dev1")
    request.assert_awaited_once_with(
        "POST",
        "/v1.0/devices/dev1/stream/actions/allocate",
        body={"type": "hls"},
    )
    assert url.endswith(".m3u8")
    assert not hasattr(client, "_stream_url")


@pytest.mark.asyncio
async def test_stream_allocation_user_fallback_once() -> None:
    """The user endpoint is tried once only after a device-endpoint failure."""
    client = _client(_session())
    client._uid = "user/1"
    request = AsyncMock(
        side_effect=[
            TuyaUnsupportedError("primary failed", code=2009),
            {"result": {"url": "https://example.invalid/fallback.m3u8"}},
        ]
    )
    with patch.object(client, "_request", request):
        url = await client.async_allocate_stream("dev1", "hls", uid="user/1")
    assert url.endswith("fallback.m3u8")
    assert request.await_count == 2
    assert request.await_args_list[0].args[:2] == (
        "POST",
        "/v1.0/devices/dev1/stream/actions/allocate",
    )
    assert request.await_args_list[1].args[:2] == (
        "POST",
        "/v1.0/users/user%2F1/devices/dev1/stream/actions/allocate",
    )


@pytest.mark.asyncio
async def test_stream_fallback_requires_uid() -> None:
    """Without uid there is no user-endpoint fallback and no extra request."""
    client = _client(_session())
    request = AsyncMock(side_effect=TuyaApiError("primary failed"))
    with (
        patch.object(client, "_request", request),
        pytest.raises(TuyaApiError),
    ):
        await client.async_allocate_stream("dev1")
    assert request.await_count == 1


@pytest.mark.asyncio
async def test_stream_fallback_not_used_for_generic_api_error() -> None:
    """Generic, auth and server errors do not trigger the user endpoint fallback."""
    client = _client(_session())
    client._uid = "user1"
    request = AsyncMock(side_effect=TuyaApiError("generic failure", code=1106))
    with patch.object(client, "_request", request), pytest.raises(TuyaApiError):
        await client.async_allocate_stream("dev1")
    assert request.await_count == 1


@pytest.mark.asyncio
async def test_stream_allocation_without_url() -> None:
    """A response without a URL is reported as an API error."""
    client = _client(_session())
    with (
        patch.object(client, "_request", AsyncMock(return_value={"result": {}})),
        pytest.raises(TuyaApiError),
    ):
        await client.async_allocate_stream("dev1")


@pytest.mark.asyncio
async def test_rate_limit_is_connection_error() -> None:
    """HTTP 429 is treated as transient instead of a successful response."""
    client = _client(_session())
    client._session = MagicMock()
    client._session.request = MagicMock(return_value=_response(429))
    with pytest.raises(TuyaConnectionError):
        await client.async_get_devices()


@pytest.mark.asyncio
async def test_device_pagination() -> None:
    """Projects with more than 100 devices are read page by page."""
    client = _client(_session())
    request = AsyncMock(
        side_effect=[
            {
                "result": {
                    "devices": [{"id": "dev1"}],
                    "has_more": True,
                    "last_row_key": "page2",
                }
            },
            {"result": {"devices": [{"id": "dev2"}], "has_more": False}},
        ]
    )
    with patch.object(client, "_request", request):
        devices = await client.async_get_devices()
    assert [device["id"] for device in devices] == ["dev1", "dev2"]
    assert "last_row_key=page2" in request.await_args_list[1].args[1]


@pytest.mark.asyncio
async def test_short_token_lifetime_is_clamped() -> None:
    """A tiny expire_time does not cause a token fetch on every request."""
    client = _client(_session())
    with patch.object(
        client,
        "_request",
        AsyncMock(return_value={"result": {"access_token": "abc", "expire_time": 5}}),
    ):
        await client.async_get_token()
    assert client._expires_at - time.time() >= 89
    assert client._valid_token()


@pytest.mark.asyncio
async def test_concurrent_requests_share_one_token_refresh() -> None:
    """Parallel calls do not trigger a token stampede."""
    client = _client(_session())
    response = _response(200)

    async def _fake_token() -> None:
        client._access_token = "abc"
        client._expires_at = time.time() + 7200

    client.async_get_token = AsyncMock(side_effect=_fake_token)
    client._session = MagicMock()
    client._session.request = MagicMock(return_value=response)
    await asyncio.gather(*(client._request("GET", "/v1.0/test") for _ in range(3)))
    client.async_get_token.assert_awaited_once()


@pytest.mark.asyncio
async def test_refresh_token_stores_rotated_token() -> None:
    """Refresh-token rotation replaces the access and refresh tokens atomically."""
    client = _client(_session())
    client._refresh_token = "old-refresh"
    request = AsyncMock(
        return_value={
            "success": True,
            "result": {
                "access_token": "new-access",
                "refresh_token": "new-refresh",
                "expire_time": 7200,
                "uid": "user-2",
            },
        }
    )
    with patch.object(client, "_request", request):
        await client.async_refresh_token()
    assert client._access_token == "new-access"
    assert client._refresh_token == "new-refresh"
    assert client.uid == "user-2"
    assert request.await_args.args[:2] == ("GET", "/v1.0/token/old-refresh")


@pytest.mark.asyncio
async def test_project_device_fallback_on_empty_associated_list() -> None:
    """The direct project list fills discovery when app-account links are empty."""
    client = _client(_session())
    request = AsyncMock(
        side_effect=[
            {"result": {"devices": [], "has_more": False}},
            {
                "result": {
                    "list": [{"id": "project-dev1"}],
                    "total": 1,
                    "has_more": False,
                }
            },
        ]
    )
    with patch.object(client, "_request", request):
        devices = await client.async_get_devices()
    assert [device["id"] for device in devices] == ["project-dev1"]
    assert request.await_count == 2


@pytest.mark.asyncio
async def test_project_device_fallback_deduplicates_ids() -> None:
    """Direct project pagination never emits duplicate device ids."""
    client = _client(_session())
    request = AsyncMock(
        side_effect=[
            {"result": {"list": [], "has_more": False}},
            {
                "result": {
                    "devices": [{"id": "dev1"}, {"id": "dev1"}],
                    "has_more": False,
                }
            },
        ]
    )
    with patch.object(client, "_request", request):
        devices = await client.async_get_devices()
    assert [device["id"] for device in devices] == ["dev1"]


@pytest.mark.parametrize("code", [1010, 1011])
@pytest.mark.asyncio
async def test_expired_token_response_uses_refresh_once(code: int) -> None:
    """Expired/invalid token codes retry once after a successful refresh."""
    client = _client(_session())
    client._access_token = "old-access"
    client._refresh_token = "refresh"
    client._expires_at = time.time() + 7200

    first = _response(200, {"success": False, "code": code, "msg": "invalid token"})
    success = _response(200, {"success": True, "result": {"ok": True}})
    client._session = MagicMock()
    client._session.request = MagicMock(side_effect=[first, success])

    async def _mock_refresh(*, force: bool = True) -> None:
        client._access_token = "new-access"
        client._expires_at = time.time() + 7200

    client.async_refresh_token = AsyncMock(side_effect=_mock_refresh)

    result = await client._request("GET", "/v1.0/test")

    assert result == {"success": True, "result": {"ok": True}}
    client.async_refresh_token.assert_awaited_once()


@pytest.mark.asyncio
async def test_retry_after_is_parsed_and_bounded() -> None:
    """Retry-After seconds are exposed without allowing an unbounded sleep."""
    response_headers = MagicMock()
    response_headers.get.return_value = "45"
    assert 45.0 == __import__(
        "custom_components.tuya_project_cloud.api", fromlist=["_retry_after"]
    )._retry_after(response_headers)

    response_headers.get.return_value = "9999"
    assert 60.0 == __import__(
        "custom_components.tuya_project_cloud.api", fromlist=["_retry_after"]
    )._retry_after(response_headers)


@pytest.mark.asyncio
async def test_429_retries_once_before_connection_error() -> None:
    """HTTP 429 is retried once with the server delay, not retried forever."""
    client = _client(_session())
    client._access_token = "abc"
    client._expires_at = time.time() + 7200

    limited = _response(429)
    limited.headers = {"Retry-After": "0"}
    success = _response(200, {"success": True, "result": {"ok": True}})
    client._session = MagicMock()
    client._session.request = MagicMock(side_effect=[limited, success])

    result = await client._request("GET", "/v1.0/test")
    assert result == {"success": True, "result": {"ok": True}}
    assert client._session.request.call_count == 2


@pytest.mark.asyncio
async def test_http_5xx_retries_once_then_connection_error() -> None:
    """A 5xx response retries once and never retries forever."""
    client = _client(_session())
    client._access_token = "abc"
    client._expires_at = time.time() + 7200
    client._session = MagicMock()
    client._session.request = MagicMock(side_effect=[_response(500), _response(500)])
    with pytest.raises(TuyaConnectionError):
        await client._request("GET", "/v1.0/test")
    assert client._session.request.call_count == 2


@pytest.mark.asyncio
async def test_device_pagination_accepts_list_and_devices() -> None:
    """Both documented device-list response shapes are mapped safely."""
    client = _client(_session())
    request = AsyncMock(
        side_effect=[
            {
                "result": {
                    "list": [{"id": "dev1"}],
                    "has_more": True,
                    "last_row_key": "next",
                }
            },
            {"result": {"devices": [{"id": "dev2"}], "has_more": False}},
        ]
    )
    with patch.object(client, "_request", request):
        devices = await client.async_get_devices()
    assert [device["id"] for device in devices] == ["dev1", "dev2"]


@pytest.mark.asyncio
async def test_associated_pagination_cap_is_logged(
    caplog: pytest.LogCaptureFixture,
) -> None:
    """Stopping at the page cap is logged without cursors or device IDs."""
    client = _client(_session())
    request = AsyncMock(
        side_effect=[
            {
                "result": {
                    "devices": [{"id": f"dev{page}"}],
                    "has_more": True,
                    "last_row_key": f"cursor{page}",
                }
            }
            for page in range(20)
        ]
    )
    with caplog.at_level(logging.WARNING), patch.object(client, "_request", request):
        devices = await client.async_get_devices()
    assert len(devices) == 20
    assert request.await_count == 20
    assert "Associated-user device list exceeds 20 pages" in caplog.text
    assert "cursor" not in caplog.text


@pytest.mark.asyncio
async def test_project_pagination_cap_is_logged(
    caplog: pytest.LogCaptureFixture,
) -> None:
    """The direct-project fallback reports its own page cap."""
    client = _client(_session())
    request = AsyncMock(
        side_effect=[{"result": {"devices": [], "has_more": False}}]
        + [
            {"result": {"list": [{"id": f"dev{page}"}], "has_more": True}}
            for page in range(20)
        ]
    )
    with caplog.at_level(logging.WARNING), patch.object(client, "_request", request):
        devices = await client.async_get_devices()
    assert len(devices) == 20
    assert request.await_count == 21
    assert "Project device list exceeds 20 pages" in caplog.text


@pytest.mark.asyncio
async def test_complete_pagination_is_not_logged_as_truncated(
    caplog: pytest.LogCaptureFixture,
) -> None:
    """A list that ends within the page cap produces no warning."""
    client = _client(_session())
    request = AsyncMock(
        side_effect=[
            {
                "result": {
                    "devices": [{"id": "dev1"}],
                    "has_more": True,
                    "last_row_key": "n",
                }
            },
            {"result": {"devices": [{"id": "dev2"}], "has_more": False}},
        ]
    )
    with caplog.at_level(logging.WARNING), patch.object(client, "_request", request):
        await client.async_get_devices()
    assert "exceeds 20 pages" not in caplog.text


@pytest.mark.asyncio
@pytest.mark.parametrize(
    ("method", "payload"),
    [
        ("async_get_status", {"result": None}),
        ("async_get_status", {"result": {"switch": True}}),
        ("async_get_functions", {"result": None}),
        ("async_get_functions", {"result": {"functions": "switch"}}),
        ("async_get_specifications", {"result": {"functions": [], "status": "x"}}),
        ("async_get_thing_shadow", {"result": {"properties": {"code": "x"}}}),
    ],
)
async def test_malformed_payload_is_an_api_error(method: str, payload: dict) -> None:
    """A payload of the wrong shape is reported as a clear API error."""
    client = _client(_session())
    with (
        patch.object(client, "_request", AsyncMock(return_value=payload)),
        pytest.raises(TuyaApiError, match="malformed"),
    ):
        await getattr(client, method)("dev1")


@pytest.mark.asyncio
async def test_null_lists_are_treated_as_empty() -> None:
    """Explicit null lists mean no entries, not a crash."""
    client = _client(_session())
    with patch.object(
        client,
        "_request",
        AsyncMock(return_value={"result": {"functions": None, "status": None}}),
    ):
        assert await client.async_get_specifications("dev1") == {}
    with patch.object(
        client, "_request", AsyncMock(return_value={"result": {"properties": None}})
    ):
        assert await client.async_get_thing_shadow("dev1") == {}
