# Brief — Other objects (after windows)

Owner decision 2026-12-07: build **all** remaining families, one after another, each as a **full system like AU Multi Window** (one master object per family, all options, schedule fields, brick snap where relevant, scale-sensitive plan + elevation symbols, tested).

Target: **Archicad 20** (main), WA / NCC housing, Midland brick coursing. No supplier brand: brick-friendly standard sizes + custom.

## Order (commit after every step, never push)

### 1. AU Door (master door object) — do this first
Door types, all in one object:
- Hinged: single, double (pair), uneven pair; optional sidelight(s) and highlight; entry + internal.
- Sliding glass doors: 2/3/4-panel slider and stacker (OX, XO, OXXO, stacker layouts).
- Cavity slider: single and double, into wall cavity (show pocket in plan).
- Garage: panel-lift (sectional) door; bi-fold doors (2–6 leaves, fold direction).

Steps (like windows M1–M8):
- D1 Hinged single/double + leaf/frame/jamb params, swing in plan, opening line in elevation.
- D2 Schedule fields (type code, operation, frame size, leaf size, glass spec, fire/acoustic notes, hardware), reuse the window schedule pattern.
- D3 Brick snap + masonry/stud/frame sizes (reuse window brick-snap code).
- D4 Sliding glass + stacker layouts; light/vent areas for glazed doors (reuse window area code; vent = openable panel size).
- D5 Cavity slider (pocket shown in plan).
- D6 Bi-fold + garage panel-lift (3D + plan + elevation).
- D7 Sidelights/highlights, thresholds, BAL/NatHERS fields (reuse window M7).

### 2. AU Cabinet (kitchen / laundry / vanity)
Base, wall, tall units; doors/drawers config; benchtop + kickboard; standard AU widths (300–1200 in 50/100 steps), heights (base 720 carcass + kick, wall 720/900); schedule fields.

### 3. AU Gutter + Downpipe + Fascia
Profiles (quad, half-round, square-line, OG/box), fascia, downpipe (round/rect) with plan tag; length/fall params; schedule fields.

### 4. AU Cornice
Profiles (cove 55/75/90, square set shadow line, decorative simple); run length; plan/section display.

## Rules
- Reuse code from `src/AU Multi Window` (brick snap, schedule, areas, symbols); do not fork it into a mess — copy the patterns.
- Sources in `src/<Object Name>/` (HSF), build with `python ac20.py build`, verify with `python ac20.py check build-ac20/<name>.gsm`.
- Add a test file per family in `tests/` (like `test_window_areas.py`) for any area/size math.
- Update README with a short section per family.
- One commit per step, message like `AU Door D1: hinged single/double`. No AI credit lines. Do not push.
- Optional live proof: if Archicad 20 is running, `tools\ac20ctl.cmd` may place the object and save a screenshot to `showcase/live/`. Never close the owner's Archicad.
- Do the whole job in this run; do not stop to report progress. If blocked on one family, note it in `docs/other-objects-status.md` and move to the next.

## Done means
All four families build to `build-ac20/`, pass `check`, tests pass, README updated, status file `docs/other-objects-status.md` lists each step done / not done / not tested live.
