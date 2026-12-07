# Archicad objects

## Archicad 20

```powershell
python ac20.py build
python ac20.py extract "build-ac20/AU Multi Window.gsm" extracted
python ac20.py check "build-ac20/AU Multi Window.gsm"
python ac20.py raw help
```

`build` uses the Archicad 30 converter to compile the HSF folders under `src/`
and export Archicad 20-compatible XML. The Archicad 20 converter writes the
final GSMs to `build-ac20/`. Converter paths are defined in `ac20.py`.

`extract` exports readable XML with embedded GDL scripts. `check` verifies that
the Archicad 20 converter can read, rebuild, and reread the GSM. Place the
windows in an Archicad 20 project to verify their behavior and geometry.

### Driving the running Archicad 20 (ac20ctl)

AC20 has no modern JSON API, so `tools/ac20ctl.py` (via `tools\ac20ctl.cmd`)
prefers a native C++ add-on, `addon/AC20Bridge.apx`. It serves a JSON line
socket on `127.0.0.1:19720` and runs every Archicad API call on Archicad's main
thread, so agents can drive the model without moving the owner's mouse or
keyboard. Until the add-on is built and loaded, the original Win32 backend is
available explicitly with `--gui`. See [docs/ac20ctl.md](docs/ac20ctl.md) and
[addon/README.md](addon/README.md).

```powershell
tools\ac20ctl.cmd status
tools\ac20ctl.cmd wall 0 0 4000 0
tools\ac20ctl.cmd list window
tools\ac20ctl.cmd place-window <wallGuid> 2000 --name "AU Multi Window"
tools\ac20ctl.cmd set-param <windowGuid> b 1200
tools\ac20ctl.cmd screenshot showcase\live\shot.png
tools\ac20ctl.cmd status --gui
```

Building the add-on needs the login-gated ARCHICAD 20 API Development Kit and a
C++ toolset; the exact owner steps are in
[addon/README.md](addon/README.md). Proof screenshots drawn and placed against
the live Archicad 20 are in `showcase/live/`. Phase 2 research and the
implementation status are in
[docs/phase2-addon-research.md](docs/phase2-addon-research.md).

## Room light and ventilation totals in Archicad 20

In **AU Multi Window** settings, click **Opening sizes** → **Room areas**.
Give every window serving the room the same **Room ID**, unique within the
project (for example, `G-LIVING`). Enter the room floor area in m² on one
window only, such as the lowest-numbered window mark. Leave the others at
`0` so the required areas are counted once. If you delete the window carrying
the area, transfer the entry to another window in the room.

The window with a floor area reports required light at 10% and required
ventilation at 5%. Its **Single-window area check** shows `PASS` when that
window alone meets both targets and `CHECK` when either falls short.
At zero floor area, both requirements are zero and the check is blank.

1. Open **Document → Schedules and Lists → Schedules → Scheme Settings**.
   Click **New**, choose **Construction Elements**, and name it
   **Room window areas**.
2. Under **Criteria**, set **Element Type** to **Window** and add
   **Library Part Name** is **AU Multi Window**.
3. Under **Fields**, add **Element ID**. Use the arrow beside **Add Fields →
   Library Part Parameters**, choose **Folder View**, then select
   **AU Multi Window**. Add the fields below. Drag **Room ID** to the top of
   the field list.
4. Choose ascending sort and the flag on **Room ID**. Select **Σ** (sum) on
   each numeric area field indicated below. Click **OK**, then double-click
   **Room window areas** under **Navigator → Project Map → Schedules**.
   Turn off **Merge Uniform Items** so each window keeps its own row.
5. Compare the light and ventilation subtotals to their matching required
   subtotals in each room group. For a 20 m² room, the targets are 2.00 m²
   light and 1.00 m² ventilation. Check that the room ID is filled on every
   row and exactly one row in each group has a positive floor area.

| Library part field | Setting |
| --- | --- |
| Room ID (`roomId`) | Ascending + flag |
| Room floor area (m2, enter once per room) (`roomFloorArea`) | Σ |
| NCC light total (m2) - net visible glass (`glazedArea`) | Σ |
| NCC ventilation total (m2) - openable sash (`ventArea`) | Σ |
| Required light area (m2) (`requiredLightArea`) | Σ |
| Required ventilation area (m2) (`requiredVentArea`) | Σ |
| Window layout description (`layoutDescription`), Operation code (exterior view) (`operationCode`) | Optional |
| Single-window area check (`windowAreaCheck`) | Optional, applies to its own row |

The flag gives room subtotals and Σ also gives a grand total. Compare the
room subtotals manually. AC20's Interactive Schedule cannot put a formula
comparing two subtotals into the room row. Room IDs are entered by hand.
The results cover the scheduled windows and the direct-window light and
natural ventilation area checks. [Graphisoft AC20 scheme settings](https://help.graphisoft.com/AC/20/INT/AC20Help/Appendix_Settings/Appendix_Settings-100.htm)

## Wider sliders

Choose **Layout seen from outside** in **AU Multi Window** settings. All
three layouts are available in Australian product ranges. [Wintec Fraser 48 configuration chart](https://wintecsystems.com.au/wp-content/uploads/2021/05/Wintec-Systems-Sliding-Window-Fabrication-Reference-Fraser48-Full-Book.pdf#page=12)

| Layout | Schedule description and operation | Opening direction in exterior elevation |
| --- | --- | --- |
| `OXO` | Sliding FSF · F-S-F | Centre sash slides towards one fixed panel, according to placement handing |
| `XOX` | Sliding SFS · S-F-S | End sashes slide towards the fixed centre |
| `OXXO` | Sliding FSSF · F-S-S-F | Centre sashes meet when closed and slide outwards |

Panels are equal width on a generic two-track frame, with sliding sashes on
the inner track. The overlap is limited on narrow three-panel frames to keep
the two end panels from overlapping on their common track. Actual supplier
panel proportions can vary. The ventilation field uses the sum of openable
sash areas. Clear opening at full travel depends on the track and hardware.
Use **Floor Plan and Section → Floor Plan Display → Symbolic** at 1:100 or
larger to see the plan arrows. [Graphisoft AC20 window display settings](https://help.graphisoft.com/AC/20/INT/AC20Help/Appendix_Tools/Appendix_Tools-30.htm)

### AC20 owner check (9 minutes)

Start in a sample project with an exterior wall at least 7 m long and an
exterior elevation facing it. Keep the library part's stock fitting gaps,
brick snap, and **Transom on top** set to **None**.

1. **1 minute.** Click **File → Libraries and Objects → Library Manager →
   Add → Add Linked Library**. Choose `build-ac20`, then click **OK**. If
   that folder is already linked, click **Reload & Apply** and close the
   manager.
2. **2 minutes.** On the floor plan, double-click the **Window** tool and
   select **AU Multi Window**. In its custom settings, set **Layout seen from
   outside** to `OXO`. Click **Opening sizes** and set **Masonry opening** to
   2410 × 1200 mm. Click **Room areas**, enter `G-LIVING` and `20`, then
   click **OK**. Click the wall near one end and click to confirm the preview
   with the reveal side facing the exterior.
3. **1 minute.** Double-click the **Window** tool again, return to the first
   custom settings page via **Opening sizes → Window settings**, and select
   `OXXO`. Set **Opening sizes** to 3010 × 1200 mm and **Room areas** to
   `G-LIVING` and `0`. Click **OK** and place it farther along the same wall.
4. **3 minutes.** Follow the schedule setup above and include **Operation
   code** and **Single-window area check**. Verify `F-S-F` and `F-S-S-F`, and
   the first window's `CHECK`. The `G-LIVING` subtotal is about
   **4.683 m² light / 2.466 m² vent** against **2.000 / 1.000 m²** required.
   In plan, set the scale to **1:50**. Then double-click the exterior
   elevation under **Navigator → Project Map → Elevations**. Verify the FSF
   centre arrow points towards a fixed panel and the FSSF arrows point
   outwards, with the two centre sashes meeting on the same track in plan.
5. **2 minutes.** On the floor plan, select the `OXO` window and press
   **Ctrl+T**. On the first custom settings page, switch the layout to
   `XOX`. Click **Opening sizes**, change the masonry width to 2530 mm, then
   click **OK**. Check the inward arrows in plan and elevation. Reopen
   **Room window areas** and verify `S-F-S`, `PASS`, and subtotals of about
   **4.802 m² light / 3.409 m² vent**, against the same **2.000 / 1.000 m²**.
   [Graphisoft AC20 Library Manager](https://help.graphisoft.com/AC/20/INT/AC20Help/01_Configuration/01_Configuration-66.htm)

## AU Door

A master door object covering hinged doors (single, pair, uneven pair, with
sidelights and highlights), sliding and stacking glass doors, cavity sliders
with the pocket shown in plan, bi-fold doors and sectional garage doors. It
reuses the AU Multi Window brick-snap, glazing/ventilation area and room
requirement patterns and adds fire/acoustic/hardware schedule fields. Set the
family in **Door family** and the leaf layout in **Leaf / panel layout**.

## AU Cabinet

Base, wall and tall units for kitchens, laundries and vanities. Choose the
front configuration (doors, drawers or both), benchtop with overhang,
recessed kickboard and a module width snap (default 50 mm). Standard AU
widths are 300-1200 mm; base carcass 720 mm plus kick, wall 720/900 mm.

## AU Gutter + Downpipe + Fascia

An eaves gutter with quad, half-round, square-line, OG and box profiles, a
fall along the run, an optional fascia board and a round or rectangular
downpipe tagged in plan. Length, fall and downpipe size feed the schedule.

## AU Cornice

A wall-ceiling cornice with concave cove (55/75/90), square-set bead,
shadow-line rebate and decorative profiles, drawn as a swept section with run
length and projection/drop schedule fields.

## AU Sanitary

WC, basin, shower, bath, laundry trough and kitchen sink variants with standard or custom sizes. Configure shower screens and tiled shower fall markers, sink bowls and drainer side. Enable the editable AS 1428 reference clearance overlay for plan coordination. Enter project-specific dimensions and fixture notes before scheduling.

## AU Appliance

Model gas and induction cooktops, ovens, rangehoods, dishwashers, fridge spaces, washers, dryers and microwaves. Standard modules and custom dimensions are available. Set side, rear and top clearances for fridge spaces and add a clearance note for the schedule. Schedule type, width in millimetres, fuel and clearance notes.

## AU Electrical

Place GPO, lighting, switching, interconnected smoke alarm, communications, board, isolator and exterior light symbols. Use a circuit reference to identify an interconnected group and set mounting height when required.

Place **AU Electrical Legend** for a symbol key and count table. In Archicad 20, create an Element Interactive Schedule filtered to Library Part Name AU Electrical. Add its library part parameters typeCode and description plus Quantity, and enable Merge Uniform Items. Use this schedule directly on layouts for live quantities, or transfer its grouped quantities into the legend object's count fields and refresh them after project changes. The legend object supports all symbols or used symbols only.

## AU Roof Accessory

Place PV arrays, solar and heat-pump hot water, fixed, vented and tubular skylights, whirlybirds, roof vents and evaporative coolers. Set PV rows, columns, spacing, orientation and tilt. Schedule module count, plan footprint and coordination notes. Set the object's elevation and rotation to suit the roof.

## AU Balustrade

Model frameless or semi-framed glass, vertical balusters, wire and solid infill with an optional top handrail. Deck and stair presets use 1000 and 865 mm respectively. For stairs, enter signed rise over the object's horizontal run. Schedule the largest modeled opening, number of bays and review flags. Check the project-specific barrier and non-climbable zone requirements separately.

## AU Fence + Gate

Model profiled steel (Colorbond-style), timber paling, pool and slat fences. Choose post centres and integrate a single, double or sliding gate with its own opening, location and handing. Pool mode defaults to 1200 mm and flags height and gap issues. The optional plan band identifies the side to review for pool non-climbable zones. Verify actual site levels, zones and gate hardware against the applicable WA requirements.

See [WA Rules for Pools and Spas](https://www.wa.gov.au/government/publications/rules-pools-and-spas).

## AU Stair

Straight, L and U landing stairs and quarter-turn winders. Set riser count, riser, going, clear width, well gap and balustrade side. The stair controls drive the bounding dimensions and total rise. Schedule layout, size, risers, going, 2R+G and review. The numeric warning uses the requested NCC housing ranges. Review the winder walk line, landings and barriers in project context.

## AU Robe

Built-in robes, linen cupboards and open walk-in modules. Standard depth is 600 mm. Select sliding, hinged or open fronts, number of leaves, adjustable shelves and long or double hanging. Turn off Show doors to see the interior. Schedule effective door operation, interior layout and overall size.

## AU Bathroom Accessory

Towel rail, robe hook, toilet roll holder, mirror, shaving cabinet, straight, angled and L grab rails, and a shower niche marker. Set mounting height and custom dimensions. Grab rail modes give an AS 1428.1 grip, stand-off and mounting layout review prompt. Schedule the accessory type, size, height and review text.

## AU Furniture

Beds in five Australian sizes, two- and three-seat sofas, handed L sofa, dining sets for four, six or eight, desk, armchair and TV unit. Toggle the plan clearance and set its offset. Dining dimensions describe the table. The clearance outline accounts for the chairs.

## AU Vehicle + Parking

B85 and B99 passenger vehicles, ute, bin trolley, parking bay and garage clearance. Use standalone bay and garage envelopes or overlay one on a vehicle. The screening checks use the displayed reference envelopes and flag vehicles that exceed them. Confirm the applicable AS 2890.1 classification, site conditions and obstructions.

## AU Site Item

Round and slimline water tanks, AC condenser, rotary and fold-down clotheslines, letterbox, 120/240/360 L bins, gas meter, external hot water unit and rainwater head. Tank presets calculate nominal cylinder or box volume from litres. Custom mode sets the tank envelope directly. Toggle a plan service allowance where needed.

## AU Landscape

Tree, shrub and palm symbols with editable canopy diameters, lawn and garden edging, and paving pads with stack- or running-bond tile grids. Schedule the overall size, nominal plan area and paving pattern.

## AU Pergola + Patio

Flat, skillion and gable pergolas and patios. Set eaves height, pitch, post and rafter centres, member sizes, and attachment along local Y=0. Roof options include open rafters, profiled steel, insulated panels and polycarbonate. Schedule roof cover, support, pitch and member counts. The plan describes the eaves footprint.
