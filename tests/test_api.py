# Copyright (c) 2026 Ian Clanton-Thuon. All rights reserved.
# SPDX-License-Identifier: MIT

"""Tests for endpoint validation and malformed firmware data."""

import pytest

from custom_components.monitor_8311.api import InvalidMetrics, normalize_url, parse_metrics


@pytest.mark.parametrize(
    "url",
    [
        "file:///etc/passwd",
        "https://user:password@192.0.2.1",
        "https://192.0.2.1/other-endpoint",
        "https://192.0.2.1?query=value",
        "https://192.0.2.1#fragment",
        "not a URL",
    ],
)
def test_invalid_origins(url):
    with pytest.raises(ValueError):
        normalize_url(url)


def test_normalized_origin():
    assert normalize_url("https://EXAMPLE.COM/") == "https://example.com"
    assert normalize_url("http://[2001:db8::1]:8080/") == "http://[2001:db8::1]:8080"


@pytest.mark.parametrize("invalid", ["<html>Log in</html>", {}, {"cpu1_tempC": 52}])
def test_missing_metrics(invalid):
    with pytest.raises(InvalidMetrics):
        parse_metrics(invalid)


@pytest.mark.parametrize(
    ("key", "invalid"),
    [
        ("cpu1_tempC", "nan"),
        ("cpu2_tempC", True),
        ("optic_tempC", None),
        ("module_voltage", "invalid"),
        ("ploam_state", 51.5),
        ("ploam_state", -1),
    ],
)
def test_invalid_measurements(metrics, key, invalid):
    metrics[key] = invalid
    with pytest.raises(InvalidMetrics):
        parse_metrics(metrics)


def test_no_optical_signal_does_not_invent_zero_power(metrics):
    metrics["rx_power_dBm"] = "-inf"
    metrics["tx_power_dBm"] = "nan"
    parsed = parse_metrics(metrics)
    assert parsed["rx_power_dBm"] is None
    assert parsed["tx_power_dBm"] is None
    assert parsed["cpu1_tempC"] == 53.86
