#!/usr/bin/env python3
"""Add the 3D stills (img3d/*.png) to the printed AU-Object-Catalog.pdf.

Re-reads ``showcase/catalog/catalog.html`` (the print layout), inserts each
object's 3D snapshot beside its schematic, then prints the result to
``AU-Object-Catalog.pdf`` using a headless Chromium/Edge. Requires the stills to
exist (see ``tools/make_3d_catalog.py`` + a headless-browser still pass).

Usage:
    py tools/make_catalog_pdf.py
"""

import re
import shutil
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CATALOG_HTML = ROOT / "showcase" / "catalog" / "catalog.html"
PDF = ROOT / "showcase" / "catalog" / "AU-Object-Catalog.pdf"
IMG3D = ROOT / "showcase" / "catalog" / "img3d"

IDS = [
    "multi-window", "sliding-window-2p", "door",
    "cabinet", "sanitary", "appliance", "bathroom-accessory",
    "electrical", "electrical-legend",
    "gutter", "roof-accessory", "pergola-patio",
    "cornice", "stair", "robe", "furniture", "balustrade",
    "fence-gate", "vehicle-parking", "site-item", "landscape",
]

EDGE_CANDIDATES = [
    "C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe",
    "C:/Program Files/Microsoft/Edge/Application/msedge.exe",
    "C:/Program Files/Google/Chrome/Application/chrome.exe",
    "C:/Program Files (x86)/Google/Chrome/Application/chrome.exe",
]

CSS = (
    "<style>"
    "figure.dual{display:flex;flex-direction:row;gap:6px;align-items:stretch}"
    "figure.dual img{flex:1 1 0;min-width:0;width:auto;height:auto;"
    "aspect-ratio:auto;object-fit:contain;max-height:152px}"
    "</style>"
)


def find_browser():
    for c in EDGE_CANDIDATES:
        if Path(c).exists():
            return c
    for name in ("msedge", "chrome", "chromium"):
        p = shutil.which(name)
        if p:
            return p
    return None


def main():
    missing = [i for i in IDS if not (IMG3D / f"{i}.png").exists()]
    if missing:
        print(f"Missing stills: {missing}")
        print("Generate them first (3D stills pass). Skipping PDF.")
        return

    browser = find_browser()
    if not browser:
        print("No headless browser found — skipping PDF stills.")
        return

    html = CATALOG_HTML.read_text(encoding="utf-8")
    figures = [m.start() for m in re.finditer(r"<figure>", html)]
    if len(figures) != len(IDS):
        print(f"Expected {len(IDS)} figures, found {len(figures)}. Aborting.")
        return

    # inject each 3D still inside its figure, right before </figure>
    for i in range(len(IDS) - 1, -1, -1):
        end = html.index("</figure>", figures[i])
        still = f'<img class="d3" alt="3D preview" src="img3d/{IDS[i]}.png">'
        html = html[:end] + still + html[end:]
    html = html.replace("<figure>", '<figure class="dual">')
    html = html.replace("</head>", CSS + "</head>")

    temp = CATALOG_HTML.parent / "_catalog_print.html"
    temp.write_text(html, encoding="utf-8")
    url = temp.resolve().as_uri()
    out = str(PDF.resolve())

    subprocess.run(
        [browser, "--headless=new", "--disable-gpu", "--no-pdf-header-footer",
         f"--print-to-pdf={out}", url],
        check=True,
    )
    temp.unlink()
    print(f"Wrote {PDF} ({PDF.stat().st_size/1024:.0f} KB)")


if __name__ == "__main__":
    main()
