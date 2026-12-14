# Copyright (c) 2026 Ian Clanton-Thuon. All rights reserved.
# SPDX-License-Identifier: MIT

"""Diagnostics without network addresses, identifiers or credentials."""

from homeassistant.core import HomeAssistant

from .coordinator import MonitorConfigEntry


async def async_get_config_entry_diagnostics(
    hass: HomeAssistant, entry: MonitorConfigEntry
) -> dict:
    return {
        "options": entry.runtime_data.options,
        "metrics": entry.runtime_data.data,
        "temperature_warnings": entry.runtime_data.warnings,
        "last_update_success": entry.runtime_data.last_update_success,
    }
