"""Check window areas and the stored schedule defaults in source or extracted XML."""

from math import isclose
from pathlib import Path
import sys
import xml.etree.ElementTree as ET


def areas(layout, width, height, stile, overlap=0):
    sliding = "X" in layout
    glass_height = max(0, height - 2 * stile)
    light = vent = 0
    for panel in layout:
        if sliding or panel == "A":
            light += max(0, width - 2 * stile) * glass_height
        else:
            light += width * height
        if panel in "XA":
            vent += width * height
    if sliding:
        deduction = 2 * max(0, overlap - stile) - max(0, overlap - 2 * stile)
        seams = 2 if layout == "OXXO" else len(layout) - 1
        light = max(0, light - seams * deduction * glass_height)
    return light, vent


def check(actual, expected):
    assert all(isclose(a, e, abs_tol=1e-9) for a, e in zip(actual, expected)), (actual, expected)


if __name__ == "__main__":
    check(areas("A", 0.7, 1.0, 0.05), (0.54, 0.70))
    check(areas("O", 0.6, 0.9, 0.05), (0.54, 0.0))
    check(areas("A", 0.08, 0.08, 0.05), (0.0, 0.0064))
    check(areas("XO", 0.7, 1.0, 0.05, 0.12), (0.972, 0.70))
    check(areas("OXO", 0.8, 1.0, 0.045, 0.12), (1.7199, 0.8))
    check(areas("XOX", 0.8, 1.0, 0.045, 0.12), (1.7199, 1.6))
    check(areas("OXXO", 0.8, 1.0, 0.045, 0.12), (2.366, 1.6))

    source = Path(__file__).resolve().parents[1] / "src" / "AU Multi Window" / "paramlist.xml"
    for path in (source, *map(Path, sys.argv[1:])):
        params = ET.parse(path).find(".//Parameters")
        values = {param.attrib["Name"]: param.findtext("Value") for param in params if "Name" in param.attrib}
        layout = values["cfg"].strip('"')
        assert values["transomType"].strip('"') == "None"
        width, height, frame, stile, overlap = map(float, (values[p] for p in (
            "A", "B", "frameWidth", "sashWidth", "overlap",
        )))
        width -= 2 * (float(values["studInsetX"]) + float(values["frameGapX"]))
        height -= 2 * (float(values["studInsetY"]) + float(values["frameGapY"]))
        panel_width = (width - 2 * frame + (len(layout) - 1) * overlap) / len(layout)
        check((float(values["glazedArea"]), float(values["ventArea"])),
              areas(layout, panel_width, height - 2 * frame, stile, overlap))
        print(f"OK   {path.name}: schedule defaults match area formulas")
    print("OK   awning, fixed, zero visible glass, and two-, three- and four-panel slider areas")
