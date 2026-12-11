"""Async client for the Tuya OpenAPI using a cloud project token only."""

from __future__ import annotations

import asyncio
import hashlib
import hmac
import json
import logging
import time
import uuid
from dataclasses import dataclass, field
from datetime import UTC, datetime
from email.utils import parsedate_to_datetime
from typing import Any
from urllib.parse import quote

from aiohttp import ClientError, ClientSession, ClientTimeout

from .const import (
    ENDPOINT_ASSOCIATED_DEVICES,
    ENDPOINT_DEVICE_COMMANDS,
    ENDPOINT_DEVICE_FUNCTIONS,
    ENDPOINT_DEVICE_SPECIFICATIONS,
    ENDPOINT_DEVICE_STATUS,
    ENDPOINT_MQTT_CONFIG,
    ENDPOINT_PROJECT_DEVICES,
    ENDPOINT_STREAM_ALLOCATE,
    ENDPOINT_THING_SHADOW,
    ENDPOINT_THING_SHADOW_ISSUE,
    ENDPOINT_TOKEN,
    ENDPOINT_TOKEN_REFRESH,
    ENDPOINT_USER_STREAM_ALLOCATE,
    ENDPOINT_WEBRTC_CONFIG,
    ERR_ACCESS_TOKEN_EXPIRED,
    ERR_API_NOT_AUTHORIZED,
    ERR_DEVICE_NOT_SUPPORTED,
    ERR_FUNCTION_NOT_SUPPORTED,
    ERR_NO_PERMISSION,
    ERR_SIGN_INVALID,
    ERR_TOKEN_INVALID,
    REGIONS,
)

EMPTY_BODY_HASH = "e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855"

_LOGGER = logging.getLogger(__name__)


def _function_values(raw: Any) -> dict[str, Any]:
    """Normalize Tuya function values, which may be a JSON-encoded string."""
    if isinstance(raw, dict):
        return raw
    if isinstance(raw, str):
        try:
            parsed = json.loads(raw)
        except ValueError:
            return {}
        return parsed if isinstance(parsed, dict) else {}
    return {}


class TuyaApiError(Exception):
    """Base exception for Tuya OpenAPI errors."""

    def __init__(self, message: str, *, code: int | str | None = None) -> None:
        super().__init__(message)
        self.code = code


class TuyaAuthenticationError(TuyaApiError):
    """Invalid credentials, signature or token."""


class TuyaAuthorizationError(TuyaApiError):
    """The project is not authorized for the requested API or command."""


class TuyaUnsupportedError(TuyaApiError):
    """The device does not expose this legacy endpoint (IoT Core-only device)."""


class TuyaConnectionError(TuyaApiError):
    """Transient network or server error."""

    def __init__(self, message: str, *, retry_after: float | None = None) -> None:
        """Initialize the error with an optional server-suggested retry delay."""
        super().__init__(message)
        self.retry_after = retry_after


@dataclass(slots=True)
class TuyaFunction:
    """A single DPS function or status definition."""

    code: str
    type: str = ""
    values: dict[str, Any] = field(default_factory=dict)
    is_status_spec: bool = False


@dataclass(slots=True)
class TuyaShadowProperty:
    """A single property from the IoT Core thing shadow."""

    code: str
    value: Any = None
    dp_id: int | None = None
    time: int | None = None


@dataclass(slots=True)
class TuyaDevice:
    """A cloud device visible to the project."""

    id: str
    name: str
    category: str
    product_id: str
    product_name: str = ""
    online: bool = False
    last_update_success: bool = True
    uid: str = ""
    owner_id: str = ""
    status: dict[str, Any] = field(default_factory=dict)
    functions: dict[str, TuyaFunction] = field(default_factory=dict)
    specifications: dict[str, TuyaFunction] = field(default_factory=dict)
    shadow: dict[str, TuyaShadowProperty] = field(default_factory=dict)
    shadow_last_update_success: bool = True


class TuyaOpenApi:
    """Minimal async Tuya OpenAPI client with HMAC-SHA256 signing."""

    def __init__(
        self,
        session: ClientSession,
        access_id: str,
        access_secret: str,
        region: str,
    ) -> None:
        """Initialize the client. Credentials stay in memory only."""
        if region not in REGIONS:
            raise ValueError(f"Unknown region: {region}")
        self._session = session
        self._access_id = access_id
        self._secret = access_secret.encode("utf-8")
        self._base_url = REGIONS[region].rstrip("/")
        self._access_token: str | None = None
        self._refresh_token: str | None = None
        self._expires_at = 0.0
        self._token_lock = asyncio.Lock()
        self._uid: str | None = None

    def _sign(
        self,
        method: str,
        path: str,
        body: str,
        timestamp: str,
        nonce: str,
        *,
        token: str | None = None,
    ) -> str:
        """Build the canonical HMAC-SHA256 signature."""
        body_hash = (
            EMPTY_BODY_HASH
            if not body
            else hashlib.sha256(body.encode("utf-8")).hexdigest()
        )
        string_to_sign = f"{method}\n{body_hash}\n\n{path}"
        material = (
            f"{self._access_id}{token}{timestamp}{nonce}{string_to_sign}"
            if token
            else f"{self._access_id}{timestamp}{nonce}{string_to_sign}"
        )
        return (
            hmac.new(self._secret, material.encode("utf-8"), hashlib.sha256)
            .hexdigest()
            .upper()
        )

    async def _request(
        self,
        method: str,
        path: str,
        *,
        body: dict[str, Any] | None = None,
        authenticated: bool = True,
        _auth_retry: bool = False,
        _rate_retry: bool = False,
        _server_retry: bool = False,
    ) -> dict[str, Any]:
        """Perform a signed request and return the decoded response."""
        if authenticated and not self._valid_token():
            # Concurrent platform/service calls must not fetch multiple tokens.
            async with self._token_lock:
                if not self._valid_token():
                    await self.async_get_token()

        payload = "" if body is None else _json_dumps(body)
        timestamp = str(int(time.time() * 1000))
        nonce = _nonce()
        token = self._access_token if authenticated else None
        signature = self._sign(method, path, payload, timestamp, nonce, token=token)
        headers = {
            "client_id": self._access_id,
            "sign": signature,
            "sign_method": "HMAC-SHA256",
            "t": timestamp,
            "nonce": nonce,
        }
        if token:
            headers["access_token"] = token
        if body is not None:
            headers["Content-Type"] = "application/json"

        try:
            async with self._session.request(
                method,
                f"{self._base_url}{path}",
                headers=headers,
                data=payload if body is not None else None,
                timeout=ClientTimeout(total=20),
            ) as response:
                data = await response.json(content_type=None)
        except (ClientError, TimeoutError, OSError) as err:
            raise TuyaConnectionError("Cannot reach Tuya OpenAPI") from err
        except ValueError as err:
            raise TuyaApiError("Invalid JSON from Tuya OpenAPI") from err

        if not isinstance(data, dict):
            raise TuyaApiError("Unexpected response from Tuya OpenAPI")

        status = response.status if isinstance(response.status, int) else 200
        if status in (401, 403):
            self._access_token = None
            self._expires_at = 0.0
            if authenticated and not _auth_retry and self._refresh_token:
                await self.async_refresh_token(force=False)
                return await self._request(
                    method,
                    path,
                    body=body,
                    authenticated=True,
                    _auth_retry=True,
                )
            raise TuyaAuthenticationError("Tuya request was rejected")
        if status == 429:
            retry_after = _retry_after(response.headers)
            if not _rate_retry:
                await asyncio.sleep(retry_after if retry_after is not None else 1.0)
                return await self._request(
                    method,
                    path,
                    body=body,
                    authenticated=authenticated,
                    _auth_retry=_auth_retry,
                    _rate_retry=True,
                    _server_retry=_server_retry,
                )
            raise TuyaConnectionError(
                f"Tuya Cloud returned HTTP {status}", retry_after=retry_after
            )
        if status >= 500:
            if not _server_retry:
                return await self._request(
                    method,
                    path,
                    body=body,
                    authenticated=authenticated,
                    _auth_retry=_auth_retry,
                    _rate_retry=_rate_retry,
                    _server_retry=True,
                )
            raise TuyaConnectionError(f"Tuya Cloud returned HTTP {status}")
        if status >= 400:
            raise TuyaApiError(f"Tuya Cloud returned HTTP {status}", code=status)

        if data.get("success") is False:
            code = data.get("code")
            message = str(data.get("msg", "Tuya API error"))
            if code == ERR_API_NOT_AUTHORIZED:
                raise TuyaAuthorizationError(message, code=code)
            if code == ERR_NO_PERMISSION:
                raise TuyaAuthorizationError(message, code=code)
            if code in (ERR_FUNCTION_NOT_SUPPORTED, ERR_DEVICE_NOT_SUPPORTED):
                raise TuyaUnsupportedError(message, code=code)
            if code in (ERR_TOKEN_INVALID, ERR_ACCESS_TOKEN_EXPIRED):
                self._access_token = None
                self._expires_at = 0.0
                if authenticated and not _auth_retry and self._refresh_token:
                    await self.async_refresh_token(force=False)
                    return await self._request(
                        method,
                        path,
                        body=body,
                        authenticated=True,
                        _auth_retry=True,
                    )
                raise TuyaAuthenticationError(message)
            sign_rejected = ERR_SIGN_INVALID in message.lower() or code in (1004, 1005)
            if sign_rejected and method == "GET" and not _auth_retry:
                # A short outage can leave a stale token or clock. Reads are safe
                # to repeat; writes are never retried, so a command runs at most once.
                self._access_token = None
                self._expires_at = 0.0
                return await self._request(
                    method,
                    path,
                    body=body,
                    authenticated=authenticated,
                    _auth_retry=True,
                    _rate_retry=_rate_retry,
                    _server_retry=_server_retry,
                )
            if sign_rejected:
                raise TuyaAuthenticationError(message)
            if status in (401, 403):
                raise TuyaAuthenticationError(message)
            raise TuyaApiError(message)

        return data

    def _valid_token(self) -> bool:
        """Return True when a token is present and not close to expiry."""
        return bool(self._access_token) and time.time() < self._expires_at - 60

    async def async_get_token(self) -> None:
        """Fetch a project token using grant_type=1 (no app user login)."""
        data = await self._request(
            "GET", f"{ENDPOINT_TOKEN}?grant_type=1", authenticated=False
        )
        result = data.get("result", data)
        token = result.get("access_token")
        if not token:
            raise TuyaAuthenticationError("Tuya token response missing access_token")
        self._access_token = str(token)
        uid = result.get("uid")
        self._uid = str(uid) if uid is not None else None
        try:
            expire = int(result.get("expire_time", 7200))
        except (TypeError, ValueError):
            expire = 7200
        refresh_token = result.get("refresh_token")
        self._refresh_token = str(refresh_token) if refresh_token else None
        # Keep a usable window even when Tuya reports a very short lifetime.
        self._expires_at = time.time() + max(expire, 90)

    async def async_refresh_token(self, *, force: bool = True) -> None:
        """Rotate the access token once when a refresh is actually required."""
        if not self._refresh_token:
            raise TuyaAuthenticationError("Tuya refresh token is missing")
        async with self._token_lock:
            if not force and self._valid_token():
                return
            path = ENDPOINT_TOKEN_REFRESH.format(
                refresh_token=quote(self._refresh_token, safe="")
            )
            data = await self._request("GET", path, authenticated=False)
            result = data.get("result", data)
            if not isinstance(result, dict):
                raise TuyaAuthenticationError(
                    "Tuya refresh-token response missing result"
                )
            token = result.get("access_token")
            if not token:
                raise TuyaAuthenticationError(
                    "Tuya refresh-token response missing access_token"
                )
            self._access_token = str(token)
            refresh_token = result.get("refresh_token")
            self._refresh_token = (
                str(refresh_token) if refresh_token else self._refresh_token
            )
            uid = result.get("uid")
            if uid is not None:
                self._uid = str(uid)
            try:
                expire = int(result.get("expire_time", 7200))
            except (TypeError, ValueError):
                expire = 7200
            self._expires_at = time.time() + max(expire, 90)

    async def async_get_devices(self) -> list[dict[str, Any]]:
        """Return project devices, preferring app-account links with direct fallback."""
        associated: list[dict[str, Any]] = []
        associated_error: Exception | None = None
        last_row_key: str | None = None
        try:
            for _ in range(20):
                path = f"{ENDPOINT_ASSOCIATED_DEVICES}?size=100"
                if last_row_key:
                    path += f"&last_row_key={quote(last_row_key, safe='')}"
                data = await self._request("GET", path)
                result = data.get("result", {})
                if not isinstance(result, dict):
                    break
                raw_devices = result.get("devices")
                if not isinstance(raw_devices, list) and isinstance(
                    result.get("list"), list
                ):
                    raw_devices = result.get("list")
                if not isinstance(raw_devices, list):
                    raw_devices = []
                associated.extend(
                    item for item in raw_devices if isinstance(item, dict)
                )
                has_more = str(result.get("has_more", False)).lower() == "true"
                next_key = result.get("last_row_key")
                if not has_more or not next_key or str(next_key) == last_row_key:
                    break
                last_row_key = str(next_key)
            else:
                _LOGGER.warning(
                    "Associated-user device list exceeds 20 pages; further devices are not read"
                )
        except (TuyaApiError, TuyaConnectionError) as err:
            associated_error = err

        if associated:
            return associated

        project_devices: list[dict[str, Any]] = []
        project_error: Exception | None = None
        try:
            for page in range(1, 21):
                path = f"{ENDPOINT_PROJECT_DEVICES}?page_no={page}&page_size=100"
                data = await self._request("GET", path)
                result = data.get("result", {})
                if not isinstance(result, dict):
                    break
                raw_devices = result.get("list")
                if not isinstance(raw_devices, list):
                    raw_devices = result.get("devices")
                if not isinstance(raw_devices, list):
                    raw_devices = []
                project_devices.extend(
                    item for item in raw_devices if isinstance(item, dict)
                )
                total = result.get("total")
                has_more = str(result.get("has_more", False)).lower() == "true"
                if not has_more:
                    if isinstance(total, int) and page * 100 < total:
                        continue
                    break
            else:
                _LOGGER.warning(
                    "Project device list exceeds 20 pages; further devices are not read"
                )
        except (TuyaApiError, TuyaConnectionError) as err:
            project_error = err

        if project_devices:
            deduplicated: dict[str, dict[str, Any]] = {}
            for device in project_devices:
                device_id = device.get("id")
                if isinstance(device_id, str) and device_id:
                    deduplicated[device_id] = device
            return list(deduplicated.values())

        if project_error is not None:
            raise project_error
        if associated_error is not None:
            raise associated_error

        return []

    async def async_get_status(self, device_id: str) -> dict[str, Any]:
        """Return the current DPS status as code -> value."""
        path = ENDPOINT_DEVICE_STATUS.format(device_id=device_id)
        data = await self._request("GET", path)
        result = data.get("result", [])
        if not isinstance(result, list):
            raise TuyaApiError("Tuya status response is malformed")
        return {
            item["code"]: item.get("value")
            for item in result
            if isinstance(item, dict) and "code" in item
        }

    async def async_get_functions(self, device_id: str) -> dict[str, TuyaFunction]:
        """Return writable function codes for a device."""
        path = ENDPOINT_DEVICE_FUNCTIONS.format(device_id=device_id)
        data = await self._request("GET", path)
        result = data.get("result", {})
        if not isinstance(result, dict):
            raise TuyaApiError("Tuya functions response is malformed")
        functions = result.get("functions") or []
        if not isinstance(functions, list):
            raise TuyaApiError("Tuya functions response is malformed")
        return {
            item["code"]: TuyaFunction(
                code=item["code"],
                type=item.get("type", ""),
                values=_function_values(item.get("values", {})),
            )
            for item in functions
            if isinstance(item, dict) and "code" in item
        }

    async def async_get_specifications(self, device_id: str) -> dict[str, TuyaFunction]:
        """Return the full DPS specification for a device."""
        path = ENDPOINT_DEVICE_SPECIFICATIONS.format(device_id=device_id)
        data = await self._request("GET", path)
        result = data.get("result", {})
        if not isinstance(result, dict):
            raise TuyaApiError("Tuya specifications response is malformed")
        definitions = {}
        for key in ("functions", "status"):
            items = result.get(key) or []
            if not isinstance(items, list):
                raise TuyaApiError("Tuya specifications response is malformed")
            for item in items:
                if isinstance(item, dict) and "code" in item:
                    definitions[item["code"]] = TuyaFunction(
                        code=item["code"],
                        type=item.get("type", ""),
                        values=_function_values(item.get("values", {})),
                        is_status_spec=(key == "status"),
                    )
        return definitions

    async def async_send_command(self, device_id: str, code: str, value: Any) -> None:
        """Send a single DPS command to a device."""
        path = ENDPOINT_DEVICE_COMMANDS.format(device_id=device_id)
        await self._request(
            "POST", path, body={"commands": [{"code": code, "value": value}]}
        )

    async def async_get_thing_shadow(
        self, device_id: str
    ) -> dict[str, TuyaShadowProperty]:
        """Return IoT Core thing shadow properties as code -> property."""
        path = ENDPOINT_THING_SHADOW.format(device_id=device_id)
        data = await self._request("GET", path)
        result = data.get("result", {})
        if not isinstance(result, dict):
            raise TuyaApiError("Tuya shadow response is malformed")
        properties = result.get("properties") or []
        if not isinstance(properties, list):
            raise TuyaApiError("Tuya shadow response is malformed")
        return {
            item["code"]: TuyaShadowProperty(
                code=item["code"],
                value=item.get("value"),
                dp_id=item.get("dp_id"),
                time=item.get("time"),
            )
            for item in properties
            if isinstance(item, dict) and "code" in item
        }

    async def async_issue_shadow_property(
        self, device_id: str, code: str, value: Any
    ) -> None:
        """Send one thing-shadow property to the device immediately.

        Tuya expects ``properties`` as a JSON string inside the JSON body. A
        success only means the cloud accepted the request; callers must read
        the shadow back to learn what the device really applied.
        """
        path = ENDPOINT_THING_SHADOW_ISSUE.format(device_id=device_id)
        await self._request(
            "POST",
            path,
            body={"properties": _json_dumps({code: value})},
        )

    async def async_allocate_stream(
        self,
        device_id: str,
        stream_type: str = "hls",
        uid: str | None = None,
    ) -> str:
        """Allocate a short-lived signed stream URL without storing it.

        The established device endpoint remains the primary path. Only if it
        raises is the user endpoint tried once, and only when a UID is available.
        """
        primary_path = ENDPOINT_STREAM_ALLOCATE.format(device_id=device_id)
        try:
            data = await self._request("POST", primary_path, body={"type": stream_type})
            result = data.get("result", {})
            url = result.get("url") if isinstance(result, dict) else None
            if not url:
                raise TuyaApiError("Tuya stream allocation returned no URL")
            return str(url)
        except (TuyaUnsupportedError, TuyaApiError) as primary_error:
            allowed_fallback = isinstance(primary_error, TuyaUnsupportedError) or (
                getattr(primary_error, "code", None) in (404,)
            )
            effective_uid = uid if uid is not None else self._uid
            if not allowed_fallback or not effective_uid:
                raise
            fallback_path = ENDPOINT_USER_STREAM_ALLOCATE.format(
                uid=quote(str(effective_uid), safe=""),
                device_id=quote(str(device_id), safe=""),
            )
            data = await self._request(
                "POST", fallback_path, body={"type": stream_type}
            )
            result = data.get("result", {})
            url = result.get("url") if isinstance(result, dict) else None
            if not url:
                raise TuyaApiError("Tuya stream allocation returned no URL")
            return str(url)

    @property
    def uid(self) -> str | None:
        """Return the project token's user id needed by the MQTT hub."""
        return self._uid

    async def async_get_mqtt_config(self, topics: str) -> dict[str, Any]:
        """Return a short-lived IPC MQTT hub configuration for this project."""
        if not self._uid:
            raise TuyaApiError("Tuya token response did not contain a user id")
        # Tuya routes IPC downlink messages only to hubs opened with the SDK
        # link-id prefix used by its own app SDK.
        body = {
            "uid": self._uid,
            "link_id": f"tuya-iot-app-sdk-python.{uuid.uuid1()}",
            "link_type": "mqtt",
            "topics": topics,
            "msg_encrypted_version": "2.0",
        }
        data = await self._request("POST", ENDPOINT_MQTT_CONFIG, body=body)
        result = data.get("result")
        if not isinstance(result, dict):
            raise TuyaApiError("Tuya MQTT configuration returned no result")
        return result

    async def async_get_webrtc_config(self, device_id: str) -> dict[str, Any]:
        """Return the camera's cloud WebRTC configuration without logging it."""
        path = ENDPOINT_WEBRTC_CONFIG.format(device_id=device_id)
        data = await self._request("GET", path)
        result = data.get("result")
        if not isinstance(result, dict):
            raise TuyaApiError("Tuya WebRTC configuration returned no result")
        return result

    async def async_validate(self) -> None:
        """Validate credentials by fetching a token and the device list."""
        await self.async_get_token()
        await self.async_get_devices()


def _retry_after(headers: Any) -> float | None:
    """Parse Retry-After as seconds or an HTTP date, bounded to avoid blocking."""
    if headers is None:
        return None
    try:
        raw = headers.get("Retry-After")
    except (AttributeError, TypeError):
        raw = None
    if raw is None:
        return None
    raw = str(raw).strip()
    try:
        seconds = float(raw)
        return min(max(seconds, 0.0), 60.0)
    except ValueError:
        try:
            parsed = parsedate_to_datetime(raw)
            if parsed.tzinfo is None:
                parsed = parsed.replace(tzinfo=UTC)
            return min(max((parsed - datetime.now(UTC)).total_seconds(), 0.0), 60.0)
        except (TypeError, ValueError, OverflowError):
            return None


def _nonce() -> str:
    """Return a random nonce for the signed request."""
    return uuid.uuid4().hex


def _json_dumps(value: dict[str, Any]) -> str:
    """Serialize JSON compactly without external dependencies."""
    return json.dumps(value, separators=(",", ":"), ensure_ascii=False)
