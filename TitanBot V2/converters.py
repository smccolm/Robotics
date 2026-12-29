"""Rear power cassette. All XY dimensions in the Pololu top-view datum until placed."""

import csv
from functools import lru_cache
import hashlib
import math

import cadquery as cq

from design import ROOT, table, save
from cassette import LENGTH, PINS, STATIONS, world
from thread import screw, thread

FILES = {
    2849: ("0J1415", "837286fb2babc311ab61de1822ca82b1a3c3f1984da8df38336c5e1c74196406"),
    2851: ("0J1437", "1ae491b0447280613943202f74a5f2e6c53b0e6962b078a7f263601dbd28f8a9"),
}
THICK = 1.5748
SEAT = 53
DEPTH = 4.55
CARRIER = (-102, 0, 46)
PACKAGES = ROOT / "sourcing/converter-shapes.csv"


def holes(code):
    length = LENGTH[code]
    return (
        [(2.159, 2.159, 2.1844), (15.621, length - 2.159, 2.1844)]
        + [(5.715 + 2.54 * i, 1.27, 1.016) for i in range(5)]
        + [
            (x, y, 0.508)
            for x, y in (
                [(5.461, 6.477), (10.0584, 3.0734)]
                if code == 2849
                else [(10.541, 3.429), (7.62, 7.239)]
            )
        ]
    )


def axes():
    for ref, code, cy in STATIONS:
        for u, v, _ in holes(code)[:2]:
            yield ref, code, *world(code, cy, u, v)


def supplier(code):
    name, sha = FILES[code]
    path = ROOT / ".cache" / (name + ".step")
    assert hashlib.sha256(path.read_bytes()).hexdigest() == sha, path
    obj = cq.importers.importStep(str(path)).val()
    assert obj.isValid()
    through = []
    for f in obj.Faces():
        b = f.BoundingBox()
        if f.geomType() == "CYLINDER" and abs(b.zmin) < 0.001 and abs(b.zlen - THICK) < 0.001:
            through.append((b.center.x, b.center.y, b.xlen))
    assert len(through) == 9
    for h in holes(code):
        assert min(math.dist(h, w) for w in through) < 0.0001, h
    return obj


def measure():
    rows = []
    for code in FILES:
        obj = supplier(code)
        for z, h in [(-2.0001, 2), (THICK + 0.0001, 7)]:
            for s in obj.intersect(cq.Solid.makeBox(30, 30, h, (0, 0, z))).Solids():
                b = s.BoundingBox()
                height = b.zmax - THICK if z > 0 else b.zmin
                rows.append(
                    [code, *[round(k, 4) for k in [b.center.x, b.center.y, b.xlen, b.ylen, height]]]
                )
    table(PACKAGES, ["product", "u", "v", "dx", "dy", "signed_height"], sorted(rows))


@lru_cache(None)
def carrier():
    x0, y0, z0 = CARRIER
    plate = (
        cq.Workplane("XY")
        .box(36, 81, 3, centered=(True, True, False))
        .edges("|Z")
        .fillet(2)
        .faces(">Z")
        .workplane()
        .pushPoints([(-14, 37), (-14, -37)])
        .hole(3.8)
    )
    phase = 360 * (5 - THICK - 0.014 - DEPTH) / 0.35
    tool = thread(DEPTH, True, 1.6, 0.35).rotate((0, 0, 0), (0, 0, 1), phase)
    boss = cq.Workplane("XY").workplane(offset=3).circle(1.85).extrude(4)
    for _, _, x, y in axes():
        plate = plate.union(boss.translate((x - x0, y - y0, 0)), clean=False)
        plate = plate.cut(tool.translate((x - x0, y - y0, SEAT - z0 - DEPTH)), clean=False)
    assert plate.val().isValid() and len(plate.val().Solids()) == 1
    return plate


def bundle(parts):
    return cq.Workplane("XY").add(cq.Compound.makeCompound([p.val() for p in parts]))


@lru_cache(None)
def module(code):
    pcb = cq.Workplane("XY").box(17.78, LENGTH[code], THICK, centered=False)

    def disk(x, y, z, r, h, bore=0):
        o = cq.Workplane("XY").circle(r)
        if bore:
            o = o.circle(bore)
        return o.extrude(h).translate((x, y, z))

    def block(x, y, z, w, d, h, r=0.045):
        return (
            cq.Workplane("XY")
            .box(w, d, h, centered=(True, True, False))
            .edges("|Z")
            .fillet(r)
            .translate((x, y, z))
        )

    metals = []
    chips = []
    ferrite = []
    ceramic = []
    cans = []
    cores = []
    for i, (u, v, d) in enumerate(holes(code)):
        pcb = pcb.cut(disk(u, v, -0.1, d / 2, 2))
        if i < 7:
            metals.append(disk(u, v, THICK, 0.92 if i >= 2 else 1.47, 0.014, d / 2))
    with PACKAGES.open() as f:
        for row in csv.DictReader(f):
            k, x, y, w, d, h = map(float, row.values())
            if code != k:
                continue
            z = THICK if h > 0 else h
            if h > 5:
                # The leaded feet extend past the cans. Separate the collar and crimp.
                cx = 5.209 if x < 9 and code == 2849 else x
                cy = y
                chips.append(block(cx, cy, z, 6.74, 6.74, 0.78, 0.57))
                cans.append(disk(cx, cy, z + 0.78, 3.4, h - 1.18))
                cans.append(disk(cx, cy, z + h - 0.4, 3.22, 0.16))
                cans.append(disk(cx, cy, z + h - 0.24, 3.4, 0.24))
                for sign in (-1, 1):
                    metals.append(
                        block(
                            x + sign * 3.64 if w > d else x,
                            y + sign * 3.64 if d > w else y,
                            z,
                            0.52 if w > d else 0.72,
                            0.72 if w > d else 0.52,
                            0.24,
                        )
                    )
            elif h > 4:
                ferrite.append(block(x, y, z, w, d, 0.65, 0.53))
                cores.append(disk(x, y, z + 0.65, min(w, d) * 0.43, h - 1.35))
                ferrite.append(block(x, y, z + h - 0.7, w, d, 0.7, 0.74))
            else:
                h = abs(h)
                if max(w, d) > 2.4 and min(w, d) > 2:
                    chips.append(block(x, y, z, w, d, h, 0.1))
                else:
                    t = 0.17 if h < 1 else 0.25
                    ceramic.append(
                        block(x, y, z, w - 2 * t if w > d else w, d - 2 * t if d > w else d, h)
                    )
                    for sign in (-1, 1):
                        metals.append(
                            block(
                                x + sign * (w - t) / 2 if w > d else x,
                                y + sign * (d - t) / 2 if d > w else y,
                                z,
                                t if w > d else w,
                                d if w > d else t,
                                h,
                            )
                        )
    return [
        ("PCB", pcb, "reg"),
        ("contacts", bundle(metals), "post"),
        ("silicon", bundle(chips), "nylon"),
        ("MLCC", bundle(ceramic), "ceramic"),
        ("choke", bundle(ferrite), "oem"),
        ("winding", bundle(cores), "stud"),
        ("cans", bundle(cans), "alloy"),
    ]


@lru_cache(None)
def terminal():
    # Cut four positions from B36. Collar face at the top metallization.
    def bar(w, d, h, z):
        return cq.Workplane("XY").box(w, d, h, centered=(True, True, False)).translate((0, 0, z))

    collar = bar(2.54, 10.16, 2.54, 0).edges("|Z").chamfer(0.22)
    pins = []
    for off in (-3.81, -1.27, 1.27, 3.81):
        pin = bar(0.64, 0.64, 11.43, -3.05).edges(">Z").chamfer(0.14).translate((0, off, 0))
        collar = collar.cut(pin)
        pins.append(pin)
    return collar, bundle(pins)


def install(a):
    a.add("Converter carrier", carrier(), CARRIER, "peek", "power")
    for _, code, cy in STATIONS:
        origin = (*world(code, cy, 12.065, 1.27), SEAT + THICK + 0.014)
        collar, pins = terminal()
        a.add("Power collar", collar, origin, "nylon", "power")
        a.add("Power tails", pins, origin, "gold", "power")
        for part, obj, finish in module(code):
            a.add(
                f"R{code} {part}",
                obj,
                (*world(code, cy, 0, 0), SEAT),
                finish,
                "power",
                ((0, 0, 1), 90),
            )
    for _, _, x, y in axes():
        a.add("M1.6x5", screw(5, 1.6), (x, y, SEAT + THICK + 0.014 - 5), "screw", "power")


def schedule():
    table(
        ROOT / "electronics/power-pins.csv",
        ["station", "product", "pad", "net", "x", "y", "pin_bottom", "pin_top"],
        [
            [
                ref,
                code,
                i + 1,
                net,
                *world(code, cy, *holes(code)[2 + i][:2]),
                51.5388 if i else "",
                62.9688 if i else "",
            ]
            for ref, code, cy in STATIONS
            for i, net in enumerate(PINS)
        ],
    )
    grip = THICK + 0.014
    table(
        ROOT / "exports/converter-fasteners.csv",
        [
            "station",
            "product",
            "global_x",
            "global_y",
            "D048_x_from_left",
            "D048_y_from_bottom",
            "seat_z",
            "thread",
            "length",
            "usable_depth",
            "engagement",
            "tip_clearance",
        ],
        [
            [
                ref,
                code,
                x,
                y,
                round(x + 120, 4),
                round(y + 40.5, 4),
                SEAT + grip,
                "M1.6x0.35",
                5,
                DEPTH,
                round(5 - grip, 4),
                round(DEPTH - 5 + grip, 4),
            ]
            for ref, code, x, y in axes()
        ],
    )


def witness():
    plate = carrier().val().translate(CARRIER)
    observations = []
    for code in FILES:
        cy = 0 if code == 2849 else -22.5
        board = (
            supplier(code)
            .rotate((0, 0, 0), (0, 0, 1), 90)
            .translate((*world(code, cy, 0, 0), SEAT))
        )
        hardware = [plate]
        for u, v, _ in holes(code)[:2]:
            hardware.append(
                screw(5, 1.6).val().translate((*world(code, cy, u, v), SEAT + THICK - 5))
            )
        common = [round(board.intersect(s).Volume(), 7) for s in hardware]
        assert max(common) < 1e-5, common
        b = board.BoundingBox()
        observations.append(
            dict(
                code=code,
                sha256=FILES[code][1],
                verified_bores=9,
                gap_to_base_mm=round(b.zmin - 49, 4),
                gap_to_ACM_mm=round(69 - b.zmax, 4),
                interference_mm3=common,
            )
        )
    save("converter-witness.json", observations)
    print(observations)


if __name__ == "__main__":
    measure()
    schedule()
    witness()
