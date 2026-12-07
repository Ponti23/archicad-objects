"""Check AU Cornice schedule defaults and derived strings with AC20 after building."""

from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
from uuid import uuid4
from xml.dom.minidom import parse

ROOT = Path(__file__).resolve().parents[1]
DESC_CASES = (
    # profile, description, typeCode, sizeMM
    ("Cove 55", "Cove 55 cornice 6000", "C-C55", "55 x 55"),
    ("Cove 75", "Cove 75 cornice 6000", "C-C75", "75 x 75"),
    ("Cove 90", "Cove 90 cornice 6000", "C-C90", "90 x 90"),
    ("Square set", "Square set cornice 6000", "C-SQS", "10 x 10"),
    ("Shadow line", "Shadow line cornice 6000", "C-SHL", "30 x 30"),
    ("Decorative", "Decorative cornice 6000", "C-DEC", "90 x 90"),
)
LENGTH_CASES = (
    (6.0, "6000"),
    (1.25, "1250"),
    (0.3, "300"),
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
        run_ac20("extract", ROOT / "build-ac20" / "AU Cornice.gsm", work)
        source = parse(str(work / "AU Cornice.xml"))
        params = {p.getAttribute("Name"): p for p in
                  source.getElementsByTagName("Parameters")[0].childNodes if p.nodeType == p.ELEMENT_NODE}
        defaults = {
            "description": "Cove 75 cornice 6000",
            "typeCode": "C-C75",
            "sizeMM": "75 x 75",
            "runLengthMM": "6000",
            "profile": "Cove 75",
        }
        for name, expected in defaults.items():
            value = params[name].getElementsByTagName("Value")[0]
            assert value.firstChild.data == f'"{expected}"', name
        print("OK   AU Cornice GSM schedule defaults", flush=True)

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

        for index, (profile, description, code, size) in enumerate(DESC_CASES):
            write_probe(f"desc-{index}", {"profile": f'"{profile}"', "A": "6.0"},
                        '"Desc|", profile, "|", _desc, "|", _code, "|", _size')
        for index, (length, run) in enumerate(LENGTH_CASES):
            write_probe(f"len-{index}", {"A": str(length)}, '"Len|", _run')

        result = run_ac20("raw", "convertlibrary", "-l", "UTF8", "-interpret", "-reportlevel", "2",
                          probes, work / "gsm", capture_output=True)
        rows = {line.strip() for line in result.stdout.splitlines() if ">Desc|" in line}
        expected_rows = {f">Desc|{p}|{d}|{c}|{s}" for p, d, c, s in DESC_CASES}
        assert rows == expected_rows, (rows - expected_rows, expected_rows - rows)
        print(f"OK   {len(DESC_CASES)} cornice profile description cases in AC20 GDL")
        rows = {line.strip() for line in result.stdout.splitlines() if ">Len|" in line}
        expected_rows = {f">Len|{run}" for _, run in LENGTH_CASES}
        assert rows == expected_rows, (rows - expected_rows, expected_rows - rows)
        print(f"OK   {len(LENGTH_CASES)} cornice run length cases in AC20 GDL")


if __name__ == "__main__":
    main()
