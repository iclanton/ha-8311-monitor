# Copyright (c) 2026 Ian Clanton-Thuon. All rights reserved.
# SPDX-License-Identifier: MIT

"""Shared Home Assistant test fixtures."""

import pytest
from pytest_homeassistant_custom_component.common import MockConfigEntry

from custom_components.monitor_8311.const import DOMAIN

BASE_URL = "https://192.0.2.1"


@pytest.fixture(autouse=True)
def custom_integrations(enable_custom_integrations):
    """Allow loading the local integration during HA tests."""
    yield


@pytest.fixture
def metrics():
    return {
        "cpu1_tempC": 53.86,
        "cpu2_tempC": 54.27,
        "optic_tempC": 40.12,
        "module_voltage": 3.23,
        "ploam_state": 51,
        "rx_power_dBm": -17.57,
        "tx_power_dBm": 5.7,
        "tx_bias_mA": 40.52,
    }


@pytest.fixture
def config_entry():
    return MockConfigEntry(
        domain=DOMAIN,
        title="Test ONT",
        unique_id=BASE_URL,
        data={"url": BASE_URL, "verify_ssl": False},
    )
