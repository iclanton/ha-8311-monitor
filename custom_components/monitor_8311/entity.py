# Copyright (c) 2026 Ian Clanton-Thuon. All rights reserved.
# SPDX-License-Identifier: MIT

"""Device information shared by all monitoring entities."""

from homeassistant.helpers.device_registry import DeviceInfo
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .const import DOMAIN
from .coordinator import MonitorConfigEntry, MonitorCoordinator


class MonitorEntity(CoordinatorEntity[MonitorCoordinator]):
    """An entity belonging to one 8311 ONT device."""

    _attr_has_entity_name = True

    def __init__(self, entry: MonitorConfigEntry, key: str) -> None:
        super().__init__(entry.runtime_data)
        self._attr_unique_id = f"{entry.entry_id}_{key}"
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, entry.entry_id)},
            name=entry.title,
            model="8311 firmware ONT",
            configuration_url=entry.runtime_data.client.base_url,
        )
