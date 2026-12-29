"""V2 rolling frame, accessory tooling and service envelopes, in millimetres.
Run standalone for STEP, STL and exact common-volume checks. Bought modules
are envelopes. Fastener joints are resolved separately with real helical parts.
"""

import os

os.environ.setdefault("XDG_CACHE_HOME", os.path.abspath(".cache"))
import json
import math
import struct
from collections import Counter
from functools import lru_cache

import cadquery as cq

from design import (
    BLOWER,
    CLAMPS,
    CLEARANCE,
    FRAME,
    LEDGE_LEN,
    MOUNTS,
    NOSE,
    PCB,
    PERMIT_MOUNTS,
    PERMIT_SIZE,
    PERMIT_X,
    POSTS,
    ROOT,
    SHOE_SECTIONS,
    ROLLERS,
    WHEEL_WIDTH,
    WHEEL_RHO,
    ROLLER_HALF,
    MOTOR_Y,
    save,
    table,
)
import converters
from thread import insert, screw, thread

OUT = ROOT / "exports"
OUT.mkdir(exist_ok=True)
C = {
    "reg": "#17603b",
    "peek": "#bdac8e",
    "ceramic": "#b1976c",
    "plate": "#475568",
    "post": "#bac2cb",
    "stud": "#d6a34a",
    "screw": "#748493",
    "print": "#ee962a",
    "pcb": "#097a72",
    "driver": "#1664a7",
    "oem": "#2b323f",
    "gold": "#c18a33",
    "ivory": "#efeddb",
    "gear": "#e9ad1f",
    "alloy": "#b2b8be",
    "nylon": "#242729",
    "tire": "#19232e",
    "cell": "#425774",
    "glass": "#64cee2",
    "wire": "#be3b38",
    "latched": "#3bb08a",
}


def slab(w, d, h, holes=(), dia=CLEARANCE, r=0):
    p = cq.Workplane("XY").box(w, d, h, centered=(True, True, False))
    if r:
        p = p.edges("|Z").fillet(r)
    if holes:
        p = p.faces(">Z").workplane().pushPoints(list(holes)).hole(dia)
    return p


def ring(r, h, hole=0):
    p = cq.Workplane("XY").circle(r)
    if hole:
        p = p.circle(hole)
    return p.extrude(h)


@lru_cache(None)
def tapped(radius, height, depth=7, top_grip=3):
    body = ring(radius, height)
    lo = thread(depth, True)
    # Wind the upper thread in phase with the screw after allowing for grip.
    hi = thread(depth, True).rotate((0, 0, 0), (0, 0, 1), -360 * (top_grip % 0.5) / 0.5)
    part = body.cut(lo, clean=False).cut(hi.translate((0, 0, height - depth)), clean=False)
    assert part.val().isValid()
    return part


@lru_cache(None)
def oem(code):
    return tuple(
        cq.importers.importStep(str(ROOT / "vendor/adafruit" / f"{code}.step")).solids().vals()
    )


def subassembly(code, indices):
    return cq.Workplane("XY").add(cq.Compound.makeCompound([oem(code)[i] for i in indices]))


@lru_cache(None)
def wheel():
    # FIT0765/66 published envelope. Web and spoke profile inferred.
    bore = 3.45
    root = ring(18.75, WHEEL_WIDTH, bore)
    for z in (-0.1, WHEEL_WIDTH - 11.4):
        root = root.cut(ring(17.3, 11.5, 6.6).translate((0, 0, z)))
    points = [
        (12.1 * math.cos(i * math.tau / 9), 12.1 * math.sin(i * math.tau / 9)) for i in range(9)
    ]
    return root.faces(">Z").workplane().pushPoints(points).hole(6.8)


@lru_cache(None)
def spider(hand):
    # Local wheel axis +Y. Two staggered webs support the nine inclined pins.
    # Approximation from the product photographs, not an orderable separate part.
    members = []
    for s in (-1, 1):
        blank = (
            ring(17.24, 2.2, 6.72)
            .faces(">Z")
            .workplane()
            .pushPoints(
                [
                    (11.9 * math.cos(i * math.tau / 9), 11.9 * math.sin(i * math.tau / 9))
                    for i in range(9)
                ]
            )
            .hole(6.5)
            .rotate((0, 0, 0), (1, 0, 0), -90)
            .translate((0, s * 12.8 - 1.1, 0))
        )
        members.append(blank.val())
        spoke = slab(5.3, 3.0, 15.0, r=1.15).translate((0, s * 12.8, -26.8))
        spoke = spoke.rotate((0, 0, 0), (0, 1, 0), -s * hand * 21)
        # Inclined end bearing bosses on the extrapolated barrel centre line.
        pin = ring(2.34, 3.45, 0.95).translate((0, 0, 12.55))
        pin = (
            pin.rotate((0, 0, 0), (1, 0, 0), -90 * s)
            .rotate((0, 0, 0), (0, 0, 1), -hand * 45)
            .translate((0, 0, -WHEEL_RHO))
        )
        shaft = (
            ring(0.92, 3.8)
            .translate((0, 0, 12.5))
            .rotate((0, 0, 0), (1, 0, 0), -90 * s)
            .rotate((0, 0, 0), (0, 0, 1), -hand * 45)
            .translate((0, 0, -WHEEL_RHO))
        )
        for i in range(9):
            for member in (spoke, pin, shaft):
                members.append(member.rotate((0, 0, 0), (0, 1, 0), 40 * i).val())
    return cq.Workplane("XY").add(cq.Compound.makeCompound(members))


@lru_cache(None)
def coupling():
    # Published shaft adapter outside dimensions. Internal TT fit assumed.
    return ring(6.71 / 2, 27.28).cut(ring(2.78, 9).intersect(slab(5.8, 3.86, 9)))


def servo(a, x, y, z, group):
    # Origin is the ear underside, aligned with the output axis.
    for tag, index, finish in [
        ("MG90D shell", [0, 1, 2], "nylon"),
        ("MG90D boss", [4], "alloy"),
        ("MG90D pigtail", [3], "tire"),
        ("MG90D spline", [5], "gold"),
    ]:
        axis = (
            ("left" if y > 0 else "right" if y < 0 else "camera")
            if tag.endswith("spline")
            else group
        )
        a.add(tag, subassembly(1143, index), (x, y, z), finish, axis, ((0, 0, 1), 90))


@lru_cache(None)
def horn(pan=False):
    # Male spline imported from the supplier's CAD. Provisional radial clearance.
    blank = ring(6.0, 4.42 if pan else 3.0)
    if not pan:
        blank = blank.union(ring(3.08, 2.62).translate((0, 0, -2.62)))
    spline = (
        oem(1143)[5]
        .translate((0, 0, -8.38))
        .rotate((0, 0, 0), (0, 0, 1), 90)
        .scale(1.009)
        .translate((0, 0, -0.01 - (0 if pan else 2.72)))
    )
    blank = blank.cut(cq.Workplane("XY").add(spline))
    # Leave retaining screw access down the spindle axis.
    return blank.faces(">Z").workplane().hole(2.2)


@lru_cache(None)
def disk():
    part = ring(9.6, 1.2).cut(ring(2.78, 2).intersect(slab(5.8, 3.86, 2)))
    for i in range(20):
        part = part.cut(
            slab(4.1, 1.15, 2).translate((8.5, 0, -0.4)).rotate((0, 0, 0), (0, 0, 1), 18 * i)
        )
    return part


class Assembly:
    def __init__(self):
        self.items = []
        self.names = Counter()
        self.fasteners = []

    def add(self, name, obj, xyz, finish="plate", layer="structure", rotation=None, check=True):
        self.names[name] += 1
        rot = cq.Location((0, 0, 0), rotation[0], rotation[1]) if rotation else cq.Location()
        loc = cq.Location(tuple(xyz)) * rot
        shape = obj.val()
        self.items.append((name + " " + str(self.names[name]), shape, loc, finish, layer, check))
        return obj

    def bolt(self, x, y, z, length, up=False, joint="post", grip=3, depth=7):
        self.fasteners.append(
            [joint, x, y, z, "up" if up else "down", length, grip, depth, length - grip]
        )
        self.add(
            "M3x" + str(length),
            screw(length),
            (x, y, z + (length if up else -length)),
            "screw",
            "fasteners",
            ((1, 0, 0), 180) if up else None,
            False,
        )


def chassis(a):
    holes = POSTS + CLAMPS + [(x, -40.25) for x in [-19, 19]]
    floor = slab(*FRAME, holes[:-2], r=3).faces(">Z").workplane().pushPoints(holes[-2:]).hole(3.6)
    # Drain and mass relief clear of the saddles, bearings and standoffs.
    for s in [-1, 1]:
        floor = floor.cut(slab(50, 12, 5, r=4).translate((s * 84, 0, -1)))
    a.add("Keel", floor, (0, 0, 0))
    upper = slab(*FRAME, POSTS + MOUNTS + BLOWER + NOSE + PERMIT_MOUNTS, r=3)
    for x0 in [-44, 44]:
        upper = upper.cut(slab(10, 34, 5, r=4).translate((x0, 0, -1)))
    a.add("Bridge", upper, (0, 0, 43))
    for x, y in POSTS:
        a.add("Pillar40", tapped(3, 40), (x, y, 3), "post")
        a.bolt(x, y, 0, 8, True)
        a.bolt(x, y, 46, 8)
    strap = slab(7, 36, 3, [(0, -14.5), (0, 14.5)], r=1.5)
    for x, y in CLAMPS:
        a.add("Saddle pillar24", tapped(2.75, 24), (x, y, 3), "post")
        a.bolt(x, y, 0, 8, True, "motor clamp")
        a.bolt(x, y, 30, 8, False, "motor clamp")
    for u in [-1, 1]:
        for v in [-1, 1]:
            side = "F" if u == 1 else "R"
            label = side + ("L" if v == 1 else "R")
            for k in [73, 96]:
                a.add("TT tie", strap, (u * k, 25.5 * v, 27))
                a.add(
                    "Clamp pad " + str(k),
                    slab(7, 17, 0.65 if k == 73 else 0.70),
                    (u * k, 25.5 * v, 26.35 if k == 73 else 26.30),
                    "tire",
                )
            for tag, idx, finish in [
                ("TT housing", [0, 5], "gear"),
                ("TT shaft", [1], "ivory"),
                ("TT motor can", [2], "alloy"),
                ("TT end cap", [3, 4], "nylon"),
                ("TT terminal", [6, 7], "gold"),
            ]:
                a.add(
                    tag,
                    subassembly(3777, idx),
                    (u * 60.4, 25.5 * v, 15.15),
                    finish,
                    "drive",
                    ((0, 1, 0), -90 * u),
                )
            a.add("Shim", slab(49, 17, 0.95), (u * 75, 25.5 * v, 3), "tire")
            a.add(
                "TT coupling",
                coupling(),
                (u * 60.4, 36.05 * v, 15.15),
                "ivory",
                label,
                ((1, 0, 0), -90 * v),
            )
            # Side-read the disk through the 5 mm slot. Optical centre near R9.1.
            fork = slab(6, 13, 6.8).cut(slab(8, 5, 4).translate((0, 0, 3.6)))
            a.add(
                "Optical fork",
                fork,
                (u * 46.5, v * 8.1, 15.15),
                "nylon",
                "drive",
                ((0, 1, 0), u * 90),
            )
            a.add(
                "Fork support", slab(4, 12, 9.15, r=0.6), (u * 48.5, v * 8.1, 3), "print", "drive"
            )
            a.add(
                "Encoder", disk(), (u * 60.4, v * 7.50, 15.15), "oem", label, ((1, 0, 0), -v * 90)
            )
            # Nine passive rollers per supplier wheel.
            a.add(
                "Hub " + label,
                wheel(),
                (u * 60.4, v * (MOTOR_Y - WHEEL_WIDTH / 2), 15.15),
                "nylon",
                label,
                ((1, 0, 0), -v * 90),
            )
            sign = -u * v
            a.add(
                "Spider " + label,
                spider(sign),
                (u * 60.4, 62 * v, 15.15),
                "alloy",
                label,
                check=False,
            )
            for i in range(ROLLERS):
                ang = math.tau * i / ROLLERS
                pos = (
                    u * 60.4 - WHEEL_RHO * math.sin(ang),
                    62 * v,
                    15.15 - WHEEL_RHO * math.cos(ang),
                )
                # Revolved barrel, not a scaled sphere.
                barrel = (
                    cq.Workplane("XZ")
                    .moveTo(0, -ROLLER_HALF)
                    .lineTo(3.67, -ROLLER_HALF)
                    .threePointArc((30 - WHEEL_RHO, 0), (3.67, ROLLER_HALF))
                    .lineTo(0, ROLLER_HALF)
                    .close()
                    .revolve(360, (0, 0), (0, 1))
                )
                part = barrel.rotate((0, 0, 0), (1, 0, 0), 90).rotate(
                    (0, 0, 0), (0, 0, 1), -sign * 45
                )
                a.add(
                    "Roller " + label,
                    part,
                    pos,
                    "tire",
                    label,
                    ((0, 1, 0), math.degrees(ang)),
                    False,
                )
    # Protected purchased pack. A slide-out sled and two underside detent
    # pins avoid relying on battery wires for retention.
    a.add("Pack 2S", slab(37, 67, 21, r=4), (0, 0, 5.5), "cell", "battery")
    a.add("Sled", slab(50, 75, 2.5, r=2), (0, 0, 3), "print", "battery")
    for side in [-1, 1]:
        rail = slab(3, 82, 27).union(slab(9, 82, 2.5).translate((-3 * side, 0, 27)))
        a.add("Slide guide", rail, (side * 27.2, 0, 3), "post", "battery")
        a.add("Foam", slab(6, 67, 20), (side * 21.5, 0, 6), "tire", "battery")
        a.add("End cushion", slab(37, 4, 20), (0, side * 35.5, 6), "tire", "battery")
    a.add("End stop", slab(50, 2, 24), (0, 39, 3), "print", "battery")
    keeper = slab(50, 5, 21, [(x, 0) for x in (-19, 19)], dia=3.6, r=0.8)
    a.add("Quick keeper", keeper, (0, -40.25, 3), "nylon", "latch")
    for x in [-19, 19]:
        pin = ring(1.5, 27).union(ring(4, 3).translate((0, 0, -3)))
        # NETW2, 2 mm groove on a 3 mm shaft. Internal tabs are nominal.
        pin = pin.cut(ring(1.7, 0.50, 1.00).translate((0, 0, 24.25)))
        clip = ring(2.50, 0.4, 1.02)
        for side in (-1, 1):
            clip = clip.cut(ring(0.66, 0.6).translate((side * 1.07, -0.95, 0)))
        mouth = (
            cq.Workplane("XY")
            .polyline([(-0.85, 0), (0.85, 0), (0.85, 1.1), (1.63, 2.6), (-1.63, 2.6), (-0.85, 1.1)])
            .close()
            .extrude(0.6)
        )
        a.add("Retaining clip", clip.cut(mouth), (x, -40.25, 24.30), "alloy", "latch")
        a.add("Detent pin", pin, (x, -40.25, 0), "stud", "latch")


def permit_board(a):
    # Separate actuator logic supervisor, over the two local capacitors.
    # Header wires attach to top-side solder tails, no socket stacking.
    from permit import bore, parts

    board = slab(*PERMIT_SIZE, [(0, y) for _, y in PERMIT_MOUNTS])
    for dia in [1.0, 0.8]:
        pts = [(x, -y) for ref, (_, pins) in parts.items() if bore(ref) == dia for _, x, y in pins]
        board = board.faces(">Z").workplane().pushPoints(pts).hole(dia)
    a.add("Permit PCB", board, (PERMIT_X, 0, 61), "pcb", "power")
    for x, y in PERMIT_MOUNTS:
        a.add("Permit pillar15", tapped(3, 15, 6.5, 1.6), (x, y, 46), "post", "power")
        a.bolt(x, y, 43, 8, True, "permit pillar", 3, 6.5)
        a.bolt(x, y, 62.6, 6, False, "permit", 1.6, 6.5)
    # Molded body and formed leads from the PDIP pitch, plus bend allowance.
    a.add("AHCT00", slab(6.6, 19.3, 4.5, r=0.4), (PERMIT_X, 0, 63), "oem", "power")
    for ref, (_, pads) in parts.items():
        for _, x, y in pads:
            a.add("Permit lead", ring(0.24, 3.9), (PERMIT_X + x, -y, 59.65), "post", "power")
        if ref.startswith("R"):
            _, x, y = pads[0]
            a.add(
                "Permit " + ref,
                ring(0.95, 3.4),
                (PERMIT_X + x, -(y + pads[1][2]) / 2 - 1.70, 64.35),
                "driver",
                "power",
                ((1, 0, 0), -90),
            )
        if ref.startswith("J"):
            a.add(
                "Permit loom " + ref,
                slab(2.25, len(pads) * 2.54, 3.8),
                (PERMIT_X + pads[0][1], -(pads[0][2] + pads[-1][2]) / 2, 63.55),
                "oem",
                "power",
            )
    a.add(
        "Permit C1",
        slab(5.08, 3.18, 6.41),
        (PERMIT_X + 5.08, -parts["C1"][1][0][2], 63.55),
        "print",
        "power",
    )


def logic(a):
    import csv

    with (ROOT / "electronics/population.csv").open() as f:
        pads = list(csv.DictReader(f))
    carrier = slab(*PCB, MOUNTS)
    for dia in [1, 0.8]:
        pts = [(float(r["x_mm"]), float(r["y_mm"])) for r in pads if float(r["hole_mm"]) == dia]
        carrier = carrier.faces(">Z").workplane().pushPoints(pts).hole(dia)
    a.add("Controller carrier", carrier, (0, 0, 60), "pcb", "control")
    for ref in sorted({r["part"] for r in pads if r["part"].startswith("R")}):
        (x, y1), (_, y2) = [(float(r["x_mm"]), float(r["y_mm"])) for r in pads if r["part"] == ref]
        a.add(
            "Axial " + ref,
            ring(0.95, 3.4),
            (x, (y1 + y2) / 2 - 1.70, 62.57),
            "driver",
            "control",
            ((1, 0, 0), -90),
        )
        for y in [y1, y2]:
            wire = ring(0.27, 3.9).union(
                ring(0.27, abs(y2 - y1) / 2 - 1.70)
                .rotate((0, 0, 0), (1, 0, 0), -90)
                .translate((0, 0, 3.9))
            )
            a.add(
                "Lead " + ref,
                wire,
                (x, y, 58.65),
                "post",
                "control",
                ((0, 0, 1), 180 if y > (y1 + y2) / 2 else 0),
            )
    a.add("Bypass 100n", slab(5.08, 3.18, 7.36), (25.4, -18, 61.6), "print", "control")
    a.add("Bypass 47u", ring(2.5, 7), (25.4, -23, 61.6), "oem", "control")
    for x, y in MOUNTS:
        a.add("Logic pillar14", tapped(3, 14, 6.5, 1.6), (x, y, 46), "post", "control")
        a.bolt(x, y, 43, 8, True, "logic pillar", 3, 6.5)
        a.bolt(x, y, 61.6, 6, False, "carrier", 1.6, 6.5)
    from interfaces import header_stack

    header_stack(a, slab)
    # Front isolated motor modules, servo board and front sonar.
    for s in [-1, 1]:
        a.add("Driver bond", slab(14, 7, 1), (65, 14 * s, 46), "tire", "power")
        # Reconstructed Pololu 2130 board using 0J1616 reference geometry.
        board = slab(
            20.32,
            12.70,
            1.575,
            [(i * 2.54 - 8.89, k * 5.08) for i in range(8) for k in (-1, 1)],
            dia=1.016,
        )
        a.add("DRV8833", board, (65, 14 * s, 47), "driver", "power")
        for name, w, d, h, x, y, finish in [
            ("Bridge QFN", 4, 4, 1.03, 9.525, 6.858, "nylon"),
            ("Bridge input", 1.802, 2.4, 1.8, 18.669, 7.948, "alloy"),
            ("Bridge ceramic", 2.812, 1.212, 1.2, 15.748, 8.148, "gold"),
            ("Bridge bypass", 1.25, 1.701, 1.1, 16.51, 4.724, "nylon"),
        ]:
            a.add(name, slab(w, d, h), (65 + x - 10.16, 14 * s + 6.35 - y, 48.575), finish, "power")
        a.add("Local reservoir", ring(4, 13), (83, 14 * s, 46), "post", "power")
    headers = [54, 67, 80, 93]
    for label, idx, finish in [
        ("PCA9685", [0], "driver"),
        ("PCA terminal", [32], "pcb"),
        ("PCA insulator", headers, "nylon"),
        ("PCA IC", [1], "oem"),
        ("PCA parts", list(range(2, 32)) + list(range(33, 54)), "alloy"),
        ("PCA contacts", [j for j in range(54, 100) if j not in headers], "gold"),
    ]:
        a.add(
            label,
            subassembly(815, idx).translate((-29.21, -6.223, 0)),
            (61, 0, 58),
            finish,
            "control",
            ((0, 0, 1), 90),
        )
    for end in (-1, 1):
        a.add("PCA spacer", slab(9, 4, 12), (60, 28.65 * end, 46), "tire", "control")
    a.add("INA226", slab(20, 20, 10, r=0.6), (-65, 22, 46), "pcb", "power")
    a.add("TMP102", slab(16, 16, 3), (92, 0, 46), "glass", "power")
    permit_board(a)
    a.add("MPU6500", slab(25, 15, 4), (0, 0, 46), "pcb", "control")
    a.add("QMC5883", slab(14.35, 13.16, 3.4), (31, -16, 80), "pcb", "control")
    a.add("Compass riser", slab(5, 5, 18.4), (33, -16, 61.6), "print", "control")
    a.add("Sonar base", slab(4, 38, 12), (129, 0, 3), "print", "control")
    a.add("Sonar board", slab(1.6, 45.5, 20), (129, 0, 15), "driver", "control")
    for y in [-13, 13]:
        a.add("Sonar can", ring(8, 13.9), (129.8, y, 25), "post", "control", ((0, 1, 0), 90))
    converters.install(a)
    # External dipole above the rear edge. Cable model in loom.py.
    bulkhead = (
        ring(3.15, 13)
        .union(ring(4.5, 2.5).translate((0, 0, 4.5)))
        .union(cq.Workplane("XY").polygon(6, 9.2).extrude(2).translate((0, 0, 10)))
    )
    a.add("UFL mast", bulkhead, (-119, -6, 62), "stud", "cooling")
    dipole = (
        ring(4.8, 12)
        .union(ring(4.4, 11).translate((0, 0, 12)))
        .union(ring(3.6, 77).edges(">Z").fillet(1.6).translate((0, 0, 23)))
    )
    a.add("2G4 whip", dipole, (-119, -6, 75), "oem", "cooling")
    a.add(
        "Fuse cradle",
        slab(21, 10, 4, r=1).cut(
            ring(1.65, 23).rotate((0, 0, 0), (0, 1, 0), 90).translate((-11.5, 0, 4))
        ),
        (-66, -20, 46),
        "nylon",
        "power",
    )
    a.add("Fused input", ring(1.4, 7.11), (-69.555, -20, 50), "wire", "power", ((0, 1, 0), 90))


def payload(a):
    # Cooling cassette fixed to the rear bridge. Central opening directly over
    # the converters, duct and fan are separate from the HM-10 slide.
    tray = slab(77, 82, 3, [(x + 88.5, y) for x, y in BLOWER], r=3)
    tray = tray.cut(ring(16.2, 5).translate((1, 14.75, -1)))
    tray = tray.cut(ring(3.3, 5).translate((-30.5, -6, -1)))
    a.add("ACM plate", tray, (-88.5, 0, 69), "print", "cooling")
    for x, y in BLOWER:
        if x == -116:
            a.add("ACM column20", tapped(3, 20), (x, y, 49), "post", "cooling")
            a.bolt(x, y, 43, 10, True, "ACM rear", 6, 7)
        else:
            a.add("ACM column", tapped(3, 23), (x, y, 46), "post", "cooling")
            a.bolt(x, y, 43, 8, True, "ACM")
        a.bolt(x, y, 72, 8, False, "ACM")
    fan = slab(51.6, 51.2, 15, r=6).cut(ring(17, 17).translate((0, 0, -1)))
    fan = fan.cut(slab(26, 18, 11).translate((-13, -1.75, 2)))
    fan = fan.faces(">Z").workplane().pushPoints([(-20, 20), (20, -20)]).hole(3.5)
    a.add("Blower rotor", ring(7.25, 12), (-87.5, 14.75, 73.5), "nylon", "fan", check=False)
    a.add("Blower5015", fan, (-87.5, 14.75, 72), "oem", "cooling")
    for deg in range(0, 360, 15):
        blade = slab(9, 0.85, 10, r=0.32).translate((11.5, 0, 2)).rotate((0, 0, 0), (0, 0, 1), deg)
        a.add("Impeller", blade, (-87.5, 14.75, 72), "tire", "fan", check=False)

    # 18 x 11 assumed fan outlet, opens to a 24 x 14 exhaust.
    def duct(th):
        return (
            cq.Workplane("YZ")
            .rect(18 + 2 * th, 11 + 2 * th)
            .workplane(offset=19)
            .center(0, 1.4)
            .rect(24 + 2 * th, 14 + 2 * th)
            .loft()
        )

    a.add(
        "Outlet loft",
        duct(1.5).cut(duct(0)),
        (-113.3, 13, 79.5),
        "print",
        "cooling",
        ((0, 0, 1), 180),
    )
    for s in [-1, 1]:
        slide = slab(33, 2, 7).union(slab(33, 4, 1).translate((0, -s, 7)))
        a.add("BLE rail", slide, (-86, -27 + s * 13.8, 72), "print", "cooling")
    a.add("HM10 cassette", slab(32, 25, 2), (-86, -27, 72), "pcb", "cooling")
    a.add("BLE module", slab(26.9, 13, 2.2), (-86, -27, 74), "driver", "cooling")
    # Accessory bridge accepts two independent mirrored servo horns with
    # compliant fingertips. The camera sits on a separate pan bearing.
    front = slab(54, 80, 3, [(x - 96, y) for x, y in NOSE], r=3)
    front = front.faces(">Z").workplane().pushPoints([(20, -22), (20, 22)]).hole(6.5)
    for side in (-1, 1):
        # Shallow seat around the through bore. Only the insert contacts the horn.
        front = front.cut(ring(6.2, 1.1).translate((20, 22 * side, 2.1)))
        front = front.cut(ring(4.4, 0.50).translate((20, 22 * side, 0)))
        a.add("Friction washer", ring(5.8, 0.9, 3.7), (116, side * 22, 75.1), "tire", "tools")
    a.add("Tool bridge", front, (96, 0, 73), "plate", "tools")
    for x, y in NOSE:
        a.add("Tool column", tapped(3, 27), (x, y, 46), "post", "tools")
        a.bolt(x, y, 43, 8, True, "tool bridge")
        a.bolt(x, y, 76, 8, False, "tool bridge")
    # Two mirrored jaw axes. Servo PWM channels 1 and 2.
    for s, label in [(-1, "right"), (1, "left")]:
        servo(a, 116, 22 * s, 64.9, "tools")
        a.add("Servo bond", slab(20, 11, 0.10), (111, 22 * s, 46), "tire", "tools")
        a.add("Horn " + label, horn(), (116, 22 * s, 76), "post", label)
        a.add("M2x5", screw(5, 2), (116, 22 * s, 74), "screw", label)
        finger = slab(61, 7, 6, [(-27, 0)], dia=4.8, r=2)
        a.add("Finger " + label, finger, (143, 22 * s, 79), "print", label)
        a.add("Jaw grip " + label, slab(14, 3, 6), (166, 17 * s, 79), "tire", label)
        shoe = cq.Workplane("XY")
        for outer, inner, z0, z1 in SHOE_SECTIONS:
            brick = slab(LEDGE_LEN, inner - outer, z1 - z0).translate(
                (0, -s * (outer + inner) / 2, z0)
            )
            shoe = shoe.union(brick)
        assert len(shoe.solids().vals()) == 1 and shoe.val().isValid()
        a.add("Support shoe " + label, shoe, (166, 22 * s, 82), "print", label)
    servo(a, 106, 0, 94.9, "tools")
    a.add("Pan bond", slab(20, 11, 0.1), (101, 0, 76), "tire", "tools")
    a.add("Pan hub", horn(True), (106, 0, 103.28), "post", "camera")
    a.add("M2x4", screw(4, 2), (106, 0, 103.7), "screw", "camera")
    a.add(
        "Camera mount",
        slab(17, 31, 3, [(0, 0)], dia=4.8, r=1.2),
        (106, 0, 107.7),
        "print",
        "camera",
    )
    a.add("Camera ESP32", slab(4.5, 27, 40.5, r=0.3), (106, 0, 110.7), "pcb", "camera")
    a.add("Lens", ring(5.5, 10.75), (108.25, 0, 136.7), "glass", "camera", ((0, 1, 0), 90))


def inspect(a):
    # Narrow phase examines solids, not just their bounding boxes.
    solids = []
    clashes = []
    vendor_contacts = []
    for name, obj, loc, finish, layer, check in a.items:
        if not check and layer != "fasteners":
            continue
        if layer == "fasteners":
            length = int(name.split("x")[1].split()[0])
            obj = ring(2.75, 3).translate((0, 0, length)).val()
        if "pillar" in name.lower() or name.startswith(("ACM column", "Tool column")):
            b = obj.BoundingBox()
            obj = ring(round(b.xlen / 2, 2), round(b.zlen, 2)).val()
        s = obj.moved(loc)
        assert s.isValid(), name
        b = s.BoundingBox()
        for other, o, c in solids:
            if any(
                min(getattr(b, k + "max"), getattr(c, k + "max"))
                - max(getattr(b, k + "min"), getattr(c, k + "min"))
                < 1e-5
                for k in "xyz"
            ):
                continue
            v = s.intersect(o).Volume()
            if v > 1e-3:
                # Insulator overmold and leads are supplied in one 815 STEP file.
                vendor = all(
                    q.startswith(
                        (
                            "PCA9685 ",
                            "PCA terminal ",
                            "PCA IC ",
                            "PCA parts ",
                            "PCA contacts ",
                            "PCA insulator ",
                        )
                    )
                    for q in [name, other]
                )
                (vendor_contacts if vendor else clashes).append([other, name, round(v, 3)])
        solids.append((name, s, b))
    result = dict(
        parts=len(a.items),
        checked_solids=len(solids),
        clashes=clashes,
        supplier_model_overlaps=vendor_contacts,
        screws=len(a.fasteners),
        converter_screws=a.names["M1.6x5"],
        provisional_horn_screws=a.names["M2x5"] + a.names["M2x4"],
        min_engagement_mm=min(j[-1] for j in a.fasteners),
        min_bottom_margin_mm=min(j[-2] - j[-1] for j in a.fasteners),
    )
    table(
        OUT / "fasteners.csv",
        [
            "joint",
            "x_mm",
            "y_mm",
            "seat_z",
            "direction",
            "M3x0.5_length",
            "grip",
            "tap_depth",
            "engagement",
        ],
        a.fasteners,
    )
    # Nominal reach into the smooth supplier bore. No inference of a tap.
    m2 = []
    for name, shape, loc, _, layer, _ in a.items:
        if not name.startswith("M2x"):
            continue
        x, y, tip = loc.toTuple()[0]
        length = int(name.split()[0].split("x")[1])
        seat = tip + length
        shaft, position = next(
            (p, t) for k, p, t, _, l, _ in a.items if k.startswith("MG90D spline ") and l == layer
        )
        assert math.dist((x, y), position.toTuple()[0][:2]) < 1e-6
        limits = shaft.moved(position).BoundingBox()
        assert limits.zmin < tip < limits.zmax < seat
        m2.append(
            [
                layer,
                "B54" if length == 4 else "B55",
                x,
                y,
                seat,
                tip,
                length,
                0.4,
                round(seat - limits.zmax, 3),
                round(limits.zmax - tip, 3),
                round(tip - limits.zmin, 3),
                "HOLD: verify OEM tap, depth and head",
            ]
        )
    table(
        OUT / "horn-fasteners.csv",
        [
            "joint",
            "candidate",
            "x_mm",
            "y_mm",
            "seat_z",
            "tip_z",
            "length_mm",
            "pitch_mm",
            "grip_mm",
            "penetration_mm",
            "tip_above_spline_base_mm",
            "status",
        ],
        m2,
    )
    table(OUT / "counts.csv", ["item", "quantity"], sorted(a.names.items()))
    converters.schedule()
    save("clearance.json", result)
    print(result, flush=True)
    return result


def export(a, step=False):
    assembly = cq.Assembly(name="T2")
    shapes = {}
    objects = []
    data = bytearray()
    for i, (name, shape, loc, finish, layer, check) in enumerate(a.items):
        if step:
            assembly.add(shape, name=name.replace(" ", "_"), loc=loc, color=cq.Color(C[finish]))
        key = name.rsplit(" ", 1)[0]
        if key.startswith("Hub "):
            key = "Hub"
        # Only cache instances known to be identical in local coordinates.
        if key in (
            "Impeller",
            "Slide guide",
            "BLE rail",
            "Roller FL",
            "Roller FR",
            "Roller RL",
            "Roller RR",
        ):
            key = name
        if key not in shapes:
            vertices, tri = shape.tessellate(0.03, 0.14)
            start = len(data)
            for t in tri:
                for idx in t:
                    data.extend(struct.pack("<fff", *vertices[idx].toTuple()))
            shapes[key] = (start, len(tri) * 3)
            if (
                step
                and (
                    finish in ("print", "plate", "screw", "latched")
                    or "pillar" in name.lower()
                    or name.startswith(
                        ("ACM column", "Tool column", "Slide guide", "Friction washer", "Horn ")
                    )
                )
                and layer not in ("drive", "FL", "FR", "RL", "RR", "fan")
            ):
                path = OUT / (key.replace(" ", "_"))
                cq.exporters.export(shape, str(path) + ".step")
                cq.exporters.export(
                    shape, str(path) + ".stl", tolerance=0.035, angularTolerance=0.18
                )
        xyz, euler = loc.toTuple()
        objects.append(
            dict(name=name, layer=layer, color=C[finish], pos=xyz, rot=euler, span=shapes[key])
        )
    info = json.dumps(objects).encode()
    info += b" " * (-len(info) % 4)
    (OUT / "assembly.bin").write_bytes(struct.pack("<I", len(info)) + info + data)
    if step:
        assembly.export(str(OUT / "Titan-V2.step"))
        cq.exporters.export(insert().val(), str(OUT / "M3-insert.step"))
    print("Mesh bytes", len(data), flush=True)


def build():
    a = Assembly()
    chassis(a)
    logic(a)
    payload(a)
    return a


if __name__ == "__main__":
    import sys

    a = build()
    result = inspect(a)
    export(a, "--step" in sys.argv)
    if result["clashes"]:
        raise SystemExit(1)
