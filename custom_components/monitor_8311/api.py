# Copyright (c) 2026 Ian Clanton-Thuon. All rights reserved.
# SPDX-License-Identifier: MIT

"""Read-only client for the 8311 firmware metrics endpoint."""

import math

from aiohttp import ClientSession, ClientTimeout
from yarl import URL

from .const import METRIC_KEYS, METRICS_PATH

type Metrics = dict[str, float | None]


class InvalidMetrics(ValueError):
    """The endpoint did not return valid 8311 metrics."""


def normalize_url(value: str) -> str:
    """Accept an HTTP(S) origin, without credentials or an arbitrary request path."""
    url = URL(value)
    if (
        url.scheme not in {"http", "https"}
        or not url.host
        or url.user is not None
        or url.password is not None
        or url.path.rstrip("/")
        or url.query_string
        or url.fragment
    ):
        raise ValueError("Enter an HTTP(S) origin, such as https://192.168.11.1")

    return str(url.origin())


def parse_metrics(payload: object) -> Metrics:
    """Validate measurements, allowing non-finite optical power when there is no signal."""
    if not isinstance(payload, dict) or not set(METRIC_KEYS).issubset(payload):
        raise InvalidMetrics("The endpoint is missing required 8311 metrics")

    metrics: Metrics = {}
    for key in METRIC_KEYS:
        value = payload[key]
        if isinstance(value, bool) or not isinstance(value, (int, float, str)):
            raise InvalidMetrics(f"Invalid measurement: {key}")

        try:
            number = float(value)
        except (ValueError, OverflowError) as err:
            raise InvalidMetrics(f"Invalid measurement: {key}") from err

        if not math.isfinite(number):
            if key in {"rx_power_dBm", "tx_power_dBm"}:
                metrics[key] = None
                continue

            raise InvalidMetrics(f"Non-finite measurement: {key}")

        if key == "ploam_state" and (number < 0 or not number.is_integer()):
            raise InvalidMetrics("Invalid PLOAM state")

        metrics[key] = number

    return metrics


class MetricsClient:
    """Fetch metrics without authentication or commands on the ONT."""

    def __init__(self, session: ClientSession, base_url: str, verify_ssl: bool) -> None:
        self.session = session
        self.base_url = normalize_url(base_url)
        self.verify_ssl = verify_ssl

    async def async_get_metrics(self) -> Metrics:
        """Fetch and validate one JSON response."""
        async with self.session.get(
            self.base_url + METRICS_PATH,
            ssl=None if self.verify_ssl else False,
            timeout=ClientTimeout(total=10),
            allow_redirects=False,
        ) as response:
            response.raise_for_status()
            return parse_metrics(await response.json(content_type=None))
