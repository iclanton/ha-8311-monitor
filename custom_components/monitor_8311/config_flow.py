# Copyright (c) 2026 Ian Clanton-Thuon. All rights reserved.
# SPDX-License-Identifier: MIT

"""UI configuration for a read-only 8311 metrics endpoint."""

from typing import Any

import voluptuous as vol
from aiohttp import ClientError
from homeassistant.config_entries import ConfigFlow, OptionsFlow
from homeassistant.const import CONF_URL, CONF_VERIFY_SSL
from homeassistant.core import callback
from homeassistant.data_entry_flow import FlowResult
from homeassistant.helpers.aiohttp_client import async_get_clientsession

from .api import InvalidMetrics, MetricsClient, normalize_url
from .const import (
    CONF_NOTIFICATIONS,
    CONF_POLL_INTERVAL,
    CPU_LIMIT,
    DEFAULT_OPTIONS,
    DOMAIN,
    NAME,
    OPTICS_LIMIT,
)
from .coordinator import MonitorConfigEntry


def connection_schema(data: dict[str, Any]) -> vol.Schema:
    return vol.Schema(
        {
            vol.Required(CONF_URL, default=data.get(CONF_URL, "https://192.168.11.1")): str,
            vol.Required(CONF_VERIFY_SSL, default=data.get(CONF_VERIFY_SSL, True)): bool,
        }
    )


def options_schema(options: dict[str, Any]) -> vol.Schema:
    return vol.Schema(
        {
            vol.Required(CONF_POLL_INTERVAL, default=options[CONF_POLL_INTERVAL]): vol.All(
                vol.Coerce(int), vol.Range(min=30, max=3600)
            ),
            vol.Required(CPU_LIMIT, default=options[CPU_LIMIT]): vol.All(
                vol.Coerce(float), vol.Range(min=20, max=100)
            ),
            vol.Required(OPTICS_LIMIT, default=options[OPTICS_LIMIT]): vol.All(
                vol.Coerce(float), vol.Range(min=20, max=100)
            ),
            vol.Required(CONF_NOTIFICATIONS, default=options[CONF_NOTIFICATIONS]): bool,
        }
    )


class MonitorConfigFlow(ConfigFlow, domain=DOMAIN):
    """Configure an ONT without usernames, passwords, SSH or MQTT."""

    VERSION = 1

    async def _async_connection_step(
        self, step_id: str, user_input: dict[str, Any] | None
    ) -> FlowResult:
        errors: dict[str, str] = {}
        entry = self._get_reconfigure_entry() if step_id == "reconfigure" else None
        if user_input is not None:
            try:
                url = normalize_url(user_input[CONF_URL])
            except ValueError:
                errors[CONF_URL] = "invalid_url"
            else:
                try:
                    await MetricsClient(
                        async_get_clientsession(self.hass), url, user_input[CONF_VERIFY_SSL]
                    ).async_get_metrics()
                except (InvalidMetrics, ValueError):
                    errors["base"] = "invalid_metrics"
                except (ClientError, TimeoutError):
                    errors["base"] = "cannot_connect"
                else:
                    await self.async_set_unique_id(url)
                    if entry is None or entry.unique_id != url:
                        self._abort_if_unique_id_configured()
                    data = {CONF_URL: url, CONF_VERIFY_SSL: user_input[CONF_VERIFY_SSL]}
                    if entry is not None:
                        return self.async_update_reload_and_abort(
                            entry, data_updates=data, unique_id=url
                        )

                    return self.async_create_entry(title=NAME, data=data)

        return self.async_show_form(
            step_id=step_id,
            data_schema=connection_schema(
                user_input or (dict(entry.data) if entry is not None else {})
            ),
            errors=errors,
        )

    async def async_step_user(self, user_input: dict[str, Any] | None = None) -> FlowResult:
        return await self._async_connection_step("user", user_input)

    async def async_step_reconfigure(self, user_input: dict[str, Any] | None = None) -> FlowResult:
        return await self._async_connection_step("reconfigure", user_input)

    @staticmethod
    @callback
    def async_get_options_flow(config_entry: MonitorConfigEntry) -> OptionsFlow:
        return MonitorOptionsFlow()


class MonitorOptionsFlow(OptionsFlow):
    """Configure polling, temperature limits and opt-in notifications."""

    async def async_step_init(self, user_input: dict[str, Any] | None = None) -> FlowResult:
        if user_input is not None:
            return self.async_create_entry(title="", data=user_input)

        return self.async_show_form(
            step_id="init",
            data_schema=options_schema(DEFAULT_OPTIONS | dict(self.config_entry.options)),
        )
