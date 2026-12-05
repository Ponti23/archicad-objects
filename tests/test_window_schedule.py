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
    ("AO", "None", "Awning + fixed", "A-F", 1200, 1100),
    ("O", "A", "Fixed + awning highlight", "F / A", 850, 900),
)


def run_ac20(*args, capture_output=False):
    return subprocess.run([sys.executable, ROOT / "ac20.py", *args], cwd=ROOT,
                          check=True, text=True, stdout=subprocess.PIPE if capture_output else None)


def main():
    with TemporaryDirectory() as temp:
        work = Path(temp)
        run_ac20("extract", ROOT / "build-ac20" / "AU Multi Window.gsm", work)
        source = parse(str(work / "AU Multi Window.xml"))
        params = {p.getAttribute("Name"): p for p in source.getElementsByTagName("String")}
        defaults = {
            "layoutDescription": "Sliding SF",
            "operationCode": "S-F",
            "frameSizeMM": "1810 x 1204",
            "glassSpec": "6.38 lam clear",
            "roomId": "",
        }
        for name, expected in defaults.items():
            value = params[name].getElementsByTagName("Value")[0]
            assert value.firstChild.data == f'"{expected}"', name
        print("OK   AC20 GSM schedule defaults", flush=True)

        probes = work / "probes"
        probes.mkdir()
        for layout, highlight, _, _, width_mm, height_mm in CASES:
            probe = source.cloneNode(deep=True)
            probe.documentElement.setAttribute("MainGUID", str(uuid4()).upper())
            # Probe the scripts alone, without loading the stock AC20 subtype library.
            ancestry = probe.getElementsByTagName("Ancestry")[0]
            for child in list(ancestry.childNodes):
                ancestry.removeChild(child)
            params = {p.getAttribute("Name"): p for p in
                      probe.getElementsByTagName("Parameters")[0].childNodes if p.nodeType == p.ELEMENT_NODE}
            inputs = {"cfg": f'"{layout}"', "transomType": f'"{highlight}"',
                      "brickSnap": "0", "A": str(width_mm / 1000), "B": str(height_mm / 1000)}
            for name, value in inputs.items():
                params[name].getElementsByTagName("Value")[0].firstChild.data = value
            script = probe.getElementsByTagName("Script_VL")[0]
            code = next(node for node in script.childNodes if node.nodeType == node.CDATA_SECTION_NODE)
            code.data += (
                '\nprint "Schedule|", cfg, "|", transomType, "|", '
                '_description, "|", _operation, "|", _frameSize\n'
            )
            (probes / f"{layout}-{highlight}.xml").write_bytes(probe.toxml(encoding="UTF-8"))
        result = run_ac20("raw", "convertlibrary", "-l", "UTF8", "-interpret", "-reportlevel", "2",
                          probes, work / "gsm", capture_output=True)
        rows = {line.strip() for line in result.stdout.splitlines() if ">Schedule|" in line}
        expected_rows = {
            f">Schedule|{layout}|{highlight}|{description}|{operation}|{width_mm} x {height_mm}"
            for layout, highlight, description, operation, width_mm, height_mm in CASES
        }
        assert rows == expected_rows, (rows, expected_rows)
        print(f"OK   {len(CASES)} layout, operation and frame size cases in AC20 GDL")


if __name__ == "__main__":
    main()
