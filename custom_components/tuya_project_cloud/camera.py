"""Camera platform for Tuya Project Cloud live streams."""

from __future__ import annotations

import asyncio
import logging
import time
from typing import TYPE_CHECKING

from homeassistant.components.camera import Camera, CameraEntityFeature
from homeassistant.components.camera.const import DATA_CAMERA_PREFS
from homeassistant.components.camera.webrtc import (
    WebRTCClientConfiguration,
    WebRTCSendMessage,
)
from homeassistant.components.stream import Stream
from homeassistant.const import MATCH_ALL
from homeassistant.core import HomeAssistant, callback
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers.entity_platform import AddEntitiesCallback
from homeassistant.helpers.update_coordinator import CoordinatorEntity
from webrtc_models import RTCIceCandidateInit

from .api import TuyaApiError, TuyaDevice
from .const import (
    CONF_ENABLE_CAMERA,
    CONF_ENABLE_WEBRTC,
    DEFAULT_ENABLE_CAMERA,
    DEFAULT_ENABLE_WEBRTC,
)
from .discovery import DynamicEntityAdder
from .entity import tuya_device_info
from .stream_proxy import TuyaStreamProxy, async_register_stream_proxy
from .utils import redact_identifier
from .webrtc import TuyaWebRTCManager

if TYPE_CHECKING:
    from .coordinator import (
        TuyaProjectCloudConfigEntry,
        TuyaProjectCloudCoordinator,
    )

_LOGGER = logging.getLogger(__name__)

PARALLEL_UPDATES = 0

# Home Assistant's Tuya camera (and Xtend Tuya, which inherits from it) asks
# for a fresh RTSP allocation on every stream start. A 60 s live probe on
# 2026-11-28 decoded 884 frames that way for the pan/tilt camera, while the
# battery-powered door viewer stayed asleep on RTSP (one packet in 30 s) and
# delivered 911 frames in 61 s over HLS. An 8-minute UI soak on 2026-11-28
# then showed the limit of the direct path: the signed RTSP URL expires after
# roughly five minutes, the frontend player disappears while HA still reports
# `streaming`, and go2rtc keeps its own copy of the dead URL. `update_source()`
# cannot replace that copy. Both cameras therefore stream through the stable
# local HLS proxy, which keeps one local URL and renews the upstream session
# behind it. Still images and the fallback without a proxy keep the direct
# allocation, selected from the low-power DPS codes as before. A single
# `wireless_powermode`/`wireless_awake` code can also occur on mains-powered
# cameras, so require both unless `wireless_lowpower` is explicitly true.
STREAM_TYPE_PRIMARY = "rtsp"
STREAM_TYPE_FALLBACK = "hls"
LOW_POWER_DPS_CODE = "wireless_lowpower"
LOW_POWER_PAIR_CODES = frozenset({"wireless_awake", "wireless_powermode"})

# Signed URLs are short-lived. HA retries a failed stream with the same source
# until it works, so an expired URL has to be replaced explicitly.
MIN_SOURCE_RENEWAL_INTERVAL = 10.0

# Stopping an old HA stream joins its worker thread. A worker blocked on an
# expired source would otherwise hold HA's start/stop lock indefinitely and
# leave the frontend's more-info player at its loading spinner (2026-11-28).
# Never let that cleanup block the next stream request.
STREAM_STOP_TIMEOUT = 2.0

# "sp" is the Tuya category for IP cameras; the door viewer was verified live.
# Xtend Tuya additionally covers video doorbells and lock cameras; those are
# additive detections and never change existing entity identifiers.
CAMERA_CATEGORIES = frozenset({"sp", "sp_wnq", "jtmspro", "videolock", "jtmsbh"})

# Xtend Tuya's camera heuristic recognizes IPC devices by their DPS codes even
# when the category is missing or generic. Only presence is checked; no value
# is interpreted and no existing entity is renamed.
CAMERA_STATUS_CODES = frozenset(
    {
        "record_mode",
        "ipc_work_mode",
        "photo_again",
        "movement_detect_pic",
        "video_request_realtime",
        "basic_nightvision",
    }
)


def _has_camera_stream(device: TuyaDevice) -> bool:
    """Return whether a device exposes a camera stream."""
    return (
        device.category in CAMERA_CATEGORIES
        or any("stream" in code for code in device.functions)
        or any(code in device.status for code in CAMERA_STATUS_CODES)
    )


async def async_setup_entry(
    hass: HomeAssistant,
    entry: TuyaProjectCloudConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    """Set up cameras for devices that expose a live stream."""
    if not entry.options.get(CONF_ENABLE_CAMERA, DEFAULT_ENABLE_CAMERA):
        return
    coordinator = entry.runtime_data
    proxy = async_register_stream_proxy(hass)
    manager: TuyaWebRTCManager | None = None
    if entry.options.get(CONF_ENABLE_WEBRTC, DEFAULT_ENABLE_WEBRTC):
        manager = TuyaWebRTCManager(hass, coordinator.client)
    coordinator.webrtc = manager
    adder = DynamicEntityAdder(async_add_entities)
    known_devices: set[str] = set()

    def _collect_cameras() -> list[TuyaCamera]:
        """Collect cameras that are currently justified by coordinator data."""
        entities: list[TuyaCamera] = []
        for device in (coordinator.data or {}).values():
            if device.id in known_devices or not _has_camera_stream(device):
                continue
            token = proxy.register(device.id, coordinator)
            known_devices.add(device.id)
            entities.append(TuyaCamera(coordinator, device, token, proxy, manager))
        return entities

    adder.add(_collect_cameras())
    adder.register(entry, _collect_cameras)


class TuyaCamera(CoordinatorEntity["TuyaProjectCloudCoordinator"], Camera):
    """Camera backed by a fresh short-lived Tuya allocation per stream start."""

    _attr_has_entity_name = True
    _attr_name = None
    _attr_supported_features = CameraEntityFeature.STREAM
    _unrecorded_attributes = frozenset(MATCH_ALL)

    def __init__(
        self,
        coordinator: TuyaProjectCloudCoordinator,
        device: TuyaDevice,
        proxy_token: str | None = None,
        proxy: TuyaStreamProxy | None = None,
        webrtc: TuyaWebRTCManager | None = None,
    ) -> None:
        """Initialize the camera entity."""
        super().__init__(coordinator)
        # CoordinatorEntity does not chain to Camera.__init__ in all HA versions.
        Camera.__init__(self)
        self._device_id = device.id
        self._attr_unique_id = f"{device.id}_live"
        self._attr_device_info = tuya_device_info(device)
        self._proxy_token = proxy_token
        self._proxy = proxy
        self._webrtc = webrtc
        # HA derives WebRTC capability from an overridden offer handler, not
        # from the manager instance. Without this flag the frontend would offer
        # WebRTC even when the experimental option is disabled.
        self._supports_native_async_webrtc = webrtc is not None
        self._renewal_lock: asyncio.Lock | None = None
        self._last_renewal: float | None = None

    async def async_added_to_hass(self) -> None:
        """Keep HA from joining a wedged worker when the player goes idle.

        HA removes an idle HLS provider with `Stream.stop()`, which joins the
        decode thread without a timeout. A worker blocked on the upstream
        playlist holds HA's stream lock forever, so the next `camera/stream`
        call hangs and the frontend never receives a URL (reproduced on
        2026-11-28). With `preload_stream` enabled HA keeps the provider and
        never calls that blocking stop path.
        """
        await super().async_added_to_hass()
        if self._webrtc is not None:
            # MQTT can take up to 30 s to connect. Do not block camera setup;
            # disable the native hooks in the background if Tuya is unreachable.
            self.hass.async_create_task(self._async_prepare_webrtc())
        self.hass.async_create_task(self._async_enable_stream_preload())

    async def _async_prepare_webrtc(self) -> None:
        """Advertise WebRTC only after the IPC signalling path is ready."""
        if self._webrtc is None:
            return
        try:
            ready = await self._webrtc.async_prepare(self._device_id)
        except (HomeAssistantError, OSError, TimeoutError, ValueError):
            ready = False
        if not ready and self.hass is not None:
            self._supports_native_async_webrtc = False
            await self.async_refresh_providers(write_state=False)

    async def _async_enable_stream_preload(self) -> None:
        """Set HA's own preload preference for this camera."""
        prefs = self.hass.data.get(DATA_CAMERA_PREFS)
        if prefs is None:
            return
        try:
            await prefs.async_update(self.entity_id, preload_stream=True)
        except (HomeAssistantError, KeyError, TypeError, ValueError) as err:
            _LOGGER.debug(
                "Cannot enable stream preload for camera %s (%s)",
                redact_identifier(self._device_id),
                type(err).__name__,
            )

    @property
    def _tuya_device(self) -> TuyaDevice | None:
        """Return the current device data."""
        return (
            self.coordinator.data.get(self._device_id)
            if self.coordinator.data
            else None
        )

    @property
    def available(self) -> bool:
        """Match the other platforms: online and successfully refreshed."""
        device = self._tuya_device
        return super().available and bool(
            device and device.online and device.last_update_success
        )

    @property
    def is_streaming(self) -> bool:
        """Report whether a stream worker is currently attached."""
        return bool(self.stream and self.stream.available)

    async def async_create_stream(self) -> Stream | None:
        """Create a stream and observe its availability for URL renewal."""
        if self.stream is None:
            _LOGGER.debug(
                "Creating HLS-backed stream for camera %s",
                redact_identifier(self._device_id),
            )
        else:
            _LOGGER.debug(
                "Reusing HLS-backed stream for camera %s (available=%s)",
                redact_identifier(self._device_id),
                self.stream.available,
            )
        stream = await super().async_create_stream()
        if stream is not None:
            # HA uses this callback for state updates; keep that behaviour and
            # add our own reaction when the worker reports an unusable source.
            # Re-hook on every call, because HA may restore its own callback.
            stream.set_update_callback(self._async_stream_state_changed)
        return stream

    def _native_webrtc_active(self) -> bool:
        """Return whether our own Tuya signalling path is usable."""
        return self._webrtc is not None and self._supports_native_async_webrtc

    async def async_handle_async_webrtc_offer(
        self, offer_sdp: str, session_id: str, send_message: WebRTCSendMessage
    ) -> None:
        """Negotiate WebRTC natively or delegate to HA's registered provider."""
        if not self._native_webrtc_active():
            # HA calls an overridden handler even when the native capability is
            # disabled. Without delegation the frontend's WebRTC offer would be
            # rejected and the HLS/go2rtc fallback would never start.
            await super().async_handle_async_webrtc_offer(
                offer_sdp, session_id, send_message
            )
            return
        await self._webrtc.async_handle_offer(  # type: ignore[union-attr]
            self._device_id, offer_sdp, session_id, send_message
        )

    async def async_on_webrtc_candidate(
        self, session_id: str, candidate: RTCIceCandidateInit
    ) -> None:
        """Forward an ICE candidate to the active WebRTC implementation."""
        if not self._native_webrtc_active():
            await super().async_on_webrtc_candidate(session_id, candidate)
            return
        await self._webrtc.async_on_candidate(  # type: ignore[union-attr]
            session_id, candidate
        )

    @callback
    def close_webrtc_session(self, session_id: str) -> None:
        """Close a WebRTC session when the frontend disconnects."""
        if not self._native_webrtc_active():
            super().close_webrtc_session(session_id)
            return
        self._webrtc.close_session(session_id)  # type: ignore[union-attr]

    @callback
    def _async_get_webrtc_client_configuration(self) -> WebRTCClientConfiguration:
        """Expose Tuya's ICE servers to the WebRTC frontend."""
        if self._webrtc is not None:
            return self._webrtc.get_client_configuration(self._device_id)
        return super()._async_get_webrtc_client_configuration()

    @callback
    def _async_stream_state_changed(self) -> None:
        """Write state and renew a stream whose source has become unusable."""
        self.async_write_ha_state()
        if self.stream is not None and not self.stream.available:
            self.hass.async_create_task(self._async_renew_stream_source())

    @staticmethod
    def _prefers_hls(device: TuyaDevice) -> bool:
        """Return whether a battery-powered camera needs the HLS path."""
        codes = set(device.status) | set(device.functions)
        if LOW_POWER_DPS_CODE in codes:
            # An explicit false value wins even if the pair codes are present.
            return device.status.get(LOW_POWER_DPS_CODE) is not False
        return LOW_POWER_PAIR_CODES <= codes

    def _uses_proxy_for_stream(self) -> bool:
        """Return whether video must use the stable local HLS playlist.

        A direct RTSP allocation decodes correctly in a short probe, but its
        signed URL expires after roughly five minutes. The worker then retries
        a dead URL while go2rtc keeps its own copy; `update_source()` cannot
        replace it, and the frontend player disappears (8-minute UI soak on
        2026-11-28). The proxy hides signed URLs, keys and segments from the
        worker and renews the allocation behind one stable local URL. It was
        verified over two 10-minute soaks in 0.3.0 and is therefore used for
        every camera, not only battery-powered ones.
        """
        device = self._tuya_device
        return bool(
            device
            and device.online
            and device.last_update_success
            and self._proxy_token
            and self._proxy is not None
        )

    async def _async_allocate_source(self) -> str | None:
        """Return a fresh source for the device's stream type."""
        device = self._tuya_device
        if not device or not device.online or not device.last_update_success:
            return None
        preferred = (
            STREAM_TYPE_FALLBACK if self._prefers_hls(device) else STREAM_TYPE_PRIMARY
        )
        alternate = (
            STREAM_TYPE_PRIMARY
            if preferred == STREAM_TYPE_FALLBACK
            else STREAM_TYPE_FALLBACK
        )
        for stream_type in (preferred, alternate):
            try:
                return await self.coordinator.client.async_allocate_stream(
                    self._device_id, stream_type
                )
            except TuyaApiError:
                _LOGGER.debug(
                    "Cannot allocate a stream for camera %s (%s)",
                    redact_identifier(self._device_id),
                    type(self).__name__,
                )
        if self._proxy_token and self._proxy is not None:
            self._proxy.invalidate(self._proxy_token)
            return self._proxy.source_url(self._proxy_token)
        return None

    async def _async_renew_stream_source(self) -> None:
        """Replace an expired source without exposing it anywhere."""
        stream = self.stream
        if stream is None or stream.available:
            return
        if self._renewal_lock is None:
            self._renewal_lock = asyncio.Lock()
        async with self._renewal_lock:
            stream = self.stream
            if stream is None or stream.available:
                return
            now = time.monotonic()
            if (
                self._last_renewal is not None
                and now - self._last_renewal < MIN_SOURCE_RENEWAL_INTERVAL
            ):
                return
            if self._uses_proxy_for_stream():
                # The URL stays stable for go2rtc; dropping the cached
                # allocation makes the next playlist request allocate fresh.
                assert self._proxy_token is not None
                assert self._proxy is not None
                self._proxy.restore(
                    self._proxy_token, self._device_id, self.coordinator
                )
                self._proxy.invalidate(self._proxy_token)
                source = self._proxy.source_url(self._proxy_token)
            else:
                source = await self._async_allocate_source()
            if source is None:
                return
            if self.stream is not stream:
                return
            stream.update_source(source)
            self._last_renewal = time.monotonic()

    async def stream_source(self) -> str | None:
        """Return a working source; signed URLs never reach HA state or logs."""
        device = self._tuya_device
        if not device or not device.online or not device.last_update_success:
            return None
        fresh_start = self.stream is None or not self.stream.available
        if self.stream is not None and not self.stream.available:
            # HA has no way to attach a new source while the old worker keeps
            # retrying an expired URL. Ask it to stop before handing HA a new
            # one, but never wait longer than STREAM_STOP_TIMEOUT: a blocked
            # worker must not hold HA's stream lock and stall the UI.
            try:
                async with asyncio.timeout(STREAM_STOP_TIMEOUT):
                    await self.stream.stop()
            except TimeoutError:
                _LOGGER.debug(
                    "Timed out stopping an unavailable stream for camera %s",
                    redact_identifier(self._device_id),
                )
            self.stream = None
        if self._uses_proxy_for_stream():
            assert self._proxy_token is not None
            assert self._proxy is not None
            # A config-entry reload can retire the proxy route while a stream
            # still holds its old URL. Restore it so the worker never sees a
            # 404 for a token it was already given.
            self._proxy.restore(self._proxy_token, self._device_id, self.coordinator)
            # A new stream (or a recovered worker) gets a fresh upstream
            # allocation behind the same local URL. Additional clients during
            # healthy playback reuse it, avoiding go2rtc registry churn.
            if fresh_start:
                self._proxy.invalidate(self._proxy_token)
            return self._proxy.source_url(self._proxy_token)
        return await self._async_allocate_source()

    async def async_camera_image(
        self, width: int | None = None, height: int | None = None
    ) -> bytes | None:
        """Return a still image from the same fresh source HA Core uses."""
        from homeassistant.components import ffmpeg

        # Allocate directly: a snapshot must not detach a live stream worker.
        source = await self._async_allocate_source()
        if not source:
            return None
        return await ffmpeg.async_get_image(
            self.hass, source, width=width, height=height
        )
