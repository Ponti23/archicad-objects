"""Check AU Door schedule defaults and derived strings with AC20 after building."""

from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
from uuid import uuid4
from xml.dom.minidom import parse

ROOT = Path(__file__).resolve().parents[1]
DOOR_CASES = (
    # doorType, cfg, hingeSide, leafCount, description, operation
    ("Hinged", "H", "Left", 4, "Single hinged", "H-LH"),
    ("Hinged", "H", "Right", 4, "Single hinged", "H-RH"),
    ("Hinged", "HH", "Left", 4, "Double hinged (pair)", "H-LH-PAIR"),
    ("Hinged", "Hh", "Left", 4, "Double hinged (uneven)", "H-LH-PAIR"),
    ("Sliding", "XO", "Left", 4, "Sliding SF", "S-F"),
    ("Sliding", "OX", "Left", 4, "Sliding FS", "F-S"),
    ("Sliding", "OXXO", "Left", 4, "Sliding FSSF", "F-S-S-F"),
    ("Stacker", "XXX", "Left", 4, "Stacker SSS", "S-S-S"),
    ("Cavity Slider", "C", "Left", 4, "Cavity slider", "CS"),
    ("Cavity Slider", "CC", "Left", 4, "Double cavity slider", "CS-PAIR"),
    ("Bifold", "B", "Left", 2, "Bi-fold 2 leaf", "BF-2"),
    ("Bifold", "B", "Left", 6, "Bi-fold 6 leaf", "BF-6"),
    ("Garage", "G", "Left", 4, "Sectional garage", "GD"),
)
LEAF_CASES = (
    # doorType, cfg, A, B, expected leaf size
    ("Hinged", "H", 0.9, 2.1, "800 x 2000"),
    ("Hinged", "HH", 1.6, 2.1, "749/749 x 2000"),
    ("Hinged", "Hh", 1.6, 2.1, "899/599 x 2000"),
    ("Cavity Slider", "C", 0.9, 2.1, "800 x 2000"),
    ("Cavity Slider", "CC", 1.6, 2.1, "750/750 x 2000"),
    ("Bifold", "B", 1.6, 2.1, "375/375 x 2000"),
    ("Garage", "G", 2.4, 2.1, "2300 x 2000"),
)
BRICK_CASES = (
    # A, B entered, snap, stud_x, stud_y, gap_x, gap_y, masonry, stud, frame, courses, setout
    (970, 2400, 1, 0, 0, 10, 10, "970 x 2400", "970 x 2400", "950 x 2380", 28, "970 / 28C"),
    (844, 1204, 1, 5, 8, 10, 10, "850 x 1200", "840 x 1184", "820 x 1164", 14, "850 / 14C"),
    (1795, 615, 0, 5, 8, 10, 10, "1795 x 615", "1785 x 599", "1765 x 579", 0, "1795 x 615"),
)
AREA_CASES = (
    # Sliding glazed door: A, B, overlap, stile, expected light, vent
    ("Sliding", "XO", 1.8, 2.1, 0.12, 0.045, 2.9032, 1.82),
    ("Sliding", "OXO", 2.6, 2.1, 0.12, 0.045, 4.2593, 1.8267),
    ("Hinged", "H", 0.9, 2.1, 0.0, 0.045, 1.3561, 1.6),
)
BAL_RATINGS = ("", "Low", "12.5", "19", "29", "40", "FZ")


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
        run_ac20("extract", ROOT / "build-ac20" / "AU Door.gsm", work)
        source = parse(str(work / "AU Door.xml"))
        params = {p.getAttribute("Name"): p for p in
                  source.getElementsByTagName("Parameters")[0].childNodes if p.nodeType == p.ELEMENT_NODE}
        defaults = {
            "layoutDescription": "Single hinged",
            "operationCode": "H-LH",
            "typeCode": "D1",
            "frameSizeMM": "950 x 2380",
            "leafSizeMM": "850 x 2280",
            "glassSpec": "6.38 lam clear",
            "masonrySizeMM": "970 x 2400",
            "studSizeMM": "970 x 2400",
            "brickSetout": "970 / 28C",
            "brickCourseCount": 28,
            "doorAreaCheck": "",
            "roomId": "",
        }
        for name, expected in defaults.items():
            value = params[name].getElementsByTagName("Value")[0]
            assert value.firstChild.data == (f'"{expected}"' if isinstance(expected, str) else str(expected)), name
        print("OK   AU Door GSM schedule defaults", flush=True)
        for name in ("fireRating", "acousticRating", "hardware", "supplier", "supplierSeries", "productCode",
                     "windClass", "balRequired", "balProduct", "balCheck", "nathersUValue", "nathersSHGC"):
            assert params[name].tagName == "String", name
            assert params[name].getElementsByTagName("Value")[0].firstChild.data == '""', name
        print("OK   AU Door blank schedule / performance defaults", flush=True)

        probes = work / "probes"
        probes.mkdir()

        def write_probe(filename, inputs, output):
            probe = source.cloneNode(deep=True)
            probe.documentElement.setAttribute("MainGUID", str(uuid4()).upper())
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

        for index, (door_type, cfg, hinge, leaves, description, operation) in enumerate(DOOR_CASES):
            write_probe(f"door-{index}", {
                "doorType": f'"{door_type}"', "cfg": f'"{cfg}"', "hingeSide": f'"{hinge}"',
                "leafCount": str(leaves), "brickSnap": "0", "A": "1.6", "B": "2.1",
                "frameGapX": "0", "frameGapY": "0",
            }, '"Door|", doorType, "|", cfg, "|", _description, "|", _operation')
        for index, (door_type, cfg, width, height, expected) in enumerate(LEAF_CASES):
            write_probe(f"leaf-{index}", {
                "doorType": f'"{door_type}"', "cfg": f'"{cfg}"', "brickSnap": "0",
                "A": str(width), "B": str(height), "frameGapX": "0", "frameGapY": "0",
                "leafCount": "4",
            }, '"Leaf|", doorType, "|", _leafSize')
        for index, (width, height, snap, stud_x, stud_y, gap_x, gap_y, *_) in enumerate(BRICK_CASES):
            inputs = {"brickSnap": str(snap)}
            for key, mm in zip(("A", "B", "studInsetX", "studInsetY", "frameGapX", "frameGapY"),
                               (width, height, stud_x, stud_y, gap_x, gap_y)):
                inputs[key] = str(mm / 1000)
            write_probe(f"brick-{index}", inputs,
                        f'"Brick|{index}|", _masonrySize, "|", _studSize, "|", _frameSize, "|", '
                        'str(_courseCount, 1, 0), "|", _brickSize')
        for index, (door_type, cfg, width, height, overlap, stile, light, vent) in enumerate(AREA_CASES):
            write_probe(f"area-{index}", {
                "doorType": f'"{door_type}"', "cfg": f'"{cfg}"', "brickSnap": "0",
                "A": str(width), "B": str(height), "frameGapX": "0", "frameGapY": "0",
                "overlap": str(overlap), "sashWidth": str(stile), "leafType": '"Glazed"',
            }, f'"Area|{index}|", str(gArea, 6, 4), "|", str(vArea, 6, 4)')
        from itertools import product
        for (required_rank, required), (product_rank, supplied) in product(enumerate(BAL_RATINGS), repeat=2):
            write_probe(f"bal-{required_rank}-{product_rank}", {
                "balRequired": f'"{required}"', "balProduct": f'"{supplied}"',
                "balCheck": '"CHECK"',
            }, '"BAL|", balRequired, "|", balProduct, "|", _balCheck')

        result = run_ac20("raw", "convertlibrary", "-l", "UTF8", "-interpret", "-reportlevel", "2",
                          probes, work / "gsm", capture_output=True)
        rows = {line.strip() for line in result.stdout.splitlines() if ">Door|" in line}
        expected_rows = {f">Door|{t}|{c}|{d}|{o}" for t, c, _, _, d, o in DOOR_CASES}
        assert rows == expected_rows, (rows - expected_rows, expected_rows - rows)
        print(f"OK   {len(DOOR_CASES)} door description and operation cases in AC20 GDL")
        rows = {line.strip() for line in result.stdout.splitlines() if ">Leaf|" in line}
        expected_rows = {f">Leaf|{t}|{s}" for t, _, _, _, s in LEAF_CASES}
        assert rows == expected_rows, (rows - expected_rows, expected_rows - rows)
        print(f"OK   {len(LEAF_CASES)} leaf size cases in AC20 GDL")
        rows = {line.strip() for line in result.stdout.splitlines() if ">Brick|" in line}
        expected_rows = {
            f">Brick|{index}|{masonry}|{stud}|{frame}|{courses}|{setout}"
            for index, (*_, masonry, stud, frame, courses, setout) in enumerate(BRICK_CASES)
        }
        assert rows == expected_rows, (rows - expected_rows, expected_rows - rows)
        print(f"OK   {len(BRICK_CASES)} masonry snap, fitting clearance and setout cases in AC20 GDL")
        rows = {line.strip() for line in result.stdout.splitlines() if ">Area|" in line}
        expected_rows = {f">Area|{index}|{light:.4f}|{vent:.4f}"
                         for index, (*_, light, vent) in enumerate(AREA_CASES)}
        assert rows == expected_rows, (rows - expected_rows, expected_rows - rows)
        print(f"OK   {len(AREA_CASES)} glazed door light and ventilation cases in AC20 GDL")
        expected_bal_rows = set()
        for (required_rank, required), (product_rank, supplied) in product(enumerate(BAL_RATINGS), repeat=2):
            status = ""
            if required and supplied:
                status = "OK" if product_rank >= required_rank else "CHECK"
            expected_bal_rows.add(f">BAL|{required}|{supplied}|{status}")
        rows = {line.strip() for line in result.stdout.splitlines() if ">BAL|" in line}
        assert rows == expected_bal_rows, (rows - expected_bal_rows, expected_bal_rows - rows)
        print(f"OK   {len(expected_bal_rows)} required/product BAL combinations in AC20 GDL")


if __name__ == "__main__":
    main()
