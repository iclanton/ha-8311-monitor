# Copyright (c) 2026 Ian Clanton-Thuon. All rights reserved.
# SPDX-License-Identifier: MIT

"""Ensure distributed brand images match their editable SVG source."""

from pathlib import Path

import pytest
from resvg_py import svg_to_bytes

BRAND = Path(__file__).resolve().parents[1] / "custom_components" / "monitor_8311" / "brand"


@pytest.mark.parametrize(("size", "filename"), [(256, "icon.png"), (512, "icon@2x.png")])
def test_png_matches_svg(size, filename):
    expected = svg_to_bytes(
        svg_path=str(BRAND / "icon.svg"),
        width=size,
        height=size,
        skip_system_fonts=True,
    )
    assert (BRAND / filename).read_bytes() == expected, (
        f"{filename} does not match icon.svg. Regenerate with: python scripts/render_icon.py"
    )
