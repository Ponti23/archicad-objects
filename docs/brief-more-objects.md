# Brief — More objects (batch 2)

Owner 2026-12-07: "make more". Same rules as `docs/brief-other-objects.md`: one master object per family, full system, Archicad 20, WA / NCC housing, no supplier brand, standard AU sizes + custom, schedule fields, scale-sensitive 2D + 3D, reuse patterns from existing `src/` objects.

## Order (commit after each family, never push)

1. **AU Sanitary** — WC (close-coupled, wall-faced, wall-hung), basin (vanity top, wall, semi-recessed), shower (tray/tiled, screen options, hob-less fall marker), bath (built-in, freestanding, corner), laundry trough, kitchen sink (single/1¾/double bowl, drainer). Plan symbols to AU drafting style. NCC/AS 1428 clearance zone optional overlay (checking aid only).
2. **AU Appliance** — cooktop (gas/induction, 600/900), oven (under-bench, wall), rangehood, dishwasher, fridge space (with clearance), washer/dryer (front/top load, stacked), microwave. Schedule fields: type, width, fuel, clearance notes.
3. **AU Electrical** — symbol set for plans: GPO single/double/weatherproof, light (downlight, batten, pendant, wall, exhaust fan, ceiling fan), switch (1–4 gang, 2-way), smoke alarm (interconnected), data/TV/phone, meter box, switchboard, HWU isolator, external light. Plus a **legend object** that lists all symbols with counts by type (use schedule/label approach that works in AC20).
4. **AU Roof Accessory** — solar PV array (panel count/layout, tilt), solar HWU, heat-pump HWU, skylight (fixed/vented, tube), whirlybird/roof vent, evaporative cooler unit. Plan + 3D.
5. **AU Balustrade** — glass (frameless/semi), vertical baluster (max 125 mm gap check per NCC), wire, solid; handrail; stair or deck use; height 1000/865 options; non-climbable zone warning.
6. **AU Fence + Gate** — Colorbond panel, timber paling, pool fence (1200 high, gap checks, non-climbable zone), slat screen; gate single/double/sliding; post spacing param.

## Rules
- Same as batch 1: HSF in `src/<Name>/`, `python ac20.py build`, `python ac20.py check build-ac20/<name>.gsm`, a test script per family in `tests/` (math/schedule cases in AC20 GDL like `tests/test_door.py`), README section per family, add rows to `docs/other-objects-status.md`.
- One commit per family, e.g. `AU Sanitary: WC, basin, shower, bath, trough, sink`. No AI credit lines. Do not push.
- Never close the owner's running Archicad 20.
- Do the whole job in this run; don't stop to report progress. If one family blocks, note it in the status file and move on.
