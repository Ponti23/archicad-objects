#!/usr/bin/env python3
"""Generate the self-contained 3D client catalog (three.js) for BLUINQ.

Reads the real default parameters from each ``src/<Name>/paramlist.xml`` and the
card text / branding from ``showcase/catalog/catalog.html``, then writes a single
offline ``showcase/catalog/AU-Object-Catalog-3D.html`` that inlines three.js r160
(plus OrbitControls) and every object's 3D model. Re-run this script to regenerate.

Usage:
    py tools/make_3d_catalog.py
"""

import json
import re
import xml.etree.ElementTree as ET
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SRC = ROOT / "src"
CATALOG_HTML = ROOT / "showcase" / "catalog" / "catalog.html"
OUT_HTML = ROOT / "showcase" / "catalog" / "AU-Object-Catalog-3D.html"
THREE_BUNDLE = ROOT / "tools" / "vendor" / "three.r160.bundle.js"


# ---------------------------------------------------------------------------
# Parameter extraction
# ---------------------------------------------------------------------------

NUMERIC = ("Length", "Integer", "RealNum", "Angle", "Boolean")


def parse_paramlist(path: Path) -> dict:
    """Return {param name: value} for the interesting parameter kinds.

    Length/Angle/RealNum values stay in metres / degrees; Integer/Boolean become
    ints; String values are unquoted; Material/PenColor keep their raw index.
    """
    tree = ET.parse(str(path))
    params = {}
    for el in tree.iter():
        tag = el.tag
        name = el.get("Name")
        if not name:
            continue
        val = el.find("Value")
        if val is None or val.text is None:
            continue
        raw = val.text.strip()
        if tag in NUMERIC:
            try:
                if tag == "Boolean":
                    params[name] = int(raw)
                elif tag == "Integer":
                    params[name] = int(float(raw))
                else:
                    params[name] = float(raw)
            except ValueError:
                pass
        elif tag == "String":
            v = raw.strip()
            if len(v) >= 2 and v[0] == '"' and v[-1] == '"':
                v = v[1:-1]
            params[name] = v
        elif tag in ("Material", "PenColor", "LineType", "FillType"):
            try:
                params[name] = int(raw)
            except ValueError:
                params[name] = raw
    return params


def extract_brand_style() -> str:
    """Pull the embedded fonts and colour palette out of catalog.html."""
    text = CATALOG_HTML.read_text(encoding="utf-8")
    fonts = re.findall(r"@font-face\{[^}]*\}", text)
    root = re.findall(r":root\{[^}]*\}", text)
    return "\n".join(fonts + root)


# ---------------------------------------------------------------------------
# Object metadata (grouped and ordered like catalog.html)
# ---------------------------------------------------------------------------

# Each entry: id, folder (src subfolder), group, blurb, info (layouts/params/
# checks/schedule), footer, types [(key, label)].
OBJECTS = [
    # ---------------- Openings ----------------
    dict(
        id="multi-window", folder="AU Multi Window", group="Openings",
        blurb="Configure framed residential window combinations and schedule opening sizes and areas.",
        info=dict(
            layouts="Layout codes use X sliding, O fixed, A awning, C casement, D double-hung and L louvre. Sill and high-level options are selectable. Panel layout: XO, OX, OXO, XOX, OXXO, O, OO, OOO, A, AA, AAA, AO, OA, OAO, AOA, C, CO, OC, OCO, CC, D, DO, OD, ODO, DD, L, LO, OL, OLO, LL, CDL · Highlight / transom: None, O, A, C, D, L · Exterior sill type: None, Sloped brick, Timber",
            params="Panel layout, Highlight / transom, Casement hinge (exterior view), Exterior sill type, Masonry opening width, Masonry opening height, Snap size to brickwork, Frame width, AS 2047 wind class, Room floor area (m2, enter once per room)",
            checks="Natural light and ventilation targets of 10% and 5%, BAL product versus target, and wind class input.",
            schedule="Layout and operation codes, frame, masonry and stud sizes, brick setout, glazed and openable areas, room ID and light/ventilation targets, glazing, wind, BAL and NatHERS fields.",
        ),
        footer="Built · AC20 converter checked · Prior AC20 placement documented",
        types=[("XO", "Sliding · XO"), ("OX", "Sliding · OX"), ("OXXO", "4-panel slider"),
               ("XOX", "Slider · XOX"), ("AA", "Awning · AA"), ("CC", "Casement · CC"),
               ("DD", "Double-hung · DD"), ("L", "Louvre · L")],
    ),
    dict(
        id="sliding-window-2p", folder="AU Sliding Window 2P", group="Openings",
        blurb="Place a two-panel sliding window in a wall opening.",
        info=dict(
            layouts="Two-panel slider with one moving and one fixed panel. Panel layout: XO, OX",
            params="Width, Height, Panel layout, Frame width, Frame depth, Sash width, Glass thickness, Meeting stile overlap",
            checks="None built in.",
            schedule="Opening width and height, and slide configuration are selectable library-part parameters.",
        ),
        footer="Built · AC20 converter checked · Not tested live",
        types=[("XO", "XO (slide left)"), ("OX", "OX (slide right)")],
    ),
    dict(
        id="door", folder="AU Door", group="Openings",
        blurb="Place framed internal, external, glazed and garage door assemblies.",
        info=dict(
            layouts="Hinged single, equal or unequal pair. Sliding two-, three- or four-panel and three- or four-panel stacker. Single or double cavity, bi-fold and sectional garage. Door family: Hinged, Sliding, Stacker, Cavity Slider, Bifold, Garage · Panel layout: H, HH, Hh, XO, OX, OXO, XOX, OXXO, XXX, XXXX, C, CC, G · Leaf panel type: Solid, Glazed, Glazed panel · Highlight / transom: None, O · Sidelights: None, Left, Right, Both",
            params="Door family, Panel layout, Hinge side (exterior view), Bi-fold leaf count (2-6), Leaf panel type, Masonry opening width, Masonry opening height, Snap size to brickwork, Highlight / transom, Sidelights, Threshold height",
            checks="BAL product versus required rating. Reports glazed and ventilation areas when applicable.",
            schedule="Type and operation, frame, leaf, masonry and stud sizes, brick setout, glazed and vent areas, glazing, fire, acoustic, hardware, wind, BAL and NatHERS fields.",
        ),
        footer="Built · AC20 converter checked · Not tested live",
        types=[("hinged", "Hinged single"), ("pair", "Hinged pair"), ("sliding", "Sliding · XO"),
               ("stacker", "Stacker · XXX"), ("cavity", "Cavity slider"), ("bifold", "Bi-fold"),
               ("garage", "Sectional garage")],
    ),
    # ---------------- Kitchen + Bath ----------------
    dict(
        id="cabinet", folder="AU Cabinet", group="Kitchen + Bath",
        blurb="Assemble kitchen and joinery carcasses with configurable fronts.",
        info=dict(
            layouts="Base, wall or tall, with doors, drawers, mixed fronts or open bays. Cabinet type: Base, Wall, Tall · Front configuration: Doors, Drawers, Doors + Drawers, Open",
            params="Cabinet type, Front configuration, Cabinet width, Cabinet depth, Carcass height, Number of door fronts, Number of drawers, Benchtop, Kickboard, Width module step",
            checks="None built in.",
            schedule="Type code, description, module size and front description.",
        ),
        footer="Built · AC20 converter checked · Not tested live",
        types=[("base", "Base · doors"), ("drawers", "Base · drawers"), ("wall", "Wall unit"),
               ("tall", "Tall unit"), ("open", "Open bay")],
    ),
    dict(
        id="sanitary", folder="AU Sanitary", group="Kitchen + Bath",
        blurb="Place residential plumbing fixtures with selectable clearance overlays.",
        info=dict(
            layouts="WC close-coupled, WC wall-faced, WC wall-hung, Basin vanity top, Basin wall, Basin semi-recessed, Shower tray, Shower tiled, Bath built-in, Bath freestanding, Bath corner, Laundry trough, Kitchen sink single, Kitchen sink 1 3/4, Kitchen sink double · Shower screen: None, Fixed, Hinged · Kitchen drainer: None, Left, Right",
            params="Type, Dimensions, Shower screen, Hob-less fall marker, Kitchen drainer, AS 1428 reference clearance, Reference clearance width, Reference clearance depth",
            checks="Editable AS 1428 clearance overlay for coordination.",
            schedule="Type code, description, size and coordination notes.",
        ),
        footer="Built · AC20 converter checked · Not tested live",
        types=[("wc", "WC close-coupled"), ("basin", "Basin vanity top"), ("shower", "Shower tray"),
               ("bath", "Bath built-in"), ("sink", "Kitchen sink double"), ("trough", "Laundry trough")],
    ),
    dict(
        id="appliance", folder="AU Appliance", group="Kitchen + Bath",
        blurb="Coordinate kitchen and laundry equipment and appliance clearances.",
        info=dict(
            layouts="Four cooktops, two ovens, front- and top-load laundry equipment, and the built-in and freestanding options below. Cooktop gas 600, Cooktop gas 900, Cooktop induction 600, Cooktop induction 900, Oven under-bench, Oven wall, Rangehood, Dishwasher, Fridge space, Washer front load, Washer top load, Dryer front load, Dryer top load, Washer and dryer stacked, Microwave",
            params="Type, Dimensions, Equipment mounting height, Show fridge clearance, Fridge clearance each side, Fridge clearance to rear, Fridge clearance above",
            checks="None built in.",
            schedule="Type code, description, size, width, fuel and clearance notes.",
        ),
        footer="Built · AC20 converter checked · Not tested live",
        types=[("cooktop-gas", "Cooktop gas 600"), ("cooktop-ind", "Cooktop induction 900"),
               ("oven", "Oven under-bench"), ("rangehood", "Rangehood"), ("dishwasher", "Dishwasher"),
               ("fridge", "Fridge space"), ("washer", "Washer front load"), ("microwave", "Microwave")],
    ),
    dict(
        id="bathroom-accessory", folder="AU Bathroom Accessory", group="Kitchen + Bath",
        blurb="Place bath fittings, grab rails and shower niche markers.",
        info=dict(
            layouts="Towel rail, Robe hook, Toilet roll holder, Mirror, Shaving cabinet, Straight grab rail, Angled grab rail, L grab rail, Shower niche",
            params="Type, Width, Depth, Height, Height to base or rail centre, Grab rail diameter, Show grab rail reference dimensions",
            checks="AS 1428.1 grab rail grip diameter and wall stand-off screening, plus a fixture layout review prompt.",
            schedule="type code, type, size (mm), notes, mounting height (mm), access review",
        ),
        footer="Built · AC20 converter checked · Not tested live",
        types=[("towel", "Towel rail"), ("hook", "Robe hook"), ("mirror", "Mirror"),
               ("cabinet", "Shaving cabinet"), ("grab-straight", "Straight grab rail"),
               ("grab-angled", "Angled grab rail"), ("grab-l", "L grab rail"), ("niche", "Shower niche")],
    ),
    # ---------------- Services ----------------
    dict(
        id="electrical", folder="AU Electrical", group="Services",
        blurb="Draw a scale-aware electrical symbol on the floor plan.",
        info=dict(
            layouts="GPO single, GPO double, GPO weatherproof, Downlight, Batten, Pendant, Wall light, Exhaust fan, Ceiling fan, Switch 1 gang, Switch 2 gang, Switch 3 gang, Switch 4 gang, Switch 2-way, Smoke alarm interconnected, Data, TV, Phone, Meter box, Switchboard, HWU isolator, External light",
            params="Type, Dimensions, Mount height, Circuit / interconnected group",
            checks="None built in.",
            schedule="Type code, description, size, mounting height, circuit and symbol notes.",
        ),
        footer="Built · AC20 converter checked · Not tested live",
        types=[("gpo1", "GPO single"), ("gpo2", "GPO double"), ("downlight", "Downlight"),
               ("pendant", "Pendant"), ("wall", "Wall light"), ("ceiling-fan", "Ceiling fan"),
               ("switch1", "Switch 1 gang"), ("board", "Switchboard"), ("meter", "Meter box")],
    ),
    dict(
        id="electrical-legend", folder="AU Electrical Legend", group="Services",
        blurb="Display an electrical symbol key with grouped quantities entered from a schedule.",
        info=dict(
            layouts="All symbols or used symbols only. Shares the 22 symbols in AU Electrical. Electrical legend · Grouped counts for 22 symbols, all or used only.",
            params="Show only types with a count, Count - GPO single, Count - External light",
            checks="None built in.",
            schedule="Type code, description, size, per-symbol counts and quantity total.",
        ),
        footer="Built · AC20 converter checked · Not tested live",
        types=[("all", "All symbols"), ("used", "Used symbols only")],
    ),
    # ---------------- Roof + Exterior ----------------
    dict(
        id="gutter", folder="AU Gutter", group="Roof + Exterior",
        blurb="Model gutter, fascia and downpipe components along an eave.",
        info=dict(
            layouts="Gutter profile: Quad, Half-round, Square-line, OG, Box · Downpipe: None, Round, Rectangular",
            params="Gutter profile, Gutter run length, Gutter width, Gutter depth, Fall along the run, Fascia height, Downpipe, Downpipe end, Downpipe drop",
            checks="None built in.",
            schedule="Type code, description, section size, run length, downpipe description and fall.",
        ),
        footer="Built · AC20 converter checked · Not tested live",
        types=[("quad", "Quad"), ("halfround", "Half-round"), ("squareline", "Square-line"),
               ("og", "OG"), ("box", "Box")],
    ),
    dict(
        id="roof-accessory", folder="AU Roof Accessory", group="Roof + Exterior",
        blurb="Place solar equipment, skylights and roof ventilation units.",
        info=dict(
            layouts="Solar PV array, Solar HWU, Heat-pump HWU, Skylight fixed, Skylight vented, Skylight tube, Whirlybird, Roof vent, Evaporative cooler · Panel orientation: Portrait, Landscape",
            params="Type, Dimensions, PV rows up roof, PV columns across roof, Panel orientation, Panel separation, PV tilt above horizontal, Vented skylight opening",
            checks="None built in.",
            schedule="Type code, description, size, module count, footprint and notes.",
        ),
        footer="Built · AC20 converter checked · Not tested live",
        types=[("pv", "Solar PV array"), ("solar-hwu", "Solar HWU"), ("heatpump", "Heat-pump HWU"),
               ("skylight-fixed", "Skylight fixed"), ("skylight-tube", "Skylight tube"),
               ("whirlybird", "Whirlybird"), ("roof-vent", "Roof vent"), ("evap", "Evaporative cooler")],
    ),
    dict(
        id="pergola-patio", folder="AU Pergola + Patio", group="Roof + Exterior",
        blurb="Lay out posts, beams, rafters and roof panels for an attached or freestanding structure.",
        info=dict(
            layouts="Flat, Skillion, Gable · Support arrangement: Freestanding, Attached at Y=0 · Roof cover: Open rafters, Profiled steel (Colorbond type), Insulated panel, Polycarbonate",
            params="Type, Width, Depth, Height, Maximum post centres, Maximum rafter centres, Post width and depth, Beam depth, Pitch (degrees), Support arrangement, Roof cover",
            checks="None built in.",
            schedule="type code, type, size (mm), notes, posts, rafter lines, pitch (degrees), roof cover, support",
        ),
        footer="Built · AC20 converter checked · Not tested live",
        types=[("flat", "Flat · open rafters"), ("skillion", "Skillion · steel"),
               ("gable", "Gable · steel"), ("flat-poly", "Flat · polycarbonate")],
    ),
    # ---------------- Interiors ----------------
    dict(
        id="cornice", folder="AU Cornice", group="Interiors",
        blurb="Run a ceiling cornice using a standard profile.",
        info=dict(
            layouts="Cornice profile: Cove 55, Cove 75, Cove 90, Square set, Shadow line, Decorative",
            params="Cornice profile, Cornice run length, Cornice surface",
            checks="None built in.",
            schedule="Type code, description, cove size, section size and run length.",
        ),
        footer="Built · AC20 converter checked · Not tested live",
        types=[("cove55", "Cove 55"), ("cove75", "Cove 75"), ("cove90", "Cove 90"),
               ("square", "Square set"), ("shadow", "Shadow line"), ("decorative", "Decorative")],
    ),
    dict(
        id="stair", folder="AU Stair", group="Interiors",
        blurb="Lay out straight or turning stairs and flag riser and going dimensions.",
        info=dict(
            layouts="Straight, L landing, U landing, Quarter-turn winders · Balustrade side: None, Left, Right, Both",
            params="Type, Clear stair width, Riser, Going, Number of risers, U-stair well gap, Balustrade side",
            checks="Checks 115–190 mm riser, 240–355 mm going, and 550–700 mm for 2R+G. Winders use a schematic walk line.",
            schedule="type code, type, size (mm), notes, riser (mm), going (mm), 2R+G (mm), NCC review",
        ),
        footer="Built · AC20 converter checked · Not tested live",
        types=[("straight", "Straight"), ("l", "L landing"), ("u", "U landing"),
               ("winder", "Quarter-turn winders")],
    ),
    dict(
        id="robe", folder="AU Robe", group="Interiors",
        blurb="Configure linen storage, built-in robes and walk-in modules.",
        info=dict(
            layouts="Built-in robe, Linen cupboard, Walk-in module · Door operation: Sliding, Hinged, Open · Interior layout: Auto, Shelves, Long hanging, Double hanging, Shelf and hanging",
            params="Type, Width, Depth, Height, Door operation, Interior layout, Adjustable shelves, Door leaves, Show doors",
            checks="None built in.",
            schedule="type code, type, size (mm), notes, door operation, interior",
        ),
        footer="Built · AC20 converter checked · Not tested live",
        types=[("builtin-slide", "Built-in · sliding"), ("builtin-hinge", "Built-in · hinged"),
               ("linen", "Linen cupboard"), ("walkin", "Walk-in · open")],
    ),
    dict(
        id="furniture", folder="AU Furniture", group="Interiors",
        blurb="Place residential furniture and check plan allowances around it.",
        info=dict(
            layouts="Single bed, King single bed, Double bed, Queen bed, King bed, 2-seat sofa, 3-seat sofa, L sofa, 4-seat dining, 6-seat dining, 8-seat dining, Desk, Armchair, TV unit",
            params="Type, Width, Depth, Height, Clearance around group, Show plan clearance, Chaise on left, Dining chair width",
            checks="None built in.",
            schedule="type code, type, size (mm), notes, seats, clearance (mm)",
        ),
        footer="Built · AC20 converter checked · Not tested live",
        types=[("bed-single", "Single bed"), ("bed-queen", "Queen bed"), ("sofa2", "2-seat sofa"),
               ("sofa3", "3-seat sofa"), ("sofa-l", "L sofa"), ("dining6", "6-seat dining"),
               ("desk", "Desk"), ("tv", "TV unit")],
    ),
    dict(
        id="balustrade", folder="AU Balustrade", group="Interiors",
        blurb="Lay out deck and stair barriers with a modeled opening review.",
        info=dict(
            layouts="Glass frameless, Glass semi-framed, Vertical baluster, Wire, Solid · Use: Deck, Stair",
            params="Type, Use, Signed stair rise over run, Maximum post / panel centres, Baluster width, Maximum baluster centres, Horizontal wires per bay, Clear opening below infill",
            checks="Checks modeled openings against 125 mm and flags barrier height and climbability review.",
            schedule="Type code, description, size, largest gap, bays and barrier review.",
        ),
        footer="Built · AC20 converter checked · Not tested live",
        types=[("glass-frame", "Glass frameless"), ("glass-semi", "Glass semi-framed"),
               ("baluster", "Vertical baluster"), ("wire", "Wire"), ("solid", "Solid")],
    ),
    # ---------------- Site ----------------
    dict(
        id="fence-gate", folder="AU Fence + Gate", group="Site",
        blurb="Lay out fence bays with optional gates and pool barrier review.",
        info=dict(
            layouts="Profiled steel panel, Timber paling, Pool fence, Slat screen · Gate operation: None, Single, Double, Sliding · Hinge / sliding direction: Left, Right",
            params="Type, Maximum post centres, Gate operation, Clear gate opening, Gate position along run (%), Hinge / sliding direction, Gap to level ground, Clear gap between pickets / slats, Show pool barrier review zone",
            checks="Pool height and gap checks, non-climbable zone overlay, and gate width, runback and hardware review.",
            schedule="Type code, description, size, gate operation, clear opening, panel bays, notes and pool review.",
        ),
        footer="Built · AC20 converter checked · Not tested live",
        types=[("steel", "Profiled steel"), ("paling", "Timber paling"), ("pool", "Pool fence"),
               ("slat", "Slat screen")],
    ),
    dict(
        id="vehicle-parking", folder="AU Vehicle + Parking", group="Site",
        blurb="Place representative vehicles and review bay and garage clear envelopes.",
        info=dict(
            layouts="B85 car, B99 car, Ute, Bin trolley, Parking bay, Garage clearance · Vehicle overlay: Parking bay, Garage clearance",
            params="Type, Width, Depth, Height, Show bay / garage envelope on vehicle, Vehicle overlay, Overlay length, Overlay width, Overlay clear height",
            checks="AS 2890.1 coordination aid using 5.4 × 2.4 m parking and 6 × 3 m garage reference footprints, 2.2 m clear height, and vehicle fit.",
            schedule="type code, type, size (mm), notes, parking review, clear envelope (mm)",
        ),
        footer="Built · AC20 converter checked · Not tested live",
        types=[("b85", "B85 car"), ("b99", "B99 car"), ("ute", "Ute"), ("bin", "Bin trolley"),
               ("bay", "Parking bay"), ("garage", "Garage clearance")],
    ),
    dict(
        id="site-item", folder="AU Site Item", group="Site",
        blurb="Place nominal water storage, service equipment and outdoor fixtures.",
        info=dict(
            layouts="Round tank, Slimline tank, AC condenser, Rotary clothesline, Fold-down clothesline, Letterbox, 120 L wheelie bin, 240 L wheelie bin, 360 L wheelie bin, Gas meter, External hot water unit, Rainwater head",
            params="Type, Width, Depth, Height, Nominal tank capacity (L), Show service allowance, Plan service allowance",
            checks="None built in.",
            schedule="type code, type, size (mm), notes, nominal litres, service allowance (mm)",
        ),
        footer="Built · AC20 converter checked · Not tested live",
        types=[("round-tank", "Round tank"), ("slimline", "Slimline tank"), ("ac", "AC condenser"),
               ("clothesline", "Rotary clothesline"), ("letterbox", "Letterbox"), ("bin240", "240 L wheelie bin"),
               ("gas", "Gas meter"), ("hwu", "External HWU")],
    ),
    dict(
        id="landscape", folder="AU Landscape", group="Site",
        blurb="Lay out planted areas, edges and paving pads.",
        info=dict(
            layouts="Tree, Shrub, Palm, Lawn edge, Garden edge, Paving pad · Paving pattern: Stack bond, Running bond",
            params="Type, Canopy diameter (tree, shrub or palm), Use entered canopy diameter, Paving pattern, Paver length, Paver width, Width, Depth",
            checks="None built in.",
            schedule="type code, type, size (mm), notes, plan area (m2), paving pattern",
        ),
        footer="Built · AC20 converter checked · Not tested live",
        types=[("tree", "Tree"), ("shrub", "Shrub"), ("palm", "Palm"), ("lawn", "Lawn edge"),
               ("garden", "Garden edge"), ("paving", "Paving pad")],
    ),
]

GROUP_ORDER = ["Openings", "Kitchen + Bath", "Services", "Roof + Exterior", "Interiors", "Site"]
GROUP_COUNT = {
    "Openings": 3, "Kitchen + Bath": 4, "Services": 2,
    "Roof + Exterior": 3, "Interiors": 5, "Site": 4,
}


def build_data() -> list:
    """Attach real default parameters (dims) to every object entry."""
    data = []
    for o in OBJECTS:
        dims = parse_paramlist(SRC / o["folder"] / "paramlist.xml")
        entry = dict(o)
        entry["name"] = o["folder"]
        entry["dims"] = dims
        entry["info"] = dict(o["info"])
        data.append(entry)
    return data


# ---------------------------------------------------------------------------
# Static CSS
# ---------------------------------------------------------------------------

CSS = r"""
:root{--viewer-ratio:4/3}
*{box-sizing:border-box}
body{margin:0;background:#d5d9d2;color:var(--ink);font:15px/1.38 Archivo,Arial,sans-serif;-webkit-font-smoothing:antialiased}
.wordmark,.series,.folio,figcaption,footer,.btn,.note{font-family:JetBrains,monospace}
a{color:inherit}
main{max-width:1250px;margin:auto}
.hero{background:var(--night);color:var(--chalk);padding:48px 46px 40px;position:relative;overflow:hidden}
.hero .wordmark{font-weight:850;letter-spacing:.12em;color:var(--copper);font-size:19px}
.hero .series{text-transform:uppercase;color:var(--copper);font-size:12px;letter-spacing:.10em}
.hero h1{font-family:Bricolage,Arial,sans-serif;font-weight:740;letter-spacing:-.035em;font-size:clamp(40px,6vw,84px);max-width:10ch;margin:18px 0 10px;line-height:1.02}
.hero p{max-width:56ch;color:#b4c1b9;font-size:17px;margin:0 0 22px}
.hero-stage{position:relative;width:100%;height:min(58vw,470px);border-radius:14px;overflow:hidden;background:#0e120f}
.hero-stage canvas{position:absolute;inset:0;width:100%;height:100%;display:block}
.hero-hint{position:absolute;left:16px;bottom:14px;font:11px JetBrains,monospace;color:#8f9c93;letter-spacing:.04em}
.hero-nav{border-top:1px solid #405048;margin-top:20px;padding-top:16px;display:grid;grid-template-columns:repeat(6,1fr);gap:10px}
.hero-nav a{color:var(--chalk);display:flex;justify-content:space-between;gap:8px;text-decoration:none;padding:9px 11px;border:1px solid #405048;font-size:14px}
.hero-nav a:hover,.hero-nav a:focus-visible{border-color:var(--copper)}
.hero-nav a span{color:var(--copper);font:12px JetBrains,monospace}
.sheet{padding:34px 20px 8px}
.bar{border-bottom:1px solid var(--line);display:flex;justify-content:space-between;align-items:end;margin-bottom:18px;padding-bottom:8px}
.bar h2{margin:0;font-size:31px;font-family:Bricolage,Arial,sans-serif;letter-spacing:-.03em}
.folio{font-size:11px;color:var(--muted)}
.cards{display:grid;grid-template-columns:1fr 1fr;gap:18px;align-items:start}
article{background:var(--white);border:1px solid var(--line);display:flex;flex-direction:column}
article header{padding:14px 16px 4px}
article h3{margin:0 0 4px;font-size:24px;font-family:Bricolage,Arial,sans-serif;letter-spacing:-.02em}
article header p{margin:0;color:var(--muted);font-size:14px}
.viewer{position:relative;margin:12px 16px 4px;background:#f4f2ed;border:1px solid var(--line);border-radius:6px;overflow:hidden;aspect-ratio:var(--viewer-ratio)}
.viewer canvas.view{position:absolute;inset:0;width:100%;height:100%;display:block}
.viewer .controls{position:absolute;left:8px;bottom:8px;display:flex;gap:6px;z-index:2}
.viewer .controls button{font:11px JetBrains,monospace;letter-spacing:.03em;color:var(--ink);background:rgba(251,251,248,.9);border:1px solid var(--line);border-radius:5px;padding:4px 8px;cursor:pointer}
.viewer .controls button:hover{border-color:var(--accent)}
.viewer .controls button.on{background:var(--night);color:var(--chalk);border-color:var(--night)}
.viewer .badge{position:absolute;top:8px;right:8px;font:10px JetBrains,monospace;color:var(--muted);background:rgba(251,251,248,.85);padding:3px 7px;border-radius:5px;border:1px solid var(--line)}
.picker{padding:2px 16px}
.picker .lbl{font:11px JetBrains,monospace;text-transform:uppercase;letter-spacing:.07em;color:var(--accent);font-weight:770;margin-bottom:6px}
.picker .chips{display:flex;flex-wrap:wrap;gap:6px}
.picker .chip{font:12px Archivo,Arial,sans-serif;padding:5px 10px;border-radius:20px;border:1px solid var(--line);background:var(--white);color:var(--ink);cursor:pointer}
.picker .chip:hover{border-color:var(--accent)}
.picker .chip.on{background:var(--night);color:var(--chalk);border-color:var(--night)}
dl{margin:10px 16px 12px;font-size:13px}
dl div{border-bottom:1px solid #e2e4db;padding:6px 0}
dl div:last-child{border:0}
dt{font-size:11px;font-weight:770;text-transform:uppercase;letter-spacing:.07em;color:var(--accent)}
dd{margin:2px 0 0;line-height:1.34;color:#2c3631}
article .foot{margin-top:auto;background:var(--pale);font-size:10px;padding:6px 16px;color:var(--ink)}
.sitefoot{background:var(--night);color:var(--chalk);margin-top:26px;padding:30px 22px;font:12px JetBrains,monospace;letter-spacing:.03em;text-align:center}
.sitefoot .wordmark{color:var(--copper);font-weight:850;letter-spacing:.12em;font-size:16px;margin-bottom:8px}
.sitefoot p{color:#8f9c93;max-width:70ch;margin:6px auto 0}
.note{font-size:11px;color:var(--muted)}
@media(max-width:820px){.cards{grid-template-columns:1fr}.hero{padding:32px 20px}.hero-stage{height:min(64vw,360px)}.hero-nav{grid-template-columns:repeat(2,1fr)}}
@media print{body{background:var(--paper)}.hero{background:var(--night)}}
"""


# ---------------------------------------------------------------------------
# Static JavaScript (three.js application)
# ---------------------------------------------------------------------------

JS = r"""
(function(){
'use strict';
var THREE = window.__BLUINQ3__.THREE;
var OrbitControls = window.__BLUINQ3__.OrbitControls;
var RoomEnvironment = window.__BLUINQ3__.RoomEnvironment;
var GROUP_ORDER = __GROUP_ORDER__;
var GROUP_COUNT = __GROUP_COUNT__;
var OBJECTS = __OBJECTS_JSON__;

/* ---------------- material helpers ---------------- */
var _mc = {};
function std(name, opts){ if(!_mc[name]) _mc[name] = new THREE.MeshStandardMaterial(opts); return _mc[name]; }
function makeGlass(){ return new THREE.MeshStandardMaterial({color:0xa8c8d8, transparent:true, opacity:0.3, depthWrite:false, roughness:0.08, metalness:0.15}); }

/* procedural brick texture (canvas-generated, ~230x76 bricks, 10 mm mortar) */
var _brickTex = null;
function brickTexture(){
  if (_brickTex) return _brickTex;
  var c = document.createElement('canvas');
  c.width = 480; c.height = 430;
  var ctx = c.getContext('2d');
  ctx.fillStyle = '#b9aa99'; ctx.fillRect(0,0,c.width,c.height);
  var bw = 230, bh = 76, m = 10;
  var cols = ['#a8603f','#a45b3b','#ad6544','#9f5738','#a96141'];
  var row = 0;
  for (var y = 0; y < c.height; y += bh + m){
    var off = (row % 2) ? (bw/2 + m/2) : 0;
    for (var x = -off; x < c.width; x += bw + m){
      var shade = 1 + ((row*3 + Math.floor(x)) % 5) * 0.0;
      ctx.fillStyle = cols[(row + Math.floor(x/bw)) % cols.length];
      ctx.fillRect(x + m/2, y + m/2, bw, bh);
      /* subtle per-brick tone */
      ctx.fillStyle = 'rgba(0,0,0,0.05)';
      ctx.fillRect(x + m/2, y + m/2 + bh*0.55, bw, bh*0.3);
    }
    row++;
  }
  var t = new THREE.CanvasTexture(c);
  t.wrapS = t.wrapT = THREE.RepeatWrapping;
  t.colorSpace = THREE.SRGBColorSpace;
  _brickTex = t;
  return t;
}
function brickMaterial(repeatX, repeatY){
  var t = brickTexture().clone();
  t.repeat.set(repeatX||2, repeatY||2);
  t.needsUpdate = true;
  return new THREE.MeshStandardMaterial({color:0xffffff, map:t, bumpMap:t, bumpScale:0.6, roughness:0.92, metalness:0.0});
}

/* soft neutral gradient background */
var _gradTex = null;
function gradientTexture(){
  if (_gradTex) return _gradTex;
  var c = document.createElement('canvas');
  c.width = 2; c.height = 512;
  var ctx = c.getContext('2d');
  var g = ctx.createLinearGradient(0,0,0,512);
  g.addColorStop(0, '#f8f6f1');
  g.addColorStop(0.55, '#f0ede5');
  g.addColorStop(1, '#e5e1d6');
  ctx.fillStyle = g; ctx.fillRect(0,0,2,512);
  var t = new THREE.CanvasTexture(c);
  t.colorSpace = THREE.SRGBColorSpace;
  _gradTex = t;
  return t;
}

/* soft contact shadow blob under an object */
var _shadowTex = null;
function contactShadow(g, radius){
  if (!_shadowTex){
    var c = document.createElement('canvas');
    c.width = c.height = 256;
    var ctx = c.getContext('2d');
    var gr = ctx.createRadialGradient(128,128,10,128,128,126);
    gr.addColorStop(0, 'rgba(0,0,0,0.34)');
    gr.addColorStop(0.6, 'rgba(0,0,0,0.16)');
    gr.addColorStop(1, 'rgba(0,0,0,0)');
    ctx.fillStyle = gr; ctx.fillRect(0,0,256,256);
    _shadowTex = new THREE.CanvasTexture(c);
  }
  var mesh = new THREE.Mesh(new THREE.PlaneGeometry(radius*2, radius*2), new THREE.MeshBasicMaterial({map:_shadowTex, transparent:true, depthWrite:false}));
  mesh.rotation.x = -Math.PI/2;
  mesh.position.y = 0.006;
  mesh.renderOrder = 1;
  g.add(mesh);
  return mesh;
}

var M = {
  aluminium: function(){ return std('al', {color:0xbcc4cb, metalness:0.85, roughness:0.30}); },
  aluminiumDark: function(){ return std('ald', {color:0x8e979f, metalness:0.8, roughness:0.4}); },
  frameDark: function(){ return std('frdk', {color:0x3a3f44, metalness:0.55, roughness:0.45}); },
  glass: makeGlass,
  timber: function(){ return std('tim', {color:0xbf8f5c, metalness:0.0, roughness:0.72}); },
  timberDark: function(){ return std('timd', {color:0x8a6138, metalness:0.0, roughness:0.7}); },
  colorbond: function(){ return std('cb', {color:0x67737c, metalness:0.72, roughness:0.40}); },
  colorbondLight: function(){ return std('cbl', {color:0x8a959c, metalness:0.7, roughness:0.4}); },
  chrome: function(){ return std('chr', {color:0xdfe4e8, metalness:1.0, roughness:0.16}); },
  white: function(){ return std('wh', {color:0xf4f2ec, roughness:0.55}); },
  whiteGloss: function(){ return std('whg', {color:0xf7f6f1, roughness:0.25, metalness:0.05}); },
  porcelain: function(){ return std('por', {color:0xfbfaf6, roughness:0.12, metalness:0.02}); },
  brick: function(){ return brickMaterial(3,3); },
  brickDark: function(){ return std('brkd', {color:0x8f5438, roughness:0.92}); },
  grass: function(){ return std('gr', {color:0x6f9f5e, roughness:1.0}); },
  grassDark: function(){ return std('grd', {color:0x5c8a4d, roughness:1.0}); },
  paving: function(){ return std('pv', {color:0xa3a29c, roughness:0.9}); },
  concrete: function(){ return std('cc', {color:0x9a9a94, roughness:0.85}); },
  dark: function(){ return std('dk', {color:0x2b2e2c, roughness:0.6}); },
  darkMetal: function(){ return std('dkm', {color:0x33383a, metalness:0.6, roughness:0.5}); },
  black: function(){ return std('bk', {color:0x17191a, roughness:0.5}); },
  fabric: function(c){ return new THREE.MeshStandardMaterial({color:c||0x7f8c94, roughness:0.95}); },
  roofTile: function(){ return std('rt', {color:0x6e5a52, roughness:0.8}); },
  polycarb: function(){ return new THREE.MeshPhysicalMaterial({color:0xdfe8ea, metalness:0.0, roughness:0.15, transparent:true, opacity:0.45, depthWrite:false}); },
  steelPanel: function(){ return std('stp', {color:0x5d6b74, metalness:0.7, roughness:0.45}); },
  tank: function(){ return std('tank', {color:0x6f8377, metalness:0.2, roughness:0.5}); },
  silver: function(){ return std('sil', {color:0xc3c7ca, metalness:0.9, roughness:0.35}); },
  glassClear: function(){ return new THREE.MeshStandardMaterial({color:0xa8c8d8, transparent:true, opacity:0.28, depthWrite:false, roughness:0.1, metalness:0.15}); },
  pine: function(){ return std('pine', {color:0xc99a6a, metalness:0.0, roughness:0.6}); },
  veneer: function(){ return std('ven', {color:0x9c7852, metalness:0.0, roughness:0.55}); },
  body: function(c){ return new THREE.MeshStandardMaterial({color:c||0x2f6f8f, metalness:0.35, roughness:0.35}); }
};

/* ---------------- primitives ---------------- */
function bx(g,w,h,d,m,x,y,z){ var mesh=new THREE.Mesh(new THREE.BoxGeometry(w,h,d),m); mesh.position.set(x||0,y||0,z||0); mesh.castShadow=mesh.receiveShadow=true; g.add(mesh); return mesh; }
function cy(g,rt,rb,h,m,seg,x,y,z){ var mesh=new THREE.Mesh(new THREE.CylinderGeometry(rt,rb,h,seg||24),m); mesh.position.set(x||0,y||0,z||0); mesh.castShadow=mesh.receiveShadow=true; g.add(mesh); return mesh; }
function sph(g,r,m,x,y,z){ var mesh=new THREE.Mesh(new THREE.SphereGeometry(r,24,16),m); mesh.position.set(x||0,y||0,z||0); mesh.castShadow=mesh.receiveShadow=true; g.add(mesh); return mesh; }
function pl(g,w,d,m,x,y,z,rx,ry,rz){ var geo=new THREE.PlaneGeometry(w,d); var mesh=new THREE.Mesh(geo,m); mesh.position.set(x||0,y||0,z||0); mesh.rotation.set(rx||0,ry||0,rz||0); mesh.receiveShadow=true; mesh.castShadow=false; g.add(mesh); return mesh; }

/* A short brick-veneer wall segment with an opening cut in it. */
function wallSegment(openingW, openingH, sillY, glazed){
  var g = new THREE.Group();
  var t = 0.28;
  var side = Math.min(1.05, openingW*0.5 + 0.35);
  var above = 0.55;
  var below = sillY;
  var totalH = below + openingH + above;
  var totalW = openingW + side*2;
  var brick = brickMaterial(totalW/0.48, totalH/0.43);
  var sillMat = std('sill', {color:0xd8d2c6, roughness:0.6});
  /* four pieces around a single opening */
  bx(g, side, totalH, t, brick, -(openingW/2+side/2), totalH/2 - below, 0);
  bx(g, side, totalH, t, brick,  (openingW/2+side/2), totalH/2 - below, 0);
  bx(g, openingW, above, t, brick, 0, below + openingH + above/2, 0);
  if (below > 0.001) bx(g, openingW, below, t, brick, 0, below/2, 0);
  /* sill board proud of the wall (windows only) */
  if (below > 0.001) bx(g, openingW + 0.3, 0.04, t + 0.08, sillMat, 0, below - 0.02, 0.1);
  /* light interior panel behind glazed openings (sized to the opening) */
  if (glazed) bx(g, openingW - 0.02, openingH - 0.02, 0.03, new THREE.MeshBasicMaterial({color:0xeef0f5}), 0, below + openingH/2, 0.3);
  return g;
}

/* build a window frame + sashes + glass inside an opening of W x H */
function buildWindow(g, W, H, cfg, fw, fd, mw, sw){
  var frameMat = M.frameDark();
  var sashMat = M.frameDark();
  var glass = M.glass();
  /* outer frame */
  bx(g, W+fw*2, fw, fd, frameMat, 0, H+fw/2, 0);
  bx(g, W+fw*2, fw, fd, frameMat, 0, -fw/2, 0);
  bx(g, fw, H, fd, frameMat, -(W/2+fw/2), H/2, 0);
  bx(g, fw, H, fd, frameMat,  (W/2+fw/2), H/2, 0);
  var n = cfg.length;
  var panW = (W - (n-1)*mw) / n;
  /* mullions between panels */
  for (var i=1;i<n;i++){
    var mx = -W/2 + i*panW + (i-1)*mw + mw/2;
    bx(g, mw, H, fd*0.85, frameMat, mx, H/2, 0);
  }
  /* sashes */
  for (var j=0;j<n;j++){
    var code = cfg.charAt(j);
    var px = -W/2 + j*(panW+mw) + panW/2;
    var dz = (code==='X') ? 0.012 : 0;
    drawSash(g, panW, H, sw, code, px, dz, sashMat, glass);
  }
}

function drawSash(g, pw, ph, sw, code, cx, dz, sashMat, glass){
  var inW = pw - sw*2, inH = ph - sw*2;
  /* sash rails + stiles */
  bx(g, pw, sw, 0.045, sashMat, cx, sw/2, dz);
  bx(g, pw, sw, 0.045, sashMat, cx, ph - sw/2, dz);
  bx(g, sw, ph, 0.045, sashMat, cx - pw/2 + sw/2, ph/2, dz);
  bx(g, sw, ph, 0.045, sashMat, cx + pw/2 - sw/2, ph/2, dz);
  if (code==='L'){
    var rows = Math.max(4, Math.round(ph/0.13));
    for (var i=0;i<rows;i++){
      var yy = sw + i*(ph - sw*2)/rows + (ph - sw*2)/rows/2;
      bx(g, inW, 0.045, 0.03, sashMat, cx, yy, dz);
    }
  } else if (code==='D'){
    /* double hung: two sashes with a mid rail */
    bx(g, inW, (inH-sw)/2, 0.006, glass, cx, ph/2 + (inH+sw)/4, dz + 0.002);
    bx(g, inW, (inH-sw)/2, 0.006, glass, cx, ph/2 - (inH+sw)/4, dz + 0.002);
    bx(g, inW, sw, 0.045, sashMat, cx, ph/2, dz);
  } else {
    bx(g, inW, inH, 0.006, glass, cx, ph/2, dz + 0.002);
    if (code==='A') bx(g, inW, 0.02, 0.02, sashMat, cx, ph - sw - 0.01, dz);
    if (code==='C') bx(g, sw, inH, 0.04, sashMat, cx - pw/2 + sw/2, ph/2, dz);
  }
}

function grassPad(d){
  var g = new THREE.Group();
  var geo = new THREE.CircleGeometry(d/2, 40);
  var m = new THREE.Mesh(geo, M.grass()); m.rotation.x = -Math.PI/2; m.position.y = 0.005; m.receiveShadow = true; g.add(m);
  return g;
}

/* generic bbox fit for camera */
function fitCamera(camera, controls, group, distScale){
  var box = new THREE.Box3().setFromObject(group);
  var size = box.getSize(new THREE.Vector3());
  var center = box.getCenter(new THREE.Vector3());
  var maxDim = Math.max(size.x, size.y, size.z, 0.6);
  controls.target.set(0, center.y, 0);
  var d = maxDim * (distScale || 2.1);
  camera.position.set(d*0.72, center.y + maxDim*1.05, d);
  camera.near = Math.max(0.001, maxDim/200);
  camera.far = maxDim*120;
  controls.update();
}

/* ---------------- builders: keyed by object id ---------------- */
var builders = {};

builders['multi-window'] = function(type, dims){
  var W = dims.A || 1.81, H = dims.B || 1.2;
  var fw = dims.frameWidth || 0.05, fd = dims.frameDepth || 0.1;
  var mw = dims.mullionWidth || 0.05, sw = dims.sashWidth || 0.045;
  var cfg = type || 'XO';
  var g = new THREE.Group();
  g.add(wallSegment(W, H, 0.9, true));
  var frame = new THREE.Group();
  frame.position.set(0, 0.9, 0);
  g.add(frame);
  buildWindow(frame, W, H, cfg, fw, fd, mw, sw);
  return g;
};

builders['sliding-window-2p'] = function(type, dims){
  var W = dims.A || 1.8, H = dims.B || 1.2;
  var fw = dims.frameWidth || 0.05, fd = dims.frameDepth || 0.1;
  var sw = dims.sashWidth || 0.045, ov = dims.overlap || 0.045;
  var cfg = (type === 'OX') ? 'OX' : 'XO';
  var g = new THREE.Group();
  g.add(wallSegment(W, H, 0.9, true));
  var frame = new THREE.Group(); frame.position.set(0,0.9,0); g.add(frame);
  buildWindow(frame, W, H, cfg, fw, fd, 0.05, sw);
  return g;
};

builders['door'] = function(type, dims){
  var W = dims.A || 0.97, H = dims.B || 2.4;
  var fw = dims.frameWidth || 0.05, fd = dims.frameDepth || 0.1;
  var isGlazed = (dims.leafType === 'Glazed' || dims.leafType === 'Glazed panel' || type==='sliding' || type==='stacker' || type==='cavity');
  var g = new THREE.Group();
  g.add(wallSegment(W, H, 0, isGlazed));
  var frame = new THREE.Group(); g.add(frame);
  var al = M.aluminium(); var timber = M.timber(); var chrome = M.chrome();
  bx(frame, W+fw*2, fw, fd, al, 0, H+fw/2, 0);
  bx(frame, fw, H, fd, al, -(W/2+fw/2), H/2, 0);
  bx(frame, fw, H, fd, al, (W/2+fw/2), H/2, 0);
  var lt = (dims.leafType==='Glazed' || dims.leafType==='Glazed panel') ? M.glass() : timber;
  var leafThk = dims.leafThk || 0.035;
  var stile = dims.sashWidth || 0.045;
  function handle(x, y, horiz){
    bx(frame, horiz?0.18:0.025, horiz?0.025:0.18, 0.03, chrome, x, y, leafThk/2 + 0.02);
  }
  function leaf(cx, w, hinged){
    if (hinged){
      bx(frame, w, H-0.01, leafThk, lt, cx, (H-0.01)/2, 0);
      if (lt===timber) bx(frame, stile, H-0.06, leafThk+0.002, M.timberDark(), cx-w/2+stile/2, (H-0.01)/2, 0.003);
      handle(cx + w/2 - 0.09, H*0.55, false);
    } else {
      bx(frame, w, H, 0.045, al, cx, H/2, 0.012);
      if (lt===M.glass()) bx(frame, w-0.09, H-0.09, 0.006, M.glass(), cx, H/2, 0.016);
      else bx(frame, w-stile*2, H-0.1, 0.004, M.glass(), cx, H/2, 0.016);
      handle(cx, H*0.5, true);
    }
  }
  switch(type){
    case 'pair': leaf(-W/4, W/2, true); leaf(W/4, W/2, true); break;
    case 'sliding': leaf(-W/4, W/2+0.02, false); leaf(W/4, W/2+0.02, false); break;
    case 'stacker': { var p=W/3; leaf(-W/2+p/2,p,false); leaf(0,p,false); leaf(W/2-p/2,p,false); break; }
    case 'cavity': { bx(frame, W/2, H, 0.045, al, -W/4, H/2, 0.02); bx(frame, W/2-0.09, H-0.09, 0.006, M.glass(), -W/4, H/2, 0.026); bx(frame, W*0.2, H*0.7, 0.05, M.brickDark(), W/2-0.05, H/2, 0); break; }
    case 'bifold': { var n=4, lw=W/n; for(var i=0;i<n;i++) bx(frame, lw-0.012, H-0.01, 0.02, timber, -W/2+lw/2+i*lw, (H-0.01)/2, 0); break; }
    case 'garage': { var seg=4, sh=H/seg; for(var j=0;j<seg;j++) bx(frame, W, sh-0.02, 0.02, M.colorbond(), 0, (sh-0.02)/2 + j*sh, 0); break; }
    default: leaf(0, W, true);
  }
  return g;
};

builders['cabinet'] = function(type, dims){
  var W = dims.A || 0.6, D = dims.B || 0.6, H = dims.ZZYZX || 0.91;
  var carc = dims.carcassH || 0.72, kickH = dims.kickH || 0.15, kickD = dims.kickDepth || 0.06;
  var t = dims.carcaseThk || 0.016, doorT = dims.doorThk || 0.018;
  var g = new THREE.Group();
  var body = M.veneer(), door = M.pine(), bench = M.timberDark(), chrome = M.chrome();
  var bh, baseY, kh;
  if (type==='wall'){ bh = carc; baseY = 0; kh = 0; }
  else if (type==='tall'){ bh = H; baseY = 0; kh = 0; }
  else { bh = carc; baseY = kickH; kh = kickH; }
  /* carcass */
  bx(g, W, bh, D, body, 0, baseY + bh/2, 0);
  bx(g, t, bh, D, body, -(W/2-t/2), baseY+bh/2, 0);
  bx(g, t, bh, D, body, (W/2-t/2), baseY+bh/2, 0);
  /* kickboard */
  if (kh) bx(g, W, kh, D-kickD, body, 0, kh/2, -(kickD/2));
  /* front */
  var open = (type==='open');
  if (!open){
    if (type==='drawers'){
      var rows = Math.min(dims.drawerCount||3, 4);
      var rh = bh/rows;
      for (var i=0;i<rows;i++){ bx(g, W-0.004, rh-0.006, doorT, door, 0, baseY + i*rh + rh/2, D/2); bx(g, 0.24, 0.02, 0.02, chrome, 0, baseY + i*rh + rh*0.4, D/2+doorT/2); }
    } else {
      var doors = Math.max(1, dims.doorCount||2);
      var dw = W/doors;
      for (var j=0;j<doors;j++){ bx(g, dw-0.006, bh-0.008, doorT, door, -W/2+dw/2+j*dw, baseY+bh/2, D/2); bx(g, 0.02, 0.12, 0.02, chrome, -W/2+dw/2+j*dw + (j? -dw*0.28 : dw*0.28), baseY+bh*0.55, D/2+doorT/2); }
    }
  } else {
    /* open bay: two shelves */
    bx(g, W-t*2, t, D-t, body, 0, baseY+bh*0.35, 0);
    bx(g, W-t*2, t, D-t, body, 0, baseY+bh*0.68, 0);
  }
  /* benchtop on base/tall */
  if (type!=='wall' && type!=='tall'){
    var bt = dims.benchThk||0.04, ov = dims.benchOverhang||0.02;
    bx(g, W+ov*2, bt, D+ov, bench, 0, baseY+bh+bt/2, ov/2);
  }
  return g;
};

builders['sanitary'] = function(type, dims){
  var W = dims.A || 0.38, D = dims.B || 0.68, H = dims.ZZYZX || 0.8;
  var g = new THREE.Group();
  var por = M.porcelain(), chrome = M.chrome();
  switch(type){
    case 'wc': {
      bx(g, 0.42, 0.05, 0.34, por, 0, 0.40, -0.06); /* cistern */
      bx(g, 0.36, 0.42, 0.30, por, 0, 0.20, 0.05);
      bx(g, 0.30, 0.09, 0.26, por, 0, 0.09, 0.10);
      bx(g, 0.06, 0.04, 0.02, chrome, 0, 0.42, -0.20);
      break;
    }
    case 'basin': {
      bx(g, W, 0.05, D, por, 0, H-0.03, 0);
      bx(g, W*0.7, 0.10, D*0.7, por, 0, H-0.13, 0);
      bx(g, W*0.55, 0.035, D*0.55, por, 0, H-0.20, 0);
      cy(g, 0.018, 0.018, 0.3, chrome, 16, 0, H*0.45, -D*0.2);
      break;
    }
    case 'shower': {
      bx(g, W, 0.06, D, por, 0, 0.03, 0);
      bx(g, 0.012, H, D, M.glassClear(), -W/2, H/2, 0);
      bx(g, W, H, 0.012, M.glassClear(), 0, H/2, -D/2);
      bx(g, 0.05, 0.05, 0.12, chrome, -W/2+0.05, H-0.2, D/2-0.1);
      break;
    }
    case 'bath': {
      bx(g, W, H*0.55, D, por, 0, H*0.28, 0);
      bx(g, W-0.08, H*0.4, D-0.08, por, 0, H*0.38, 0);
      cy(g, 0.02,0.02,0.2, chrome, 12, W/2-0.08, H*0.5, -D/2+0.1);
      break;
    }
    case 'sink': {
      bx(g, W, 0.05, D, M.silver(), 0, H, 0);
      bx(g, W*0.36, 0.06, D*0.36, M.silver(), -W*0.22, H-0.02, 0);
      bx(g, W*0.36, 0.06, D*0.36, M.silver(), W*0.22, H-0.02, 0);
      cy(g, 0.015,0.015,0.12, chrome, 12, W*0.1, H+0.08, -D*0.28);
      break;
    }
    default: { /* trough */
      bx(g, W, H, D, por, 0, H/2, 0);
      bx(g, W-0.08, H-0.06, D-0.08, por, 0, H/2-0.02, 0);
      break;
    }
  }
  return g;
};

builders['appliance'] = function(type, dims){
  var W = dims.A || 0.6, D = dims.B || 0.52, H = dims.ZZYZX || 0.055;
  var g = new THREE.Group();
  var dark = M.darkMetal(), steel = M.steelPanel(), chrome = M.chrome();
  switch(type){
    case 'cooktop-gas': { bx(g,W,0.03,D,dark,0,0.015,0); for(var i=0;i<4;i++){ var a=(i%2?-0.2:0.2); var b=(i<2?0.14:-0.14); bx(g,0.16,0.02,0.16,M.black(), a,0.04,b); } cy(g,0.02,0.02,0.02,chrome,8,W*0.3,0.05,D*0.3); break; }
    case 'cooktop-ind': { bx(g,W,0.025,D,dark,0,0.012,0); bx(g,W-0.1,0.005,D-0.1,M.glass(),0,0.03,0); for(var j=0;j<4;j++){ var a2=(j%2?-0.2:0.2); var b2=(j<2?0.14:-0.14); cy(g,0.09,0.09,0.004,M.glass(),20,a2,0.035,b2); } break; }
    case 'oven': { bx(g,W,0.6,D,steel,0,0.3,0); bx(g,W-0.05,0.35,D-0.05,M.glass(),0,0.35,0); bx(g,0.02,0.3,0.02,chrome,W/2-0.03,0.45,D/2-0.02); break; }
    case 'rangehood': { bx(g,W,0.1,D,steel,0,0.05,0); bx(g,W,0.32,D*0.5,steel,0,0.26,0); bx(g,W-0.06,0.26,D*0.44,M.glass(),0,0.26,0); break; }
    case 'dishwasher': { bx(g,W-0.01,H,D,steel,0,H/2,0); bx(g,W-0.1,0.03,D-0.03,chrome,0,H*0.75,D/2-0.03); break; }
    case 'fridge': { bx(g,W,1.75,D,steel,0,0.875,0); bx(g,0.02,1.0,0.02,chrome,W/2-0.01,1.0,D/2-0.02); bx(g,0.02,0.7,0.02,chrome,W/2-0.01,0.4,D/2-0.02); break; }
    case 'washer': { bx(g,W,H,D,steel,0,H/2,0); cy(g,0.16,0.16,0.02,M.dark(),20,0,0.4,D/2-0.02); bx(g,0.2,0.05,0.02,chrome,0,0.15,D/2-0.02); break; }
    default: { bx(g,W,H,D,steel,0,H/2,0); bx(g,W-0.2,0.16,D-0.05,M.glass(),0,H/2,0); bx(g,0.2,0.05,0.02,chrome,W*0.25,0.1,D/2-0.02); break; }
  }
  return g;
};

builders['bathroom-accessory'] = function(type, dims){
  var W = dims.A || 0.6, D = dims.B || 0.075, H = dims.ZZYZX || 0.05;
  var mount = dims.mountHeight || 1.05;
  var g = new THREE.Group();
  var chrome = M.chrome(), por = M.porcelain(), silver = M.silver();
  /* wall patch */
  bx(g, Math.max(1.4, W+0.6), 2.2, 0.06, M.white(), 0, 1.1, -0.45);
  bx(g, Math.max(1.4, W+0.6), 0.03, 0.5, M.white(), 0, 2.2, -0.2);
  switch(type){
    case 'towel': { cy(g,0.02,0.02,W,chrome,16,0,mount,-0.38); cy(g,0.02,0.02,W,chrome,16,0,mount-0.06,-0.38); sph(g,0.025,chrome,W/2,mount,-0.38); sph(g,0.025,chrome,-W/2,mount,-0.38); break; }
    case 'hook': { cy(g,0.018,0.018,0.04,chrome,12,0,mount,-0.38); cy(g,0.02,0.02,0.05,chrome,12,0,mount+0.03,-0.38); break; }
    case 'mirror': { bx(g,W,0.5,0.03,M.glass(),0,mount,-0.4); bx(g,W+0.04,0.5+0.04,0.02,silver,0,mount,-0.43); break; }
    case 'cabinet': { bx(g,W,0.5,D,M.whiteGloss(),0,mount,-0.4); bx(g,W-0.08,0.34,0.02,M.glass(),0,mount+0.04,-0.4+D/2); break; }
    case 'grab-straight': { cy(g,0.017,0.017,W,chrome,16,0,mount,-0.36); cy(g,0.03,0.03,0.03,silver,12,W/2,mount,-0.36); cy(g,0.03,0.03,0.03,silver,12,-W/2,mount,-0.36); break; }
    case 'grab-angled': { cy(g,0.017,0.017,W*0.7,chrome,16,-W*0.15,mount+0.25,-0.36); cy(g,0.017,0.017,W*0.5,chrome,16,W*0.15,mount-0.1,-0.36); break; }
    case 'grab-l': { cy(g,0.017,0.017,W*0.6,chrome,16,0,mount+0.3,-0.36); cy(g,0.017,0.017,W*0.5,chrome,16,W*0.3,mount-0.1,-0.36); break; }
    default: { bx(g,W,0.3,D*2,por,0,mount,-0.4); bx(g,W-0.1,0.2,D*2-0.05,M.glass(),0,mount+0.02,-0.4); break; }
  }
  return g;
};

builders['electrical'] = function(type, dims){
  var W = dims.A || 0.1, D = dims.B || 0.1, H = dims.ZZYZX || 0.05;
  var mount = dims.mountHeight || 0.3;
  var g = new THREE.Group();
  var white = M.white(), chrome = M.chrome(), dark = M.dark();
  var wall = new THREE.MeshStandardMaterial({color:0xdcd8cf, roughness:0.9});
  var ceil = new THREE.MeshStandardMaterial({color:0xefede7, roughness:0.95});
  /* wall + ceiling patch for context */
  var wallH = 2.0;
  bx(g, 1.0, wallH, 0.05, wall, 0, wallH/2, -0.5);
  bx(g, 1.0, 0.05, 0.7, ceil, 0, wallH, -0.1);
  switch(type){
    case 'gpo1': case 'gpo2': { var n = (type==='gpo2')?2:1; bx(g,W,H,D,white,0,mount,-0.44); bx(g,W*0.6,H*0.5,D*0.5,chrome,0,mount,-0.44-D/2); if(n===2) bx(g,W*0.6,H*0.5,D*0.5,chrome,0,mount,-0.44-D/2-0.01); break; }
    case 'downlight': { cy(g,0.05,0.05,0.02,chrome,16,0,wallH-0.01,-0.1); cy(g,0.03,0.03,0.02,M.glass(),16,0,wallH-0.02,-0.1); break; }
    case 'pendant': { cy(g,0.005,0.005,0.6,dark,8,0,wallH-0.3,-0.1); sph(g,0.07,M.glass(),0,wallH-0.55,-0.1); break; }
    case 'wall': { bx(g,0.12,0.12,0.08,chrome,0,mount+0.1,-0.44); sph(g,0.05,M.glass(),0,mount+0.1,-0.44-0.05); break; }
    case 'ceiling-fan': { cy(g,0.02,0.02,0.25,dark,8,0,wallH-0.13,-0.1); for(var i=0;i<3;i++){ var ang=i*Math.PI*2/3; bx(g,0.4,0.02,0.06,dark,Math.cos(ang)*0.2,wallH-0.1,Math.sin(ang)*0.2-0.1); } break; }
    case 'switch1': { bx(g,W,H*0.8,D*0.8,white,0,mount,-0.44); bx(g,W*0.5,H*0.3,0.01,chrome,0,mount,-0.44-D*0.4); break; }
    case 'board': { bx(g,W*2,H*2,D*3,white,0,mount,0); bx(g,W*2-0.03,H*2-0.03,D*0.02,dark,0,mount,0); break; }
    default: { bx(g,W,H,D,white,0,mount,0); bx(g,W*0.5,H*0.5,D*0.5,dark,0,mount,0); break; }
  }
  return g;
};

builders['electrical-legend'] = function(type, dims){
  var W = dims.A || 1.4, H = dims.ZZYZX || 0.05;
  var g = new THREE.Group();
  var white = M.white();
  /* legend board as a wall-mounted panel */
  bx(g, W, 1.0, 0.03, white, 0, 1.4, 0);
  bx(g, W+0.02, 1.02, 0.01, M.dark(), 0, 1.4, 0.015);
  var used = type==='used';
  var symbols = ['GPO','D/L','PEND','WALL','FAN','SW','DATA','TV','METER','HWU'];
  var rows = used ? 4 : symbols.length;
  var cols = Math.min(5, Math.ceil(rows/2));
  var idx=0;
  for (var r=0;r<2;r++){
    for (var c=0;c<cols;c++){
      if (idx>=rows) break;
      var px = -W/2 + 0.16 + c*(W-0.2)/cols;
      var py = 1.4 + 0.28 - r*0.42;
      bx(g, 0.14, 0.14, 0.02, M.white(), px, py, 0.02);
      bx(g, 0.06, 0.06, 0.02, M.dark(), px, py, 0.035);
      idx++;
    }
  }
  return g;
};

builders['gutter'] = function(type, dims){
  var L = dims.A || 6.0, W = dims.B || 0.15, D = dims.gutterH || 0.1;
  var g = new THREE.Group();
  var colorbond = M.colorbond(), colorbondLight = M.colorbondLight();
  var fascia = M.veneer();
  var profile = type || 'quad';
  /* wall face the gutter hangs off */
  bx(g, L, 2.4, 0.28, brickMaterial(L/0.48, 2.4/0.43), 0, 1.2, -0.35);
  /* fascia board */
  bx(g, L, dims.fasciaH||0.19, dims.fasciaThk||0.025, fascia, 0, 0.095, 0);
  /* gutter channel along the top edge */
  var gy = (dims.fasciaH||0.19);
  if (profile==='halfround'){ var hg = cy(g, W/2, W/2, L, colorbond, 32, 0, gy, W/2-0.01); hg.rotation.z = Math.PI/2; }
  else if (profile==='squareline' || profile==='box'){ bx(g, L, D, W, colorbond, 0, gy+D/2, W/2-0.01); }
  else if (profile==='og'){ bx(g, L, D*0.7, W, colorbond, 0, gy+D*0.35, W/2-0.01); bx(g, L, D*0.5, W*0.6, colorbondLight, 0, gy+D*0.7, W*0.3-0.01); }
  else { bx(g, L, D, W, colorbond, 0, gy+D/2, W/2-0.01); bx(g, L, 0.02, W, colorbondLight, 0, gy+D-0.01, W/2-0.01); }
  /* downpipe */
  var drop = dims.downpipeDrop || 2.4;
  var pipeX = (dims.downpipeEnd==='Left') ? -L/2+0.1 : L/2-0.1;
  if (drop>0){ cy(g, 0.04, 0.04, drop, colorbondLight, 16, pipeX, drop/2, W/2+0.03); }
  return g;
};

builders['roof-accessory'] = function(type, dims){
  var W = dims.A || 1.134, D = dims.B || 1.722, H = dims.ZZYZX || 0.04;
  var g = new THREE.Group();
  /* sloped roof patch under the object */
  var roof = new THREE.Group();
  pl(roof, 4, 4, M.roofTile(), 0, 0, 0, Math.PI/2 - 0.42, 0, 0);
  g.add(roof);
  var tilt = Math.PI/2 - 0.42;
  var silver = M.silver(), dark = M.darkMetal(), glass = M.glass();
  var rows = dims.panelRows||2, cols = dims.panelColumns||3;
  switch(type){
    case 'pv': {
      var pw = W/cols, pd = D/rows;
      for (var r=0;r<rows;r++) for (var c=0;c<cols;c++){
        var px = -W/2 + pw/2 + c*pw, pz = -D/2 + pd/2 + r*pd;
        bx(g, pw-0.02, 0.02, pd-0.02, dark, px, 0.03, pz);
        pl(g, pw-0.05, pd-0.05, M.glass(), px, 0.045, pz, -tilt, 0, 0);
        for (var gx=0;gx<2;gx++){ bx(g, 0.005, 0.006, pd-0.05, dark, px + (gx-0.5)*(pw-0.05)/2, 0.05, pz); }
        bx(g, pw-0.05, 0.006, 0.005, dark, px, 0.05, pz);
      }
      break;
    }
    case 'solar-hwu': { cy(g, 0.5, 0.5, 1.3, M.silver(), 24, 0, 0.2, 0); pl(g, 0.9, 1.4, glass, 0, 0.4, 0, Math.PI/2-0.42, 0, 0); break; }
    case 'heatpump': { bx(g, W, H||0.8, D, M.steelPanel(), 0, (H||0.8)/2, 0); bx(g, W*0.8, (H||0.8)*0.5, 0.02, dark, 0, (H||0.8)/2, D/2+0.01); break; }
    case 'skylight-fixed': { bx(g, W, 0.1, D, silver, 0, 0.05, 0); pl(g, W-0.1, D-0.1, glass, 0, 0.05, 0, Math.PI/2, 0, 0); break; }
    case 'skylight-tube': { cy(g, 0.25, 0.25, 0.3, silver, 24, 0, 0.15, 0); sph(g, 0.25, glass, 0, 0.3, 0); break; }
    case 'whirlybird': { cy(g, 0.05, 0.05, 0.2, silver, 12, 0, 0.1, 0); cy(g, 0.3, 0.3, 0.35, M.aluminium(), 20, 0, 0.35, 0); for (var i=0;i<8;i++){ var a=i*Math.PI/4; bx(g, 0.28, 0.06, 0.02, silver, Math.cos(a)*0.15, 0.35, Math.sin(a)*0.15); } break; }
    case 'roof-vent': { cy(g, 0.3, 0.45, 0.35, M.colorbond(), 20, 0, 0.18, 0); bx(g, 0.2, 0.08, 0.02, dark, 0, 0.02, 0); break; }
    default: { bx(g, W, 0.3, D, M.steelPanel(), 0, 0.15, 0); cy(g, 0.5, 0.5, 0.2, silver, 20, 0, 0.4, 0); break; }
  }
  return g;
};

builders['pergola-patio'] = function(type, dims){
  var W = dims.A || 4.8, D = dims.B || 3.0, H = dims.ZZYZX || 2.4;
  var post = dims.postSize||0.1, beam = dims.beamDepth||0.19;
  var g = new THREE.Group();
  var timber = M.timber(), colorbond = M.colorbond(), poly = M.polycarb();
  var topY = H;
  if (type==='skillion') topY = H + Math.tan((dims.slope||10)*Math.PI/180)*D;
  /* posts at corners */
  bx(g, post, H, post, timber, -W/2+0.1, H/2, -D/2+0.1);
  bx(g, post, H, post, timber, W/2-0.1, H/2, -D/2+0.1);
  bx(g, post, H, post, timber, -W/2+0.1, H/2, D/2-0.1);
  bx(g, post, H, post, timber, W/2-0.1, H/2, D/2-0.1);
  /* beams along length */
  bx(g, W, beam, post, timber, 0, H-beam/2, -D/2+0.1);
  bx(g, W, beam, post, timber, 0, H-beam/2, D/2-0.1);
  /* rafters spanning the width */
  var rr = dims.rafterSpacing||0.6, n = Math.max(3, Math.round(D/rr));
  var slope = Math.tan((dims.slope||10)*Math.PI/180);
  var isGable = type==='gable', isSkillion = type==='skillion';
  for (var i=0;i<=n;i++){
    var zz = -D/2 + i*(D/n);
    var y = H;
    if (isSkillion) y = H + slope*(D/2 + zz);
    else if (isGable) y = H + Math.sin((zz + D/2)/D*Math.PI) * D*0.35;
    bx(g, W-0.2, 0.06, 0.08, timber, 0, y + 0.03, zz);
  }
  if (isSkillion){
    var sh = new THREE.Mesh(new THREE.PlaneGeometry(W, D*1.18), colorbond);
    sh.rotation.x = -Math.PI/2 + Math.atan2(slope*D, D);
    sh.position.set(0, H + slope*D/2, 0);
    sh.castShadow = true; sh.receiveShadow = true;
    g.add(sh);
  } else if (isGable){
    var rise = D*0.35, half = D/2, ga = Math.atan2(rise, half);
    var sl = new THREE.Mesh(new THREE.PlaneGeometry(W, half*1.2), colorbond);
    sl.rotation.x = -Math.PI/2 + ga; sl.position.set(0, H, -half/2);
    sl.castShadow = sl.receiveShadow = true; g.add(sl);
    var sr = new THREE.Mesh(new THREE.PlaneGeometry(W, half*1.2), colorbond);
    sr.rotation.x = -Math.PI/2 - ga; sr.position.set(0, H, half/2);
    sr.castShadow = sr.receiveShadow = true; g.add(sr);
    bx(g, W-0.2, 0.08, 0.08, timber, 0, H+rise, 0);
  } else if (type==='flat-poly'){
    var pc = new THREE.Mesh(new THREE.PlaneGeometry(W, D), poly);
    pc.rotation.x = -Math.PI/2; pc.position.set(0, H+0.07, 0);
    pc.receiveShadow = true; g.add(pc);
  }
  return g;
};

builders['cornice'] = function(type, dims){
  var L = dims.A || 6.0, s = dims.coveSize || 0.075;
  var g = new THREE.Group();
  var white = M.white();
  /* wall + ceiling corner */
  bx(g, L, 1.5, 0.05, M.white(), 0, 0.75, -s/2);
  pl(g, L, 1.0, M.white(), 0, 1.5, 0, Math.PI/2, 0, 0);
  /* cornice run */
  var h = s;
  if (type==='square'){ bx(g, L, h*0.7, h*0.7, white, 0, 1.5, -s/2); }
  else if (type==='shadow'){ bx(g, L, h*0.6, h, white, 0, 1.5, -s/2); bx(g, L, h*0.3, h*0.6, white, 0, 1.5+h*0.3, -s/2-0.01); }
  else if (type==='decorative'){ bx(g, L, h*0.8, h, white, 0, 1.5, -s/2); bx(g, L, h*0.3, h*1.3, white, 0, 1.5+h*0.3, -s/2); bx(g, L, h*0.3, h*0.3, white, 0, 1.5+h*0.6, -s/2); }
  else { /* cove: a stepped quarter-round */
    var seg = 6;
    for (var i=0;i<seg;i++){
      var t = i/seg, t2 = (i+1)/seg;
      var a = Math.sin(t*Math.PI/2), a2 = Math.sin(t2*Math.PI/2);
      var b = 1-Math.cos(t*Math.PI/2), b2 = 1-Math.cos(t2*Math.PI/2);
      bx(g, L, (a2-a)*s*1.1, (b2-b)*s*1.1, white, 0, 1.5 + (a+a2)/2*s*1.1, -s/2 - (b+b2)/2*s*1.1);
    }
  }
  return g;
};

builders['stair'] = function(type, dims){
  var W = dims.stairWidth || 1.0, rise = dims.riser || 0.18, going = dims.going || 0.28;
  var n = Math.min(dims.riserCount||15, 16);
  var g = new THREE.Group();
  var timber = M.timber();
  var stringerMat = M.timberDark();
  function flight(g, steps, w, ox, oz, rot){
    var fg = new THREE.Group();
    for (var i=0;i<steps;i++){
      bx(fg, w, rise, going+0.02, timber, 0, rise/2 + i*rise, going/2 + i*going);
      if (i>0) bx(fg, w, rise, 0.03, timber, 0, i*rise - rise/2, going*(i-0.5));
    }
    /* two side stringers */
    var run = (steps-1)*going, riseTotal = steps*rise;
    var diag = Math.sqrt(run*run + riseTotal*riseTotal) + going;
    var ang = Math.atan2(riseTotal, run);
    for (var s=-1; s<=1; s+=2){
      var sg = bx(fg, 0.045, 0.26, diag, stringerMat, s*(w/2 - 0.03), riseTotal/2, run/2 + going/2);
      sg.rotation.x = -ang;
    }
    /* top landing / floor edge plate */
    bx(fg, w + 0.06, 0.04, going + 0.02, timber, 0, riseTotal + 0.02, run + going/2);
    fg.position.set(ox||0, 0, oz||0);
    if (rot) fg.rotation.y = rot;
    g.add(fg);
  }
  if (type==='l'){
    flight(g, Math.floor(n/2), W, 0, 0, 0);
    flight(g, n-Math.floor(n/2), W, (Math.floor(n/2))*going, 0, Math.PI/2);
  } else if (type==='u'){
    var half = Math.floor(n/2);
    flight(g, half, W, 0, 0, 0);
    var well = dims.wellGap||0.1;
    flight(g, n-half, W, half*going, -W-well, Math.PI);
  } else if (type==='winder'){
    var k = 3;
    flight(g, n-k, W, 0, 0, 0);
    for (var i=0;i<k;i++){ var fg=new THREE.Group(); bx(fg, W, rise, going, timber, 0, rise/2, going/2); fg.position.set((n-k)*going, (i+0.5)*rise, (i+1)*going); fg.rotation.y = (i+1)*Math.PI/(2*k); g.add(fg); }
  } else {
    flight(g, n, W, 0, 0, 0);
  }
  return g;
};

builders['robe'] = function(type, dims){
  var W = dims.A || 1.8, D = dims.B || 0.6, H = dims.ZZYZX || 2.1;
  var g = new THREE.Group();
  var body = M.veneer(), door = M.pine(), chrome = M.chrome();
  bx(g, W, H, D, body, 0, H/2, 0);
  var t = 0.016;
  bx(g, t, H, D, body, -(W/2-t/2), H/2, 0);
  bx(g, t, H, D, body, (W/2-t/2), H/2, 0);
  if (type==='walkin'){
    bx(g, W-t*2, 0.02, D-t, body, 0, H*0.35, 0);
    bx(g, W-t*2, 0.02, D-t, body, 0, H*0.6, 0);
    cy(g, 0.02, 0.02, W*0.5, chrome, 12, 0, H*0.6, -D*0.3);
  } else if (type==='linen'){
    for (var i=1;i<=3;i++) bx(g, W-t*2, 0.02, D-t, body, 0, i*H/4, 0);
    var leaves = dims.doorCount||2, dw = W/leaves;
    for (var j=0;j<leaves;j++) bx(g, dw-0.006, H-0.008, 0.018, door, -W/2+dw/2+j*dw, H/2, D/2);
  } else {
    /* hanging rail + shelves */
    cy(g, 0.02, 0.02, W-0.2, chrome, 12, 0, H*0.72, -D*0.15);
    bx(g, W-t*2, 0.02, D-t, body, 0, H*0.3, 0);
    var op = dims.doorStyle==='Hinged';
    if (type==='builtin-slide' || !op){
      var dw2 = W/(dims.doorCount||2);
      for (var k=0;k<(dims.doorCount||2);k++) bx(g, dw2-0.006, H-0.008, 0.016, door, -W/2+dw2/2+k*dw2, H/2, D/2 + (k%2?0.01:-0.01));
    } else {
      var dw3 = W/(dims.doorCount||2);
      for (var m=0;m<(dims.doorCount||2);m++) bx(g, dw3-0.006, H-0.008, 0.018, door, -W/2+dw3/2+m*dw3, H/2, D/2);
      for (var q=0;q<(dims.doorCount||2);q++) bx(g, 0.02, 0.1, 0.02, chrome, -W/2+dw3/2+q*dw3 + (q%2?-dw3*0.28:dw3*0.28), H*0.55, D/2+0.01);
    }
  }
  return g;
};

builders['furniture'] = function(type, dims){
  var W = dims.A || 0.92, D = dims.B || 1.88, H = dims.ZZYZX || 0.55;
  var g = new THREE.Group();
  var fab = M.fabric(0x7f8c94), wood = M.pine(), dark = M.dark();
  switch(type){
    case 'bed-single': case 'bed-queen': { var bw = (type==='bed-queen')?1.53:0.92, bl=(type==='bed-queen')?2.03:1.88; bx(g,bw,0.2,bl,wood,0,0.1,0); bx(g,bw,0.2,bl,fab,0,0.3,0); bx(g,bw,0.25,0.2,fab,0,0.4,-bl/2+0.1); bx(g,bw,0.12,bl*0.5,fab,0,0.35,-bl*0.25); break; }
    case 'sofa2': case 'sofa3': case 'sofa-l': { var sw2 = (type==='sofa2')?1.5:(type==='sofa-l')?2.2:2.1; var sd=0.85, sh=0.42, arm=0.18; bx(g,sw2,sh,sd,fab,0,sh/2,0); bx(g,sw2,0.5,0.2,fab,0,sh+0.2,-sd/2+0.1); bx(g,arm,0.55,sd,fab,-sw2/2+arm/2,0.275,0); bx(g,arm,0.55,sd,fab,sw2/2-arm/2,0.275,0); if(type==='sofa-l'){ bx(g,sd,0.42,0.85,fab,-sw2/2+sd/2,0.21,sd/2); bx(g,sd,0.5,0.2,fab,-sw2/2+sd/2,0.46,sd/2-0.1); } break; }
    case 'dining6': { var tw=1.8, td=0.9, th=0.75; bx(g,tw,0.05,td,wood,0,th,0); for(var i=0;i<4;i++){ var px=(i%2?-0.7:0.7), pz=(i<2?-0.4:0.4); cy(g,0.02,0.02,th,wood,10,px,th/2,pz); } for(var j=0;j<6;j++){ var a=(j<3?-0.55:0.55), b=(j%3)*0.55-0.55; bx(g,0.45,0.45,0.45,fab,a,0.22,b); } break; }
    case 'desk': { bx(g,W,0.03,D,wood,0,0.73,0); bx(g,0.05,0.72,D-0.1,wood,-W/2+0.05,0.36,0); bx(g,0.05,0.72,D-0.1,wood,W/2-0.05,0.36,0); bx(g,W*0.6,0.02,D*0.5,wood,0,0.74,0); break; }
    default: { bx(g,W,0.3,D,wood,0,0.15,0); bx(g,W*0.8,0.6,0.05,dark,0,0.55,0); break; }
  }
  return g;
};

builders['balustrade'] = function(type, dims){
  var W = dims.A || 2.4, H = dims.ZZYZX || 1.0;
  var g = new THREE.Group();
  var rail = M.timberDark(), post = M.silver();
  function railTop(){ bx(g, W, 0.05, 0.05, rail, 0, H, 0); }
  var nPosts = Math.max(2, Math.round(W/(dims.bayLimit||1.2)))+1;
  for (var i=0;i<nPosts;i++){ var px = -W/2 + i*(W/(nPosts-1)); bx(g, 0.05, H+0.05, 0.05, post, px, (H+0.05)/2, 0); }
  switch(type){
    case 'glass-frame': { for (var i=0;i<nPosts-1;i++){ var gw = W/(nPosts-1); bx(g, gw-0.02, H*0.9, 0.014, M.glassClear(), -W/2+gw/2+i*gw, H*0.45+0.05, 0); } break; }
    case 'glass-semi': { for (var j=0;j<nPosts-1;j++){ var gw2=W/(nPosts-1); bx(g, gw2-0.02, H*0.9, 0.014, M.glassClear(), -W/2+gw2/2+j*gw2, H*0.45+0.05, 0); bx(g, gw2, 0.05, 0.05, post, -W/2+gw2/2+j*gw2, H*0.05, 0); bx(g, gw2, 0.05, 0.05, post, -W/2+gw2/2+j*gw2, H*0.95, 0); } break; }
    case 'baluster': { var pitch = dims.memberPitch||0.12, bw = dims.memberSize||0.025; var n = Math.floor(W/pitch); for (var k=0;k<=n;k++){ var bx2 = -W/2 + k*pitch; bx(g, bw, H, 0.02, rail, bx2, H/2+0.03, 0); } break; }
    case 'wire': { var wires = dims.wireCount||9; for (var w=0;w<wires;w++){ cy(g, 0.004,0.004, W, M.aluminiumDark(), 12, 0, 0.05 + w*(H-0.1)/(wires-1), 0); } break; }
    default: { for (var s=0;s<nPosts-1;s++){ var sw3=W/(nPosts-1); bx(g, sw3-0.02, H*0.9, 0.03, M.veneer(), -W/2+sw3/2+s*sw3, H*0.45+0.05, 0); } break; }
  }
  railTop();
  return g;
};

builders['fence-gate'] = function(type, dims){
  var W = dims.A || 4.8, H = dims.ZZYZX || 1.8;
  var g = new THREE.Group();
  var post = M.silver();
  var nPosts = Math.max(2, Math.round(W/(dims.postSpacing||2.4)))+1;
  for (var i=0;i<nPosts;i++){ var px=-W/2+i*(W/(nPosts-1)); bx(g,0.09,H+0.05,0.09,post,px,(H+0.05)/2,0); }
  var panels = nPosts-1, pw = W/panels;
  for (var i=0;i<panels;i++){
    var cx = -W/2+pw/2+i*pw;
    if (type==='steel'){
      bx(g, pw, H-0.02, 0.03, M.colorbond(), cx, (H-0.02)/2, 0);
      var ribs = Math.max(2, Math.floor(pw/0.16));
      for (var r=0;r<=ribs;r++){ bx(g, 0.02, H-0.04, 0.06, M.colorbondLight(), cx-pw/2+r*(pw/ribs), (H-0.02)/2, 0); }
    }
    else if (type==='paling'){
      var np = Math.floor(pw/0.13);
      for (var p=0;p<np;p++){ bx(g, 0.1, H, 0.02, M.pine(), cx-pw/2+0.05+p*(pw/np), H/2, 0); }
    }
    else if (type==='pool'){
      var npp=Math.floor(pw/0.09);
      for (var q=0;q<npp;q++){ bx(g,0.018,H,0.018,M.dark(),cx-pw/2+0.04+q*(pw/npp),H/2,0); }
    }
    else {
      var nsl=9;
      for (var s=0;s<nsl;s++){ bx(g, pw, 0.03, 0.03, M.veneer(), cx, H*0.92 - s*(H*0.86/nsl), 0); }
    }
  }
  bx(g, W, 0.05, 0.05, M.timberDark(), 0, H, 0);
  return g;
};

builders['vehicle-parking'] = function(type, dims){
  var W = dims.A || 4.91, D = dims.B || 1.87, H = dims.ZZYZX || 1.5;
  var g = new THREE.Group();
  var body = M.body(0x3a6f8a);
  function wheels(x,z){ cy(g,0.28,0.28,0.18,M.dark(),20,x,0.28,z); }
  function car(W,D,H,c){ var grp=new THREE.Group(); bx(grp,W,0.5,D,c,0,0.6,0); bx(grp,W*0.8,0.45,D*0.55,c,0,1.1,0); pl(grp,W*0.8, D*0.55, M.glass(), 0, 1.05, 0, Math.PI/2,0,0); wheels(-W*0.3, D*0.32); wheels(W*0.3, D*0.32); wheels(-W*0.3, -D*0.32); wheels(W*0.3, -D*0.32); return grp; }
  switch(type){
    case 'b85': case 'b99': { g.add(car(W,D,H, type==='b99'?M.body(0x5a5f66):body)); break; }
    case 'ute': { g.add(car(W,D,H,M.body(0x8a4a3a))); bx(g, W*0.4, 0.35, D*0.4, M.darkMetal(), 0, 0.9, -D*0.55); break; }
    case 'bin': { bx(g, 0.7, 1.0, 0.6, M.body(0x4a7a4a), 0, 0.5, 0); bx(g, 0.6, 0.1, 0.55, M.dark(), 0, 1.05, 0); for(var i=0;i<2;i++){ cy(g,0.05,0.05,0.05,M.dark(),12,0.35,0.1,-0.2+i*0.4); } break; }
    case 'bay': { pl(g, dims.bayLength||5.4, dims.bayWidth||2.4, new THREE.MeshBasicMaterial({color:0xd8d4ca, transparent:true, opacity:0.35, side:THREE.DoubleSide}), 0, 0.01, 0, -Math.PI/2, 0, 0); /* boundary lines */ boxLine(g, dims.bayLength||5.4, dims.bayWidth||2.4); break; }
    default: { pl(g, dims.bayLength||6.0, dims.bayWidth||3.0, new THREE.MeshBasicMaterial({color:0xd8d4ca, transparent:true, opacity:0.35, side:THREE.DoubleSide}), 0, 0.01, 0, -Math.PI/2,0,0); boxLine(g, dims.bayLength||6.0, dims.bayWidth||3.0); break; }
  }
  return g;
};

function boxLine(g, L, W){
  var m = new THREE.LineBasicMaterial({color:0x8a8478});
  var pts = [new THREE.Vector3(-L/2,0.02,-W/2), new THREE.Vector3(L/2,0.02,-W/2), new THREE.Vector3(L/2,0.02,W/2), new THREE.Vector3(-L/2,0.02,W/2), new THREE.Vector3(-L/2,0.02,-W/2)];
  var geo = new THREE.BufferGeometry().setFromPoints(pts);
  g.add(new THREE.Line(geo, m));
}

builders['site-item'] = function(type, dims){
  var W = dims.A || 1.382, D = dims.B || 1.382, H = dims.ZZYZX || 2.0;
  var g = new THREE.Group();
  g.add(grassPad(Math.max(W,D)*1.6));
  switch(type){
    case 'round-tank': { cy(g, W/2, W/2, H, M.tank(), 32, 0, H/2, 0); cy(g, W/2-0.02, W/2-0.02, H*0.7, M.colorbond(), 32, 0, H/2, 0); cy(g, 0.03,0.03,H*0.4,M.aluminiumDark(),8, W/2-0.1, H, 0); break; }
    case 'slimline': { bx(g, W, H, D, M.tank(), 0, H/2, 0); bx(g, W-0.04, H-0.04, D-0.04, M.colorbond(), 0, H/2, 0); break; }
    case 'ac': { bx(g, W, H, D, M.steelPanel(), 0, H/2, 0); bx(g, W-0.1, H*0.6, 0.02, M.dark(), 0, H/2, D/2+0.01); cy(g, 0.1,0.1,0.1,M.silver(),12,W/2-0.15,H*0.8,-D/2-0.2); break; }
    case 'clothesline': { cy(g,0.03,0.03,H, M.aluminium(),10,0,H/2,0); var r=W*0.45; for(var i=0;i<4;i++){ var a=i*Math.PI/2; bx(g, r*2, 0.02, 0.02, M.aluminium(), 0, H, 0).rotation.y = a; cy(g,0.02,0.02,0.02,M.aluminium(),8, r, H, r); } break; }
    case 'letterbox': { bx(g, W, H, D, M.colorbond(), 0, H/2, 0); bx(g, W-0.05, H*0.5, D-0.05, M.white(), 0, H*0.55, 0); bx(g, W*0.6, 0.06, 0.02, M.dark(), 0, H*0.5, D/2+0.01); break; }
    case 'bin240': { bx(g, 0.58, 1.1, 0.74, M.body(0x4a7a4a), 0, 0.55, 0); bx(g, 0.5, 0.1, 0.66, M.dark(), 0, 1.15, 0); bx(g, 0.56, 1.0, 0.72, M.body(0x557f55), 0, 0.5, 0); break; }
    case 'gas': { bx(g, 0.4, 0.6, 0.35, M.steelPanel(), 0, 0.3, 0); cy(g,0.03,0.03,0.25,M.aluminiumDark(),8,0.1,0.6,0); break; }
    default: { bx(g, W, H, D, M.steelPanel(), 0, H/2, 0); cy(g, 0.05,0.05,0.3, M.silver(),12, W/2-0.15, H*0.7, D/2-0.15); break; }
  }
  return g;
};

builders['landscape'] = function(type, dims){
  var W = dims.A || 5, D = dims.B || 5, H = dims.ZZYZX || 5.5;
  var canopy = dims.canopy || 5;
  var g = new THREE.Group();
  g.add(grassPad(Math.max(W,D)*0.9));
  switch(type){
    case 'tree': { cy(g, 0.12, 0.16, H*0.4, M.timberDark(), 12, 0, H*0.2, 0); sph(g, canopy/2, M.grassDark(), 0, H*0.75, 0); break; }
    case 'shrub': { sph(g, canopy/2, M.grass(), 0, canopy*0.3, 0); sph(g, canopy/3, M.grassDark(), canopy*0.25, canopy*0.28, 0); break; }
    case 'palm': { cy(g, 0.1, 0.16, H*0.55, M.timberDark(), 12, 0, H*0.28, 0); for (var i=0;i<6;i++){ var a=i*Math.PI/3; pl(g, canopy*0.5, 0.25, M.grass(), Math.cos(a)*canopy*0.15, H*0.6, Math.sin(a)*canopy*0.15, 0, 0, -a); } break; }
    case 'lawn': { pl(g, W, D, M.grass(), 0, 0.01, 0, -Math.PI/2,0,0); break; }
    case 'garden': { pl(g, W, D, M.grass(), 0, 0.01, 0, -Math.PI/2,0,0); var n=8; for (var j=0;j<n;j++){ var px = -W/2 + 0.15 + j*((W-0.3)/n); sph(g, 0.12, M.fabric(0x8a4a7a), px, 0.12, -D/2+0.15); sph(g, 0.12, M.fabric(0xc98a3a), px, 0.12, D/2-0.15); } break; }
    default: { var tl = dims.tileLength||0.6, tw2 = dims.tileWidth||0.3; pl(g, W, D, M.paving(), 0, 0.01, 0, -Math.PI/2,0,0); var cols = Math.round(W/tl), rows = Math.round(D/tw2); for (var r=0;r<rows;r++) for (var c=0;c<cols;c++){ var px2=-W/2+tl/2+c*tl, pz2=-D/2+tw2/2+r*tw2; var m = ((r+c)%2)?M.paving():M.concrete(); bx(g, tl-0.02, 0.02, tw2-0.02, m, px2, 0.02, pz2); } break; }
  }
  return g;
};

/* ---------------- scene + viewer ---------------- */
var BACKGROUND = 0xf4f2ed;

function makeGround(scene){
  var geo = new THREE.PlaneGeometry(60, 60);
  var mat = new THREE.ShadowMaterial({opacity: 0.22});
  var ground = new THREE.Mesh(geo, mat);
  ground.rotation.x = -Math.PI/2;
  ground.position.y = -0.001;
  ground.receiveShadow = true;
  scene.add(ground);
  var pad = new THREE.Mesh(new THREE.PlaneGeometry(60,60), new THREE.MeshStandardMaterial({color: 0xe9e5dc, roughness:1}));
  pad.rotation.x = -Math.PI/2; pad.position.y = -0.01; pad.receiveShadow = true; scene.add(pad);
}

function buildModel(id, type, dims){
  var fn = builders[id];
  if (!fn) { var g = new THREE.Group(); bx(g, 0.6, 0.6, 0.6, M.aluminium()); return g; }
  try { return fn(type, dims); }
  catch(e){ var g2 = new THREE.Group(); bx(g2, 0.6, 0.6, 0.6, M.aluminium()); return g2; }
}

/* Shared renderer: ONE WebGL context for the whole page. */
var renderer = new THREE.WebGLRenderer({ antialias:true, preserveDrawingBuffer:true, alpha:false });
renderer.shadowMap.enabled = true;
renderer.shadowMap.type = THREE.PCFSoftShadowMap;
renderer.outputColorSpace = THREE.SRGBColorSpace;
renderer.toneMapping = THREE.ACESFilmicToneMapping;
renderer.toneMappingExposure = 1.05;
renderer.setClearColor(BACKGROUND, 1);

/* environment for reflections on glass + metal */
var ENV_TEX = null;
try {
  var _pmrem = new THREE.PMREMGenerator(renderer);
  ENV_TEX = _pmrem.fromScene(new RoomEnvironment(), 0.04).texture;
} catch (e) { ENV_TEX = null; }

function makeLights(scene){
  var hemi = new THREE.HemisphereLight(0xffffff, 0x8a8577, 1.05);
  scene.add(hemi);
  var sun = new THREE.DirectionalLight(0xfff2e0, 2.4);
  sun.position.set(5, 8, 6);
  sun.castShadow = true;
  sun.shadow.mapSize.set(1024, 1024);
  sun.shadow.camera.near = 0.5;
  sun.shadow.camera.far = 60;
  var b = 8;
  sun.shadow.camera.left = -b; sun.shadow.camera.right = b;
  sun.shadow.camera.top = b; sun.shadow.camera.bottom = -b;
  sun.shadow.bias = -0.0004;
  sun.shadow.normalBias = 0.02;
  scene.add(sun);
  var fill = new THREE.DirectionalLight(0xdfe6ee, 0.5);
  fill.position.set(-4, 2, -3);
  scene.add(fill);
}

function Viewer(canvas){
  this.canvas = canvas;
  this.ctx = canvas.getContext('2d');
  this.scene = new THREE.Scene();
  this.scene.background = gradientTexture();
  if (ENV_TEX) this.scene.environment = ENV_TEX;
  makeLights(this.scene);
  makeGround(this.scene);
  this.camPersp = new THREE.PerspectiveCamera(38, 1, 0.01, 500);
  this.camOrtho = new THREE.OrthographicCamera(-2, 2, 2, -2, 0.01, 500);
  this.controls = new OrbitControls(this.camPersp, canvas);
  this.controls.enableDamping = true; this.controls.dampingFactor = 0.08;
  this.controls.minDistance = 0.4; this.controls.maxDistance = 60;
  this.controls.maxPolarAngle = Math.PI * 0.62;
  this.controlsOrtho = new OrbitControls(this.camOrtho, canvas);
  this.controlsOrtho.enableRotate = false; this.controlsOrtho.enableDamping = true;
  this.controlsOrtho.screenSpacePanning = true; this.controlsOrtho.mouseButtons = { LEFT: THREE.MOUSE.PAN, MIDDLE: THREE.MOUSE.DOLLY, RIGHT: THREE.MOUSE.PAN };
  this.plan = false;
  this.model = null;
  this._cshadow = null;
  this.id = null; this.type = null;
  this._size = {w:1,h:1};
}
Viewer.prototype.resize = function(){
  var rect = this.canvas.getBoundingClientRect();
  var w = Math.max(2, Math.floor(rect.width * Math.min(window.devicePixelRatio||1, 2)));
  var h = Math.max(2, Math.floor(rect.height * Math.min(window.devicePixelRatio||1, 2)));
  if (w !== this._size.w || h !== this._size.h){
    this._size = {w:w, h:h};
    this.canvas.width = w; this.canvas.height = h;
  }
  var ar = rect.width / rect.height;
  this.camPersp.aspect = ar; this.camPersp.updateProjectionMatrix();
  var f = this._orthoHalf() * ar;
  this.camOrtho.left = -f; this.camOrtho.right = f;
  this.camOrtho.top = this._orthoHalf(); this.camOrtho.bottom = -this._orthoHalf();
  this.camOrtho.updateProjectionMatrix();
};
Viewer.prototype._orthoHalf = function(){
  if (!this.model) return 2;
  var box = new THREE.Box3().setFromObject(this.model);
  var s = box.getSize(new THREE.Vector3());
  return Math.max(s.x, s.y, s.z, 0.6) * 0.75;
};
Viewer.prototype.setModel = function(id, type, dims, refit){
  if (this.model){ this.scene.remove(this.model); this._dispose(this.model); }
  this.id = id; this.type = type;
  this.model = buildModel(id, type, dims);
  this.scene.add(this.model);
  var box = new THREE.Box3().setFromObject(this.model);
  var c = box.getCenter(new THREE.Vector3());
  this.model.position.x -= c.x;
  this.model.position.z -= c.z;
  var box2 = new THREE.Box3().setFromObject(this.model);
  this.model.position.y -= box2.min.y;
  var box3 = new THREE.Box3().setFromObject(this.model);
  var size = box3.getSize(new THREE.Vector3());
  var c2 = box3.getCenter(new THREE.Vector3());
  this.controls.target.set(0, c2.y, 0);
  this.controlsOrtho.target.set(0, c2.y, 0);
  this._refit(size, c2.y);
  /* contact shadow under the object */
  if (this._cshadow){ this.scene.remove(this._cshadow); this._dispose(this._cshadow); }
  this._cshadow = new THREE.Group();
  contactShadow(this._cshadow, Math.max(size.x, size.z) * 0.62);
  this.scene.add(this._cshadow);
  this.resize();
};
Viewer.prototype._refit = function(size, cy){
  var halfH = Math.max(size.y, 0.3) * 0.5;
  var halfW = Math.max(size.x, size.z, 0.3) * 0.5;
  var fov = this.camPersp.fov * Math.PI/180;
  var aspect = this.camPersp.aspect || 1.3;
  var distV = (halfH / Math.tan(fov/2)) / 0.75;
  var distH = (halfW / (Math.tan(fov/2) * aspect)) / 0.75;
  var dist = Math.max(distV, distH, 1.2);
  this.camPersp.position.set(dist*0.55, cy + halfH*0.55, dist);
  this.camPersp.near = Math.max(0.01, dist*0.02);
  this.camPersp.far = dist*20;
  this.camPersp.updateProjectionMatrix();
  this.camOrtho.near = Math.max(0.001, dist*0.02);
  this.camOrtho.far = dist*20;
  this.camOrtho.updateProjectionMatrix();
  this.controls.update();
  this.setPlan(this.plan);
};
Viewer.prototype._dispose = function(g){
  g.traverse(function(o){ if (o.isMesh || o.isLine){ if (o.geometry) o.geometry.dispose(); } });
};
Viewer.prototype.setPlan = function(on){
  this.plan = on;
  var cy = this.controls.target.y;
  var half = this._orthoHalf();
  if (on){
    this.controls.enabled = false;
    this.controlsOrtho.enabled = true;
    this.camOrtho.position.set(0, 60, 0.001);
    this.camOrtho.up.set(0,0,-1);
    this.camOrtho.zoom = 1;
    this.camOrtho.updateProjectionMatrix();
    this.controlsOrtho.target.set(0, 0, 0);
    this.controlsOrtho.update();
  } else {
    this.controls.enabled = true;
    this.controlsOrtho.enabled = false;
    this.camPersp.up.set(0,1,0);
  }
};
Viewer.prototype.render = function(){
  if (!this.model) return;
  this.resize();
  var w = this._size.w, h = this._size.h;
  renderer.setSize(w, h, false);
  var cam = this.plan ? this.camOrtho : this.camPersp;
  var ctl = this.plan ? this.controlsOrtho : this.controls;
  if (ctl.enableDamping && ctl.enabled) ctl.update();
  renderer.render(this.scene, cam);
  this.ctx.clearRect(0,0,w,h);
  this.ctx.drawImage(renderer.domElement, 0, 0, w, h);
};

/* ---------------- orchestration ---------------- */
var hero = null;
var viewers = [];
var byId = {};
window.__catalogViewers = viewers;

function buildPage(){
  var main = document.getElementById('main');
  var nav = document.getElementById('groupnav');
  var heroCanvas = document.getElementById('herocanvas');
  hero = new Viewer(heroCanvas);
  hero.scene.background = new THREE.Color(0x0e120f);
  hero._isHero = true;
  buildHero();

  GROUP_ORDER.forEach(function(grp){
    var section = document.createElement('section');
    section.className = 'sheet';
    section.id = 'group-' + GROUP_ORDER.indexOf(grp);
    var bar = document.createElement('header');
    bar.className = 'bar';
    bar.innerHTML = '<h2>' + grp + '</h2><span class="folio">BLUINQ · 3D</span>';
    section.appendChild(bar);
    var cards = document.createElement('div');
    cards.className = 'cards';
    var items = OBJECTS.filter(function(o){ return o.group === grp; });
    items.forEach(function(o){ cards.appendChild(makeCard(o)); });
    section.appendChild(cards);
    main.appendChild(section);
  });
  /* nav */
  GROUP_ORDER.forEach(function(grp, i){
    var a = document.createElement('a');
    a.href = '#group-' + i;
    a.innerHTML = grp + '<span>' + GROUP_COUNT[grp] + '</span>';
    nav.appendChild(a);
  });
}

function makeCard(o){
  var art = document.createElement('article');
  art.id = o.id;
  var header = document.createElement('header');
  header.innerHTML = '<h3>' + o.name + '</h3><p>' + o.blurb + '</p>';
  art.appendChild(header);
  var viewerWrap = document.createElement('div');
  viewerWrap.className = 'viewer';
  var canvas = document.createElement('canvas');
  canvas.className = 'view';
  viewerWrap.appendChild(canvas);
  var controls = document.createElement('div');
  controls.className = 'controls';
  var planBtn = document.createElement('button');
  planBtn.textContent = 'Plan';
  var resetBtn = document.createElement('button');
  resetBtn.textContent = 'Reset';
  controls.appendChild(planBtn);
  controls.appendChild(resetBtn);
  viewerWrap.appendChild(controls);
  var badge = document.createElement('div');
  badge.className = 'badge';
  badge.textContent = 'drag to orbit';
  viewerWrap.appendChild(badge);
  art.appendChild(viewerWrap);
  var picker = document.createElement('div');
  picker.className = 'picker';
  var lbl = document.createElement('div');
  lbl.className = 'lbl';
  lbl.textContent = 'Type / layout';
  picker.appendChild(lbl);
  var chips = document.createElement('div');
  chips.className = 'chips';
  o.types.forEach(function(t){
    var b = document.createElement('button');
    b.type = 'button';
    b.className = 'chip';
    b.textContent = t[1];
    b.dataset.key = t[0];
    chips.appendChild(b);
  });
  picker.appendChild(chips);
  art.appendChild(picker);
  var dl = document.createElement('dl');
  dl.innerHTML =
    '<div><dt>Types and layouts</dt><dd>' + o.info.layouts + '</dd></div>' +
    '<div><dt>Key parameters</dt><dd>' + o.info.params + '</dd></div>' +
    '<div><dt>NCC and AS checks</dt><dd>' + o.info.checks + '</dd></div>' +
    '<div><dt>Schedule fields</dt><dd>' + o.info.schedule + '</dd></div>';
  art.appendChild(dl);
  var foot = document.createElement('footer');
  foot.className = 'foot';
  foot.textContent = o.footer + ' · 3D preview rebuilt from parameters';
  art.appendChild(foot);

  var v = new Viewer(canvas);
  v.card = art;
  v.setModel(o.id, o.types[0][0], o.dims);
  v.setPlan(false);
  planBtn.onclick = function(){ v.setPlan(!v.plan); planBtn.classList.toggle('on', v.plan); };
  resetBtn.onclick = function(){ v.setModel(v.id, v.type, o.dims); v.setPlan(v.plan); };
  chips.querySelectorAll('.chip').forEach(function(c){
    c.onclick = function(){
      chips.querySelectorAll('.chip').forEach(function(x){ x.classList.remove('on'); });
      c.classList.add('on');
      v.setModel(o.id, c.dataset.key, o.dims, true);
    };
  });
  chips.querySelectorAll('.chip')[0].classList.add('on');
  v.o = o;
  viewers.push(v);
  byId[o.id] = v;
  return art;
}

function buildHero(){
  var g = new THREE.Group();
  /* house corner: wall with window + door */
  var wallH = 3.0;
  var heroBrick = brickMaterial(4/0.48, wallH/0.43);
  bx(g, 4, wallH, 0.28, heroBrick, 0, wallH/2, 0);
  bx(g, 0.28, wallH, 4, heroBrick, -2, wallH/2, -2);
  /* window opening + window */
  var winW = 1.8, winH = 1.2, sill = 1.0;
  var fw = 0.06;
  bx(g, 1.1, wallH, 0.28, heroBrick, -1.6, wallH/2, 0);
  bx(g, 1.1, wallH, 0.28, heroBrick, 1.6, wallH/2, 0);
  bx(g, winW, 0.5, 0.28, heroBrick, 0, wallH-0.25, 0);
  bx(g, winW, sill, 0.28, heroBrick, 0, sill/2, 0);
  var al = M.aluminium();
  bx(g, winW+fw*2, fw, 0.1, al, 0, sill+winH+fw/2, 0);
  bx(g, winW+fw*2, fw, 0.1, al, 0, sill-fw/2, 0);
  bx(g, fw, winH, 0.1, al, -(winW/2+fw/2), sill+winH/2, 0);
  bx(g, fw, winH, 0.1, al, (winW/2+fw/2), sill+winH/2, 0);
  bx(g, winW/2, winH, 0.06, al, -winW/4, sill+winH/2, 0.02);
  bx(g, winW/2, winH, 0.06, al, winW/4, sill+winH/2, 0.02);
  bx(g, winW/2-0.05, winH-0.05, 0.01, M.glass(), -winW/4, sill+winH/2, 0.05);
  bx(g, winW/2-0.05, winH-0.05, 0.01, M.glass(), winW/4, sill+winH/2, 0.05);
  /* door */
  bx(g, 1.0, 2.1, 0.06, M.timber(), 1.6, 1.05, 0.04);
  bx(g, 0.05, 0.12, 0.05, M.chrome(), 2.0, 1.05, 0.08);
  /* pergola */
  var tw = M.timber();
  bx(g, 0.12, 3.4, 0.12, tw, 2.2, 1.7, 1.5);
  bx(g, 0.12, 3.4, 0.12, tw, 4.2, 1.7, 1.5);
  bx(g, 0.12, 3.4, 0.12, tw, 2.2, 1.7, 3.5);
  bx(g, 0.12, 3.4, 0.12, tw, 4.2, 1.7, 3.5);
  for (var i=0;i<=4;i++){ bx(g, 2.4, 0.08, 0.08, tw, 3.2, 3.4, 1.3 + i*0.55); }
  bx(g, 2.4, 0.15, 0.15, M.timberDark(), 3.2, 3.4, 1.5);
  bx(g, 2.4, 0.15, 0.15, M.timberDark(), 3.2, 3.4, 3.5);
  /* fence */
  for (var f=0; f<8; f++){ bx(g, 0.1, 1.2, 0.02, M.pine(), -4 + f*0.4, 0.6, 2.0); }
  bx(g, 3.2, 0.06, 0.04, M.timberDark(), -2.4, 1.2, 2.0);
  /* gutter along eave */
  bx(g, 4.2, 0.12, 0.15, M.colorbond(), 0, 3.05, 0.14);
  hero.scene.add(g);
  hero.model = g;
  var hbox = new THREE.Box3().setFromObject(g);
  var hsize = hbox.getSize(new THREE.Vector3());
  var hc = hbox.getCenter(new THREE.Vector3());
  hero.controls.target.set(0, hc.y, 0);
  hero._refit(hsize, hc.y);
  hero.scene.background = new THREE.Color(0x0e120f);
}

/* auto-rotate hero */
var heroAngle = 0;
function animate(){
  requestAnimationFrame(animate);
  /* hero */
  if (hero){
    hero.resize();
    heroAngle += 0.0025;
    var r = hero.camPersp.position.length();
    hero.camPersp.position.x = Math.sin(heroAngle) * r;
    hero.camPersp.position.z = Math.cos(heroAngle) * r;
    hero.camPersp.lookAt(hero.controls.target);
    hero.render();
  }
  /* visible viewers */
  viewers.forEach(function(v){
    if (v.active) v.render();
  });
}

/* lazy activation via IntersectionObserver */
function activate(id, on){
  var v = byId[id];
  if (v) v.active = on;
}

function initObservers(){
  if (!('IntersectionObserver' in window)){
    viewers.forEach(function(v){ v.active = true; });
    return;
  }
  var io = new IntersectionObserver(function(entries){
    entries.forEach(function(e){
      var v = byId[e.target.id];
      if (!v) return;
      v.active = e.isIntersecting;
    });
  }, {rootMargin: '300px 0px'});
  viewers.forEach(function(v){ io.observe(v.card); });
}

window.addEventListener('resize', function(){
  viewers.forEach(function(v){ v.resize(); });
  if (hero) hero.resize();
});

document.addEventListener('DOMContentLoaded', function(){
  buildPage();
  initObservers();
  viewers.forEach(function(v){ v.active = false; });
  /* mark the first few active to warm up */
  requestAnimationFrame(animate);
  /* also handle stills mode */
  handleStills();
});

/* ---------------- stills mode (?still=id or #still=id) ---------------- */
function renderStill(id){
  var o = OBJECTS.filter(function(x){ return x.id === id; })[0];
  if (!o) return false;
  var v = byId[id];
  if (!v) return false;
  document.body.classList.add('still-mode');
  document.querySelectorAll('#main, #hero, .sitefoot').forEach(function(n){ n.style.display='none'; });
  viewers.forEach(function(x){ if (x !== v) x.card.style.display = 'none'; });
  document.body.appendChild(v.card);
  v.card.style.display='block';
  v.card.querySelector('.picker').style.display='none';
  v.card.querySelector('dl').style.display='none';
  v.card.querySelector('header').style.display='none';
  v.card.querySelector('.foot').style.display='none';
  var vw = v.card.querySelector('.viewer');
  vw.style.position='fixed'; vw.style.inset='0'; vw.style.margin='0'; vw.style.border='0'; vw.style.aspectRatio='auto'; vw.style.borderRadius='0';
  v.card.style.border='0'; v.card.style.position='fixed'; v.card.style.inset='0'; v.card.style.background='#f4f2ed'; v.card.style.margin='0';
  v.resize();
  v.render();
  window.__stillViewer = v;
  return true;
}
window.__renderStill = renderStill;
function handleStills(){
  var m = location.hash.match(/still=([\w-]+)/);
  if (m) renderStill(m[1]);
}
window.addEventListener('hashchange', handleStills);
})();
"""


# ---------------------------------------------------------------------------
# HTML assembly
# ---------------------------------------------------------------------------

HTML_TEMPLATE = """<!doctype html>
<html lang="en-AU">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>AU Object Catalog 3D | BLUINQ</title>
<style>
__BRAND__
__CSS__
.still-mode .hero-stage{display:none!important}
</style>
</head>
<body>
<main id="main"></main>
<section class="hero" id="hero">
<div class="wordmark">BLUINQ</div>
<div class="series">Archicad 20 · 21 library parts · December 2026</div>
<h1>AU Object Catalog · 3D</h1>
<p>Residential openings, fittings and site objects for Australian project documentation — explore every library part as an interactive 3D model, rebuilt live from its real default parameters.</p>
<div class="hero-stage" id="herostage"><canvas class="view" id="herocanvas"></canvas><div class="hero-hint">HOUSE CORNER — SLOWLY ROTATING</div></div>
<nav class="hero-nav" id="groupnav" aria-label="Object families"></nav>
</section>
<footer class="sitefoot">
<div class="wordmark">BLUINQ</div>
<p>3D previews generated from object parameters. Archicad 20 library parts by BLUINQ.</p>
<p class="note">Shapes are rebuilt from each object's parameters, not Archicad geometry — sizes shown reflect the default values in the library parts.</p>
</footer>
<script>__THREE__</script>
<script>__JS__</script>
</body>
</html>
"""


def main():
    data = build_data()
    brand = extract_brand_style()
    three = THREE_BUNDLE.read_text(encoding="utf-8")
    js = (
        JS
        .replace("__GROUP_ORDER__", json.dumps(GROUP_ORDER))
        .replace("__GROUP_COUNT__", json.dumps(GROUP_COUNT))
        .replace("__OBJECTS_JSON__", json.dumps(data, ensure_ascii=False))
    )
    html = (
        HTML_TEMPLATE
        .replace("__BRAND__", brand)
        .replace("__CSS__", CSS)
        .replace("__THREE__", three)
        .replace("__JS__", js)
    )
    OUT_HTML.parent.mkdir(parents=True, exist_ok=True)
    OUT_HTML.write_text(html, encoding="utf-8")
    print(f"Wrote {OUT_HTML} ({OUT_HTML.stat().st_size/1024:.0f} KB)")


if __name__ == "__main__":
    main()
