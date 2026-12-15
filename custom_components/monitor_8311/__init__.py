# Copyright (c) 2026 Ian Clanton-Thuon. All rights reserved.
# SPDX-License-Identifier: MIT

"""8311 Monitor integration."""

from homeassistant.components import persistent_notification
from homeassistant.const import CONF_URL, CONF_VERIFY_SSL
from homeassistant.core import HomeAssistant
from homeassistant.helpers import config_validation as cv
from homeassistant.helpers.aiohttp_client import async_get_clientsession
from homeassistant.helpers.storage import Store

from .api import MetricsClient
from .const import DOMAIN, PLATFORMS, TEMPERATURE_GROUPS
from .coordinator import MonitorConfigEntry, MonitorCoordinator

CONFIG_SCHEMA = cv.config_entry_only_config_schema(DOMAIN)


async def async_setup_entry(hass: HomeAssistant, entry: MonitorConfigEntry) -> bool:
    """Set up an ONT device from a config entry."""
    client = MetricsClient(
        async_get_clientsession(hass),
        entry.data[CONF_URL],
        entry.data[CONF_VERIFY_SSL],
    )
    entry.runtime_data = coordinator = MonitorCoordinator(hass, entry, client)
    await coordinator.async_restore_warnings()
    await coordinator.async_config_entry_first_refresh()
    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    entry.async_on_unload(entry.add_update_listener(_async_options_updated))
    return True


async def _async_options_updated(hass: HomeAssistant, entry: MonitorConfigEntry) -> None:
    await entry.runtime_data.async_update_options()


async def async_unload_entry(hass: HomeAssistant, entry: MonitorConfigEntry) -> bool:
    """Unload device entities and stop polling."""
    return await hass.config_entries.async_unload_platforms(entry, PLATFORMS)


async def async_remove_entry(hass: HomeAssistant, entry: MonitorConfigEntry) -> None:
    """Remove only this device's temperature notifications."""
    for group in TEMPERATURE_GROUPS:
        persistent_notification.async_dismiss(hass, f"{DOMAIN}_{entry.entry_id}_{group}")

    await Store(hass, 1, f"{DOMAIN}.{entry.entry_id}.warnings").async_remove()
