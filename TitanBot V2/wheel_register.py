"""N registered wheel. Local +Z outboard, roller coordinates along the inclined shaft."""

from functools import lru_cache
from hashlib import sha256
import math
import cadquery as cq
import mecanum as g
import mecanum_cad as m
from thread import thread
from mecanum_cad import tube, hexagon, O, Y, Z
from wheel_process import FOLDER, HANDS, spin, roll
from design import table

LEAD = 0.45
LENGTH = 5 * LEAD
START = 14.55
SEAT = START + LENGTH
INDEX = 36.0
PREFIX = "Wheel-N-"


def dog(width, z):
    # Unique clocking key between two screw lines. Trim the outside to the rim.
    p = cq.Workplane("XY").box(width, 4, z + 0.1).translate((0, 17.6, z / 2 - 0.05))
    return p.rotate(O, Z, INDEX)


@lru_cache(None)
def male(radius=18.70):
    # Radius 17.60 over a 1.10 mm projection. Thin lead on the free inside edge.
    spigot = tube(radius, -0.08, 1.10, 17.60).faces(">Z").edges().chamfer(0.12)
    key = dog(3.0, 1.10).intersect(tube(radius-.12, -0.1, 1.1, 16.35))
    return spigot.union(key)


@lru_cache(None)
def inner():
    return m.socket().union(male())


@lru_cache(None)
def outer():
    groove = tube(19, -0.1, 1.25, 17.48).union(dog(3.20, 1.25))
    return m.body().cut(groove)


@lru_cache(None)
def axle():
    # Journal crosses both ears. The head bears on a separate recessed land.
    stem = tube(0.90, -16.55, START + 0.1).faces("<Z").edges().chamfer(0.10)
    flank = thread(LENGTH, False, 2.5, LEAD).translate((0, 0, START))
    head = tube(1.60, SEAT, 17.56).faces(">Z").edges().chamfer(0.08)
    return (
        stem.union(flank, clean=False)
        .union(head, clean=False)
        .cut(hexagon(1.36, 16.48, 18), clean=False)
    )


@lru_cache(None)
def tap():
    # Run a full additional turn into the counterbore to clear the lead.
    return thread(LENGTH + LEAD, True, 2.5, LEAD).translate((0, 0, START))


@lru_cache(None)
def lug(hand):
    # Right hand threads on BOTH wheels. Never mirror a tapped part.
    p = m.seat(hand, 1, edge=0.24)
    return p.cut(m.inclined(tube(1.73, SEAT, 22), hand)).cut(
        m.inclined(tap(), hand), clean=False
    )


def complete(hand, positive):
    if positive:
        base = outer().val().Solids()[0]
        add = [m.receiver().val().translate((x, y, 0)) for x, y in g.positions()]
        piece = lug(hand).val()
    else:
        base = inner().val().Solids()[0]
        add = []
        piece = m.seat(hand, -1).val()
    add.extend(spin(piece, i) for i in range(9))
    part = base.fuse(*add)
    assert part.isValid() and len(part.Solids()) == 1
    assert abs(part.Volume() - base.Volume() - sum(q.Volume() for q in add)) < 0.25
    return part


def export():
    rows = []

    def save(name, solid, n):
        path = FOLDER / (name + ".step")
        cq.exporters.export(solid, str(path))
        p = cq.importers.importStep(str(path)).val()
        assert (
            p.isValid()
            and len(p.Solids()) == 1
            and abs(p.Volume() - solid.Volume()) < 0.02
        ), name
        rows.append(
            [path.name, n, round(p.Volume(), 6), sha256(path.read_bytes()).hexdigest()]
        )
        print(rows[-1], flush=True)
        return p

    a = save("N03-axle", axle().val(), 36)
    for hand, name in HANDS.items():
        wheel = cq.Assembly(name="N_" + name.replace("-", "_"))
        for positive, tag in enumerate(("N01", "N02")):
            part = save(tag + "-" + name, complete(hand, positive), 2)
            wheel.add(
                part, name=tag, color=cq.Color("gray25" if not positive else "gray30")
            )
        wheel.add(m.insert().val(), name="K01", color=cq.Color("ivory"))
        for i, (x, y) in enumerate(g.positions()):
            wheel.add(
                m.screw().val().translate((x, y, 0)),
                name=f"L08_{i + 1}",
                color=cq.Color("gray65"),
            )
        for i in range(9):
            for label, p, c in [
                ("N03", a, "gray70"),
                ("L07", m.barrel().val(), "gray12"),
            ]:
                wheel.add(
                    spin(p.rotate(O, Y, 45 * hand).translate((0, 24.8, 0)), i),
                    name=f"{label}_{i + 1}",
                    color=cq.Color(c),
                )
        path = FOLDER / (PREFIX + name + ".step")
        wheel.export(str(path))
        check = cq.importers.importStep(str(path)).val()
        assert check.isValid() and len(check.Solids()) == 26
        rows.append(
            [
                path.name,
                2,
                round(check.Volume(), 6),
                sha256(path.read_bytes()).hexdigest(),
            ]
        )
        print(rows[-1], flush=True)
    table(FOLDER / "registered-parts.csv", "file qty mm3 sha256".split(), rows)


if __name__ == "__main__":
    export()
    from wheel_study import estimate
    from design import save

    save("keyed-inertia.json", estimate("keyed"))
