# Copyright (c) 2026 Ian Clanton-Thuon. All rights reserved.
# SPDX-License-Identifier: MIT

"""Export the SVG icon at Home Assistant's standard PNG sizes."""

from pathlib import Path

from resvg_py import svg_to_bytes

BRAND = Path(__file__).resolve().parents[1] / "custom_components" / "monitor_8311" / "brand"
if __name__ == "__main__":
    for dimension, filename in ((256, "icon.png"), (512, "icon@2x.png")):
        output = BRAND / filename
        output.write_bytes(
            svg_to_bytes(
                svg_path=str(BRAND / "icon.svg"),
                width=dimension,
                height=dimension,
                skip_system_fonts=True,
            )
        )
        print(f"Rendered {output.relative_to(BRAND.parent.parent.parent)}")
