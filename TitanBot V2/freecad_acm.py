"""Create editable FreeCAD features, then measure the reopened solids against shop STEP.
Run in the network-disabled FreeCAD tool image with the project mounted at /work.
"""

import json
from pathlib import Path

import FreeCAD as App
import Part
import Sketcher

from acm import TRAY, DUCT, APERTURES, HOLES, FLANGE, SLIDE, CLIP, FASTEN, STOPS

V = App.Vector
ROOT = Path(__file__).resolve().parent
OUT = ROOT / "fabrication/ACM-01.FCStd"
App.ParamGet("User parameter:BaseApp/Preferences/Document").SetBool("CreateBackupFiles", False)
doc = App.newDocument("Cooling")
doc.Label = "TitanBot V2  •  ACM-01"
doc.Comment = (
    "Assembly coordinates in mm. Edit the named section widths and heights to tune the diffuser."
)


def part(objtype, name):
    return doc.addObject(objtype, name)


def rect(name, center, w, h, th, r=0):
    x, y, z = center
    box = part("Part::Box", name + "Stock")
    box.Length = w
    box.Width = h
    box.Height = th
    box.Placement = App.Placement(V(x - w / 2, y - h / 2, z), App.Rotation())
    if not r:
        return box
    doc.recompute()
    fillet = part("Part::Fillet", name + "Corners")
    fillet.Base = box
    fillet.Edges = [(i + 1, r, r) for i, e in enumerate(box.Shape.Edges) if e.BoundBox.ZLength > 0]
    box.Visibility = False
    return fillet


def combine(a, b, name, cut=False):
    solid = part("Part::Cut" if cut else "Part::Fuse", name)
    solid.Base = a
    solid.Tool = b
    solid.Refine = True
    a.Visibility = b.Visibility = False
    return solid


def drill(body, tag, holes, z):
    for i, (key, x, y, d) in enumerate(holes):
        bore = part("Part::Cylinder", tag + key.title() + "Drill")
        bore.Radius = d / 2
        bore.Height = 6
        bore.Placement = App.Placement(V(x, y, z - 1), App.Rotation())
        body = combine(body, bore, tag + "Hole" + str(i + 1), True)
    return body


def section(name, y0, w, h, z0, offset):
    sketch = part("Sketcher::SketchObject", name)
    sketch.Placement = App.Placement(
        V(DUCT[0], y0 + DUCT[1], z0 + DUCT[2]), App.Rotation(V(1, 0, 0), 90)
    )
    xy = [
        V(a * (w / 2 + offset), b * (h / 2 + offset), 0)
        for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1))
    ]
    for i, p in enumerate(xy):
        sketch.addGeometry(Part.LineSegment(p, xy[(i + 1) % 4]), False)

    def constrain(*args):
        return sketch.addConstraint(Sketcher.Constraint(*args))

    for i in range(4):
        constrain("Coincident", i, 2, (i + 1) % 4, 1)
        constrain("Horizontal" if i % 2 == 0 else "Vertical", i)
    constrain("Symmetric", 0, 1, 2, 1, -1, 1)
    for index, size, label in [(0, w, "Width"), (1, h, "Height")]:
        k = constrain("Distance", index, size + 2 * offset)
        sketch.renameConstraint(k, label)
        if offset:
            sketch.setExpression(
                "Constraints." + label,
                name.replace("Outer", "Air") + ".Constraints." + label + " + 3 mm",
            )
    doc.recompute()
    assert sketch.FullyConstrained and sketch.Shape.isValid(), (name, sketch.State)
    return sketch


def loft(name, offset):
    profiles = [
        section(name + ref, *coords, offset) for ref, coords in zip(("Throat", "Exit"), APERTURES)
    ]
    body = part("Part::Loft", name + "Loft")
    body.Sections = profiles
    body.Solid = True
    body.Ruled = True
    for obj in profiles:
        obj.Visibility = False
    return body


plate = rect("Tray", (-88.5, -0.75, 69), 77, 83.5, 3, 3)
tongue = rect("Tongue", (DUCT[0], 48.25, 69), 43, 19, 2, 2.5)
plate = drill(combine(plate, tongue, "TrayUnion"), "Tray", HOLES, 69)
base = rect("Flange", (DUCT[0], DUCT[1] + 8, 71), 43, 16, 2.6, 2.5)
base = drill(base, "Foot", [("bolt", x, y, 3.8) for x, y in FLANGE], 71)
interior = loft("Air", 0)
exterior = loft("Outer", 1.5)
duct = combine(combine(base, exterior, "FlangedDuct"), interior, "HollowDuct", True)
models = [
    ("D027", "Cooling tray", plate, TRAY),
    ("D029", "Port diffuser", duct, DUCT),
]
for i, s in enumerate([-1, 1]):
    x, y, z = -86, -27 + s * 13.8, 72
    wall = rect("Wall", (x, y, z), 33, 2, 2.5)
    lip = rect("Return", (x, y - 0.65 * s, z + 2.5), 33, 3.3, 1.5)
    guide = combine(wall, lip, "Guide")
    models.append((f"D03{i}", "BLE guide " + str(i + 1), guide, (x, y, z)))
    plate = combine(plate, guide, "IntegralRail")
models[0] = ("D027", "One-piece tray including guides", plate, TRAY)
lock_holes = [("lock", x, y, 2.5) for x, y in FASTEN]
slide = drill(rect("Slide", SLIDE, 32, 25, 2), "Slide", lock_holes, 72)
for x, y in STOPS:
    slide = combine(
        slide, rect("Stop", (SLIDE[0] + x, SLIDE[1] + y, 74), 1.8, 3.2, 1.6), "SlideStop"
    )
models.append(("D032", "25 mm slide", slide, SLIDE))
clip = drill(rect("Keeper", CLIP, 6, 22, 4.2), "Keeper", lock_holes, 74)
clip = combine(clip, rect("Pocket", (CLIP[0], CLIP[1], 73), 8, 13.8, 3.55), "Retainer", True)
models.append(("D050", "BLE keeper", clip, CLIP))
targets = {}
for code, label, solid, position in models:
    solid.Label = code + "  •  " + label
    solid.Visibility = code not in ("D030", "D031")
    targets[code] = (solid.Name, position)
doc.recompute()
assert all(obj.isValid() for obj in doc.Objects)
doc.saveAs(str(OUT))
App.closeDocument(doc.Name)
doc = App.openDocument(str(OUT))
doc.recompute()
result = {}
for code, (name, offset) in targets.items():
    shape = doc.getObject(name).Shape
    step = next((ROOT / "fabrication/parts").glob(code + "_*.step"))
    shop = Part.read(str(step))
    shop.translate(V(*offset))
    common = shape.common(shop)
    error = shape.Volume + shop.Volume - 2 * common.Volume
    print(code, shape.Volume, shop.Volume, "symmetric difference", error, flush=True)
    assert shape.isValid() and len(shape.Solids) == 1 and abs(error) < 0.001, code
    result[code] = dict(volume_mm3=shape.Volume, delta_mm3=abs(error), offset=offset)
# Verify live constraints after reopening. Do not persist this edit.
before = result["D029"]["volume_mm3"]
doc.AirExit.setDatum("Width", App.Units.Quantity("24 mm"))
doc.recompute()
after = doc.HollowDuct.Shape.Volume
assert abs(after - before) > 1 and doc.HollowDuct.Shape.isValid()
assert abs(doc.OuterExit.Shape.BoundBox.XLength - 27) < 0.00001
report = dict(
    version=App.Version()[:3],
    solids=result,
    features=len(doc.Objects),
    width_edit_mm=[23, 24],
    wall_per_side_mm=1.5,
    edited_volume_mm3=after,
)
(ROOT / "results/acm-freecad.json").write_text(json.dumps(report, indent=2) + "\n")
App.closeDocument(doc.Name)
