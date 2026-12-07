"""Check AU Gutter schedule defaults and derived strings with AC20 after building."""

from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
from uuid import uuid4
from xml.dom.minidom import parse

ROOT = Path(__file__).resolve().parents[1]
DESC_CASES = (
    # profile, downpipe, description, typeCode, size, downpipeDesc
    ("Quad", "Round", "Quad gutter 6000", "G-QUAD", "150 x 100", "Round 100"),
    ("Half-round", "Round", "Half-round gutter 6000", "G-HALF", "150 x 75", "Round 100"),
    ("Square-line", "Rectangular", "Square-line gutter 6000", "G-SQR", "150 x 100", "Rect 100x75"),
    ("OG", "None", "OG gutter 6000", "G-OG", "150 x 100", "None"),
    ("Box", "None", "Box gutter 6000", "G-BOX", "150 x 100", "None"),
)
FALL_CASES = (
    (0.0, "0"),
    (0.01, "10"),
    (0.0525, "53"),
    (0.2, "200"),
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
        run_ac20("extract", ROOT / "build-ac20" / "AU Gutter.gsm", work)
        source = parse(str(work / "AU Gutter.xml"))
        params = {p.getAttribute("Name"): p for p in
                  source.getElementsByTagName("Parameters")[0].childNodes if p.nodeType == p.ELEMENT_NODE}
        defaults = {
            "description": "Quad gutter 6000",
            "typeCode": "G-QUAD",
            "sizeMM": "150 x 100",
            "runLengthMM": "6000",
            "downpipeDesc": "Round 100",
            "fallMM": "10",
            "profile": "Quad",
            "downpipe": "Round",
        }
        for name, expected in defaults.items():
            value = params[name].getElementsByTagName("Value")[0]
            assert value.firstChild.data == f'"{expected}"', name
        print("OK   AU Gutter GSM schedule defaults", flush=True)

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

        for index, (profile, downpipe, description, code, size, dp_desc) in enumerate(DESC_CASES):
            write_probe(f"desc-{index}", {
                "profile": f'"{profile}"', "downpipe": f'"{downpipe}"',
                "A": "6.0", "B": "0.15", "gutterH": "0.1", "fall": "0.01",
            }, '"Desc|", profile, "|", _desc, "|", _code, "|", _size, "|", _dp')
        for index, (fall, fall_mm) in enumerate(FALL_CASES):
            write_probe(f"fall-{index}", {"fall": str(fall)}, '"Fall|", _fall')

        result = run_ac20("raw", "convertlibrary", "-l", "UTF8", "-interpret", "-reportlevel", "2",
                          probes, work / "gsm", capture_output=True)
        rows = {line.strip() for line in result.stdout.splitlines() if ">Desc|" in line}
        expected_rows = {f">Desc|{p}|{d}|{c}|{s}|{dp}" for p, _, d, c, s, dp in DESC_CASES}
        assert rows == expected_rows, (rows - expected_rows, expected_rows - rows)
        print(f"OK   {len(DESC_CASES)} gutter profile and downpipe schedule cases in AC20 GDL")
        rows = {line.strip() for line in result.stdout.splitlines() if ">Fall|" in line}
        expected_rows = {f">Fall|{mm}" for _, mm in FALL_CASES}
        assert rows == expected_rows, (rows - expected_rows, expected_rows - rows)
        print(f"OK   {len(FALL_CASES)} gutter fall cases in AC20 GDL")


if __name__ == "__main__":
    main()
