# Copyright (c) 2026 Ian Clanton-Thuon. All rights reserved.
# SPDX-License-Identifier: MIT

"""PON connectivity and temperature warning indicators."""

from homeassistant.components.binary_sensor import (
    BinarySensorDeviceClass,
    BinarySensorEntity,
    BinarySensorEntityDescription,
)
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from .const import CPU_LIMIT, OPTICS_LIMIT
from .coordinator import MonitorConfigEntry
from .entity import MonitorEntity

SENSORS = (
    BinarySensorEntityDescription(
        key="pon_link",
        translation_key="pon_link",
        device_class=BinarySensorDeviceClass.CONNECTIVITY,
    ),
    BinarySensorEntityDescription(
        key=CPU_LIMIT,
        translation_key="cpu_over_temperature",
        device_class=BinarySensorDeviceClass.PROBLEM,
    ),
    BinarySensorEntityDescription(
        key=OPTICS_LIMIT,
        translation_key="optics_over_temperature",
        device_class=BinarySensorDeviceClass.PROBLEM,
    ),
)


async def async_setup_entry(
    hass: HomeAssistant, entry: MonitorConfigEntry, async_add_entities: AddEntitiesCallback
) -> None:
    async_add_entities(MonitorBinarySensor(entry, description) for description in SENSORS)


class MonitorBinarySensor(MonitorEntity, BinarySensorEntity):
    """A connectivity or threshold condition."""

    def __init__(
        self, entry: MonitorConfigEntry, description: BinarySensorEntityDescription
    ) -> None:
        super().__init__(entry, description.key)
        self.entity_description = description

    @property
    def is_on(self) -> bool:
        key = self.entity_description.key
        if key == "pon_link":
            return self.coordinator.data["ploam_state"] in {50, 51}

        return self.coordinator.warnings[key]
