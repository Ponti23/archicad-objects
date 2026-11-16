"""Compile every source folder in src/ into a .gsm in build/ with Archicad's LP_XMLConverter.

Usage: python build.py
"""
import pathlib
import subprocess
import sys

CONVERTER = r"E:\Program Files\Archicad\LP_XMLConverter.exe"
root = pathlib.Path(__file__).parent
out = root / "build"
out.mkdir(exist_ok=True)

for src in sorted(p for p in (root / "src").iterdir() if p.is_dir()):
    dest = out / f"{src.name}.gsm"
    r = subprocess.run([CONVERTER, "hsf2libpart", "-l", "UTF8", str(src), str(dest)], capture_output=True, text=True)
    print(("OK   " if r.returncode == 0 else "FAIL ") + dest.name)
    if r.returncode != 0:
        print(r.stdout + r.stderr)
        sys.exit(1)
