#!/usr/bin/env python
"""Generate a simple IFC2X3 room for the IfcOpenShell / Archicad 20 proof.

The room is modelled on the wall CENTRELINES: a `width` x `depth` rectangle of
`thickness`-thick walls, `height` tall, with a floor slab, one door and one
window. Openings are real IfcOpeningElement solids linked with
IfcRelVoidsElement, and the door/window fill them through IfcRelFillsElement.

Usage:
    py tools/ifc_room.py showcase/ifc/room.ifc
    py tools/ifc_room.py out.ifc --width 5000 --depth 4000 --height 2700 \
        --thickness 230 --slab 200 --door-width 900 --door-height 2100 \
        --window-width 1200 --window-height 1200 --window-sill 900

Lengths are millimetres. The generated file is reopened and checked at the end
(IfcOpenShell validate when available).
"""
from __future__ import annotations

import argparse
import sys

import ifcopenshell
import ifcopenshell.guid
import ifcopenshell.util.element  # noqa: F401  (ensures util module loads)

Z = (0.0, 0.0, 1.0)
X = (1.0, 0.0, 0.0)


def _guid() -> str:
    return ifcopenshell.guid.new()


def _pt(x, y, z=0.0):
    return (float(x), float(y), float(z))


def axis3(f, origin=(0.0, 0.0, 0.0), z=Z, x=X):
    return f.create_entity(
        "IfcAxis2Placement3D",
        Location=f.create_entity("IfcCartesianPoint", Coordinates=_pt(*origin)),
        Axis=f.create_entity("IfcDirection", DirectionRatios=tuple(float(v) for v in z)),
        RefDirection=f.create_entity("IfcDirection", DirectionRatios=tuple(float(v) for v in x)),
    )


def axis2(f, origin=(0.0, 0.0)):
    return f.create_entity(
        "IfcAxis2Placement2D",
        Location=f.create_entity("IfcCartesianPoint",
                                 Coordinates=(float(origin[0]), float(origin[1]))),
        RefDirection=f.create_entity("IfcDirection", DirectionRatios=(1.0, 0.0)),
    )


def local_placement(f, origin=(0.0, 0.0, 0.0), x=X, rel=None):
    return f.create_entity(
        "IfcLocalPlacement",
        PlacementRelTo=rel,
        RelativePlacement=axis3(f, origin, x=tuple(float(v) for v in x)),
    )


def extruded_box(f, context, xdim, ydim, height, center=(0.0, 0.0, 0.0)):
    """A rectangular solid extruded upward (local +Z) by `height`."""
    profile = f.create_entity(
        "IfcRectangleProfileDef",
        ProfileType="AREA",
        Position=axis2(f, origin=(center[0], center[1])),
        XDim=float(xdim),
        YDim=float(ydim),
    )
    solid = f.create_entity(
        "IfcExtrudedAreaSolid",
        SweptArea=profile,
        Position=axis3(f),
        ExtrudedDirection=f.create_entity("IfcDirection", DirectionRatios=Z),
        Depth=float(height),
    )
    return f.create_entity(
        "IfcShapeRepresentation",
        ContextOfItems=context,
        RepresentationIdentifier="Body",
        RepresentationType="SweptSolid",
        Items=[solid],
    )


def owner_history(f):
    person = f.create_entity("IfcPerson", GivenName="ac20", FamilyName="objects")
    org = f.create_entity("IfcOrganization", Name="archicad-objects")
    p_and_o = f.create_entity("IfcPersonAndOrganization", ThePerson=person, TheOrganization=org)
    application = f.create_entity(
        "IfcApplication",
        ApplicationDeveloper=org,
        Version="ifc_room 1",
        ApplicationFullName="ifc_room",
        ApplicationIdentifier="ifc_room",
    )
    return f.create_entity(
        "IfcOwnerHistory",
        OwningUser=p_and_o,
        OwningApplication=application,
        ChangeAction="ADDED",
        CreationDate=0,
    )


def units(f):
    def si(unit_type, prefix=None):
        return f.create_entity(
            "IfcSIUnit",
            UnitType=unit_type,
            Prefix=prefix,
            Name="METRE" if unit_type != "PLANEANGLEUNIT" else "RADIAN",
        )

    return f.create_entity(
        "IfcUnitAssignment",
        Units=[
            si("LENGTHUNIT", "MILLI"),
            si("AREAUNIT"),
            si("VOLUMEUNIT"),
            si("PLANEANGLEUNIT"),
        ],
    )


def build(args):
    f = ifcopenshell.file(schema="IFC2X3")
    oh = owner_history(f)

    context = f.create_entity(
        "IfcGeometricRepresentationContext",
        ContextIdentifier="Model",
        ContextType="Model",
        CoordinateSpaceDimension=3,
        Precision=1.0e-5,
        WorldCoordinateSystem=axis3(f),
    )

    project = f.create_entity(
        "IfcProject",
        GlobalId=_guid(),
        OwnerHistory=oh,
        Name="IFC Room POC",
        RepresentationContexts=[context],
        UnitsInContext=units(f),
    )
    site = f.create_entity(
        "IfcSite", GlobalId=_guid(), OwnerHistory=oh, Name="Site",
        CompositionType="ELEMENT",
        ObjectPlacement=local_placement(f),
    )
    building = f.create_entity(
        "IfcBuilding", GlobalId=_guid(), OwnerHistory=oh, Name="Building",
        CompositionType="ELEMENT",
        ObjectPlacement=local_placement(f, rel=site.ObjectPlacement),
    )
    storey = f.create_entity(
        "IfcBuildingStorey", GlobalId=_guid(), OwnerHistory=oh, Name="Level 1",
        Elevation=0.0, CompositionType="ELEMENT",
        ObjectPlacement=local_placement(f, rel=building.ObjectPlacement),
    )

    f.create_entity(
        "IfcRelAggregates", GlobalId=_guid(), OwnerHistory=oh,
        RelatingObject=project, RelatedObjects=[site],
    )
    f.create_entity(
        "IfcRelAggregates", GlobalId=_guid(), OwnerHistory=oh,
        RelatingObject=site, RelatedObjects=[building],
    )
    f.create_entity(
        "IfcRelAggregates", GlobalId=_guid(), OwnerHistory=oh,
        RelatingObject=building, RelatedObjects=[storey],
    )

    W, D = float(args.width), float(args.depth)
    T = float(args.thickness)
    H = float(args.height)

    # Walls on the centreline rectangle. Each wall's local +X runs along its
    # own length from the start point; local +Y is the thickness axis.
    specs = [
        ("Wall South", (0.0, 0.0), X, W),
        ("Wall East", (W, 0.0), (0.0, 1.0), D),
        ("Wall North", (W, D), (-1.0, 0.0), W),
        ("Wall West", (0.0, D), (0.0, -1.0), D),
    ]
    walls = []
    for name, start, direction, length in specs:
        shape = extruded_box(
            f, context, length, T, H, center=(length / 2.0, 0.0, 0.0)
        )
        placing = local_placement(f, origin=start, x=(direction[0], direction[1], 0.0),
                                  rel=storey.ObjectPlacement)
        wall = f.create_entity(
            "IfcWallStandardCase",
            GlobalId=_guid(), OwnerHistory=oh, Name=name,
            ObjectPlacement=placing,
            Representation=f.create_entity(
                "IfcProductDefinitionShape", Representations=[shape]),
        )
        walls.append((wall, start, direction, length))

    # Floor slab: full footprint, top face at z = 0, extruded upward.
    slab_shape = extruded_box(
        f, context, W + T, D + T, float(args.slab),
        center=(W / 2.0, D / 2.0, 0.0),
    )
    slab = f.create_entity(
        "IfcSlab", GlobalId=_guid(), OwnerHistory=oh, Name="Floor slab",
        PredefinedType="FLOOR",
        ObjectPlacement=local_placement(f, origin=(0.0, 0.0, -float(args.slab)),
                                        rel=storey.ObjectPlacement),
        Representation=f.create_entity(
            "IfcProductDefinitionShape", Representations=[slab_shape]),
    )

    def opening_and_filler(wall, offset_mm, width, height, sill, filler_type, name,
                           filler_depth):
        wall_place = wall.ObjectPlacement
        void_shape = extruded_box(
            f, context, width, T + 100.0, height)
        opening_place = local_placement(
            f, origin=(offset_mm, 0.0, sill), rel=wall_place)
        opening = f.create_entity(
            "IfcOpeningElement", GlobalId=_guid(), OwnerHistory=oh,
            Name=f"{name} opening",
            ObjectPlacement=opening_place,
            Representation=f.create_entity(
                "IfcProductDefinitionShape", Representations=[void_shape]),
        )
        f.create_entity(
            "IfcRelVoidsElement", GlobalId=_guid(), OwnerHistory=oh,
            RelatingBuildingElement=wall, RelatedOpeningElement=opening,
        )

        fill_shape = extruded_box(f, context, width, filler_depth, height)
        fill_place = local_placement(f, origin=(0.0, 0.0, 0.0), rel=opening_place)
        if filler_type == "IfcDoor":
            filler = f.create_entity(
                "IfcDoor", GlobalId=_guid(), OwnerHistory=oh, Name=name,
                OverallHeight=float(height), OverallWidth=float(width),
                ObjectPlacement=fill_place,
                Representation=f.create_entity(
                    "IfcProductDefinitionShape", Representations=[fill_shape]),
            )
        else:
            filler = f.create_entity(
                "IfcWindow", GlobalId=_guid(), OwnerHistory=oh, Name=name,
                OverallHeight=float(height), OverallWidth=float(width),
                ObjectPlacement=fill_place,
                Representation=f.create_entity(
                    "IfcProductDefinitionShape", Representations=[fill_shape]),
            )
        f.create_entity(
            "IfcRelFillsElement", GlobalId=_guid(), OwnerHistory=oh,
            RelatingOpeningElement=opening, RelatedBuildingElement=filler,
        )
        return opening, filler

    # Door in the south wall, window in the east wall.
    south = walls[0][0]
    east = walls[1][0]
    door_offset = W / 2.0
    window_offset = D / 2.0
    door_opening, door = opening_and_filler(
        south, door_offset, float(args.door_width), float(args.door_height),
        0.0, "IfcDoor", "Door D01", 40.0)
    window_opening, window = opening_and_filler(
        east, window_offset, float(args.window_width), float(args.window_height),
        float(args.window_sill), "IfcWindow", "Window W01", 60.0)

    f.create_entity(
        "IfcRelContainedInSpatialStructure", GlobalId=_guid(), OwnerHistory=oh,
        RelatingStructure=storey,
        RelatedElements=[w[0] for w in walls] + [slab, door, window,
                                                 door_opening, window_opening],
    )
    return f


def validate(path: str) -> int:
    f = ifcopenshell.open(path)
    schema = f.schema
    print(f"reopened : schema={schema}  size={path}")
    counts = {}
    for inst in f:
        counts[inst.is_a()] = counts.get(inst.is_a(), 0) + 1
    for name in sorted(counts):
        print(f"  {counts[name]:3d}  {name}")

    walls = f.by_type("IfcWall")
    slabs = f.by_type("IfcSlab")
    doors = f.by_type("IfcDoor")
    windows = f.by_type("IfcWindow")
    voids = f.by_type("IfcRelVoidsElement")
    fills = f.by_type("IfcRelFillsElement")
    print(f"elements : walls={len(walls)} slabs={len(slabs)} "
          f"doors={len(doors)} windows={len(windows)}")
    print(f"relations: IfcRelVoidsElement={len(voids)} "
          f"IfcRelFillsElement={len(fills)}")

    ok = True
    for opening in f.by_type("IfcOpeningElement"):
        if not any(r.RelatedOpeningElement == opening for r in voids):
            print(f"  WARN opening {opening.Name} has no IfcRelVoidsElement")
            ok = False
        if not any(r.RelatingOpeningElement == opening for r in fills):
            print(f"  WARN opening {opening.Name} has no IfcRelFillsElement")
            ok = False

    try:
        import ifcopenshell.validate as validate_mod
        try:
            logger = validate_mod.json_logger()
        except AttributeError:
            logger = validate_mod.logger()
        validate_mod.validate(f, logger)
        issues = getattr(logger, "statements", [])
        if issues:
            print(f"validate : {len(issues)} issue(s)")
            for item in issues[:10]:
                print(f"  - {item}")
            ok = ok and False
        else:
            print("validate : no issues")
    except Exception as exc:  # validator API differs between releases
        print(f"validate : skipped ({exc})")

    return 0 if ok else 1


def main(argv=None) -> int:
    p = argparse.ArgumentParser(description=__doc__,
                                formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("out", help="output .ifc path")
    p.add_argument("--width", type=float, default=5000.0, help="centreline width in mm (X)")
    p.add_argument("--depth", type=float, default=4000.0, help="centreline depth in mm (Y)")
    p.add_argument("--height", type=float, default=2700.0, help="wall height in mm")
    p.add_argument("--thickness", type=float, default=230.0, help="wall thickness in mm")
    p.add_argument("--slab", type=float, default=200.0, help="floor slab thickness in mm")
    p.add_argument("--door-width", type=float, default=900.0)
    p.add_argument("--door-height", type=float, default=2100.0)
    p.add_argument("--window-width", type=float, default=1200.0)
    p.add_argument("--window-height", type=float, default=1200.0)
    p.add_argument("--window-sill", type=float, default=900.0)
    args = p.parse_args(argv)

    model = build(args)
    from pathlib import Path
    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    model.write(str(out))
    print(f"wrote    : {out.resolve()}")
    return validate(str(out))


if __name__ == "__main__":
    sys.exit(main())
