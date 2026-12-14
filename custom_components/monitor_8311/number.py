# Copyright (c) 2026 Ian Clanton-Thuon. All rights reserved.
# SPDX-License-Identifier: MIT

"""Persisted, per-device temperature warning limits."""

from homeassistant.components.number import NumberDeviceClass, NumberEntity, NumberMode
from homeassistant.const import CONF_UNIT_OF_MEASUREMENT, UnitOfTemperature
from homeassistant.core import HomeAssistant
from homeassistant.helpers import entity_registry as er
from homeassistant.helpers.entity import EntityCategory
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from .const import TEMPERATURE_GROUPS
from .coordinator import MonitorConfigEntry
from .entity import MonitorEntity


async def async_setup_entry(
    hass: HomeAssistant, entry: MonitorConfigEntry, async_add_entities: AddEntitiesCallback
) -> None:
    async_add_entities(TemperatureLimit(entry, key) for key in TEMPERATURE_GROUPS)


class TemperatureLimit(MonitorEntity, NumberEntity):
    """A warning setting, not a hardware temperature cap."""

    _attr_entity_category = EntityCategory.CONFIG
    _attr_device_class = NumberDeviceClass.TEMPERATURE
    _attr_native_unit_of_measurement = UnitOfTemperature.CELSIUS
    _attr_native_min_value = 20
    _attr_native_max_value = 100
    _attr_native_step = 1
    _attr_mode = NumberMode.BOX

    def __init__(self, entry: MonitorConfigEntry, key: str) -> None:
        super().__init__(entry, key)
        self._entry = entry
        self._key = key
        self._attr_translation_key = key

    async def async_added_to_hass(self) -> None:
        await super().async_added_to_hass()
        assert self.registry_entry is not None
        options = self.registry_entry.options.get("number", {})
        if CONF_UNIT_OF_MEASUREMENT not in options:
            # NumberEntity has no suggested unit; preserve explicit unit preferences.
            self.registry_entry = er.async_get(self.hass).async_update_entity_options(
                self.entity_id,
                "number",
                options | {CONF_UNIT_OF_MEASUREMENT: UnitOfTemperature.CELSIUS},
            )
            self.async_registry_entry_updated()

    @property
    def available(self) -> bool:
        return True

    @property
    def native_value(self) -> float:
        return self.coordinator.options[self._key]

    async def async_set_native_value(self, value: float) -> None:
        """Save the threshold without writing anything to the ONT."""
        self.hass.config_entries.async_update_entry(
            self._entry, options=dict(self._entry.options) | {self._key: value}
        )
