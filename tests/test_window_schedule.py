"""Check schedule defaults and interpret the derived strings with AC20 after building."""

from itertools import product
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
from uuid import uuid4
from xml.dom.minidom import parse


ROOT = Path(__file__).resolve().parents[1]
CASES = (
    ("XO", "None", "Sliding SF", "S-F", 1810, 1204),
    ("OX", "None", "Sliding FS", "F-S", 1450, 1200),
    ("OXO", "None", "Sliding FSF", "F-S-F", 2410, 1200),
    ("XOX", "None", "Sliding SFS", "S-F-S", 2410, 1200),
    ("OXXO", "None", "Sliding FSSF", "F-S-S-F", 3010, 1200),
    ("OXO", "O", "Sliding FSF + fixed highlight", "F-S-F / F", 2410, 1500),
    ("OXXO", "O", "Sliding FSSF + fixed highlight", "F-S-S-F / F", 3010, 1500),
    ("AO", "None", "Awning + fixed", "A-F", 1200, 1100),
    ("O", "A", "Fixed + awning highlight", "F / A", 850, 900),
    ("C", "None", "Casement", "C", 800, 1100),
    ("CO", "None", "Casement + fixed", "C-F", 1300, 1100),
    ("OC", "None", "Casement + fixed", "F-C", 1300, 1100),
    ("D", "None", "Double-hung", "DH", 800, 1100),
    ("DD", "None", "Double-hung", "DH-DH", 1600, 1100),
    ("L", "None", "Louvre", "L", 800, 1100),
    ("CDL", "None", "Casement + Double-hung + Louvre", "C-DH-L", 2300, 1100),
    ("O", "C", "Fixed + casement highlight", "F / C", 800, 1100),
    ("O", "D", "Fixed + double-hung highlight", "F / DH", 800, 1100),
    ("O", "L", "Fixed + louvre highlight", "F / L", 800, 1100),
)
PANEL_AREA_CASES = (
    # 700 mm panel width, 50 mm sash profiles and 1 m between head and sill at B = 1.1.
    # With a highlight, the fixed main row is 550 mm high and the highlight 400 mm high.
    ("C", "None", 0.8, 1.1, 0.006, "Left", "0.54000", "0.70000", 0, 1),
    ("C", "None", 0.8, 1.1, 0.006, "Right", "0.54000", "0.70000", 0, -1),
    ("D", "None", 0.8, 1.1, 0.006, "Left", "0.51000", "0.36750", 0, 1),
    ("L", "None", 0.8, 1.1, 0.006, "Left", "0.64350", "0.61100", 10, 1),
    ("L", "None", 0.8, 1.15, 0.01, "Left", "0.67535", "0.61100", 11, 1),
    ("CDL", "None", 2.3, 1.1, 0.006, "Left", "1.69350", "1.67850", 10, 1),
    ("O", "C", 0.8, 1.1, 0.006, "Right", "0.56500", "0.28000", 0, -1),
    ("O", "D", 0.8, 1.1, 0.006, "Left", "0.53500", "0.15750", 0, 1),
    ("O", "L", 0.8, 1.1, 0.006, "Left", "0.64240", "0.24440", 4, 1),
)
BRICK_CASES = (
    # Width/height entered, snap, stud and frame gaps per edge, expected openings and setout.
    (1800, 600, 1, 0, 0, 10, 10, "1810 x 600", "1810 x 600", "1790 x 580", 7, "1810 / 7C"),
    (844, 1204, 1, 5, 8, 10, 10, "850 x 1200", "840 x 1184", "820 x 1164", 14, "850 / 14C"),
    (1200, 599, 1, 0, 0, 10, 10, "1210 x 600", "1210 x 600", "1190 x 580", 7, "1210 / 7C"),
    (1440, 600, 1, 0, 0, 10, 10, "1450 x 600", "1450 x 600", "1430 x 580", 7, "1450 / 7C"),
    (2400, 1200, 1, 0, 0, 10, 10, "2410 x 1200", "2410 x 1200", "2390 x 1180", 14, "2410 / 14C"),
    (1795, 615, 0, 5, 8, 10, 10, "1795 x 615", "1785 x 599", "1765 x 579", 0, "1795 x 615"),
    (600, 400, 1, 0, 0, 10, 10, "610 x 429", "610 x 429", "590 x 409", 5, "610 / 5C"),
    (6000, 3600, 1, 0, 0, 10, 10, "5890 x 3600", "5890 x 3600", "5870 x 3580", 42, "5890 / 42C"),
)
DRAWING_CASES = (
    # X arrows point to the fixed neighbour. Zero means no sliding arrow.
    ("XO", "1,0"),
    ("OX", "0,-1"),
    ("OXO", "0,1,0"),
    ("XOX", "1,0,-1"),
    ("OXXO", "0,-1,1,0"),
    ("AO", "0,0"),
)
WIDE_CASES = (
    # Opening width, adjacent panel gaps, track depths, light and vent at 120 mm overlap.
    ("OXO", 2.26, "-120,-120", "10,55,10", "1.7199", "0.8000"),
    ("XOX", 2.26, "-120,-120", "55,10,55", "1.7199", "1.6000"),
    ("OXXO", 3.06, "-120,0,-120", "10,55,55,10", "2.3660", "1.6000"),
)
ROOM_CASES = (
    # One-metre-square clear panels, no overlap. FSF with 50 mm stiles has 2.43 m2 light and 1 m2 vent.
    ("OXO", 0, "0.000", "0.000", ""),
    ("OXO", 18.5, "1.850", "0.925", "PASS"),
    ("OXO", 20, "2.000", "1.000", "PASS"),  # exactly enough ventilation
    ("OXO", 21, "2.100", "1.050", "CHECK"),  # light passes, ventilation falls short
    ("A", 8.1, "0.810", "0.405", "PASS"),  # exactly enough light
    ("A", 10, "1.000", "0.500", "CHECK"),  # ventilation passes, light falls short
    ("O", 10, "1.000", "0.500", "CHECK"),  # fixed glass contributes no ventilation
    ("D", 7, "0.700", "0.350", "PASS"),
    ("D", 8, "0.800", "0.400", "CHECK"),
)
BAL_RATINGS = ("", "Low", "12.5", "19", "29", "40", "FZ")
PERFORMANCE_FIELDS = (
    "supplier", "supplierSeries", "productCode",
    "windClass", "serviceabilityPa", "ultimatePa", "waterPenetrationPa", "as2047Evidence",
    "balRequired", "balProduct", "balEvidence", "screenMesh", "balCheck",
    "nathersUValue", "nathersSHGC", "nathersOpeningPct", "nathersCode", "nathersAssessorNotes",
)


def run_ac20(*args, capture_output=False):
    result = subprocess.run([sys.executable, ROOT / "ac20.py", *args], cwd=ROOT,
                            text=True, stdout=subprocess.PIPE if capture_output else None)
    if result.returncode and result.stdout:
        print(result.stdout, flush=True)
    result.check_returncode()
    return result


def main():
    with TemporaryDirectory() as temp:
        work = Path(temp)
        run_ac20("extract", ROOT / "build-ac20" / "AU Multi Window.gsm", work)
        source = parse(str(work / "AU Multi Window.xml"))
        params = {p.getAttribute("Name"): p for p in
                  source.getElementsByTagName("Parameters")[0].childNodes if p.nodeType == p.ELEMENT_NODE}
        defaults = {
            "layoutDescription": "Sliding SF",
            "operationCode": "S-F",
            "frameSizeMM": "1790 x 1180",
            "glassSpec": "6.38 lam clear",
            "roomId": "",
            "roomFloorArea": 0,
            "requiredLightArea": 0,
            "requiredVentArea": 0,
            "windowAreaCheck": "",
            "masonrySizeMM": "1810 x 1200",
            "studSizeMM": "1810 x 1200",
            "brickSetout": "1810 / 14C",
            "brickCourseCount": 14,
            "casementHinge": "Left",
        }
        for name, expected in defaults.items():
            value = params[name].getElementsByTagName("Value")[0]
            assert value.firstChild.data == (f'"{expected}"' if isinstance(expected, str) else str(expected)), name
        print("OK   AC20 GSM schedule defaults", flush=True)
        for name in PERFORMANCE_FIELDS:
            assert params[name].tagName == "String", name
            assert params[name].getElementsByTagName("Value")[0].firstChild.data == '""', name
        print(f"OK   {len(PERFORMANCE_FIELDS)} blank AC20 performance schedule defaults", flush=True)
        assert float(params["ac_wido_sill"].getElementsByTagName("Value")[0].firstChild.data) == 0.05
        assert params["sillType"].getElementsByTagName("Value")[0].firstChild.data == '"Sloped brick"'
        print("OK   AC20 GSM reveal and sill defaults", flush=True)

        probes = work / "probes"
        probes.mkdir()
        def write_probe(filename, inputs, output):
            probe = source.cloneNode(deep=True)
            probe.documentElement.setAttribute("MainGUID", str(uuid4()).upper())
            # Probe the scripts alone, without loading the stock AC20 subtype library.
            ancestry = probe.getElementsByTagName("Ancestry")[0]
            for child in list(ancestry.childNodes):
                ancestry.removeChild(child)
            params = {p.getAttribute("Name"): p for p in
                      probe.getElementsByTagName("Parameters")[0].childNodes if p.nodeType == p.ELEMENT_NODE}
            for name, value in inputs.items():
                params[name].getElementsByTagName("Value")[0].firstChild.data = value
            script = probe.getElementsByTagName("Script_VL")[0]
            code = next(node for node in script.childNodes if node.nodeType == node.CDATA_SECTION_NODE)
            code.data += f"\nprint {output}\n"
            (probes / f"{filename}.xml").write_bytes(probe.toxml(encoding="UTF-8"))

        for layout, highlight, _, _, width_mm, height_mm in CASES:
            write_probe(f"{layout}-{highlight}", {
                "cfg": f'"{layout}"', "transomType": f'"{highlight}"', "brickSnap": "0",
                "A": str(width_mm / 1000), "B": str(height_mm / 1000), "frameGapX": "0", "frameGapY": "0",
            }, '"Schedule|", cfg, "|", transomType, "|", _description, "|", _operation, "|", _frameSize')
        for index, (layout, highlight, width, height, glass, hinge, _, _, blades, _) in enumerate(PANEL_AREA_CASES):
            blade_result = 'str(bladeCount[n + hasTransom], 1, 0)' if blades else '"0"'
            write_probe(f"panel-area-{index}", {
                "cfg": f'"{layout}"', "transomType": f'"{highlight}"', "brickSnap": "0",
                "A": str(width), "B": str(height), "frameGapX": "0", "frameGapY": "0",
                "sashWidth": "0.05", "glassThk": str(glass), "casementHinge": f'"{hinge}"',
            }, f'"PanelArea|{index}|", str(gArea, 7, 5), "|", str(vArea, 7, 5), "|", '
               f'{blade_result}, "|", str(casementDir, 1, 0)')
        for index, (width, height, snap, stud_x, stud_y, gap_x, gap_y, *_) in enumerate(BRICK_CASES):
            inputs = {"brickSnap": str(snap)}
            for key, mm in zip(("A", "B", "studInsetX", "studInsetY", "frameGapX", "frameGapY"),
                               (width, height, stud_x, stud_y, gap_x, gap_y)):
                inputs[key] = str(mm / 1000)
            write_probe(f"brick-{index}", inputs,
                        f'"Brick|{index}|", _masonrySize, "|", _studSize, "|", _frameSize, "|", '
                        'str(_courseCount, 1, 0), "|", _brickSize')
        for layout, _ in DRAWING_CASES:
            # Read the same directions used by both view scripts.
            output = ', ",", '.join(f'str(slideDir[{i}], 1, 0)' for i in range(1, len(layout) + 1))
            if layout == "OXXO":
                output += ', "|", str((panelLeft[3] - panelLeft[2] - cw) * 1000, 1, 0)'
            write_probe(f"drawing-{layout}", {"cfg": f'"{layout}"'}, f'"Drawing|", cfg, "|", {output}')
        for layout, width, *_ in WIDE_CASES:
            gaps = ', ",",\n'.join(
                f'str((panelLeft[{i + 1}] - panelLeft[{i}] - cw) * 1000, 1, 0)'
                for i in range(1, len(layout))
            )
            tracks = ', ",",\n'.join(f'str(panelDepth[{i}] * 1000, 1, 0)' for i in range(1, len(layout) + 1))
            write_probe(f"wide-{layout}", {
                "cfg": f'"{layout}"', "brickSnap": "0", "A": str(width), "B": "1.1",
                "frameGapX": "0", "frameGapY": "0", "overlap": "0.12",
            }, f'"Wide|", cfg, "|", {gaps}, "|",\n{tracks}, "|", str(cw, 5, 3), "|",\n'
               'str((panelLeft[n] + cw - xR) * 1000, 1, 0), "|", str(gArea, 6, 4), "|", str(vArea, 6, 4)')
        write_probe("wide-narrow", {
            "cfg": '"XOX"', "brickSnap": "0", "A": "0.9", "frameWidth": "0.15",
            "frameGapX": "0.025", "studInsetX": "0.025", "overlap": "0.15",
        }, '"Narrow|", str(panelOverlap * 1000, 1, 0), "|", str((panelLeft[3] - panelLeft[1] - cw) * 1000, 1, 0)')
        for i, (layout, area, *_) in enumerate(ROOM_CASES):
            write_probe(f"room-{i}", {
                "cfg": f'"{layout}"', "roomFloorArea": str(area), "brickSnap": "0",
                "A": str(len(layout) + 0.1), "B": "1.1",
                "frameGapX": "0", "frameGapY": "0", "overlap": "0", "sashWidth": "0.05",
            }, f'"Room|{i}|", str(_requiredLight, 5, 3), "|", str(_requiredVent, 5, 3), "|", _areaCheck')
        expected_bal_rows = set()
        for (required_rank, required), (product_rank, supplied) in product(enumerate(BAL_RATINGS), repeat=2):
            write_probe(f"bal-{required_rank}-{product_rank}", {
                "balRequired": f'"{required}"', "balProduct": f'"{supplied}"',
                "balCheck": '"CHECK"',  # The missing-input cases must clear a previous result.
            }, '"BAL|", balRequired, "|", balProduct, "|", _balCheck')
            status = ""
            if required and supplied:
                status = "OK" if product_rank >= required_rank else "CHECK"
            expected_bal_rows.add(f">BAL|{required}|{supplied}|{status}")
        result = run_ac20("raw", "convertlibrary", "-l", "UTF8", "-interpret", "-reportlevel", "2",
                          probes, work / "gsm", capture_output=True)
        rows = {line.strip() for line in result.stdout.splitlines() if ">Schedule|" in line}
        expected_rows = {
            f">Schedule|{layout}|{highlight}|{description}|{operation}|{width_mm} x {height_mm}"
            for layout, highlight, description, operation, width_mm, height_mm in CASES
        }
        assert rows == expected_rows, (rows, expected_rows)
        print(f"OK   {len(CASES)} layout, operation and frame size cases in AC20 GDL")
        rows = {line.strip() for line in result.stdout.splitlines() if ">PanelArea|" in line}
        expected_rows = {f">PanelArea|{index}|{light}|{vent}|{blades}|{direction}"
                         for index, (*_, light, vent, blades, direction) in enumerate(PANEL_AREA_CASES)}
        assert rows == expected_rows, (rows - expected_rows, expected_rows - rows)
        print(f"OK   {len(PANEL_AREA_CASES)} sash and highlight area, blade count and hinge cases in AC20 GDL")
        rows = {line.strip() for line in result.stdout.splitlines() if ">Brick|" in line}
        expected_rows = {
            f">Brick|{index}|{masonry}|{stud}|{frame}|{courses}|{setout}"
            for index, (*_, masonry, stud, frame, courses, setout) in enumerate(BRICK_CASES)
        }
        assert rows == expected_rows, (rows - expected_rows, expected_rows - rows)
        print(f"OK   {len(BRICK_CASES)} masonry snap, fitting clearance and setout cases in AC20 GDL")
        rows = {line.strip() for line in result.stdout.splitlines() if ">Drawing|" in line}
        expected_rows = {f">Drawing|{layout}|{directions}" + ("|0" if layout == "OXXO" else "")
                         for layout, directions in DRAWING_CASES}
        assert rows == expected_rows, (rows - expected_rows, expected_rows - rows)
        print(f"OK   {len(DRAWING_CASES)} drawing direction cases and the four-panel centre seam in AC20 GDL")
        rows = {line.strip() for line in result.stdout.splitlines() if ">Wide|" in line or ">Narrow|" in line}
        expected_rows = {f">Wide|{layout}|{gaps}|{tracks}|0.800|0|{light}|{vent}"
                         for layout, _, gaps, tracks, light, vent in WIDE_CASES} | {">Narrow|125|0"}
        assert rows == expected_rows, (rows - expected_rows, expected_rows - rows)
        print("OK   wider slider tracks, seams, equal widths and areas in AC20 GDL")
        rows = {line.strip() for line in result.stdout.splitlines() if ">Room|" in line}
        expected_rows = {f">Room|{i}|{light}|{vent}|{status}"
                         for i, (_, _, light, vent, status) in enumerate(ROOM_CASES)}
        assert rows == expected_rows, (rows - expected_rows, expected_rows - rows)
        print(f"OK   {len(ROOM_CASES)} room requirement and single-window PASS/CHECK cases in AC20 GDL")
        rows = {line.strip() for line in result.stdout.splitlines() if ">BAL|" in line}
        assert rows == expected_bal_rows, (rows - expected_bal_rows, expected_bal_rows - rows)
        print(f"OK   {len(expected_bal_rows)} required/product BAL combinations in AC20 GDL")


if __name__ == "__main__":
    main()
