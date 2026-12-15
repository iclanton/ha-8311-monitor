# Copyright (c) 2026 Ian Clanton-Thuon. All rights reserved.
# SPDX-License-Identifier: MIT

"""Tests for device entities, polling, warnings, and history-friendly defaults."""

import asyncio
from unittest.mock import AsyncMock, patch

import pytest
from aiohttp import ClientConnectionError
from homeassistant.config_entries import ConfigEntryState
from homeassistant.helpers import device_registry as dr
from homeassistant.helpers import entity_registry as er
from homeassistant.util.unit_system import US_CUSTOMARY_SYSTEM

from custom_components.monitor_8311.const import (
    CONF_NOTIFICATIONS,
    CONF_POLL_INTERVAL,
    CPU_LIMIT,
    DOMAIN,
    METRICS_PATH,
    OPTICS_LIMIT,
)

from .conftest import BASE_URL


def entity_id(hass, entry, key, domain="sensor"):
    return er.async_get(hass).async_get_entity_id(domain, DOMAIN, f"{entry.entry_id}_{key}")


async def setup_monitor(hass, config_entry, aioclient_mock, metrics):
    aioclient_mock.get(BASE_URL + METRICS_PATH, json=metrics)
    if hass.config_entries.async_get_entry(config_entry.entry_id) is None:
        config_entry.add_to_hass(hass)

    assert await hass.config_entries.async_setup(config_entry.entry_id)
    await hass.async_block_till_done()
    return config_entry.runtime_data


async def test_device_grouping_and_history_defaults(hass, config_entry, aioclient_mock, metrics):
    await setup_monitor(hass, config_entry, aioclient_mock, metrics)
    registry = er.async_get(hass)
    entries = er.async_entries_for_config_entry(registry, config_entry.entry_id)
    assert len(entries) == 13
    assert len({e.device_id for e in entries}) == 1
    device = dr.async_get(hass).async_get_device_by_identifier(
        identifier=(DOMAIN, config_entry.entry_id), config_entry_id=config_entry.entry_id
    )
    assert device is not None
    assert device.configuration_url == BASE_URL
    assert len([e for e in entries if e.disabled_by is not None]) == 5
    cpu_id = entity_id(hass, config_entry, "cpu1_tempC")
    assert hass.states.get(cpu_id).state == "53.9"
    assert hass.states.get(cpu_id).attributes["unit_of_measurement"] == "°C"
    link_id = entity_id(hass, config_entry, "pon_link", "binary_sensor")
    assert hass.states.get(link_id).state == "on"
    assert aioclient_mock.call_count == 1


@pytest.mark.parametrize(
    ("code", "state", "link"),
    [
        (51, "associated", "on"),
        (50, "operational", "on"),
        (60, "intermittent_signal_loss", "off"),
        (99, "unrecognized", "off"),
    ],
)
async def test_pon_enum(hass, config_entry, aioclient_mock, metrics, code, state, link):
    coordinator = await setup_monitor(hass, config_entry, aioclient_mock, metrics)
    pon_id = entity_id(hass, config_entry, "ploam_state")
    registry = er.async_get(hass)
    registry.async_update_entity(pon_id, disabled_by=None)
    await hass.config_entries.async_reload(config_entry.entry_id)
    await hass.async_block_till_done()
    coordinator = config_entry.runtime_data
    with patch.object(
        coordinator.client, "async_get_metrics", return_value=metrics | {"ploam_state": code}
    ):
        await coordinator.async_refresh()

    pon = hass.states.get(pon_id)
    assert pon.state == state
    assert pon.attributes["device_class"] == "enum"
    assert pon.attributes["raw_state_code"] == code
    assert state in pon.attributes["options"]
    assert hass.states.get(entity_id(hass, config_entry, "pon_link", "binary_sensor")).state == link


@pytest.mark.parametrize(
    ("group", "metric", "limit"),
    [(CPU_LIMIT, "cpu2_tempC", 65), (OPTICS_LIMIT, "optic_tempC", 55)],
)
async def test_warning_hysteresis_and_notifications(
    hass, config_entry, aioclient_mock, metrics, group, metric, limit
):
    config_entry.add_to_hass(hass)
    hass.config_entries.async_update_entry(config_entry, options={CONF_NOTIFICATIONS: True})
    coordinator = await setup_monitor(hass, config_entry, aioclient_mock, metrics)
    warning_id = entity_id(hass, config_entry, group, "binary_sensor")
    with (
        patch(
            "custom_components.monitor_8311.coordinator.persistent_notification.async_create"
        ) as create,
        patch(
            "custom_components.monitor_8311.coordinator.persistent_notification.async_dismiss"
        ) as dismiss,
        patch.object(coordinator.client, "async_get_metrics", new_callable=AsyncMock) as fetch,
    ):
        fetch.return_value = metrics | {metric: limit}
        await coordinator.async_refresh()
        assert hass.states.get(warning_id).state == "on"
        assert create.call_count == 1
        assert f"{limit:.1f}°C" in create.call_args.args[1]

        fetch.return_value = metrics | {metric: limit - 1}
        await coordinator.async_refresh()
        assert hass.states.get(warning_id).state == "on"
        assert create.call_count == 1
        dismiss.assert_not_called()

        fetch.side_effect = ClientConnectionError("offline")
        await coordinator.async_refresh()
        assert hass.states.get(warning_id).state == "unavailable"
        dismiss.assert_not_called()

        fetch.side_effect = None
        fetch.return_value = metrics | {metric: limit - 3}
        await coordinator.async_refresh()
        assert hass.states.get(warning_id).state == "off"
        dismiss.assert_called_once_with(hass, coordinator.notification_id(group))


async def test_edit_limit_persists_without_extra_poll(hass, config_entry, aioclient_mock, metrics):
    coordinator = await setup_monitor(hass, config_entry, aioclient_mock, metrics)
    number_id = entity_id(hass, config_entry, CPU_LIMIT, "number")
    warning_id = entity_id(hass, config_entry, CPU_LIMIT, "binary_sensor")
    with patch(
        "custom_components.monitor_8311.coordinator.persistent_notification.async_create"
    ) as create:
        await hass.services.async_call(
            "number", "set_value", {"entity_id": number_id, "value": 50}, blocking=True
        )
        await hass.async_block_till_done()
        assert config_entry.options[CPU_LIMIT] == 50
        assert hass.states.get(warning_id).state == "on"
        assert aioclient_mock.call_count == 1
        create.assert_not_called()

        hass.config_entries.async_update_entry(
            config_entry, options=dict(config_entry.options) | {CONF_NOTIFICATIONS: True}
        )
        await hass.async_block_till_done()
        assert create.call_count == 1

        hass.config_entries.async_update_entry(
            config_entry, options=dict(config_entry.options) | {CONF_NOTIFICATIONS: False}
        )
        await hass.async_block_till_done()
        await coordinator.async_refresh()
        assert create.call_count == 1

    await hass.config_entries.async_reload(config_entry.entry_id)
    await hass.async_block_till_done()
    assert config_entry.options[CPU_LIMIT] == 50
    assert float(hass.states.get(number_id).state) == 50


@pytest.mark.parametrize(
    ("group", "metric", "limit"),
    [(CPU_LIMIT, "cpu2_tempC", 65), (OPTICS_LIMIT, "optic_tempC", 55)],
)
@pytest.mark.parametrize("peak", [None, 500])
async def test_active_warning_survives_reload_until_cooled(
    hass, config_entry, aioclient_mock, metrics, group, metric, limit, peak
):
    config_entry.add_to_hass(hass)
    hass.config_entries.async_update_entry(config_entry, options={CONF_NOTIFICATIONS: True})
    coordinator = await setup_monitor(hass, config_entry, aioclient_mock, metrics)
    warning_id = entity_id(hass, config_entry, group, "binary_sensor")

    with patch.object(
        coordinator.client,
        "async_get_metrics",
        return_value=metrics | {metric: peak if peak is not None else limit},
    ):
        await coordinator.async_refresh()

    assert hass.states.get(warning_id).state == "on"
    await hass.config_entries.async_unload(config_entry.entry_id)

    with (
        patch(
            "custom_components.monitor_8311.api.MetricsClient.async_get_metrics",
            return_value=metrics | {metric: peak - 4 if peak is not None else limit - 1},
        ),
        patch(
            "custom_components.monitor_8311.coordinator.persistent_notification.async_create"
        ) as create,
    ):
        assert await hass.config_entries.async_setup(config_entry.entry_id)
        await hass.async_block_till_done()

    assert config_entry.runtime_data is not coordinator
    assert hass.states.get(warning_id).state == "on"
    create.assert_called_once()

    coordinator = config_entry.runtime_data
    with patch.object(
        coordinator.client, "async_get_metrics", return_value=metrics | {metric: limit - 1}
    ):
        await coordinator.async_refresh()

    assert hass.states.get(warning_id).state == "on"
    with patch.object(
        coordinator.client, "async_get_metrics", return_value=metrics | {metric: limit - 3}
    ):
        await coordinator.async_refresh()

    assert hass.states.get(warning_id).state == "off"
    with patch(
        "custom_components.monitor_8311.api.MetricsClient.async_get_metrics",
        return_value=metrics | {metric: limit - 1},
    ):
        await hass.config_entries.async_reload(config_entry.entry_id)
        await hass.async_block_till_done()

    assert hass.states.get(warning_id).state == "off"


async def test_restored_warning_requires_fresh_data(hass, config_entry, aioclient_mock, metrics):
    coordinator = await setup_monitor(hass, config_entry, aioclient_mock, metrics)
    warning_id = entity_id(hass, config_entry, CPU_LIMIT, "binary_sensor")
    with patch.object(
        coordinator.client, "async_get_metrics", return_value=metrics | {"cpu1_tempC": 65}
    ):
        await coordinator.async_refresh()

    await hass.config_entries.async_unload(config_entry.entry_id)
    with patch(
        "custom_components.monitor_8311.api.MetricsClient.async_get_metrics",
        side_effect=ClientConnectionError("offline"),
    ):
        assert not await hass.config_entries.async_setup(config_entry.entry_id)
        await hass.async_block_till_done()

    assert config_entry.state == ConfigEntryState.SETUP_RETRY
    assert hass.states.get(warning_id).state == "unavailable"
    with patch(
        "custom_components.monitor_8311.api.MetricsClient.async_get_metrics",
        return_value=metrics | {"cpu1_tempC": 64},
    ):
        await hass.config_entries.async_reload(config_entry.entry_id)
        await hass.async_block_till_done()

    assert hass.states.get(warning_id).state == "on"


async def test_options_during_poll_save_do_not_clear_fresh_warning(
    hass, config_entry, aioclient_mock, metrics
):
    coordinator = await setup_monitor(hass, config_entry, aioclient_mock, metrics)
    warning_id = entity_id(hass, config_entry, CPU_LIMIT, "binary_sensor")
    saving = asyncio.Event()
    resume_save = asyncio.Event()
    options_started = asyncio.Event()
    save = coordinator._warning_store.async_save
    update_options = coordinator.async_update_options

    async def delayed_save(data):
        if not saving.is_set():
            saving.set()
            await resume_save.wait()

        await save(data)

    async def observed_options_update():
        options_started.set()
        await update_options()

    with (
        patch.object(coordinator._warning_store, "async_save", side_effect=delayed_save),
        patch.object(coordinator, "async_update_options", side_effect=observed_options_update),
        patch.object(
            coordinator.client, "async_get_metrics", return_value=metrics | {"cpu1_tempC": 65}
        ),
    ):
        poll = hass.async_create_task(coordinator.async_refresh())
        await saving.wait()
        hass.config_entries.async_update_entry(config_entry, options={CONF_POLL_INTERVAL: 900})
        await options_started.wait()
        resume_save.set()
        await poll
        await hass.async_block_till_done()

    assert hass.states.get(warning_id).state == "on"
    with patch(
        "custom_components.monitor_8311.api.MetricsClient.async_get_metrics",
        return_value=metrics | {"cpu1_tempC": 64},
    ):
        await hass.config_entries.async_reload(config_entry.entry_id)
        await hass.async_block_till_done()

    assert hass.states.get(warning_id).state == "on"


async def test_removed_device_does_not_restore_warning(hass, config_entry, aioclient_mock, metrics):
    from custom_components.monitor_8311 import async_remove_entry
    from custom_components.monitor_8311.api import MetricsClient
    from custom_components.monitor_8311.coordinator import MonitorCoordinator

    coordinator = await setup_monitor(hass, config_entry, aioclient_mock, metrics)
    with patch.object(
        coordinator.client, "async_get_metrics", return_value=metrics | {"cpu1_tempC": 65}
    ):
        await coordinator.async_refresh()

    await async_remove_entry(hass, config_entry)
    replacement = MonitorCoordinator(
        hass, config_entry, MetricsClient(coordinator.client.session, BASE_URL, False)
    )
    await replacement.async_restore_warnings()
    await replacement.async_evaluate_warnings(metrics | {"cpu1_tempC": 64})
    assert not replacement.warnings[CPU_LIMIT]


@pytest.mark.parametrize("existing_entities", [False, True])
async def test_warning_limits_default_to_celsius_with_fahrenheit_system(
    hass, config_entry, aioclient_mock, metrics, existing_entities
):
    hass.config.units = US_CUSTOMARY_SYSTEM
    config_entry.add_to_hass(hass)
    if existing_entities:
        for key in (CPU_LIMIT, OPTICS_LIMIT):
            er.async_get(hass).async_get_or_create(
                "number", DOMAIN, f"{config_entry.entry_id}_{key}", config_entry=config_entry
            )

    await setup_monitor(hass, config_entry, aioclient_mock, metrics)
    for key, expected in ((CPU_LIMIT, 65), (OPTICS_LIMIT, 55)):
        number_id = entity_id(hass, config_entry, key, "number")
        state = hass.states.get(number_id)
        assert state.attributes["unit_of_measurement"] == "°C"
        assert (state.attributes["min"], state.attributes["max"]) == (20, 100)
        assert float(state.state) == expected

        await hass.services.async_call(
            "number", "set_value", {"entity_id": number_id, "value": 60}, blocking=True
        )
        await hass.async_block_till_done()
        assert config_entry.options[key] == 60

    assert hass.config.units.temperature_unit == "°F"


async def test_explicit_warning_unit_preference_survives_reload(
    hass, config_entry, aioclient_mock, metrics
):
    hass.config.units = US_CUSTOMARY_SYSTEM
    await setup_monitor(hass, config_entry, aioclient_mock, metrics)
    number_id = entity_id(hass, config_entry, CPU_LIMIT, "number")
    registry = er.async_get(hass)
    registry.async_update_entity_options(number_id, "number", {"unit_of_measurement": "°F"})
    await hass.config_entries.async_reload(config_entry.entry_id)
    await hass.async_block_till_done()
    state = hass.states.get(number_id)
    assert state.attributes["unit_of_measurement"] == "°F"
    assert float(state.state) == 149

    await hass.services.async_call(
        "number", "set_value", {"entity_id": number_id, "value": 140}, blocking=True
    )
    await hass.async_block_till_done()
    assert config_entry.options[CPU_LIMIT] == 60


async def test_failure_does_not_display_stale_temperatures(
    hass, config_entry, aioclient_mock, metrics
):
    coordinator = await setup_monitor(hass, config_entry, aioclient_mock, metrics)
    cpu_id = entity_id(hass, config_entry, "cpu1_tempC")
    with patch.object(
        coordinator.client, "async_get_metrics", side_effect=ClientConnectionError("offline")
    ):
        await coordinator.async_refresh()

    assert hass.states.get(cpu_id).state == "unavailable"
    hass.config_entries.async_update_entry(config_entry, options={CPU_LIMIT: 70})
    await hass.async_block_till_done()
    assert hass.states.get(cpu_id).state == "unavailable"
    assert await hass.config_entries.async_unload(config_entry.entry_id)
    assert config_entry.state == ConfigEntryState.NOT_LOADED


async def test_diagnostics_do_not_include_address(hass, config_entry, aioclient_mock, metrics):
    from custom_components.monitor_8311.diagnostics import async_get_config_entry_diagnostics

    await setup_monitor(hass, config_entry, aioclient_mock, metrics)
    diagnostics = await async_get_config_entry_diagnostics(hass, config_entry)
    assert BASE_URL not in str(diagnostics)
    assert config_entry.entry_id not in str(diagnostics)
    assert diagnostics["metrics"]["cpu1_tempC"] == 53.86
