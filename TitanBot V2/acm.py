"""ACM-01, millimetres. Polar hardware datums from Same Sky CBM-50BF, sheet 5.
Supplier hole coordinates mirrored from underside and rotated for the port outlet.
"""

from functools import lru_cache
import math
from design import BLOWER, ROOT, table

FAN = (-84.0, 15.75, 72.0)
TRAY = (-88.5, 0.0, 69.0)
DUCT = (-102.05, 41.75, 71.0)
BOLT = [(-23.1, -20.7), (20.3, 18.1)]
EARS = [(FAN[0] + x, FAN[1] + y) for x, y in BOLT]
FLANGE = [(DUCT[0] + x, DUCT[1] + 8.0) for x in (-17.75, 17.75)]
SLIDE = (-86.0, -27.0, 72.0)
CLIP = (-81.0, -27.0, 74.0)
FASTEN = [(CLIP[0], CLIP[1] + s * 9.1) for s in (-1, 1)]
STOPS = [(s * 14.65, t * 5.2) for s in (-1, 1) for t in (-1, 1)]
# Hole outlines on D027 in assembly coordinates. Finish after cooling.
HOLES = (
    [("post", x, y, 3.8) for x, y in BLOWER]
    + [("mast", -119, -6, 6.6), ("inlet", *FAN[:2], 34.0)]
    + [("lock", x, y, 2.5) for x, y in FASTEN]
    + [("ear", x, y, 5.2) for x, y in EARS]
    + [("flange", x, y, 3.8) for x, y in FLANGE]
)
APERTURES = [(0.0, 17.8, 13.6, 8.5), (16.0, 23.0, 14.5, 9.1)]
NBLADES = 40
OUTLET = (16.8, 12.8)
EYE = 33.0
HUB = 21.8
PORT_Y = 25.2


def schedule():
    table(
        ROOT / "fabrication/acm-bores.csv",
        ["drawing", "function", "X", "Y", "diameter", "through_mm"],
        [
            ["D027", key, round(x, 4), round(y, 4), d, 2 if key == "flange" else 3]
            for key, x, y, d in HOLES
        ]
        + [["D029", "flange", round(x, 4), round(y, 4), 3.8, 2.6] for x, y in FLANGE]
        + [
            [code, "lock", x, y, 2.5, t]
            for x, y in FASTEN
            for code, t in [("D032", 2), ("D050", 4.2)]
        ],
    )
    table(
        ROOT / "exports/acm-fasteners.csv",
        [
            "supplier",
            "nut",
            "x",
            "y",
            "seat_z",
            "thread",
            "length",
            "grip",
            "nut_height",
            "projection",
            "tip_z",
        ],
        [
            ["B60", "B61", round(x, 3), round(y, 3), 87, "M4x0.7", 25, 18, 3.2, 3.8, 62]
            for x, y in EARS
        ]
        + [
            ["B06", "B62", round(x, 3), round(y, 3), 73.6, "M3x0.5", 8, 4.6, 2.4, 1, 65.6]
            for x, y in FLANGE
        ]
        + [["B63", "B64", x, y, 78.2, "M2x0.4", 12, 9.2, 1.6, 1.2, 66.2] for x, y in FASTEN],
    )


def tray(slab, ring):
    x0, y0, _ = TRAY
    base = slab(77, 83.5, 3, r=3).translate((0, -0.75, 0))
    lip = slab(43, 19, 2, r=2.5).translate((DUCT[0] - x0, 48.25, 0))
    base = base.union(lip)
    for _, x, y, d in HOLES:
        base = base.cut(ring(d / 2, 5).translate((x - x0, y - y0, -1)))
    return base


def duct(slab):
    import cadquery as cq

    def taper(t):
        sections = []
        for y, w, h, z in APERTURES:
            sections.append(cq.Workplane("XZ", origin=(0, y, z)).rect(w + 2 * t, h + 2 * t).val())
        return cq.Workplane("XY").add(cq.Solid.makeLoft(sections, ruled=True))

    shoe = slab(43, 16, 2.6, [(-17.75, 0), (17.75, 0)], dia=3.8, r=2.5).translate((0, 8, 0))
    # Both cut faces are co-planar with the shoe ends.
    return shoe.union(taper(1.5)).cut(taper(0))


@lru_cache(None)
def nut(diameter):
    import cadquery as cq
    from thread import thread

    af, t, p, extra = {2: (4, 1.6, 0.4, 1.2), 4: (7, 3.2, 0.7, 3.8), 3: (5.5, 2.4, 0.5, 1)}[
        diameter
    ]
    blank = (
        cq.Workplane("XY")
        .polygon(6, af / math.cos(math.pi / 6))
        .extrude(t)
        .edges("not |Z")
        .chamfer(0.2)
    )
    # Thread angle at the nut bottom matches the screw at its projection.
    tool = thread(t, True, diameter, p).rotate((0, 0, 0), (0, 0, 1), 360 * extra / p)
    part = blank.cut(tool, clean=False)
    assert part.val().isValid() and len(part.solids().vals()) == 1
    assert not part.val().isInside((0, 0, t / 2))
    return part


@lru_cache(None)
def pan_head():
    import cadquery as cq
    from thread import thread

    cap = (
        cq.Workplane("XY")
        .workplane(offset=25)
        .circle(4)
        .extrude(3.1)
        .edges(">Z")
        .fillet(1.68)
        .edges("<Z")
        .fillet(0.14)
    )
    # Pan crown and tapered cruciform are a tooling envelope for a PH2 bit.
    for angle in [0, 90]:
        tool = (
            cq.Workplane("XY")
            .workplane(offset=26.16)
            .rect(0.55, 2.18)
            .workplane(offset=2)
            .rect(1, 4.6)
            .loft()
            .rotate((0, 0, 0), (0, 0, 1), angle)
        )
        cap = cap.cut(tool)
    part = thread(25, False, 4, 0.7).union(cap, clean=False)
    assert part.val().isValid() and len(part.val().Solids()) == 1
    return part


def blower(slab, ring):
    import cadquery as cq

    # Nominal 51.6 x 51.2 case. Two walls enclose the scroll above the eye.
    radius = (27.55**2 + 26**2) / 52
    case = (
        cq.Workplane("XY")
        .moveTo(-27.55, PORT_Y)
        .lineTo(-27.55, 0)
        .threePointArc((-19.35, radius - 26 - math.sqrt(radius**2 - 19.35**2)), (0, -26))
        .threePointArc((24.05, -1), (0, 24))
        .threePointArc((-4.2, 23.49), (-8.55, 22.27))
        .lineTo(-8.55, PORT_Y)
        .close()
        .extrude(15)
    )
    for x, y in BOLT:
        extension = (
            ring(3.15, 15)
            .translate((x, y, 0))
            .union(
                slab(math.hypot(x, y), 6.3, 15)
                .translate((math.hypot(x, y) / 2, 0, 0))
                .rotate((0, 0, 0), (0, 0, 1), math.degrees(math.atan2(y, x)))
            )
        )
        case = case.union(extension)
        case = case.cut(ring(2.25, 17).translate((x, y, -1)))
    case = case.cut(ring(EYE / 2, 3).translate((0, 0, -1)))
    case = case.cut(ring(22.75, 12.8).translate((0, 0, 1.1)))
    case = case.cut(slab(OUTLET[0], 28, OUTLET[1]).translate((-18.05, 14, 1.1)))
    # Molded web on the label face, recessed by 0.45.
    groove = ring(22.35, 1, 12.6).translate((0, 0, 14.55))
    for deg in range(0, 180, 45):
        groove = groove.cut(
            slab(50, 1.2, 2).translate((0, 0, 14.25)).rotate((0, 0, 0), (0, 0, 1), deg)
        )
    case = case.cut(groove)
    case = case.cut(ring(10.7, 1).translate((0, 0, 14.82)))
    # Lead exit near +X, matching the supplier label view. Keep within envelope.
    case = case.union(slab(11.7, 4.5, 0.6, r=0.38).translate((18.05, 0, 14.4)))
    return case


def slide_parts(a, slab):
    from thread import screw

    for s in [-1, 1]:
        rib = slab(33, 2, 2.5).union(slab(33, 3.3, 1.5).translate((0, -0.65 * s, 2.5)))
        a.add("BLE rail", rib, (SLIDE[0], SLIDE[1] + s * 13.8, 72), "print", "cooling")
    bottom = slab(32, 25, 2, [(x - SLIDE[0], y - SLIDE[1]) for x, y in FASTEN], dia=2.5)
    # Four end stops leave an open central channel for the UART leads.
    for x, y in STOPS:
        bottom = bottom.union(slab(1.8, 3.2, 1.6).translate((x, y, 2)))
    a.add("HM10 cassette", bottom, SLIDE, "print", "cooling")
    a.add("BLE module", slab(26.9, 13, 2.2), (-86, -27, 74), "driver", "cooling")
    keeper = slab(6, 22, 4.2, [(0, y - CLIP[1]) for _, y in FASTEN], dia=2.5)
    keeper = keeper.cut(slab(8, 13.8, 3.55).translate((0, 0, -1)))
    a.add("BLE keeper", keeper, CLIP, "print", "cooling")
    for x, y in FASTEN:
        a.add("M2x12", screw(12, 2), (x, y, 66.2), "screw", "cooling")
        a.add("M2 nut", nut(2), (x, y, 67.4), "stud", "cooling")


def install(a, slab, ring):
    from thread import screw

    a.add("Blower5015", blower(slab, ring), FAN, "oem", "cooling")
    fx, fy, fz = FAN
    # Inlet faces down, with running clearance to the underside of the lid.
    hub = ring(HUB / 2, 11.6).union(ring(21.55, 0.86).translate((0, 0, 10.74)))
    a.add("Blower rotor", hub, (fx, fy, fz + 1.6), "nylon", "fan")
    blade = slab(6.6, 0.64, 10.62, r=0.25).rotate((0, 0, 0), (0, 0, 1), -18).translate((18.1, 0, 0))
    for deg in range(0, 360, 360 // NBLADES):
        a.add("Impeller", blade, (fx, fy, fz + 1.72), "tire", "fan", ((0, 0, 1), deg))
    a.add("Outlet loft", duct(slab), DUCT, "print", "cooling")
    for x, y in EARS:
        a.add("M4x25 PH2", pan_head(), (x, y, 62), "screw", "cooling")
        a.add("M4 nut", nut(4), (x, y, 65.8), "alloy", "cooling")
    for x, y in FLANGE:
        a.add("M3x8", screw(8), (x, y, 65.6), "screw", "cooling")
        a.add("M3 nut", nut(3), (x, y, 66.6), "stud", "cooling")


if __name__ == "__main__":
    schedule()
