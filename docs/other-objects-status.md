# Other objects — status

Owner decision 2026-12-07: build all remaining families as full GDL systems,
one master object per family, following the AU Multi Window patterns. See
`docs/brief-other-objects.md`.

Status key: ✅ done, ⏳ not tested live (needs Archicad 20), ➡️ next.

| Step | Object | Built | `check` | Tests | Live |
| --- | --- | --- | --- | --- | --- |
| D1-D7 | AU Door | ✅ | ✅ | ✅ | ⏳ |
| 2 | AU Cabinet | ✅ | ✅ | ✅ | ⏳ |
| 3 | AU Gutter + Downpipe + Fascia | ✅ | ✅ | ✅ | ⏳ |
| 4 | AU Cornice | ✅ | ✅ | ✅ | ⏳ |
| B2.1 | AU Sanitary | ✅ | ✅ | ✅ | ⏳ |
| B2.2 | AU Appliance | ✅ | ✅ | ✅ | ⏳ |
| B2.3 | AU Electrical | ✅ | ✅ | ✅ | ⏳ |
| B2.3 | AU Electrical Legend | ✅ | ✅ | ✅ | ⏳ |
| B2.4 | AU Roof Accessory | ✅ | ✅ | ✅ | ⏳ |
| B2.5 | AU Balustrade | ✅ | ✅ | ✅ | ⏳ |
| B2.6 | AU Fence + Gate | ✅ | ✅ | ✅ | ⏳ |
| B3.1 | AU Stair | ✅ | ✅ | ✅ | ⏳ |
| B3.2 | AU Robe | ✅ | ✅ | ✅ | ⏳ |
| B3.3 | AU Bathroom Accessory | ✅ | ✅ | ✅ | ⏳ |
| B3.4 | AU Furniture | ✅ | ✅ | ✅ | ⏳ |
| B3.5 | AU Vehicle + Parking | ✅ | ✅ | ✅ | ⏳ |
| B3.6 | AU Site Item | ✅ | ✅ | ✅ | ⏳ |
| B3.7 | AU Landscape | ✅ | ✅ | ✅ | ⏳ |
| B3.8 | AU Pergola + Patio | ✅ | ✅ | ✅ | ⏳ |

## AU Door (D1-D7)

- ✅ D1 hinged single/double/uneven, leaf/frame/jamb params, swing in plan, opening hint in elevation.
- ✅ D2 schedule fields (type code, operation, frame size, leaf size, glass spec, fire/acoustic/hardware).
- ✅ D3 brick snap + masonry/stud/frame sizes (reused from AU Multi Window).
- ✅ D4 sliding + stacker glass doors, light/vent areas for glazed doors.
- ✅ D5 cavity slider with pocket shown in plan.
- ✅ D6 bi-fold and sectional garage (3D + plan + elevation).
- ✅ D7 sidelights/highlights, threshold, BAL/NatHERS fields.

Door subtype ancestry recovered from the stock Archicad 30 "Doors and
Windows" library (`11E85B84-8DD1-491B-A2FE-337454A91545`). Uses the same
`WIDO_*` opening globals as the window.

## AU Cabinet

Base/wall/tall units, doors/drawers/combined fronts, benchtop + kickboard,
module width snap, schedule fields. ✅

## AU Gutter + Downpipe + Fascia

Quad, half-round, square-line, OG and box profiles; fascia; round/rectangular
downpipe with plan tag; length/fall params; schedule fields. ✅

## AU Cornice

Cove 55/75/90, square-set, shadow-line and decorative profiles; run length;
plan/section display. ✅

## Not tested live

None of the listed families has been placed in the owner's Archicad 20
(optional live proof was not run so the running Archicad 20 stayed open).
Each GSM round-trips through the Archicad 20 converter and its schedule math
is verified against the Archicad 20 GDL interpreter in `tests/`.
