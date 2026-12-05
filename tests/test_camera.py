"""Tests for the camera platform."""

from __future__ import annotations

import asyncio
import json
import logging
from pathlib import Path
from unittest.mock import AsyncMock, MagicMock, call, patch

import pytest
from homeassistant.components.camera import CameraEntityFeature
from homeassistant.components.camera.const import DATA_CAMERA_PREFS, StreamType

from custom_components.tuya_project_cloud.api import TuyaApiError, TuyaDevice
from custom_components.tuya_project_cloud.camera import (
    PROACTIVE_SOURCE_RENEWAL_INTERVAL,
    STREAM_TYPE_PRIMARY,
    TuyaCamera,
)
from custom_components.tuya_project_cloud.camera import (
    async_setup_entry as camera_setup,
)
from custom_components.tuya_project_cloud.stream_proxy import PLAYLIST_PATH

DIRECT_URL = "rtsp://example.invalid:554/live"
FALLBACK_URL = "https://example.invalid/live.m3u8"


@pytest.fixture(autouse=True)
def _no_real_renewal_timers() -> None:
    """Keep proactive timers out of unit tests unless a test inspects them."""
    with patch(
        "custom_components.tuya_project_cloud.camera.async_call_later",
        return_value=MagicMock(),
    ):
        yield


def _entry(
    *,
    online: bool = True,
    enabled: bool = True,
    refreshed: bool = True,
    dps_codes: tuple[str, ...] = (),
) -> MagicMock:
    """Return an entry with one mocked camera device."""
    device = TuyaDevice(
        id="cam1",
        name="Door viewer",
        category="sp",
        product_id="p1",
        online=online,
        last_update_success=refreshed,
        status={code: True for code in dps_codes},
    )
    coordinator = MagicMock()
    coordinator.data = {"cam1": device}
    coordinator.client.async_allocate_stream = AsyncMock(return_value=DIRECT_URL)
    entry = MagicMock()
    entry.runtime_data = coordinator
    entry.options = {"enable_camera": enabled}
    return entry


async def _setup_camera(entry: MagicMock) -> MagicMock:
    """Set up the platform and return the single camera entity."""
    hass = MagicMock()
    hass.data = {}
    added: list = []
    await camera_setup(hass, entry, lambda entities: added.extend(entities))
    assert len(added) == 1
    return added[0]


@pytest.mark.asyncio
@pytest.mark.parametrize("category", ["sp", "sp_wnq", "jtmspro", "videolock", "jtmsbh"])
async def test_xtend_camera_categories_create_camera(category: str) -> None:
    """Xtend Tuya's camera categories are detected additively."""
    entry = _entry()
    entry.runtime_data.data["cam1"].category = category
    hass = MagicMock()
    hass.data = {}
    added: list = []
    await camera_setup(hass, entry, lambda entities: added.extend(entities))
    assert len(added) == 1


@pytest.mark.asyncio
async def test_camera_appears_after_startup() -> None:
    """A device that gains camera DPS later gets one additive camera entity."""
    entry = _entry()
    device = entry.runtime_data.data["cam1"]
    device.category = "other"
    device.status = {}
    hass = MagicMock()
    hass.data = {}
    added: list = []

    await camera_setup(hass, entry, lambda entities: added.extend(entities))
    assert added == []

    device.category = "sp"
    listener = entry.runtime_data.async_add_listener.call_args.args[0]
    listener()
    assert [entity.unique_id for entity in added] == ["cam1_live"]

    listener()
    assert len(added) == 1


@pytest.mark.asyncio
@pytest.mark.parametrize(
    "code",
    [
        "record_mode",
        "ipc_work_mode",
        "photo_again",
        "movement_detect_pic",
        "video_request_realtime",
        "basic_nightvision",
    ],
)
async def test_xtend_camera_dps_codes_create_camera(code: str) -> None:
    """A generic category with an IPC DPS code still creates a camera."""
    entry = _entry()
    device = entry.runtime_data.data["cam1"]
    device.category = "other"
    device.status = {code: True}
    hass = MagicMock()
    hass.data = {}
    added: list = []
    await camera_setup(hass, entry, lambda entities: added.extend(entities))
    assert len(added) == 1


@pytest.mark.asyncio
async def test_unrelated_device_does_not_create_camera() -> None:
    """Adding camera detection must not create cameras for unrelated devices."""
    entry = _entry()
    device = entry.runtime_data.data["cam1"]
    device.category = "other"
    device.status = {"switch_1": True}
    hass = MagicMock()
    hass.data = {}
    added: list = []
    await camera_setup(hass, entry, lambda entities: added.extend(entities))
    assert added == []


def _stream(*, available: bool = False) -> MagicMock:
    """Return a fake HA stream for renewal tests."""
    stream = MagicMock()
    stream.available = available
    stream.stop = AsyncMock()
    return stream


async def _camera_with_stream(entry: MagicMock, stream: MagicMock) -> MagicMock:
    """Set up one camera and attach a fake stream to it."""
    camera = await _setup_camera(entry)
    camera.stream = stream
    return camera


@pytest.mark.asyncio
async def test_camera_enables_stream_preload_when_added() -> None:
    """HA must not join a wedged worker when the player becomes idle."""
    entry = _entry()
    coordinator = entry.runtime_data
    prefs = MagicMock()
    prefs.async_update = AsyncMock(return_value={"preload_stream": True})
    hass = MagicMock()
    hass.data = {DATA_CAMERA_PREFS: prefs}
    hass.async_create_task = asyncio.ensure_future
    camera = TuyaCamera(coordinator, coordinator.data["cam1"])
    camera.hass = hass
    camera.entity_id = "camera.cam1"

    await camera.async_added_to_hass()
    await asyncio.sleep(0)

    prefs.async_update.assert_awaited_once_with("camera.cam1", preload_stream=True)


@pytest.mark.asyncio
async def test_battery_camera_keeps_stream_preload_off() -> None:
    """A battery camera's preload opens a second upstream session; keep it off."""
    entry = _entry(dps_codes=("wireless_lowpower",))
    coordinator = entry.runtime_data
    prefs = MagicMock()
    prefs.async_update = AsyncMock(return_value={"preload_stream": False})
    hass = MagicMock()
    hass.data = {DATA_CAMERA_PREFS: prefs}
    hass.async_create_task = asyncio.ensure_future
    device = coordinator.data["cam1"]
    device.status["wireless_lowpower"] = True
    camera = TuyaCamera(coordinator, device)
    camera.hass = hass
    camera.entity_id = "camera.cam1"

    await camera.async_added_to_hass()
    await asyncio.sleep(0)

    prefs.async_update.assert_awaited_once_with("camera.cam1", preload_stream=False)


@pytest.mark.asyncio
async def test_battery_camera_never_keeps_a_webrtc_provider() -> None:
    """A registered go2rtc provider makes the frontend wait for WebRTC that never answers."""
    entry = _entry(dps_codes=("wireless_lowpower",))
    coordinator = entry.runtime_data
    device = coordinator.data["cam1"]
    device.status["wireless_lowpower"] = True
    camera = TuyaCamera(coordinator, device)
    camera.hass = MagicMock()
    camera.entity_id = "camera.cam1"
    camera.async_write_ha_state = MagicMock()
    provider = MagicMock()
    provider.async_unregister_camera = AsyncMock()
    camera._webrtc_provider = provider

    await camera.async_refresh_providers(write_state=True)

    provider.async_unregister_camera.assert_awaited_once_with(camera)
    assert camera._webrtc_provider is None
    camera.async_write_ha_state.assert_called_once()


@pytest.mark.asyncio
async def test_stream_source_restores_a_retired_proxy_route() -> None:
    """A reload must not leave a live stream with a 404ing playlist URL."""
    entry = _entry(dps_codes=("wireless_lowpower",))
    camera = await _setup_camera(entry)
    token = camera._proxy_token
    assert token is not None
    camera._proxy._routes.pop(token)

    source = await camera.stream_source()

    assert source is not None
    assert token in camera._proxy._routes


@pytest.mark.asyncio
async def test_mains_camera_uses_fresh_rtsp_stream() -> None:
    """Mains cameras use RTSP because Tuya's HLS main stream stays black.

    A browser probe on 2026-11-30 showed a black 1920x1080 HLS frame while the
    same camera's RTSP allocation delivered a bright 640x360 image with the
    live timestamp. Battery cameras keep the stable proxy path.
    """
    entry = _entry()
    camera = await _setup_camera(entry)
    assert CameraEntityFeature.STREAM in camera.supported_features
    source = await camera.stream_source()
    assert source == DIRECT_URL
    entry.runtime_data.client.async_allocate_stream.assert_awaited_once_with(
        "cam1", "rtsp"
    )
    assert DIRECT_URL not in str(camera.state_attributes)
    assert DIRECT_URL not in str(camera.extra_state_attributes)


@pytest.mark.asyncio
async def test_camera_without_proxy_uses_fresh_rtsp_url() -> None:
    """Without a proxy route a stream still allocates a fresh RTSP URL."""
    entry = _entry()
    coordinator = entry.runtime_data
    camera = TuyaCamera(coordinator, coordinator.data["cam1"])
    source = await camera.stream_source()
    assert source == DIRECT_URL
    coordinator.client.async_allocate_stream.assert_awaited_once_with("cam1", "rtsp")
    assert DIRECT_URL not in str(camera.state_attributes)
    assert DIRECT_URL not in str(camera.extra_state_attributes)


@pytest.mark.asyncio
async def test_unavailable_stream_is_stopped_before_a_fresh_one_is_requested() -> None:
    """A failed worker must not keep retrying its expired source in parallel."""
    entry = _entry()
    old = _stream(available=False)
    camera = await _camera_with_stream(entry, old)
    with patch.object(camera._proxy, "invalidate") as invalidate:
        source = await camera.stream_source()
    assert source == DIRECT_URL
    invalidate.assert_not_called()
    old.stop.assert_awaited_once_with()
    assert camera.stream is None


@pytest.mark.asyncio
async def test_blocked_stream_stop_cannot_stall_a_new_stream() -> None:
    """A wedged worker must not keep the frontend's player at its spinner."""

    async def never_finishes() -> None:
        await asyncio.Event().wait()

    entry = _entry()
    old = _stream(available=False)
    old.stop = AsyncMock(side_effect=never_finishes)
    camera = await _camera_with_stream(entry, old)
    with (
        patch("custom_components.tuya_project_cloud.camera.STREAM_STOP_TIMEOUT", 0.01),
        patch.object(camera._proxy, "invalidate"),
    ):
        source = await asyncio.wait_for(camera.stream_source(), timeout=1)
    assert source == DIRECT_URL
    assert camera.stream is None


@pytest.mark.asyncio
async def test_low_power_camera_uses_stable_hls_proxy() -> None:
    """Battery-powered cameras use the proven HLS proxy, not a direct URL."""
    entry = _entry(dps_codes=("wireless_lowpower",))
    camera = await _setup_camera(entry)
    with patch.object(camera._proxy, "invalidate") as invalidate:
        source = await camera.stream_source()
    assert source is not None
    assert f"{PLAYLIST_PATH}/" in source
    assert source.endswith("/index.m3u8")
    invalidate.assert_called_once_with(camera._proxy_token)
    entry.runtime_data.client.async_allocate_stream.assert_not_awaited()


@pytest.mark.asyncio
async def test_healthy_hls_stream_does_not_reallocate_on_second_client() -> None:
    """Repeated clients during healthy playback reuse the cached playlist."""
    entry = _entry(dps_codes=("wireless_lowpower",))
    camera = await _camera_with_stream(entry, _stream(available=True))
    with patch.object(camera._proxy, "invalidate") as invalidate:
        source = await camera.stream_source()
    assert source is not None
    assert f"{PLAYLIST_PATH}/" in source
    invalidate.assert_not_called()


@pytest.mark.asyncio
async def test_low_power_function_codes_do_not_select_hls_proxy() -> None:
    """Capabilities alone must not route a mains camera to the black HLS feed.

    The pan/tilt camera exposes the low-power pair as functions but never
    reports a low-power state; its RTSP stream is the one with live video.
    """
    entry = _entry()
    camera = await _setup_camera(entry)
    camera.coordinator.data["cam1"].functions = {
        "wireless_awake": MagicMock(),
        "wireless_powermode": MagicMock(),
    }
    source = await camera.stream_source()
    assert source == DIRECT_URL
    entry.runtime_data.client.async_allocate_stream.assert_awaited_once_with(
        "cam1", "rtsp"
    )


@pytest.mark.asyncio
async def test_low_power_without_proxy_uses_direct_hls() -> None:
    """Without a proxy route the battery camera still gets a fresh HLS URL."""
    entry = _entry(dps_codes=("wireless_lowpower",))
    coordinator = entry.runtime_data
    coordinator.client.async_allocate_stream = AsyncMock(
        side_effect=lambda _id, kind: FALLBACK_URL if kind == "hls" else DIRECT_URL
    )
    camera = TuyaCamera(coordinator, coordinator.data["cam1"])
    assert await camera.stream_source() == FALLBACK_URL
    coordinator.client.async_allocate_stream.assert_awaited_once_with("cam1", "hls")


@pytest.mark.asyncio
async def test_single_power_code_keeps_rtsp_for_still_images() -> None:
    """A lone power-mode code must not misclassify a mains-powered camera."""
    entry = _entry(dps_codes=("wireless_powermode",))
    camera = await _setup_camera(entry)
    assert camera._prefers_hls(camera._tuya_device) is False
    source = await camera.stream_source()
    assert source == DIRECT_URL
    entry.runtime_data.client.async_allocate_stream.assert_awaited_once_with(
        "cam1", "rtsp"
    )


@pytest.mark.asyncio
async def test_explicit_non_lowpower_value_keeps_rtsp_for_still_images() -> None:
    """An explicit false low-power flag wins over the pair heuristic."""
    entry = _entry(
        dps_codes=("wireless_lowpower", "wireless_awake", "wireless_powermode")
    )
    camera = await _setup_camera(entry)
    camera.coordinator.data["cam1"].status["wireless_lowpower"] = False
    assert camera._prefers_hls(camera._tuya_device) is False
    source = await camera.stream_source()
    assert source == DIRECT_URL
    entry.runtime_data.client.async_allocate_stream.assert_awaited_once_with(
        "cam1", "rtsp"
    )


@pytest.mark.asyncio
async def test_rtsp_failure_falls_back_to_direct_hls() -> None:
    """A camera without the low-power codes tries the other stream type."""
    entry = _entry()
    coordinator = entry.runtime_data
    coordinator.client.async_allocate_stream = AsyncMock(
        side_effect=[TuyaApiError("denied"), FALLBACK_URL]
    )
    camera = TuyaCamera(coordinator, coordinator.data["cam1"])
    assert await camera.stream_source() == FALLBACK_URL
    coordinator.client.async_allocate_stream.assert_has_awaits(
        [call("cam1", "rtsp"), call("cam1", "hls")]
    )


@pytest.mark.asyncio
async def test_camera_uses_proxy_even_when_allocation_would_fail() -> None:
    """A proxy route keeps the stable URL instead of asking Tuya for a source."""
    entry = _entry()
    coordinator = entry.runtime_data
    coordinator.client.async_allocate_stream = AsyncMock(
        side_effect=[TuyaApiError("denied"), TuyaApiError("denied")]
    )
    camera = await _setup_camera(entry)
    source = await camera.stream_source()
    assert source is not None
    assert f"{PLAYLIST_PATH}/" in source
    assert source.endswith("/index.m3u8")
    coordinator.client.async_allocate_stream.assert_has_awaits(
        [call("cam1", "rtsp"), call("cam1", "hls")]
    )


@pytest.mark.asyncio
async def test_camera_offline_has_no_source() -> None:
    """An offline camera does not expose a stream."""
    entry = _entry(online=False)
    assert await (await _setup_camera(entry)).stream_source() is None
    entry.runtime_data.client.async_allocate_stream.assert_not_awaited()


@pytest.mark.asyncio
async def test_stale_camera_is_unavailable_and_has_no_source() -> None:
    """A failed refresh marks the camera unavailable like every other entity."""
    entry = _entry(refreshed=False)
    camera = await _setup_camera(entry)
    assert camera.available is False
    assert await camera.stream_source() is None
    entry.runtime_data.client.async_allocate_stream.assert_not_awaited()


@pytest.mark.asyncio
async def test_camera_option_disables_platform() -> None:
    """Disabling the option skips camera creation entirely."""
    hass = MagicMock()
    hass.data = {}
    added: list = []
    await camera_setup(
        hass, _entry(enabled=False), lambda entities: added.extend(entities)
    )
    assert added == []


@pytest.mark.asyncio
async def test_native_webrtc_is_opt_in() -> None:
    """HLS stays the default until the experimental WebRTC path is enabled."""
    entry = _entry()
    hass = MagicMock()
    hass.data = {}
    added: list = []
    await camera_setup(hass, entry, added.extend)
    assert entry.runtime_data.webrtc is None
    types = added[0].camera_capabilities.frontend_stream_types
    assert StreamType.HLS in types
    assert StreamType.WEB_RTC not in types

    entry.options["enable_webrtc"] = True
    added.clear()
    await camera_setup(hass, entry, added.extend)
    assert entry.runtime_data.webrtc is not None
    assert added[0]._supports_native_async_webrtc is True


@pytest.mark.asyncio
async def test_webrtc_disabled_delegates_to_ha_provider() -> None:
    """Our override must not block go2rtc when the Tuya path is off."""
    entry = _entry()
    hass = MagicMock()
    hass.data = {}
    added: list = []
    await camera_setup(hass, entry, added.extend)
    entity = added[0]
    provider = MagicMock()
    provider.async_handle_async_webrtc_offer = AsyncMock()
    provider.async_on_webrtc_candidate = AsyncMock()
    entity._webrtc_provider = provider

    await entity.async_handle_async_webrtc_offer("sdp", "sid", lambda _msg: None)
    await entity.async_on_webrtc_candidate("sid", MagicMock(candidate="candidate"))
    entity.close_webrtc_session("sid")

    provider.async_handle_async_webrtc_offer.assert_awaited_once()
    provider.async_on_webrtc_candidate.assert_awaited_once()
    provider.async_close_session.assert_called_once_with("sid")


@pytest.mark.asyncio
async def test_webrtc_prepare_failure_delegates_to_ha_provider() -> None:
    """A manager that failed preparation must not swallow provider offers."""
    entry = _entry()
    entry.options["enable_webrtc"] = True
    hass = MagicMock()
    hass.data = {}
    added: list = []
    await camera_setup(hass, entry, added.extend)
    entity = added[0]
    entity._supports_native_async_webrtc = False
    manager = entry.runtime_data.webrtc
    manager.async_handle_offer = AsyncMock()
    provider = MagicMock()
    provider.async_handle_async_webrtc_offer = AsyncMock()
    entity._webrtc_provider = provider

    await entity.async_handle_async_webrtc_offer("sdp", "sid", lambda _msg: None)

    manager.async_handle_offer.assert_not_awaited()
    provider.async_handle_async_webrtc_offer.assert_awaited_once()


@pytest.mark.asyncio
async def test_webrtc_not_ready_falls_back_to_hls_capability() -> None:
    """A failed IPC preparation removes the native WebRTC capability again."""
    entry = _entry()
    entry.options["enable_webrtc"] = True
    hass = MagicMock()
    hass.data = {}
    added: list = []
    await camera_setup(hass, entry, added.extend)
    entity = added[0]
    entity.hass = hass
    entry.runtime_data.webrtc.async_prepare = AsyncMock(return_value=False)
    entity.async_refresh_providers = AsyncMock()

    await entity._async_prepare_webrtc()

    assert entity._supports_native_async_webrtc is False
    entity.__dict__.pop("camera_capabilities", None)
    types = entity.camera_capabilities.frontend_stream_types
    assert StreamType.HLS in types
    assert StreamType.WEB_RTC not in types


@pytest.mark.asyncio
async def test_fallback_allocation_error_is_not_fatal() -> None:
    """A direct allocation error returns no source without breaking setup."""
    entry = _entry()
    entry.runtime_data.client.async_allocate_stream = AsyncMock(
        side_effect=[TuyaApiError("denied"), TuyaApiError("denied")]
    )
    coordinator = entry.runtime_data
    camera = TuyaCamera(coordinator, coordinator.data["cam1"])
    assert await camera.stream_source() is None


@pytest.mark.asyncio
async def test_expired_stream_source_is_renewed_with_fresh_rtsp() -> None:
    """A mains camera renews through RTSP instead of the black HLS proxy."""
    entry = _entry()
    stream = _stream()
    camera = await _camera_with_stream(entry, stream)
    with patch.object(camera._proxy, "invalidate") as invalidate:
        await camera._async_renew_stream_source()
    invalidate.assert_not_called()
    stream.update_source.assert_called_once_with(DIRECT_URL)
    entry.runtime_data.client.async_allocate_stream.assert_awaited_once_with(
        "cam1", STREAM_TYPE_PRIMARY
    )


@pytest.mark.asyncio
async def test_proactive_renewal_replaces_healthy_mains_stream() -> None:
    """A healthy RTSP source is renewed before its signed URL expires."""
    entry = _entry()
    stream = _stream(available=True)
    camera = await _camera_with_stream(entry, stream)
    await camera._async_proactive_renewal(MagicMock())
    stream.update_source.assert_called_once_with(DIRECT_URL)
    entry.runtime_data.client.async_allocate_stream.assert_awaited_once_with(
        "cam1", STREAM_TYPE_PRIMARY
    )


@pytest.mark.asyncio
async def test_proactive_renewal_skips_battery_camera() -> None:
    """Battery cameras keep the stable proxy URL without a renewal timer."""
    entry = _entry(dps_codes=("wireless_lowpower",))
    stream = _stream(available=True)
    camera = await _camera_with_stream(entry, stream)
    await camera._async_proactive_renewal(MagicMock())
    stream.update_source.assert_not_called()
    entry.runtime_data.client.async_allocate_stream.assert_not_awaited()


@pytest.mark.asyncio
async def test_proactive_renewal_is_scheduled_with_stream() -> None:
    """Creating a stream arms the next renewal at the configured interval."""
    entry = _entry()
    stream = _stream(available=True)
    camera = await _camera_with_stream(entry, stream)
    with (
        patch(
            "custom_components.tuya_project_cloud.camera.async_call_later",
            return_value=MagicMock(),
        ) as schedule,
        patch(
            "homeassistant.components.camera.Camera.async_create_stream",
            new_callable=AsyncMock,
            return_value=stream,
        ),
    ):
        assert await camera.async_create_stream() is stream
    schedule.assert_called_once_with(
        camera.hass,
        PROACTIVE_SOURCE_RENEWAL_INTERVAL,
        camera._async_proactive_renewal,
    )


@pytest.mark.asyncio
async def test_low_power_renewal_invalidates_proxy_allocation() -> None:
    """A stalled HLS worker reconnects to the same URL with a fresh playlist."""
    entry = _entry(dps_codes=("wireless_lowpower",))
    stream = _stream()
    camera = await _camera_with_stream(entry, stream)
    with patch.object(camera._proxy, "invalidate") as invalidate:
        await camera._async_renew_stream_source()
    invalidate.assert_called_once_with(camera._proxy_token)
    expected = camera._proxy.source_url(camera._proxy_token)
    stream.update_source.assert_called_once_with(expected)
    entry.runtime_data.client.async_allocate_stream.assert_not_awaited()


@pytest.mark.asyncio
async def test_offline_low_power_camera_does_not_renew() -> None:
    """An offline battery camera must not reconnect the proxy worker."""
    entry = _entry(dps_codes=("wireless_lowpower",), online=False)
    stream = _stream()
    camera = await _camera_with_stream(entry, stream)
    with patch.object(camera._proxy, "invalidate") as invalidate:
        await camera._async_renew_stream_source()
    invalidate.assert_not_called()
    stream.update_source.assert_not_called()
    entry.runtime_data.client.async_allocate_stream.assert_not_awaited()


@pytest.mark.asyncio
async def test_available_stream_is_not_renewed() -> None:
    """A healthy stream keeps its source and allocates nothing."""
    entry = _entry()
    stream = _stream(available=True)
    camera = await _camera_with_stream(entry, stream)
    await camera._async_renew_stream_source()
    stream.update_source.assert_not_called()
    entry.runtime_data.client.async_allocate_stream.assert_not_awaited()


@pytest.mark.asyncio
async def test_renewal_is_throttled_and_recovers_after_interval() -> None:
    """Repeated failures do not churn allocations, but still renew later."""
    entry = _entry()
    stream = _stream()
    camera = await _camera_with_stream(entry, stream)
    clock = {"now": 0.0}
    with (
        patch(
            "custom_components.tuya_project_cloud.camera.time.monotonic",
            side_effect=lambda: clock["now"],
        ),
        patch.object(camera._proxy, "invalidate") as invalidate,
    ):
        await camera._async_renew_stream_source()
        await camera._async_renew_stream_source()
        clock["now"] = 100.0
        await camera._async_renew_stream_source()
    invalidate.assert_not_called()
    assert stream.update_source.call_count == 2
    assert entry.runtime_data.client.async_allocate_stream.await_count == 2


@pytest.mark.asyncio
async def test_fallback_renewal_allocation_error_is_not_fatal() -> None:
    """A failed direct renewal leaves the stream untouched and raises nothing."""
    entry = _entry()
    entry.runtime_data.client.async_allocate_stream = AsyncMock(
        side_effect=[TuyaApiError("denied"), TuyaApiError("denied")]
    )
    coordinator = entry.runtime_data
    camera = TuyaCamera(coordinator, coordinator.data["cam1"])
    stream = _stream()
    camera.stream = stream
    await camera._async_renew_stream_source()
    stream.update_source.assert_not_called()


@pytest.mark.asyncio
async def test_offline_camera_does_not_renew() -> None:
    """An offline or stale device never triggers a stream renewal."""
    entry = _entry(online=False)
    stream = _stream()
    camera = await _camera_with_stream(entry, stream)
    await camera._async_renew_stream_source()
    entry.runtime_data.client.async_allocate_stream.assert_not_awaited()
    stream.update_source.assert_not_called()


@pytest.mark.asyncio
async def test_stream_state_callback_triggers_renewal() -> None:
    """HA's state callback is retained and starts a renewal on failure."""
    entry = _entry()
    stream = _stream()
    camera = await _camera_with_stream(entry, stream)
    camera.hass = MagicMock()
    camera.async_write_ha_state = MagicMock()
    tasks: list = []
    camera.hass.async_create_task = lambda coro: tasks.append(coro)
    with patch(
        "homeassistant.components.camera.Camera.async_create_stream",
        new_callable=AsyncMock,
        return_value=stream,
    ):
        assert await camera.async_create_stream() is stream
        stream.set_update_callback.assert_called_once()
        callback = stream.set_update_callback.call_args.args[0]
        callback()
        camera.async_write_ha_state.assert_called_once()
        assert len(tasks) == 1
        await tasks[0]
    stream.update_source.assert_called_once_with(DIRECT_URL)


@pytest.mark.asyncio
async def test_callback_is_reinstalled_on_repeated_stream_creation() -> None:
    """A later HA callback overwrite cannot disable URL renewal."""
    entry = _entry()
    stream = _stream()
    camera = await _camera_with_stream(entry, stream)
    camera.hass = MagicMock()
    camera.async_write_ha_state = MagicMock()
    tasks: list = []
    camera.hass.async_create_task = lambda coro: tasks.append(coro)

    async def create_stream(*args: object, **kwargs: object) -> MagicMock:
        stream.set_update_callback(MagicMock())
        return stream

    with patch(
        "homeassistant.components.camera.Camera.async_create_stream",
        new=create_stream,
    ):
        await camera.async_create_stream()
        await camera.async_create_stream()
    assert stream.set_update_callback.call_count == 4
    callback = stream.set_update_callback.call_args.args[0]
    callback()
    assert len(tasks) == 1
    await tasks[0]
    stream.update_source.assert_called_once_with(DIRECT_URL)


@pytest.mark.asyncio
async def test_renewal_applies_source_if_worker_recovers_during_renewal() -> None:
    """A recovered worker must not cause the prepared source to be dropped."""
    entry = _entry()
    stream = _stream()
    camera = await _camera_with_stream(entry, stream)

    async def allocate() -> str:
        stream.available = True
        return DIRECT_URL

    with patch.object(camera, "_async_allocate_source", new=allocate):
        await camera._async_renew_stream_source()
    assert stream.update_source.call_count == 1


@pytest.mark.asyncio
async def test_renewal_does_not_touch_a_replaced_stream() -> None:
    """A source prepared for a detached stream is not applied to the new one."""
    entry = _entry()
    stream = _stream()
    camera = await _camera_with_stream(entry, stream)
    # Without a proxy route the direct allocator is exercised.
    camera._proxy = None
    camera._proxy_token = None

    async def allocate() -> str:
        camera.stream = _stream()
        return DIRECT_URL

    with patch.object(camera, "_async_allocate_source", new=allocate):
        await camera._async_renew_stream_source()
    stream.update_source.assert_not_called()


def test_manifest_loads_ffmpeg_for_still_images() -> None:
    """The still-image path needs HA's ffmpeg manager to be set up."""
    manifest = (
        Path(__file__).parents[1]
        / "custom_components"
        / "tuya_project_cloud"
        / "manifest.json"
    )
    assert "ffmpeg" in json.loads(manifest.read_text(encoding="utf-8"))["dependencies"]


@pytest.mark.asyncio
async def test_camera_image_uses_fresh_source(
    caplog: pytest.LogCaptureFixture,
) -> None:
    """Still images use the same fresh source as upstream Tuya."""
    entry = _entry()
    camera = await _setup_camera(entry)
    get_image = AsyncMock(return_value=b"jpeg")
    with patch("homeassistant.components.ffmpeg.async_get_image", new=get_image):
        assert await camera.async_camera_image(320, 240) == b"jpeg"
    get_image.assert_awaited_once_with(camera.hass, DIRECT_URL, width=320, height=240)
    assert DIRECT_URL not in caplog.text


@pytest.mark.asyncio
async def test_camera_image_without_source_returns_none() -> None:
    """No allocation means no image, without calling ffmpeg."""
    entry = _entry(online=False)
    camera = await _setup_camera(entry)
    get_image = AsyncMock(return_value=b"jpeg")
    with patch("homeassistant.components.ffmpeg.async_get_image", new=get_image):
        assert await camera.async_camera_image() is None
    get_image.assert_not_awaited()


@pytest.mark.asyncio
async def test_camera_image_does_not_detach_unavailable_stream() -> None:
    """A snapshot must leave an existing stream worker attached."""
    entry = _entry()
    stream = _stream()
    camera = await _camera_with_stream(entry, stream)
    get_image = AsyncMock(return_value=b"jpeg")
    with patch("homeassistant.components.ffmpeg.async_get_image", new=get_image):
        assert await camera.async_camera_image() == b"jpeg"
    assert camera.stream is stream
    get_image.assert_awaited_once()


@pytest.mark.asyncio
async def test_camera_image_ffmpeg_error_is_not_swallowed() -> None:
    """A real ffmpeg failure stays visible to HA's image endpoint."""
    entry = _entry()
    camera = await _setup_camera(entry)
    get_image = AsyncMock(side_effect=RuntimeError("ffmpeg failed"))
    with (
        patch("homeassistant.components.ffmpeg.async_get_image", new=get_image),
        pytest.raises(RuntimeError),
    ):
        await camera.async_camera_image()


@pytest.mark.asyncio
async def test_renewal_logs_no_url_or_device_id(
    caplog: pytest.LogCaptureFixture,
) -> None:
    """Even debug messages must not expose a URL or device identifier."""
    entry = _entry()
    entry.runtime_data.client.async_allocate_stream = AsyncMock(
        side_effect=[TuyaApiError("denied"), TuyaApiError("denied")]
    )
    coordinator = entry.runtime_data
    camera = TuyaCamera(coordinator, coordinator.data["cam1"])
    stream = _stream()
    camera.stream = stream
    with caplog.at_level(
        logging.DEBUG, logger="custom_components.tuya_project_cloud.camera"
    ):
        await camera._async_renew_stream_source()
    assert "cam1" not in caplog.text
    assert DIRECT_URL not in caplog.text
    assert FALLBACK_URL not in caplog.text
