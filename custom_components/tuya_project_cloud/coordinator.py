"""DataUpdateCoordinator for Tuya Project Cloud."""

from __future__ import annotations

import asyncio
import logging
import time
from datetime import timedelta
from typing import TYPE_CHECKING, TypeAlias

from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import (
    ConfigEntryAuthFailed,
    HomeAssistantError,
    ServiceValidationError,
)
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed

from .api import (
    TuyaApiError,
    TuyaAuthenticationError,
    TuyaAuthorizationError,
    TuyaConnectionError,
    TuyaDevice,
    TuyaOpenApi,
    TuyaUnsupportedError,
)
from .charge_controller import ChargeController
from .charger_control import (
    allowed_levels,
    current_setpoint,
    pick_level,
    supports_charge_control,
)
from .const import (
    CHARGE_CONFIRM_ATTEMPTS,
    CHARGE_CONFIRM_INTERVAL,
    CHARGE_CURRENT_CODE,
    CHARGE_SHADOW_STALE_AFTER,
    CONF_ENABLE_SHADOW,
    CONF_SCAN_INTERVAL,
    DEFAULT_ENABLE_SHADOW,
    DEFAULT_SCAN_INTERVAL,
    DOMAIN,
    ERR_API_NOT_AUTHORIZED,
    ERR_NO_PERMISSION,
    SHADOW_REFRESH_INTERVAL,
    UNSUPPORTED_METADATA_RETRY_INTERVAL,
)
from .device_description import category_description
from .repairs import async_update_command_issue, async_update_issues
from .utils import (
    error_label,
    has_unreadable_text,
    readable_label,
    redact_identifier,
)

if TYPE_CHECKING:
    from .webrtc import TuyaWebRTCManager

_LOGGER = logging.getLogger(__name__)


def _device_name(hass: HomeAssistant, raw_name: object, category: object = "") -> str:
    """Use a readable label instead of raw CJK text or an internal device ID."""
    fallback = (
        "Tuya-Gerät" if hass.config.language.lower().startswith("de") else "Tuya device"
    )
    if has_unreadable_text(raw_name):
        fallback = category_description(str(category or ""), hass.config.language)
    return readable_label(raw_name, fallback)


type TuyaProjectCloudConfigEntry = ConfigEntry[TuyaProjectCloudCoordinator]

_CoordinatorBase: TypeAlias = DataUpdateCoordinator[dict[str, TuyaDevice]]


def battery_asleep(shadow: dict) -> bool:
    """Return True when a battery device reports that it is asleep.

    Commands to a sleeping device are accepted by the cloud but only take
    effect when the device wakes up.
    """
    prop = shadow.get("wireless_awake")
    value = getattr(prop, "value", None)
    return value is False or value in ("0", "false", "False")


class TuyaProjectCloudCoordinator(_CoordinatorBase):
    """Poll devices and their DPS status from the Tuya OpenAPI."""

    config_entry: TuyaProjectCloudConfigEntry

    def __init__(
        self,
        hass: HomeAssistant,
        entry: TuyaProjectCloudConfigEntry,
        client: TuyaOpenApi,
    ) -> None:
        """Initialize the coordinator."""
        interval = entry.options.get(
            CONF_SCAN_INTERVAL, DEFAULT_SCAN_INTERVAL.total_seconds()
        )
        super().__init__(
            hass,
            _LOGGER,
            name=DOMAIN,
            config_entry=entry,
            update_interval=timedelta(seconds=interval),
        )
        self.client = client
        self._known: dict[str, TuyaDevice] = {}
        self.api_not_authorized = False
        self.iot_core_not_authorized = False
        self._enable_shadow = bool(
            entry.options.get(CONF_ENABLE_SHADOW, DEFAULT_ENABLE_SHADOW)
        )
        self._last_issue_state: tuple[bool, bool, int] | None = None
        self._last_shadow_refresh: dict[str, float] = {}
        self._unsupported_metadata_until: dict[str, float] = {}
        self.webrtc: TuyaWebRTCManager | None = None
        self._charge_lock = asyncio.Lock()
        self.charge_controller = ChargeController(self)

    def shadow_age(self, device_id: str) -> float | None:
        """Return seconds since the shadow was last read successfully."""
        last = self._last_shadow_refresh.get(device_id)
        return None if last is None else time.monotonic() - last

    @property
    def charge_lock_busy(self) -> bool:
        """Return whether a charge-current write is in progress."""
        return self._charge_lock.locked()

    async def _async_update_data(self) -> dict[str, TuyaDevice]:
        """Fetch devices, functions and status."""
        try:
            raw_devices = await self.client.async_get_devices()
        except TuyaAuthenticationError as err:
            _LOGGER.debug(
                "Authentication failed while fetching devices: %s", error_label(err)
            )
            raise ConfigEntryAuthFailed(
                translation_domain=DOMAIN,
                translation_key="authentication_failed",
            ) from err
        except (TuyaApiError, TuyaConnectionError) as err:
            _LOGGER.debug("Device list request failed: %s", error_label(err))
            raise UpdateFailed(
                translation_domain=DOMAIN,
                translation_key="update_failed",
            ) from err

        devices: dict[str, TuyaDevice] = {}
        api_denied = False
        iot_core_denied = False
        now = time.monotonic()
        for raw in raw_devices:
            device_id = raw.get("id")
            if not device_id:
                continue
            device = self._known.get(device_id) or TuyaDevice(
                id=device_id,
                name=_device_name(self.hass, raw.get("name"), raw.get("category", "")),
                category=str(raw.get("category", "")),
                product_id=str(raw.get("product_id", "")),
                product_name=str(raw.get("product_name", "") or ""),
                online=bool(raw.get("online", False)),
                uid=str(raw.get("uid", "")),
                owner_id=str(raw.get("owner_id", "")),
            )
            if isinstance(raw.get("name"), str) and raw["name"].strip():
                device.name = _device_name(
                    self.hass, raw["name"], raw.get("category", "")
                )
            if isinstance(raw.get("product_name"), str) and raw["product_name"].strip():
                device.product_name = readable_label(raw["product_name"].strip())
            elif not device.product_name:
                device.product_name = ""
            if isinstance(raw.get("product_id"), str) and raw["product_id"].strip():
                device.product_id = str(raw["product_id"].strip())
            elif not device.product_id:
                device.product_id = ""
            if isinstance(raw.get("category"), str) and raw["category"].strip():
                device.category = str(raw["category"].strip())
            elif not device.category:
                device.category = ""
            if isinstance(raw.get("uid"), str):
                device.uid = str(raw["uid"])
            if isinstance(raw.get("owner_id"), str):
                device.owner_id = str(raw["owner_id"])
            device.online = bool(raw.get("online", device.online))
            label = redact_identifier(device_id)

            # Status determines freshness; static metadata is read only once.
            try:
                device.status = await self.client.async_get_status(device_id)
                device.last_update_success = True
            except TuyaUnsupportedError as err:
                # IoT Core-only devices serve values through the thing shadow,
                # not the legacy status endpoint. This is expected, not a failure.
                device.last_update_success = True
                device.status = {}
                _LOGGER.debug(
                    "Legacy status not supported for device %s: %s",
                    label,
                    error_label(err),
                )
            except TuyaAuthorizationError as err:
                device.last_update_success = False
                if err.code == ERR_API_NOT_AUTHORIZED:
                    api_denied = True
                _LOGGER.debug(
                    "No API permission for device %s: %s", label, error_label(err)
                )
            except (TuyaApiError, TuyaConnectionError) as err:
                device.last_update_success = False
                _LOGGER.debug("Cannot read device %s: %s", label, error_label(err))

            functions_key = f"{device_id}:functions"
            functions_retry_at = self._unsupported_metadata_until.get(
                functions_key, 0.0
            )
            if not device.functions and now >= functions_retry_at:
                try:
                    device.functions = await self.client.async_get_functions(device_id)
                except TuyaUnsupportedError as err:
                    self._unsupported_metadata_until[functions_key] = (
                        now + UNSUPPORTED_METADATA_RETRY_INTERVAL
                    )
                    _LOGGER.debug(
                        "Legacy functions not supported for device %s: %s",
                        label,
                        error_label(err),
                    )
                except TuyaAuthorizationError as err:
                    if err.code == ERR_API_NOT_AUTHORIZED:
                        api_denied = True
                    _LOGGER.debug(
                        "No function permission for %s: %s", label, error_label(err)
                    )
                except (TuyaApiError, TuyaConnectionError) as err:
                    _LOGGER.debug(
                        "Cannot read functions for %s: %s", label, error_label(err)
                    )
            specifications_key = f"{device_id}:specifications"
            specifications_retry_at = self._unsupported_metadata_until.get(
                specifications_key, 0.0
            )
            if not device.specifications and now >= specifications_retry_at:
                try:
                    device.specifications = await self.client.async_get_specifications(
                        device_id
                    )
                except TuyaUnsupportedError as err:
                    self._unsupported_metadata_until[specifications_key] = (
                        now + UNSUPPORTED_METADATA_RETRY_INTERVAL
                    )
                    _LOGGER.debug(
                        "Legacy specifications not supported for device %s: %s",
                        label,
                        error_label(err),
                    )
                except (TuyaApiError, TuyaConnectionError) as err:
                    _LOGGER.debug(
                        "Cannot read specifications for %s: %s",
                        label,
                        error_label(err),
                    )

            # Charger values change while charging. Refresh on a slower cadence
            # and retry quickly when the first response was empty or failed.
            last_refresh = self._last_shadow_refresh.get(device_id, 0.0)
            shadow_due = (
                not device.shadow or now - last_refresh >= SHADOW_REFRESH_INTERVAL
            )
            if self._enable_shadow and device.online and shadow_due:
                try:
                    device.shadow = await self.client.async_get_thing_shadow(device_id)
                    device.shadow_last_update_success = True
                    self._last_shadow_refresh[device_id] = now
                except TuyaAuthorizationError as err:
                    device.shadow_last_update_success = False
                    if err.code == ERR_API_NOT_AUTHORIZED:
                        iot_core_denied = True
                    _LOGGER.debug(
                        "No IoT Core permission for device %s: %s",
                        label,
                        error_label(err),
                    )
                except (TuyaApiError, TuyaConnectionError) as err:
                    device.shadow_last_update_success = False
                    _LOGGER.debug(
                        "Cannot read shadow for device %s: %s",
                        label,
                        error_label(err),
                    )
            devices[device_id] = device

        self._known = devices
        self.api_not_authorized = api_denied
        self.iot_core_not_authorized = iot_core_denied

        issue_state = (api_denied, iot_core_denied, len(devices))
        if self.config_entry.entry_id and issue_state != self._last_issue_state:
            async_update_issues(
                self.hass,
                self.config_entry.entry_id,
                api_not_authorized=api_denied,
                iot_core_not_authorized=iot_core_denied,
                device_count=len(devices),
            )
            self._last_issue_state = issue_state
        return devices

    async def async_send_command(
        self, device_id: str, code: str, value: object
    ) -> None:
        """Send a command, surface Tuya's denial as a repair and refresh data."""
        try:
            await self.client.async_send_command(device_id, code, value)
        except TuyaAuthorizationError as err:
            if err.code == ERR_NO_PERMISSION:
                if self.config_entry.entry_id:
                    async_update_command_issue(
                        self.hass, self.config_entry.entry_id, not_authorized=True
                    )
                raise ServiceValidationError(
                    translation_domain=DOMAIN,
                    translation_key="command_not_authorized",
                ) from err
            raise HomeAssistantError(
                translation_domain=DOMAIN,
                translation_key="command_rejected",
            ) from err
        except (TuyaApiError, TuyaConnectionError) as err:
            raise HomeAssistantError(
                translation_domain=DOMAIN,
                translation_key="send_command_failed",
            ) from err
        if self.config_entry.entry_id:
            async_update_command_issue(
                self.hass, self.config_entry.entry_id, not_authorized=False
            )
        device = (self.data or {}).get(device_id)
        if device is not None and battery_asleep(device.shadow):
            _LOGGER.info(
                "Device %s is asleep; the command takes effect when it wakes up",
                redact_identifier(device_id),
            )
        await self.async_request_refresh()

    async def async_set_charge_current(self, device_id: str, requested: float) -> int:
        """Set the charger's current and confirm it by reading the shadow back.

        Only ``x_charge_current`` is written, only to an allowed level at or
        below the installation limit, and only while the device is online. A
        cloud ``success`` is not trusted: the call succeeds only once the shadow
        reports the new value.
        """
        device = (self.data or {}).get(device_id)
        shadow = device.shadow if device is not None else {}
        levels = allowed_levels(shadow)
        age = self.shadow_age(device_id)
        if (
            device is None
            or not device.online
            or not device.shadow_last_update_success
            or age is None
            or age > CHARGE_SHADOW_STALE_AFTER
            or not supports_charge_control(shadow)
        ):
            raise HomeAssistantError(
                translation_domain=DOMAIN,
                translation_key="charge_control_unavailable",
            )
        target = pick_level(requested, levels)
        if target is None:
            raise ServiceValidationError(
                translation_domain=DOMAIN,
                translation_key="charge_current_invalid",
                translation_placeholders={
                    "requested": str(requested),
                    "levels": ", ".join(str(level) for level in levels),
                },
            )
        async with self._charge_lock:
            age = self.shadow_age(device_id)
            if (
                not device.online
                or not device.shadow_last_update_success
                or age is None
                or age > CHARGE_SHADOW_STALE_AFTER
                or not supports_charge_control(device.shadow)
            ):
                raise HomeAssistantError(
                    translation_domain=DOMAIN,
                    translation_key="charge_control_unavailable",
                )
            # Read the baseline inside the lock so a queued call never compares
            # against a setpoint the previous call has just changed.
            shadow = device.shadow
            if current_setpoint(shadow) == target:
                return target
            baseline_time = getattr(shadow.get(CHARGE_CURRENT_CODE), "time", None)
            try:
                await self.client.async_issue_shadow_property(
                    device_id, CHARGE_CURRENT_CODE, target
                )
            except TuyaAuthorizationError as err:
                raise HomeAssistantError(
                    translation_domain=DOMAIN,
                    translation_key="command_rejected",
                ) from err
            except (TuyaApiError, TuyaConnectionError) as err:
                raise HomeAssistantError(
                    translation_domain=DOMAIN,
                    translation_key="send_command_failed",
                ) from err
            _LOGGER.debug(
                "Charge-current write accepted for device %s, target=%s",
                redact_identifier(device_id),
                target,
            )
            for _ in range(CHARGE_CONFIRM_ATTEMPTS):
                await asyncio.sleep(CHARGE_CONFIRM_INTERVAL)
                try:
                    fresh = await self.client.async_get_thing_shadow(device_id)
                except (TuyaApiError, TuyaConnectionError):
                    continue
                prop = fresh.get(CHARGE_CURRENT_CODE)
                if current_setpoint(fresh) == target and (
                    getattr(prop, "time", None) != baseline_time
                ):
                    device.shadow = fresh
                    device.shadow_last_update_success = True
                    self._last_shadow_refresh[device_id] = time.monotonic()
                    self.async_update_listeners()
                    return target
        raise HomeAssistantError(
            translation_domain=DOMAIN,
            translation_key="charge_current_unconfirmed",
            translation_placeholders={"target": str(target)},
        )
