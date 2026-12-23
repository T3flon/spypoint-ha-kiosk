"""Show the photos of SpyPoint trail cameras in Home Assistant."""

from __future__ import annotations

from homeassistant.const import Platform
from homeassistant.core import HomeAssistant
from homeassistant.helpers.device_registry import DeviceEntry

from .const import DOMAIN
from .coordinator import SpypointConfigEntry, SpypointCoordinator

PLATFORMS = [Platform.IMAGE]


async def async_setup_entry(hass: HomeAssistant, entry: SpypointConfigEntry) -> bool:
    """Set up SpyPoint Photos from a config entry."""
    coordinator = SpypointCoordinator(hass, entry)
    await coordinator.async_config_entry_first_refresh()
    entry.runtime_data = coordinator
    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    return True


async def async_unload_entry(hass: HomeAssistant, entry: SpypointConfigEntry) -> bool:
    """Unload a config entry."""
    return await hass.config_entries.async_unload_platforms(entry, PLATFORMS)


async def async_remove_config_entry_device(
    hass: HomeAssistant, entry: SpypointConfigEntry, device: DeviceEntry
) -> bool:
    """Allow deleting cameras that are no longer in the SpyPoint account."""
    return not any(
        domain == DOMAIN and camera_id in entry.runtime_data.data
        for domain, camera_id in device.identifiers
    )
