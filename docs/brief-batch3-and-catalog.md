# Brief — Batch 3 objects + catalog

Owner 2026-12-07: "make more objects, then give me a catalog". Same rules as `docs/brief-more-objects.md` (one master object per family, full system, Archicad 20, WA / NCC housing, no supplier brand, standard AU sizes + custom, schedule fields, scale-sensitive 2D + 3D, reuse patterns from existing `src/` objects).

## Part A — objects (commit after each family, never push)

1. **AU Stair** — straight, L (landing), U (landing), winder options; riser/going/width params; NCC 2R+G (550–700), riser 115–190, going 240–355 check with warning; balustrade side option (reuse AU Balustrade logic only if simple); plan cut line + up arrow.
2. **AU Robe** — built-in robe and linen: sliding/hinged doors, shelf + hanging rail layouts, walk-in robe module; depth 600 default.
3. **AU Bathroom Accessory** — towel rail, robe hook, toilet roll holder, mirror/shaving cabinet, grab rails (AS 1428.1 layouts as checking aid), shower niche marker.
4. **AU Furniture** — plan + simple 3D: beds (single, king single, double, queen, king), sofa (2/3 seat, L), dining table + chairs (4/6/8), desk, armchair, TV unit. Clearance zone toggle.
5. **AU Vehicle + Parking** — B85 / B99 car, ute, bin trolley; parking bay + garage clearance (AS 2890.1 dimensions as checking aid); swept path not needed.
6. **AU Site Item** — water tank (round/slimline, litres → size), AC condenser, clothesline (rotary/fold-down), letterbox, wheelie bins (120/240/360), gas meter, HWU external, rainwater head.
7. **AU Landscape** — tree/shrub/palm plan symbols with canopy size, lawn/garden edge marker, paving tile pattern pad.
8. **AU Pergola + Patio** — posts, beams, rafters, roof (flat/skillion/gable, Colorbond/insulated/polycarb), attached or freestanding; post spacing; schedule fields.

Same per-family work as before: HSF in `src/<Name>/`, `python ac20.py build`, `python ac20.py check build-ac20/<name>.gsm`, a test script in `tests/` for any math/schedule cases, README section, rows in `docs/other-objects-status.md`. Commit message e.g. `AU Stair: straight, L, U and winder stairs with NCC checks`.

## Part B — catalog (after all objects)

Make a **catalog of every object in `build-ac20/`** (windows, batch 1, batch 2, batch 3):
- `showcase/catalog/catalog.html` (single self-contained file, images inline or relative in `showcase/catalog/img/`) **and** `showcase/catalog/AU-Object-Catalog.pdf`.
- One card per object: name, what it does (1 line), all types/layouts it offers, key parameters, NCC/AS checks it includes, schedule fields, status (built / checked / not tested live).
- A picture per object. Best option: render a real plan + 3D view from the object itself without touching the owner's Archicad (e.g. a second headless/portable AC20 instance if possible, or the GSM preview image). If that is not possible, draw clean plan/elevation diagrams in Python from the object's real default parameters (like the BLUINQ showcase PDF diagrams in `showcase/`). Say in the catalog which pictures are diagrams.
- BLUINQ branding style like the existing showcase PDF. Group by family: Openings, Kitchen + Bath, Services, Roof + Exterior, Interiors, Site.
- Commit as `Add AU object catalog (HTML + PDF)`.

## Rules
- No AI credit lines. Do not push. Never close the owner's running Archicad 20.
- Do the whole job in this run; don't stop to report progress. If one family blocks, note it in the status file and move on; the catalog must still be made.
