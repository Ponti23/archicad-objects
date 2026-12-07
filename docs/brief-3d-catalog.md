# Brief — 3D client catalog (three.js)

Owner 2026-12-07: wants an HTML catalog to give a client, with a 3D view of every object. Use three.js. Shapes are rebuilt from each object's parameters (not Archicad geometry) — say so in small print.

## Deliverable
`showcase/catalog/AU-Object-Catalog-3D.html` — ONE self-contained file the owner can email/send. Works offline by double-click:
- Inline three.js (pinned version, e.g. three r160 module + OrbitControls) into the file; no CDN, no server, no build step needed to open it.
- BLUINQ branding, same look and grouping as the existing `showcase/catalog/catalog.html` (Openings, Kitchen + Bath, Services, Roof + Exterior, Interiors, Site). Keep the existing info per card (types, key params, checks, schedule fields).

## 3D per object (all 21 in build-ac20/)
- Each card gets a 3D viewer: orbit/zoom/pan, soft lighting, shadows on a ground plane, materials close to real (aluminium frame, glass transparent, timber, Colorbond, tiles, chrome). Clean architectural look, white/neutral background.
- A **type/layout picker** per card that rebuilds the model (e.g. door: hinged single/double, slider, stacker, cavity, bi-fold, garage; window: awning, 2/3/4-panel slider…; cabinet base/wall/tall; stair straight/L/U…). Cover the main types in the object's "Types and layouts", at least 3 per object where it has them.
- Sizes from the object's real default parameters: read them from `src/<Name>/paramlist.xml` with a small Python generator script (`tools/make_3d_catalog.py`) that writes the HTML. Re-running the script regenerates the file.
- Openings (windows/doors) shown set in a short wall segment (brick veneer look) so they read right. Electrical symbols shown as small 3D fittings on a wall/ceiling patch. Landscape/site items on a grass pad.
- Optional "plan" toggle: top-down orthographic view.

## Performance (important)
- Browsers allow ~16 WebGL contexts. Use ONE shared renderer (or create viewers only when the card scrolls into view and dispose when it leaves). Must not crash with 21 cards.
- File size target under 5 MB. Smooth on a laptop and an iPhone; layout works at phone width.

## Also
- Hero section: a small "showroom" 3D scene with a few objects together (house corner: wall with window + door, gutter, pergola, fence) that slowly rotates.
- Footer: "3D previews generated from object parameters. Archicad 20 library parts by BLUINQ."
- Regenerate the PDF stills if a headless browser (playwright/chromium/Edge) is available: save a 3D snapshot per object into `showcase/catalog/img3d/` and add them to `AU-Object-Catalog.pdf` next to the diagrams. If no headless browser, skip and note it.
- Test: open the HTML headlessly if possible and confirm no console errors and every viewer renders; otherwise at least validate the JS syntax with node.

## Rules
- Commit as `Add 3D client catalog (three.js)`. No AI credit lines. Do not push. Never close the owner's running Archicad 20.
- Do the whole job in this run; don't stop to ask or report progress.
