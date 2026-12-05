"""Build and inspect Archicad 20 library parts using LP_XMLConverter."""

import argparse
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory


ROOT = Path(__file__).resolve().parent
AC20 = Path(r"E:\Archicad\ArchiCAD 20 PORTABLE\ARCHICAD 20\LP_XMLConverter.exe")
AC30 = Path(r"E:\Program Files\Archicad\LP_XMLConverter.exe")


def run(converter, *args, output=None):
    if not converter.is_file():
        raise FileNotFoundError(f"Converter not found: {converter}")
    subprocess.run([str(converter), *map(str, args)], check=True)
    if output is not None and (not output.is_file() or output.stat().st_size == 0):
        raise ValueError(f"{args[0]} produced no output at {output}")


def convert(converter, command, source, dest, *options):
    run(converter, command, "-l", "UTF8", *options, source, dest, output=dest)


def build():
    out = ROOT / "build-ac20"
    out.mkdir(exist_ok=True)
    for source in sorted((ROOT / "src").iterdir()):
        if not source.is_dir():
            continue
        with TemporaryDirectory(dir=out) as temp:
            work = Path(temp)
            gsm = work / "modern.gsm"
            xml = work / "object.xml"
            legacy = work / "legacy.gsm"
            convert(AC30, "hsf2libpart", source, gsm)
            convert(AC30, "libpart2xml", gsm, xml, "-compatibility", "20")
            convert(AC20, "xml2libpart", xml, legacy)
            dest = out / f"{source.name}.gsm"
            legacy.replace(dest)
            print(f"OK   {dest.relative_to(ROOT)}", flush=True)


def check(gsm):
    with TemporaryDirectory() as temp:
        work = Path(temp)
        xml = work / "object.xml"
        rebuilt = work / "roundtrip.gsm"
        convert(AC20, "libpart2xml", gsm, xml)
        convert(AC20, "xml2libpart", xml, rebuilt)
        convert(AC20, "libpart2xml", rebuilt, work / "roundtrip.xml")
    print(f"OK   {gsm.name} (AC20 GSM -> XML -> GSM -> XML)")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("build", help="Build all source folders into build-ac20/")
    extract = commands.add_parser("extract", help="Export a GSM as readable XML")
    extract.add_argument("file", type=Path)
    extract.add_argument("outdir", type=Path)
    check_parser = commands.add_parser("check", help="Round-trip a GSM with AC20")
    check_parser.add_argument("file", type=Path)
    raw = commands.add_parser("raw", help="Pass arguments directly to AC20")
    raw.add_argument("args", nargs=argparse.REMAINDER)

    try:
        if sys.argv[1:2] == ["raw"] and len(sys.argv) > 2:
            # argparse otherwise rejects converter options in the first position.
            run(AC20, *sys.argv[2:])
            return 0
        args = parser.parse_args()
        if args.command == "build":
            build()
        elif args.command == "check":
            check(args.file)
        elif args.command == "extract":
            args.outdir.mkdir(parents=True, exist_ok=True)
            dest = args.outdir / f"{args.file.stem}.xml"
            if dest.exists():
                raise FileExistsError(f"XML already exists: {dest}")
            convert(AC20, "libpart2xml", args.file, dest)
            print(dest)
        else:
            parser.error("raw requires converter arguments, for example raw help")
    except subprocess.CalledProcessError as error:
        print(f"{error.cmd[1]} failed (exit {error.returncode})", file=sys.stderr)
        return error.returncode
    except (OSError, ValueError) as error:
        print(error, file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
