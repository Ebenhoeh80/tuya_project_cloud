"""The Tuya Project Cloud integration."""

from __future__ import annotations

import logging
from datetime import timedelta
from typing import Any

import voluptuous as vol
from homeassistant.config_entries import ConfigEntry
from homeassistant.const import Platform
from homeassistant.core import HomeAssistant, ServiceCall, SupportsResponse
from homeassistant.exceptions import (
    ConfigEntryAuthFailed,
    ConfigEntryNotReady,
    ServiceValidationError,
)
from homeassistant.helpers import config_validation as cv
from homeassistant.helpers import device_registry as dr
from homeassistant.helpers import issue_registry as ir
from homeassistant.helpers.aiohttp_client import async_get_clientsession
from homeassistant.helpers.event import async_track_time_interval
from homeassistant.helpers.typing import ConfigType

from .api import (
    TuyaApiError,
    TuyaAuthenticationError,
    TuyaOpenApi,
)
from .charge_controller import DITHER_TICK
from .const import (
    ATTR_DEVICE_ID,
    ATTR_INCLUDE_SHADOW,
    CONF_ACCESS_ID,
    CONF_ACCESS_SECRET,
    CONF_REGION,
    ISSUE_API_NOT_AUTHORIZED,
    ISSUE_COMMAND_NOT_AUTHORIZED,
    ISSUE_IOT_CORE_NOT_AUTHORIZED,
    ISSUE_REGION_MISMATCH,
    PLATFORMS,
    SERVICE_GET_DEVICE_STATUS,
)
from .const import (
    DOMAIN as DOMAIN,
)
from .coordinator import TuyaProjectCloudCoordinator
from .stream_proxy import TuyaStreamProxy
from .utils import error_label, redact_value
from .webrtc import TuyaWebRTCManager

_LOGGER = logging.getLogger(__name__)


async def async_setup(hass: HomeAssistant, config: ConfigType) -> bool:
    """Register the read-only status service once per Home Assistant instance."""

    async def _async_get_device_status(call: ServiceCall) -> dict[str, Any]:
        """Return cached, redacted device data without contacting the device."""
        device_id = str(call.data[ATTR_DEVICE_ID])
        include_shadow = bool(call.data.get(ATTR_INCLUDE_SHADOW, False))
        for entry in hass.config_entries.async_entries(DOMAIN):
            coordinator = getattr(entry, "runtime_data", None)
            devices = getattr(coordinator, "data", None)
            if not isinstance(devices, dict) or device_id not in devices:
                continue
            device = devices[device_id]
            result: dict[str, Any] = {
                "name": getattr(device, "name", ""),
                "online": bool(getattr(device, "online", False)),
                "status": redact_value(getattr(device, "status", {})),
            }
            if include_shadow:
                result["shadow"] = {
                    code: redact_value(getattr(prop, "value", prop))
                    for code, prop in getattr(device, "shadow", {}).items()
                }
            return result
        raise ServiceValidationError(
            translation_domain=DOMAIN,
            translation_key="device_not_found",
        )

    hass.services.async_register(
        DOMAIN,
        SERVICE_GET_DEVICE_STATUS,
        _async_get_device_status,
        schema=vol.Schema(
            {
                vol.Required(ATTR_DEVICE_ID): cv.string,
                vol.Optional(ATTR_INCLUDE_SHADOW, default=False): cv.boolean,
            }
        ),
        supports_response=SupportsResponse.OPTIONAL,
    )
    return True


def async_migrate_legacy_device_identifiers(
    hass: HomeAssistant, entry: ConfigEntry
) -> int:
    """Remove legacy core-Tuya identifiers from this integration's devices.

    Versions before 0.4.45 could attach ("tuya", device_id) to registry devices.
    Removing that identifier is safe because it only targets identifiers matching
    this config entry's own (DOMAIN, device_id) identifiers. Foreign config-entry
    associations and all other identifiers remain untouched.
    """
    registry = dr.async_get(hass)
    migrated = 0
    for device_entry in dr.async_entries_for_config_entry(registry, entry.entry_id):
        own_ids = {
            identifier[1]
            for identifier in device_entry.identifiers
            if identifier[0] == DOMAIN
        }
        legacy_ids = {("tuya", device_id) for device_id in own_ids}
        remaining = device_entry.identifiers - legacy_ids
        if remaining == device_entry.identifiers:
            continue
        registry.async_update_device(
            device_entry.id,
            new_identifiers=remaining,
        )
        migrated += 1
    if migrated:
        _LOGGER.debug("Removed legacy Tuya identifiers from %s devices", migrated)
    return migrated


async def async_cleanup_device_registry(
    hass: HomeAssistant, entry: ConfigEntry, coordinator: Any
) -> None:
    """Detach registry devices that the cloud project no longer reports.

    Only entries carrying this integration's own identifier are considered, so
    devices belonging to other integrations are never touched. Detach only this
    config entry; Home Assistant removes the device record itself once no config
    entry references it. Entity IDs and unique IDs of existing devices stay
    unchanged.
    """
    data = coordinator.data if isinstance(coordinator.data, dict) else {}
    if not data or not getattr(coordinator, "last_update_success", True):
        # An empty or failed refresh must never delete devices from the registry.
        return
    registry = dr.async_get(hass)
    current_ids = set(data)
    removed = 0
    for device_entry in dr.async_entries_for_config_entry(registry, entry.entry_id):
        own_ids = {
            identifier[1]
            for identifier in device_entry.identifiers
            if identifier[0] == DOMAIN
        }
        if own_ids and not own_ids.intersection(current_ids):
            registry.async_update_device(
                device_entry.id, remove_config_entry_id=entry.entry_id
            )
            removed += 1
    if removed:
        _LOGGER.debug("Detached %s stale Tuya device registry entries", removed)


async def async_setup_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    """Set up Tuya Project Cloud from a config entry."""
    client = TuyaOpenApi(
        async_get_clientsession(hass),
        entry.data[CONF_ACCESS_ID],
        entry.data[CONF_ACCESS_SECRET],
        entry.data[CONF_REGION],
    )
    coordinator = TuyaProjectCloudCoordinator(hass, entry, client)
    try:
        await coordinator.async_config_entry_first_refresh()
    except ConfigEntryAuthFailed:
        raise
    except TuyaAuthenticationError as err:
        _LOGGER.debug("Authentication failed during setup: %s", error_label(err))
        raise ConfigEntryAuthFailed(
            translation_domain=DOMAIN,
            translation_key="authentication_failed",
        ) from err
    except (TuyaApiError, OSError) as err:
        # Authorization and transient API errors must not become an
        # unhandled exception during setup; retrying is always safer.
        _LOGGER.debug("Setup failed: %s", error_label(err))
        raise ConfigEntryNotReady(
            translation_domain=DOMAIN,
            translation_key="setup_failed",
        ) from err

    entry.runtime_data = coordinator
    async_migrate_legacy_device_identifiers(hass, entry)
    await async_cleanup_device_registry(hass, entry, coordinator)
    await hass.config_entries.async_forward_entry_setups(
        entry, [Platform(platform) for platform in PLATFORMS]
    )
    entry.async_on_unload(
        async_track_time_interval(
            hass,
            coordinator.charge_controller.async_tick,
            timedelta(seconds=DITHER_TICK),
        )
    )
    return True


async def async_unload_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    """Unload a config entry."""
    unloaded = await hass.config_entries.async_unload_platforms(
        entry, [Platform(platform) for platform in PLATFORMS]
    )
    if unloaded:
        proxy = hass.data.get(DOMAIN, {}).get("stream_proxy")
        coordinator = getattr(entry, "runtime_data", None)
        if isinstance(proxy, TuyaStreamProxy) and coordinator is not None:
            proxy.unregister_coordinator(coordinator)
        webrtc = getattr(coordinator, "webrtc", None)
        if isinstance(webrtc, TuyaWebRTCManager):
            await webrtc.async_close()
    return unloaded


async def async_remove_entry(hass: HomeAssistant, entry: ConfigEntry) -> None:
    """Remove repairs that belong to a deleted config entry."""
    for issue in (
        ISSUE_API_NOT_AUTHORIZED,
        ISSUE_COMMAND_NOT_AUTHORIZED,
        ISSUE_IOT_CORE_NOT_AUTHORIZED,
        ISSUE_REGION_MISMATCH,
    ):
        ir.async_delete_issue(hass, DOMAIN, f"{entry.entry_id}_{issue}")
