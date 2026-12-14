# Copyright (c) 2026 Ian Clanton-Thuon. All rights reserved.
# SPDX-License-Identifier: MIT

"""Tests for UI setup, reconfiguration, options, and localized metadata."""

import json
from pathlib import Path
from unittest.mock import AsyncMock, patch

import pytest
from homeassistant.config_entries import SOURCE_RECONFIGURE, SOURCE_USER
from homeassistant.data_entry_flow import FlowResultType

from custom_components.monitor_8311.const import (
    DEFAULT_OPTIONS,
    DOMAIN,
    METRICS_PATH,
    PON_STATE_OPTIONS,
)

from .conftest import BASE_URL


async def test_setup_and_duplicate(hass, aioclient_mock, metrics):
    aioclient_mock.get(BASE_URL + METRICS_PATH, json=metrics)
    with patch(
        "custom_components.monitor_8311.async_setup_entry", new=AsyncMock(return_value=True)
    ):
        result = await hass.config_entries.flow.async_init(DOMAIN, context={"source": SOURCE_USER})
        assert result["type"] == FlowResultType.FORM
        result = await hass.config_entries.flow.async_configure(
            result["flow_id"], {"url": BASE_URL + "/", "verify_ssl": False}
        )
        assert result["type"] == FlowResultType.CREATE_ENTRY
        assert result["data"] == {"url": BASE_URL, "verify_ssl": False}
        await hass.async_block_till_done()
        duplicate = await hass.config_entries.flow.async_init(
            DOMAIN,
            context={"source": SOURCE_USER},
            data={"url": BASE_URL, "verify_ssl": False},
        )
        assert duplicate["type"] == FlowResultType.ABORT
        assert duplicate["reason"] == "already_configured"


@pytest.mark.parametrize(
    ("url", "payload", "errors"),
    [
        (BASE_URL + "/bad", {}, {"url": "invalid_url"}),
        (BASE_URL, {}, {"base": "invalid_metrics"}),
    ],
)
async def test_invalid_configuration(hass, aioclient_mock, url, payload, errors):
    aioclient_mock.get(BASE_URL + METRICS_PATH, json=payload)
    result = await hass.config_entries.flow.async_init(
        DOMAIN, context={"source": SOURCE_USER}, data={"url": url, "verify_ssl": False}
    )
    assert result["type"] == FlowResultType.FORM
    assert result["errors"] == errors


async def test_reconfigure_same_origin(hass, config_entry, aioclient_mock, metrics):
    config_entry.add_to_hass(hass)
    aioclient_mock.get(BASE_URL + METRICS_PATH, json=metrics)
    with patch.object(hass.config_entries, "async_reload", return_value=True):
        result = await hass.config_entries.flow.async_init(
            DOMAIN,
            context={"source": SOURCE_RECONFIGURE, "entry_id": config_entry.entry_id},
        )
        result = await hass.config_entries.flow.async_configure(
            result["flow_id"], {"url": BASE_URL, "verify_ssl": True}
        )
        assert result["type"] == FlowResultType.ABORT
        assert result["reason"] == "reconfigure_successful"
        assert config_entry.data["verify_ssl"] is True


async def test_options(hass, config_entry):
    config_entry.add_to_hass(hass)
    result = await hass.config_entries.options.async_init(config_entry.entry_id)
    assert result["type"] == FlowResultType.FORM
    options = DEFAULT_OPTIONS | {"poll_interval": 900, "temperature_notifications": True}
    result = await hass.config_entries.options.async_configure(result["flow_id"], options)
    assert result["type"] == FlowResultType.CREATE_ENTRY
    assert config_entry.options == options


def test_localizable_enum_and_notification_catalog():
    root = Path(__file__).parents[1] / "custom_components" / DOMAIN
    source = json.loads((root / "strings.json").read_text())
    english = json.loads((root / "translations" / "en.json").read_text())
    assert source == english
    assert set(source["entity"]["sensor"]["pon_state"]["state"]) == set(PON_STATE_OPTIONS)
    for group in ("cpu_warning_temperature", "optics_warning_temperature"):
        issue = source["issues"][group]
        assert "{name}" in issue["title"]
        assert "{temperature}" in issue["description"]
        assert "{limit}" in issue["description"]
