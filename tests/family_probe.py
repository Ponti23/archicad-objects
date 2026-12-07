
from pathlib import Path
from tempfile import TemporaryDirectory
from uuid import uuid4
from xml.dom.minidom import parse

from test_door import ROOT, run_ac20


def check_family(name, cases, expression=' _code, "|", _size'):
    """Run each variant's parameter and geometry scripts through the AC20 interpreter."""
    with TemporaryDirectory() as temp:
        work = Path(temp)
        run_ac20("extract", ROOT / "build-ac20" / f"{name}.gsm", work)
        source = parse(str(work / f"{name}.xml"))
        probes = work / "probes"
        probes.mkdir()
        for index, (inputs, expected) in enumerate(cases):
            probe = source.cloneNode(deep=True)
            probe.documentElement.setAttribute("MainGUID", str(uuid4()).upper())
            ancestry = probe.getElementsByTagName("Ancestry")[0]
            for child in list(ancestry.childNodes):
                ancestry.removeChild(child)
            params = {
                node.getAttribute("Name"): node
                for node in probe.getElementsByTagName("Parameters")[0].childNodes
                if node.nodeType == node.ELEMENT_NODE
            }
            for key, value in inputs.items():
                params[key].getElementsByTagName("Value")[0].firstChild.data = (
                    f'"{value}"' if isinstance(value, str) else str(value)
                )
            script = probe.getElementsByTagName("Script_VL")[0]
            code = next(node for node in script.childNodes if node.nodeType == node.CDATA_SECTION_NODE)
            code.data += f'\nprint "Case|{index}|", {expression}\n'
            (probes / f"case-{index}.xml").write_bytes(probe.toxml(encoding="UTF-8"))

        result = run_ac20("raw", "convertlibrary", "-l", "UTF8", "-interpret", "-reportlevel", "2",
                          probes, work / "gsm", capture_output=True)
        rows = {line.strip() for line in result.stdout.splitlines() if ">Case|" in line}
        expected_rows = {f">Case|{index}|{expected}" for index, (_, expected) in enumerate(cases)}
        assert rows == expected_rows, (rows - expected_rows, expected_rows - rows, result.stdout)
        errors = [line for line in result.stdout.splitlines() if "error" in line.lower()
                  and not line.lower().strip().startswith(("0 error", "errors: 0"))]
        assert not errors, errors
        print(f"OK   {name}: {len(cases)} AC20 GDL cases")
