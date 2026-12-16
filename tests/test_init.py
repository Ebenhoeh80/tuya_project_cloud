"""Tests for integration setup and unload."""

from __future__ import annotations

from unittest.mock import AsyncMock, MagicMock, patch

import pytest
from homeassistant.config_entries import ConfigEntryState
from homeassistant.exceptions import (
    ConfigEntryAuthFailed,
    ConfigEntryNotReady,
    ServiceValidationError,
)
from homeassistant.helpers import device_registry as dr
from pytest_homeassistant_custom_component.common import MockConfigEntry

from custom_components.tuya_project_cloud import (
    async_cleanup_device_registry,
    async_migrate_legacy_device_identifiers,
    async_remove_entry,
    async_setup,
    async_setup_entry,
)
from custom_components.tuya_project_cloud.api import (
    TuyaApiError,
    TuyaAuthenticationError,
    TuyaAuthorizationError,
    TuyaConnectionError,
    TuyaDevice,
    TuyaShadowProperty,
)
from custom_components.tuya_project_cloud.const import (
    DOMAIN,
    SERVICE_GET_DEVICE_STATUS,
)


@pytest.fixture
def suppress_reauth(hass):
    """Keep the automatic reauth flow from outliving an auth-failure test."""
    with patch.object(
        hass.config_entries.flow,
        "async_init",
        AsyncMock(return_value={"type": "abort", "reason": "already_configured"}),
    ):
        yield


@pytest.mark.asyncio
async def test_setup_entry_success(hass, mock_config_entry) -> None:
    """A successful setup stores the coordinator in runtime_data."""
    mock_config_entry.add_to_hass(hass)
    coordinator = MagicMock()
    coordinator.async_config_entry_first_refresh = AsyncMock()
    forward = AsyncMock()
    with (
        patch(
            "custom_components.tuya_project_cloud.TuyaOpenApi",
            return_value=MagicMock(),
        ),
        patch(
            "custom_components.tuya_project_cloud.TuyaProjectCloudCoordinator",
            return_value=coordinator,
        ),
        patch.object(hass.config_entries, "async_forward_entry_setups", forward),
    ):
        assert await hass.config_entries.async_setup(mock_config_entry.entry_id)
    assert mock_config_entry.state is ConfigEntryState.LOADED
    assert mock_config_entry.runtime_data is coordinator
    forwarded = {str(platform) for platform in forward.call_args.args[1]}
    assert "camera" in forwarded


@pytest.mark.asyncio
async def test_setup_auth_failed(hass, mock_config_entry, suppress_reauth) -> None:
    """Auth errors become ConfigEntryAuthFailed."""
    mock_config_entry.add_to_hass(hass)
    coordinator = MagicMock()
    coordinator.async_config_entry_first_refresh = AsyncMock(
        side_effect=ConfigEntryAuthFailed("bad")
    )
    with (
        patch(
            "custom_components.tuya_project_cloud.TuyaOpenApi", return_value=MagicMock()
        ),
        patch(
            "custom_components.tuya_project_cloud.TuyaProjectCloudCoordinator",
            return_value=coordinator,
        ),
    ):
        await hass.config_entries.async_setup(mock_config_entry.entry_id)
    assert mock_config_entry.state is ConfigEntryState.SETUP_ERROR


@pytest.mark.asyncio
async def test_setup_not_ready(hass, mock_config_entry) -> None:
    """Connection errors become ConfigEntryNotReady."""
    mock_config_entry.add_to_hass(hass)
    coordinator = MagicMock()
    coordinator.async_config_entry_first_refresh = AsyncMock(
        side_effect=TuyaConnectionError("offline")
    )
    with (
        patch(
            "custom_components.tuya_project_cloud.TuyaOpenApi", return_value=MagicMock()
        ),
        patch(
            "custom_components.tuya_project_cloud.TuyaProjectCloudCoordinator",
            return_value=coordinator,
        ),
    ):
        await hass.config_entries.async_setup(mock_config_entry.entry_id)
    assert mock_config_entry.state is ConfigEntryState.SETUP_RETRY


@pytest.mark.asyncio
async def test_status_service_is_read_only_and_redacted(
    hass, mock_config_entry
) -> None:
    """The status service returns cached data and never writes to a device."""
    assert await async_setup(hass, {})
    mock_config_entry.add_to_hass(hass)
    coordinator = MagicMock()
    client = MagicMock()
    client.async_send_command = AsyncMock()
    coordinator.client = client
    coordinator.data = {
        "dev1": TuyaDevice(
            id="dev1",
            name="Socket",
            category="cz",
            product_id="p1",
            online=True,
            status={"switch": True, "hls_url": "https://example.invalid/live.m3u8"},
            shadow={
                "x_debug": TuyaShadowProperty("x_debug", {"token": "secret-value"})
            },
        )
    }
    mock_config_entry.runtime_data = coordinator

    result = await hass.services.async_call(
        DOMAIN,
        SERVICE_GET_DEVICE_STATUS,
        {"device_id": "dev1", "include_shadow": True},
        blocking=True,
        return_response=True,
    )

    assert result["name"] == "Socket"
    assert result["status"]["switch"] is True
    assert result["status"]["hls_url"] == "**REDACTED**"
    assert result["shadow"]["x_debug"]["token"] == "**REDACTED**"
    client.async_send_command.assert_not_called()


@pytest.mark.asyncio
async def test_status_service_rejects_unknown_device(hass, mock_config_entry) -> None:
    """Unknown devices produce a localized validation error."""
    assert await async_setup(hass, {})
    mock_config_entry.add_to_hass(hass)
    coordinator = MagicMock()
    coordinator.data = {}
    mock_config_entry.runtime_data = coordinator

    with pytest.raises(ServiceValidationError):
        await hass.services.async_call(
            DOMAIN,
            SERVICE_GET_DEVICE_STATUS,
            {"device_id": "unknown"},
            blocking=True,
            return_response=True,
        )


@pytest.mark.asyncio
async def test_remove_entry_deletes_issues(hass, mock_config_entry) -> None:
    """Deleting a config entry also removes its repairs."""
    with patch(
        "custom_components.tuya_project_cloud.ir.async_delete_issue"
    ) as delete_issue:
        await async_remove_entry(hass, mock_config_entry)
    assert delete_issue.call_count == 4
    assert all(
        call.args[1] == "tuya_project_cloud" for call in delete_issue.call_args_list
    )


@pytest.mark.asyncio
async def test_setup_authorization_error_retries(hass, mock_config_entry) -> None:
    """An authorization error during setup must not become an unhandled error."""
    mock_config_entry.add_to_hass(hass)
    coordinator = MagicMock()
    coordinator.async_config_entry_first_refresh = AsyncMock(
        side_effect=TuyaAuthorizationError("denied")
    )
    with (
        patch(
            "custom_components.tuya_project_cloud.TuyaOpenApi", return_value=MagicMock()
        ),
        patch(
            "custom_components.tuya_project_cloud.TuyaProjectCloudCoordinator",
            return_value=coordinator,
        ),
    ):
        await hass.config_entries.async_setup(mock_config_entry.entry_id)
    assert mock_config_entry.state is ConfigEntryState.SETUP_RETRY


def test_migration_removes_only_matching_legacy_tuya_identifier(
    hass, mock_config_entry
) -> None:
    """Legacy shared identifiers are removed without detaching foreign entries."""
    mock_config_entry.add_to_hass(hass)
    foreign_entry = MockConfigEntry(domain="tuya", title="Core Tuya")
    foreign_entry.add_to_hass(hass)
    registry = dr.async_get(hass)

    device = registry.async_get_or_create(
        config_entry_id=mock_config_entry.entry_id,
        identifiers={(DOMAIN, "dev1")},
    )
    device = registry.async_update_device(
        device.id,
        merge_identifiers={("tuya", "dev1")},
        add_config_entry_id=foreign_entry.entry_id,
    )

    migrated = async_migrate_legacy_device_identifiers(hass, mock_config_entry)

    assert migrated == 1
    updated = registry.async_get(device.id)
    assert updated is not None
    assert updated.identifiers == {(DOMAIN, "dev1")}
    assert mock_config_entry.entry_id in updated.config_entries
    assert foreign_entry.entry_id in updated.config_entries


@pytest.mark.asyncio
async def test_registry_cleanup_is_conservative(hass, mock_config_entry) -> None:
    """Only stale devices of this integration are detached after a full refresh."""
    mock_config_entry.add_to_hass(hass)
    registry = dr.async_get(hass)
    current = registry.async_get_or_create(
        config_entry_id=mock_config_entry.entry_id,
        identifiers={(DOMAIN, "dev1")},
    )
    stale = registry.async_get_or_create(
        config_entry_id=mock_config_entry.entry_id,
        identifiers={(DOMAIN, "dev2")},
    )
    foreign = registry.async_get_or_create(
        config_entry_id=mock_config_entry.entry_id,
        identifiers={("tuya", "dev3")},
    )
    foreign_config_entry = MockConfigEntry(domain="tuya", title="Core Tuya")
    foreign_config_entry.add_to_hass(hass)
    shared = registry.async_get_or_create(
        config_entry_id=mock_config_entry.entry_id,
        identifiers={(DOMAIN, "dev4"), ("tuya", "dev4")},
    )
    shared = registry.async_update_device(
        shared.id, add_config_entry_id=foreign_config_entry.entry_id
    )
    coordinator = MagicMock()
    coordinator.data = {"dev1": MagicMock()}
    coordinator.last_update_success = True

    await async_cleanup_device_registry(hass, mock_config_entry, coordinator)

    assert registry.async_get(current.id) is not None
    stale_entry = registry.async_get(stale.id)
    assert stale_entry is None
    foreign_device = registry.async_get(foreign.id)
    assert foreign_device is not None
    assert mock_config_entry.entry_id in foreign_device.config_entries
    shared_entry = registry.async_get(shared.id)
    assert shared_entry is not None
    assert mock_config_entry.entry_id not in shared_entry.config_entries
    assert foreign_config_entry.entry_id in shared_entry.config_entries

    coordinator.data = {}
    await async_cleanup_device_registry(hass, mock_config_entry, coordinator)
    assert registry.async_get(foreign.id) is not None


@pytest.mark.asyncio
async def test_unload_entry_unloads_every_platform(hass, mock_config_entry) -> None:
    """Unloading removes all forwarded platforms."""
    with patch.object(
        hass.config_entries, "async_unload_platforms", AsyncMock(return_value=True)
    ) as unload:
        from custom_components.tuya_project_cloud import async_unload_entry

        assert await async_unload_entry(hass, mock_config_entry) is True
    platforms = {str(platform) for platform in unload.call_args.args[1]}
    assert platforms == {
        "binary_sensor",
        "camera",
        "climate",
        "cover",
        "event",
        "fan",
        "light",
        "number",
        "select",
        "sensor",
        "switch",
    }


@pytest.mark.asyncio
async def test_unload_entry_forgets_camera_proxy_routes(
    hass, mock_config_entry
) -> None:
    """A successful unload removes stale proxy routes for this entry."""
    from custom_components.tuya_project_cloud import async_unload_entry
    from custom_components.tuya_project_cloud.stream_proxy import TuyaStreamProxy

    coordinator = MagicMock()
    mock_config_entry.runtime_data = coordinator
    proxy = MagicMock(spec=TuyaStreamProxy)
    hass.data.setdefault("tuya_project_cloud", {})["stream_proxy"] = proxy
    with patch.object(
        hass.config_entries, "async_unload_platforms", AsyncMock(return_value=True)
    ):
        assert await async_unload_entry(hass, mock_config_entry) is True
    proxy.unregister_coordinator.assert_called_once_with(coordinator)


@pytest.mark.asyncio
async def test_setup_errors_use_localized_keys(hass, mock_config_entry) -> None:
    """Setup failures never pass raw API text into the UI."""
    coordinator = MagicMock()
    coordinator.async_config_entry_first_refresh = AsyncMock(
        side_effect=TuyaAuthenticationError("secret-value")
    )
    with (
        patch(
            "custom_components.tuya_project_cloud.TuyaOpenApi", return_value=MagicMock()
        ),
        patch(
            "custom_components.tuya_project_cloud.TuyaProjectCloudCoordinator",
            return_value=coordinator,
        ),
        pytest.raises(ConfigEntryAuthFailed) as auth_err,
    ):
        await async_setup_entry(hass, mock_config_entry)
    assert auth_err.value.translation_key == "authentication_failed"
    assert "secret-value" not in str(auth_err.value)

    coordinator.async_config_entry_first_refresh = AsyncMock(
        side_effect=TuyaApiError("secret-value")
    )
    with (
        patch(
            "custom_components.tuya_project_cloud.TuyaOpenApi", return_value=MagicMock()
        ),
        patch(
            "custom_components.tuya_project_cloud.TuyaProjectCloudCoordinator",
            return_value=coordinator,
        ),
        pytest.raises(ConfigEntryNotReady) as retry_err,
    ):
        await async_setup_entry(hass, mock_config_entry)
    assert retry_err.value.translation_key == "setup_failed"
    assert "secret-value" not in str(retry_err.value)
