"""Check AU Cabinet schedule defaults and derived strings with AC20 after building."""

from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
from uuid import uuid4
from xml.dom.minidom import parse

ROOT = Path(__file__).resolve().parents[1]
DESC_CASES = (
    # unitType, frontType, doors, drawers, A, description, typeCode, front
    ("Base", "Doors", 2, 2, 0.6, "Base 600 2 doors", "BC-600", "2 doors"),
    ("Wall", "Doors", 1, 2, 0.45, "Wall 450 1 door", "WC-450", "1 door"),
    ("Tall", "Doors", 2, 2, 0.9, "Tall 900 2 doors", "TC-900", "2 doors"),
    ("Base", "Drawers", 2, 3, 0.6, "Base 600 3 drawers", "BC-600", "3 drawers"),
    ("Base", "Doors + Drawers", 2, 2, 0.6, "Base 600 2 doors + 2 drawers", "BC-600", "2 doors + 2 drawers"),
    ("Base", "Open", 2, 2, 0.6, "Base 600 open", "BC-600", "open"),
)
SNAP_CASES = (
    (0.62, 0.05, 600),
    (0.63, 0.05, 650),
    (0.47, 0.05, 450),
    (0.73, 0.05, 750),
)
SIZE_CASES = (
    # unitType, A, B, carcassH, kick, kickH, bench, benchThk, size, totalH
    ("Base", 0.6, 0.6, 0.72, 1, 0.15, 1, 0.04, "600 x 600 x 910", 0.91),
    ("Wall", 0.45, 0.3, 0.72, 0, 0.15, 1, 0.04, "450 x 300 x 760", 0.76),
    ("Tall", 0.6, 0.6, 2.0, 1, 0.15, 1, 0.04, "600 x 600 x 2190", 2.19),
    ("Base", 0.6, 0.6, 0.72, 1, 0.15, 0, 0.04, "600 x 600 x 870", 0.87),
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
        run_ac20("extract", ROOT / "build-ac20" / "AU Cabinet.gsm", work)
        source = parse(str(work / "AU Cabinet.xml"))
        params = {p.getAttribute("Name"): p for p in
                  source.getElementsByTagName("Parameters")[0].childNodes if p.nodeType == p.ELEMENT_NODE}
        defaults = {
            "description": "Base 600 2 doors",
            "frontDescription": "2 doors",
            "typeCode": "BC-600",
            "sizeMM": "600 x 600 x 910",
            "unitType": "Base",
            "frontType": "Doors",
        }
        for name, expected in defaults.items():
            value = params[name].getElementsByTagName("Value")[0]
            assert value.firstChild.data == f'"{expected}"', name
        print("OK   AU Cabinet GSM schedule defaults", flush=True)
        for name in ("supplier", "supplierSeries", "productCode"):
            assert params[name].tagName == "String", name
            assert params[name].getElementsByTagName("Value")[0].firstChild.data == '""', name
        print("OK   AU Cabinet blank supplier defaults", flush=True)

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

        for index, (unit, front, doors, drawers, width, description, code, front_desc) in enumerate(DESC_CASES):
            write_probe(f"desc-{index}", {
                "unitType": f'"{unit}"', "frontType": f'"{front}"', "doorCount": str(doors),
                "drawerCount": str(drawers), "widthSnap": "0", "A": str(width),
            }, '"Desc|", unitType, "|", _description, "|", _typeCode, "|", _front')
        for index, (width, step, snapped) in enumerate(SNAP_CASES):
            write_probe(f"snap-{index}", {
                "widthSnap": "1", "widthStep": str(step), "A": str(width),
            }, '"Snap|", str(_snapW * 1000, 1, 0)')
        for index, (unit, width, depth, carcass, kick, kick_h, bench, bench_t, size, total) in enumerate(SIZE_CASES):
            write_probe(f"size-{index}", {
                "unitType": f'"{unit}"', "widthSnap": "0", "A": str(width), "B": str(depth),
                "carcassH": str(carcass), "kick": str(kick), "kickH": str(kick_h),
                "benchtop": str(bench), "benchThk": str(bench_t),
            }, '"Size|", _size, "|", str(_totalH * 1000, 1, 0)')

        result = run_ac20("raw", "convertlibrary", "-l", "UTF8", "-interpret", "-reportlevel", "2",
                          probes, work / "gsm", capture_output=True)
        rows = {line.strip() for line in result.stdout.splitlines() if ">Desc|" in line}
        expected_rows = {f">Desc|{unit}|{desc}|{code}|{front}"
                         for unit, _, _, _, _, desc, code, front in DESC_CASES}
        assert rows == expected_rows, (rows - expected_rows, expected_rows - rows)
        print(f"OK   {len(DESC_CASES)} cabinet description, code and front cases in AC20 GDL")
        rows = {line.strip() for line in result.stdout.splitlines() if ">Snap|" in line}
        expected_rows = {f">Snap|{snapped}" for _, _, snapped in SNAP_CASES}
        assert rows == expected_rows, (rows - expected_rows, expected_rows - rows)
        print(f"OK   {len(SNAP_CASES)} width module snap cases in AC20 GDL")
        rows = {line.strip() for line in result.stdout.splitlines() if ">Size|" in line}
        expected_rows = {f">Size|{size}|{str(round(total * 1000))}"
                         for _, _, _, _, _, _, _, _, size, total in SIZE_CASES}
        assert rows == expected_rows, (rows - expected_rows, expected_rows - rows)
        print(f"OK   {len(SIZE_CASES)} cabinet size and height cases in AC20 GDL")


if __name__ == "__main__":
    main()
