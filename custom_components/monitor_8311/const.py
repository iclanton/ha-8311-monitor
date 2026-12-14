# Copyright (c) 2026 Ian Clanton-Thuon. All rights reserved.
# SPDX-License-Identifier: MIT

"""Constants for 8311 Monitor."""

from homeassistant.const import Platform

DOMAIN = "monitor_8311"
NAME = "8311 Monitor"
METRICS_PATH = "/cgi-bin/luci/8311/metrics"
PLATFORMS = [Platform.SENSOR, Platform.BINARY_SENSOR, Platform.NUMBER]
CONF_POLL_INTERVAL = "poll_interval"
CONF_NOTIFICATIONS = "temperature_notifications"
CPU_LIMIT = "cpu_warning_temperature"
OPTICS_LIMIT = "optics_warning_temperature"
HYSTERESIS = 3.0
DEFAULT_OPTIONS = {
    CONF_POLL_INTERVAL: 600,
    CONF_NOTIFICATIONS: False,
    CPU_LIMIT: 65.0,
    OPTICS_LIMIT: 55.0,
}
TEMPERATURE_GROUPS = {
    CPU_LIMIT: ("cpu1_tempC", "cpu2_tempC"),
    OPTICS_LIMIT: ("optic_tempC",),
}
METRIC_KEYS = (
    "cpu1_tempC",
    "cpu2_tempC",
    "optic_tempC",
    "module_voltage",
    "ploam_state",
    "rx_power_dBm",
    "tx_power_dBm",
    "tx_bias_mA",
)
PON_STATES = {
    0: "power_up",
    10: "initial",
    11: "off_sync",
    12: "profile_learning",
    20: "standby",
    23: "serial_number",
    30: "serial_number",
    40: "ranging",
    50: "operational",
    51: "associated",
    52: "pending",
    60: "intermittent_signal_loss",
    70: "emergency_stop",
    71: "emergency_stop_off_sync",
    72: "emergency_stop_in_sync",
    81: "downstream_tuning_off_sync",
    82: "downstream_tuning_profile_learning",
    90: "upstream_tuning",
}
PON_STATE_OPTIONS = list(dict.fromkeys(PON_STATES.values())) + ["unrecognized"]
