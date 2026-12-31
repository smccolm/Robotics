"""Revision O prototype wheel. Keep the keyed split and change the roller load path."""

from functools import lru_cache
from hashlib import sha256
import numpy as np
import cadquery as cq
from design import OUT, ROOT, table, save
import mecanum as g
import mecanum_cad as m
from mecanum_cad import O, Y, Z, tube
from wheel_register import FOLDER, HANDS, START, SEAT, LEAD, LENGTH, thread
from wheel_process import roll, spin

DEST = ROOT / "fabrication/rolling"
B = 12.65
LAND = 13.98
D = 1.992
BORE = 2.040


@lru_cache(None)
def pin():
    shaft = tube(D / 2, -16.55, 14.42).faces("<Z").edges().chamfer(0.10)
    neck = tube(0.91, 14.36, START + 0.10)
    helix = thread(LENGTH, False, 2.5, LEAD).translate((0, 0, START))
    head = tube(1.6, SEAT, 17.56).faces(">Z").edges().chamfer(0.08)
    return (
        shaft.union(neck)
        .union(helix, clean=False)
        .union(head, clean=False)
        .cut(m.hexagon(1.36, 16.48, 18), clean=False)
    )


@lru_cache(None)
def core():
    # Turn a continuous blank, drill through, then face-bore identical
    # steps from each end. No internal groove behind the bearing shoulder.
    s = tube(2.15, -10.90, 10.90).union(tube(2.90, 10.90, 13.80))
    s = s.union(tube(2.90, -13.80, -10.90)).cut(tube(1.65, -14, 14))
    for side in (-1, 1):
        for radius, floor in ((2.25, 11.20), (2.50, 11.40)):
            tool = tube(radius, floor, 14)
            s = s.cut(tool if side > 0 else tool.rotate(O, Y, 180))
        # Two opposed flats retain the original overmould clocking.
        s = s.cut(
            cq.Workplane("XY")
            .box(2, 6, 14)
            .edges("|Y")
            .fillet(0.35)
            .translate((side * 2.98, 0, 0))
        )
    return s


@lru_cache(None)
def boot():
    return (
        m.barrel()
        .intersect(tube(6, -13.8, 13.8))
        .cut(core())
        .cut(tube(1.85, -11.05, 11.05))
        .cut(tube(2.9, -14, -11.05))
        .cut(tube(2.9, 11.05, 14))
    )


@lru_cache(None)
def bearing():
    # EZO MR52ZZ. Purchased external dimensions. Internals intentionally
    # represented as a clearance envelope, since race profiles are unknown.
    return tube(2.50, -1.25, 1.25, 1.0).edges("%Circle").chamfer(0.10)


@lru_cache(None)
def rim(hand, side):
    tag = "N01" if side < 0 else "N02"
    old = cq.importers.importStep(str(FOLDER / f"{tag}-{HANDS[hand]}.step")).val()
    land = tube(1.30, LAND, 14.25)
    cutter = tube(BORE / 2, 13.9, 16.89 if side < 0 else START)

    def array(part):
        p = roll(part.rotate(O, Y, 180) if side < 0 else part, hand)
        return [spin(p, i) for i in range(9)]

    s = old.fuse(*array(land)).cut(*array(cutter))
    assert s.isValid() and len(s.Solids()) == 1
    return s


def pieces():
    return [
        ("O03", pin().val(), "gray70"),
        ("O04", core().val(), "gray75"),
        ("O05", boot().val(), "gray15"),
        ("B74A", bearing().val().translate((0, 0, -B)), "gray65"),
        ("B74B", bearing().val().translate((0, 0, B)), "gray65"),
    ]


def pusher():
    return tube(2.45, 0, 12, 2.30)


def tools():
    from spring_cad import cup
    guide=cup(4.29).val()
    out=DEST/"O08-Cup.step"
    cq.exporters.export(guide,str(out))
    solid=cq.importers.importStep(str(out)).val()
    assert solid.isValid() and len(solid.Solids())==1 and abs(solid.Volume()-guide.Volume())<1e-6
    file = DEST / "O07-pusher.step"
    cq.exporters.export(pusher(), str(file))
    check = cq.importers.importStep(str(file)).val()
    assert check.isValid() and abs(check.Volume() - pusher().val().Volume()) < 1e-6


def export():
    DEST.mkdir(exist_ok=True, parents=True)
    tools()
    rows = []

    def issue(tag, s, qty):
        file = DEST / (tag + ".step")
        cq.exporters.export(s, str(file))
        check = cq.importers.importStep(str(file)).val()
        assert (
            s.isValid()
            and check.isValid()
            and len(check.Solids()) == 1
            and abs(check.Volume() - s.Volume()) < 0.02
        ), tag
        rows.append(
            [
                file.name,
                qty,
                round(s.Volume(), 6),
                sha256(file.read_bytes()).hexdigest(),
            ]
        )
        print(rows[-1][:3], flush=True)

    for tag, s, _ in pieces()[:3]:
        issue(tag, s, 36)
    for hand, name in HANDS.items():
        wheel = cq.Assembly(name="O_" + name.replace("-", "_"))
        for side, tag in ((-1, "O01"), (1, "O02")):
            s = rim(hand, side)
            issue(tag + "-" + name, s, 2)
            wheel.add(s, name=tag, color=cq.Color("gray25" if side < 0 else "gray30"))
        wheel.add(m.insert().val(), name="K01", color=cq.Color("ivory"))
        for i, (x, y) in enumerate(g.positions()):
            wheel.add(
                m.screw().val(),
                loc=cq.Location((x, y, 0)),
                name=f"L08_{i + 1}",
                color=cq.Color("gray65"),
            )
        for i in range(9):
            t = cq.Location(O, Z, i * 40) * cq.Location((0, 24.8, 0), Y, hand * 45)
            for tag, s, col in pieces():
                wheel.add(s, loc=t, name=f"{tag}_{i + 1}", color=cq.Color(col))
        file = DEST / f"Wheel-O-{name}.step"
        wheel.export(str(file))
        check = cq.importers.importStep(str(file)).val()
        assert check.isValid() and len(check.Solids()) == 53
        rows.append(
            [
                file.name,
                2,
                round(check.Volume(), 6),
                sha256(file.read_bytes()).hexdigest(),
            ]
        )
        print(rows[-1][:3], flush=True)
    table(DEST / "parts.csv", "file qty mm3 sha256".split(), rows)


def measure():
    # Lump the two purchased bearing envelopes with the rotating group.
    # This overstates spin inertia because both inner rings actually stand still.
    masses = []
    total = 0.0
    tensor = np.zeros((3, 3))
    for name, p, _ in pieces()[1:]:
        mass = (
            0.00019
            if name.startswith("B74")
            else p.Volume() * 1e-6 * (1.13 if name == "O05" else 2.70)
        )
        arm = np.array(p.Center().toTuple()) * 0.001
        tensor += np.array(
            cq.Shape.matrixOfInertia(p)
        ) * mass / p.Volume() * 1e-6 + mass * (
            np.eye(3) * arm.dot(arm) - np.outer(arm, arm)
        )
        total += mass
        masses.append([name, round(p.Volume(), 6), round(mass * 1000, 7)])
    table(OUT / "rolling-roller.csv", "part envelope_mm3 g".split(), masses)
    return total, np.linalg.eigvalsh(tensor)


def inertia():
    from wheel_study import estimate

    result = estimate("rolling")
    print(result, flush=True)
    save("rolling-inertia.json", result)


if __name__ == "__main__":
    import sys

    if "--mass" not in sys.argv:
        export()
    inertia()
