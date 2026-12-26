"""Rivable for Home Assistant: one Hub per vehicle, and entities that listen to it."""

from __future__ import annotations

from homeassistant.config_entries import ConfigEntry
from homeassistant.const import Platform
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import ConfigEntryAuthFailed, ConfigEntryNotReady
from homeassistant.helpers.aiohttp_client import async_get_clientsession

from rivable import Cloud, Hub, Keys, MemoryStore, RivableError, SignInError

from .const import CONF_KEYS, CONF_VEHICLE

PLATFORMS = [Platform.NUMBER, Platform.SENSOR, Platform.SWITCH]
type RivableEntry = ConfigEntry[Hub]


async def async_setup_entry(hass: HomeAssistant, entry: RivableEntry) -> bool:
    cloud = Cloud(MemoryStore(Keys.from_dict(entry.data[CONF_KEYS])), async_get_clientsession(hass))
    try:
        vehicle = await cloud.vehicle(entry.data[CONF_VEHICLE])
    except SignInError as e:
        raise ConfigEntryAuthFailed(str(e)) from e
    except RivableError as e:
        raise ConfigEntryNotReady(str(e)) from e
    hub = Hub(cloud, vehicle, on_signed_out=lambda: entry.async_start_reauth(hass))
    entry.runtime_data = hub
    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    await hub.start()
    entry.async_on_unload(hub.stop)
    return True


async def async_unload_entry(hass: HomeAssistant, entry: RivableEntry) -> bool:
    return await hass.config_entries.async_unload_platforms(entry, PLATFORMS)
