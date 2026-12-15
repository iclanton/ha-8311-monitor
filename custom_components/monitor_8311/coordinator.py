# Copyright (c) 2026 Ian Clanton-Thuon. All rights reserved.
# SPDX-License-Identifier: MIT

"""Shared polling, hysteresis, and opt-in temperature notifications."""

import asyncio
import logging
from datetime import timedelta

from aiohttp import ClientError
from homeassistant.components import persistent_notification
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.storage import Store
from homeassistant.helpers.translation import async_get_translations
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed

from .api import Metrics, MetricsClient
from .const import (
    CONF_NOTIFICATIONS,
    CONF_POLL_INTERVAL,
    DEFAULT_OPTIONS,
    DOMAIN,
    HYSTERESIS,
    TEMPERATURE_GROUPS,
)

_LOGGER = logging.getLogger(__name__)
type MonitorConfigEntry = ConfigEntry[MonitorCoordinator]


class MonitorCoordinator(DataUpdateCoordinator[Metrics]):
    """Poll once for every entity on the device."""

    def __init__(
        self, hass: HomeAssistant, entry: MonitorConfigEntry, client: MetricsClient
    ) -> None:
        self.client = client
        self._warning_lock = asyncio.Lock()
        self._latest_metrics: Metrics | None = None
        self.warnings = dict.fromkeys(TEMPERATURE_GROUPS, False)
        self._warning_store = Store[dict[str, bool]](
            hass, 1, f"{DOMAIN}.{entry.entry_id}.warnings", atomic_writes=True
        )
        self._notification_states: dict[str, bool] = {}
        super().__init__(
            hass,
            _LOGGER,
            name=DOMAIN,
            config_entry=entry,
            update_interval=timedelta(
                seconds=entry.options.get(CONF_POLL_INTERVAL, DEFAULT_OPTIONS[CONF_POLL_INTERVAL])
            ),
            always_update=True,
        )

    @property
    def options(self) -> dict:
        """Return persisted options, including defaults for newly added settings."""
        assert self.config_entry is not None
        return DEFAULT_OPTIONS | dict(self.config_entry.options)

    def notification_id(self, group: str) -> str:
        """Return a device-scoped notification ID."""
        assert self.config_entry is not None
        return f"{DOMAIN}_{self.config_entry.entry_id}_{group}"

    async def async_restore_warnings(self) -> None:
        """Restore hysteresis latches, never temperatures or connectivity."""
        if (stored := await self._warning_store.async_load()) is None:
            return

        if not isinstance(stored, dict) or any(
            not isinstance(stored.get(group), bool) for group in TEMPERATURE_GROUPS
        ):
            _LOGGER.warning("Ignoring invalid stored temperature warning state")
            return

        self.warnings.update({group: stored[group] for group in TEMPERATURE_GROUPS})

    async def async_evaluate_warnings(self, metrics: Metrics) -> None:
        """Raise at the limit and clear only after cooling by the hysteresis amount."""
        assert self.config_entry is not None
        options = self.options
        previous = self.warnings.copy()
        for group, keys in TEMPERATURE_GROUPS.items():
            readings = [metrics[key] for key in keys]
            if any(value is None for value in readings):
                raise ValueError("Temperature measurements must be finite")

            hottest = max(value for value in readings if value is not None)
            limit = options[group]
            if hottest >= limit:
                self.warnings[group] = True
            elif hottest <= limit - HYSTERESIS:
                self.warnings[group] = False

        if self.warnings != previous:
            await self._warning_store.async_save(self.warnings.copy())

        for group, keys in TEMPERATURE_GROUPS.items():
            hottest = max(value for key in keys if (value := metrics[key]) is not None)
            limit = options[group]
            notify = options[CONF_NOTIFICATIONS] and self.warnings[group]
            if self._notification_states.get(group) == notify:
                continue

            notification_id = self.notification_id(group)
            if notify:
                translations = await async_get_translations(
                    self.hass, self.hass.config.language, "issues", {DOMAIN}
                )
                prefix = f"component.{DOMAIN}.issues.{group}"
                placeholders = {
                    "name": self.config_entry.title,
                    "temperature": f"{hottest:.1f}",
                    "limit": f"{limit:.1f}",
                }
                persistent_notification.async_create(
                    self.hass,
                    translations[f"{prefix}.description"].format(**placeholders),
                    title=translations[f"{prefix}.title"].format(**placeholders),
                    notification_id=notification_id,
                )
            else:
                persistent_notification.async_dismiss(self.hass, notification_id)

            self._notification_states[group] = notify

    async def _async_update_data(self) -> Metrics:
        try:
            metrics = await self.client.async_get_metrics()
        except (ClientError, TimeoutError, ValueError) as err:
            raise UpdateFailed(f"Unable to read valid ONT metrics: {err}") from err

        async with self._warning_lock:
            self._latest_metrics = metrics
            await self.async_evaluate_warnings(metrics)
        return metrics

    async def async_update_options(self) -> None:
        """Apply limits and notifications immediately without another ONT request."""
        self.update_interval = timedelta(seconds=self.options[CONF_POLL_INTERVAL])
        async with self._warning_lock:
            if self._latest_metrics is not None:
                await self.async_evaluate_warnings(self._latest_metrics)
                self.async_update_listeners()
