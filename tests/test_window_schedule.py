"""Check schedule defaults and interpret the derived strings with AC20 after building."""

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
    ("OXO", "O", "Sliding FSF + fixed highlight", "F-S-F / F", 2410, 1500),
    ("OXXO", "O", "Sliding FSSF + fixed highlight", "F-S-S-F / F", 3010, 1500),
    ("AO", "None", "Awning + fixed", "A-F", 1200, 1100),
    ("O", "A", "Fixed + awning highlight", "F / A", 850, 900),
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
            "masonrySizeMM": "1810 x 1200",
            "studSizeMM": "1810 x 1200",
            "brickSetout": "1810 / 14C",
            "brickCourseCount": 14,
        }
        for name, expected in defaults.items():
            value = params[name].getElementsByTagName("Value")[0]
            assert value.firstChild.data == (f'"{expected}"' if isinstance(expected, str) else str(expected)), name
        print("OK   AC20 GSM schedule defaults", flush=True)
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
        result = run_ac20("raw", "convertlibrary", "-l", "UTF8", "-interpret", "-reportlevel", "2",
                          probes, work / "gsm", capture_output=True)
        rows = {line.strip() for line in result.stdout.splitlines() if ">Schedule|" in line}
        expected_rows = {
            f">Schedule|{layout}|{highlight}|{description}|{operation}|{width_mm} x {height_mm}"
            for layout, highlight, description, operation, width_mm, height_mm in CASES
        }
        assert rows == expected_rows, (rows, expected_rows)
        print(f"OK   {len(CASES)} layout, operation and frame size cases in AC20 GDL")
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


if __name__ == "__main__":
    main()
