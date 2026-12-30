"""Wheel assembly L. Local Z is outboard. A completed, sealed drilling
has the same silhouette as K. Dimensions and all interference checks in mm.
"""

from functools import lru_cache
import cadquery as cq
from design import ROOT, OUT, ROLLERS, table
import mecanum as g
import mecanum_cad as m
from mecanum_cad import tube, inclined, O, Z

FOLDER = ROOT / "fabrication/hub"
HANDS = {-1: "FL-RR", 1: "FR-RL"}
PITCH = 360 / ROLLERS
FEED = 46.0
PLUNGE = 40.0


def spin(s, i):
    return s.rotate(O, Z, i * PITCH)


def roll(s, hand):
    return inclined(s, hand).val()


@lru_cache(None)
def access(hand):
    # Only open the positive end of each pin seat. Finish the original
    # 1.84 bore from outside in a 45 degree indexing fixture.
    cutter = roll(tube(0.92, 15.5, 22), hand)
    return m.seat(hand, 1).val().cut(cutter)


def items(hand):
    return [m.seat(hand, -1).val(), access(hand)]


def slug(hand):
    return roll(tube(0.89, 16.90, 17.70), hand)


def roller_sweep(hand):
    # Extrude the real barrel meridian in the feed direction. The union
    # with the installed and starting revolutions fills the swept capsule
    # at every axial station. Include the hollow centre conservatively.
    pts = [(g.radius(s), s) for s in [g.HALF * (i / 10 - 1) for i in range(21)]]
    rev = [(-x, y) for x, y in reversed(pts)]
    p = (
        cq.Workplane("XZ")
        .moveTo(*pts[0])
        .spline(pts[1:], includeCurrent=True)
        .lineTo(*rev[0])
        .spline(rev[1:], includeCurrent=True)
        .close()
        .extrude(-PLUNGE)
    )
    return roll(p, hand)


def process(hand):
    side = HANDS[hand]
    inner, outer = items(hand)
    roller = roll(m.barrel(), hand)
    pin = roll(m.pin(), hand)
    # A full stroke of the pin and a narrower guided pusher.
    shaft = roll(tube(g.PIN, -16.55, 16.55 + FEED), hand)
    ram = roll(tube(0.79, 16.55, 80), hand)
    plug = roll(tube(0.89, 16.90, 64.0), hand)
    travel = roller_sweep(hand)
    print("process", side, flush=True)
    assert all(s.isValid() for s in [roller, pin, inner, outer, travel])
    records = []

    def test(name, a, label, b):
        u, v = a.BoundingBox(), b.BoundingBox()
        gap = max(
            max(
                getattr(u, c + "min") - getattr(v, c + "max"),
                getattr(v, c + "min") - getattr(u, c + "max"),
            )
            for c in "xyz"
        )
        # Record conservative bounding-box separations when unambiguous.
        common = 0.0
        method = "bounds"
        if gap <= 0.0001:
            gap = a.distance(b)
            method = "BRep"
            if gap < 0.0001:
                common = a.intersect(b).Volume()
        if common > 1e-5:
            print("collision", name, label, common, flush=True)
        records.append([side, name, label, method, round(gap, 6), round(common, 8)])

    start = roller.translate((0, PLUNGE, 0))
    obstacles = [("inside rim", m.socket().val()), ("outside rim", m.body().val())]
    for i in range(9):
        obstacles.extend([(f"in seat {i}", spin(inner, i)), (f"out seat {i}", spin(outer, i))])
        if i:
            obstacles.extend(
                [
                    (f"roller {i}", spin(roller, i)),
                    (f"pin {i}", spin(pin, i)),
                    (f"plug {i}", spin(slug(hand), i)),
                ]
            )
    for label, b in obstacles:
        for name, p in [
            ("barrel", roller),
            ("start", start),
            ("radial", travel),
            ("pin", shaft),
            ("pusher", ram),
            ("plug", plug),
        ]:
            test(name, p, label, b)
    test("pin", shaft, "bearing", roller)
    test("plug", plug, "seated pin", pin)
    test("pusher", ram, "bearing", roller)
    # Negative controls. Blind axial mating traps all angled pins and
    # a pin cannot be pushed through the unmodified finished outboard seat.
    test("K axial closure", pin, "blind seat", m.seat(hand, 1).val().translate((0, 0, 1.5)))
    test("K external feed", shaft, "blind seat", m.seat(hand, 1).val())
    table(
        OUT / f"process-{side}.csv",
        ["hand", "motion", "obstacle", "method", "gap_mm", "intersection_mm3"],
        records,
    )
    return records


if __name__ == "__main__":
    import sys

    for hand in HANDS:
        if not sys.argv[1:] or HANDS[hand] in sys.argv:
            rows = process(hand)
            print("real hits", [x for x in rows if x[-1] > 1e-5 and not x[1].startswith("K ")])
