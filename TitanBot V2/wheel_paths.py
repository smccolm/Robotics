"""N wheel sweeps, thread phase, register engagement, tool access and animation audit."""

from concurrent.futures import ProcessPoolExecutor
import cadquery as cq
from wheel_motion import driver, ORDER, FPS, screw, spindle, loader, REPEAT, INSERT
from wheel_register import inner, outer, axle, lug, male, SEAT, START, LENGTH, LEAD
from wheel_process import HANDS, spin, roll, roller_sweep
from mecanum_cad import O, Z, tube
from design import OUT, table
import mecanum_cad as m
import mecanum as g


def audit():
    rows = []
    for tool, count, lead, limit, sign, path in [
        ("cross", 5, 0.4, 13, 1, screw),
        ("hex", 9, 0.45, 5, -1, spindle),
    ]:
        for i in range(count):
            seq = []
            for frame in range(INSERT * FPS):
                t = frame / FPS
                p = path(t, i)
                if not p.driving:
                    continue
                assert abs(p.z - p.degrees * lead / 360) < 1e-10 and p.clearance < 1e-10
                seq.append((frame, p))
            changes = [
                sign * (q.degrees - p.degrees) for (_, p), (_, q) in zip(seq, seq[1:])
            ]
            assert min(changes) > 0 and max(changes) < 45
            assert seq[0][1].turns < 0.11 and seq[-1][1].turns > limit - 0.11
            assert path(INSERT, i).degrees == 0 and path(INSERT, i).z == 0
            rows.append(
                [
                    tool,
                    i + 1,
                    seq[0][0],
                    seq[-1][0],
                    len(seq),
                    round(max(changes), 5),
                    sign * limit,
                    round(sign * limit * lead, 5),
                ]
            )
    table(
        OUT / "wheel-drivers.csv",
        "tool station start_frame last_frame engaged_frames max_deg_per_frame signed_turns signed_feed_mm".split(),
        rows,
    )


def options():
    import retainer as h

    # Hypothetical through-drilled ears. B70 sits on the existing end plane.
    # Rotate each nut within its circumscribed radius. Max radial projection is
    # over the full azimuth of each axial section. Tool withdrawal is on the bench.
    import numpy as np

    rows = []
    for tag, s, r in [
        ("end of existing pin", 16.55, 0.90),
        ("outer end of plug", 17.70, 0.89),
        ("N03 head", 17.56, 1.60),
        ("B70 steel", 17.70 + h.METAL, h.HEX / np.sqrt(3)),
        ("B70 collar", 17.70 + h.NUT, 1.34),
        ("M1.6 + 2 pitches", 17.70 + h.NUT + 2 * h.PITCH, 0.8),
    ]:
        phi = np.linspace(0, 2 * np.pi, 36001)
        radius = np.hypot(
            (s + r * np.cos(phi)) / np.sqrt(2), 24.8 + r * np.sin(phi)
        ).max()
        half = (s + r) / np.sqrt(2)
        rows.append(
            [
                tag,
                s,
                r,
                round(half, 5),
                round(15.31 - half, 5),
                round(radius, 5),
                round(30 - radius, 5),
            ]
        )
    table(
        OUT / "roller-options.csv",
        "feature axial_end_mm bound_radius_mm half_width_mm width_margin_mm max_radius_mm tread_margin_mm".split(),
        rows,
    )
    print(rows[-3:], flush=True)


def checks(hand):
    rows = []

    def test(op, obstacle, a, b, negative=False):
        box = a.BoundingBox()
        other = b.BoundingBox()
        gap = max(
            max(
                getattr(box, k + "min") - getattr(other, k + "max"),
                getattr(other, k + "min") - getattr(box, k + "max"),
            )
            for k in "xyz"
        )
        kind = "bounds"
        if gap < 1.0e-5:
            gap = a.distance(b)
            kind = "BRep"
        volume = abs(a.intersect(b).Volume()) if gap < 1e-5 else 0.0
        ok = (volume > 1e-5) == negative
        rows.append(
            [
                HANDS[hand],
                op,
                obstacle,
                kind,
                round(gap, 7),
                round(volume, 8),
                int(negative),
                int(ok),
            ]
        )
        if not ok:
            print("failed", rows[-1], flush=True)

    # No undercut on the socket or dog. The final insertion covers their full penetration.
    n1, n2 = inner().val(), outer().val()
    for z in (1.25, 0.75, 0.25, 0):
        test(f"register {z}", "lip and key", male().val(), n2.translate((0, 0, z)))
    test("wrong index", "72 degrees", male().val().rotate(O, Z, 72), n2, True)
    test("eccentric", "0.25 mm", male().val().translate((0.25, 0, 0)), n2, True)
    test("head swept", "eye", roll(tube(1.60, SEAT, 70), hand), lug(hand).val())
    test("shaft swept", "eye", roll(tube(0.90, 14.1, 70), hand), lug(hand).val())
    # Right-hand engagement is preserved on opposite-hand wheels.
    for turn in (5.0, 4.625, 3.25, 2.5, 1.75, 0.125, 0.0):
        moving = axle().rotate(O, Z, turn * 360).translate((0, 0, turn * LEAD))
        test("helix " + str(turn), "tapped ear", roll(moving, hand), lug(hand).val())
    test(
        "wrong lead",
        "half pitch",
        roll(axle().translate((0, 0, LEAD / 2)), hand),
        lug(hand).val(),
        True,
    )
    for is_hex, part in [(False, m.screw()), (True, axle())]:
        bit, mark = driver(is_hex)
        test("driver seat", "hex" if is_hex else "cross", bit.val(), part.val())
        test(
            "misaligned driver",
            "hex" if is_hex else "cross",
            bit.val().rotate(O, Z, 30),
            part.val(),
            True,
        )
    # Exact barrel surface and translational sweeps. Use the largest tool envelope
    # along each axial interval. The rotating stripe fits inside radius 3.60.
    ear = m.seat(hand, -1).val()
    eye = lug(hand).val()
    roller = roll(m.barrel(), hand)
    path = [
        ("barrel", roller),
        ("load", roller_sweep(hand)),
        ("start", roller.translate((0, 40, 0))),
        ("shaft", roll(tube(0.9, -16.55, 70), hand)),
        ("thread", roll(tube(1.25, START, 70), hand)),
        ("head", roll(tube(1.60, SEAT, 70), hand)),
        ("hex shaft", roll(tube(1.12, 20.85, 88), hand)),
        ("hex grip", roll(tube(3.60, 24, 100), hand)),
    ]
    obstacles = [("inner", n1), ("outer", n2)]
    for i in range(9):
        obstacles.append((f"inner lug {i}", spin(ear, i)))
        if i:
            for key, b in (
                ("eye", eye),
                ("roller", roller),
                ("axle", roll(axle(), hand)),
            ):
                obstacles.append((key + str(i), spin(b, i)))
    for key, a in path:
        for label, b in obstacles:
            test(key, label, a, b)
    test("barrel", "own eye", roller, eye)
    test("load", "own eye", roller_sweep(hand), eye)
    test("shaft", "own barrel", path[3][1], roller)
    test("thread", "own barrel", path[4][1], roller)
    for i, (x, y) in enumerate(g.positions()):
        for label, r, stop in [
            ("handle", 3.60, -18.0),
            ("bit", 1.87, -10.8),
            ("shank", 0.975, 0.0),
        ]:
            swept = tube(r, -90, stop).val().translate((x, y, 0))
            test(label + str(i), "inner", swept, n1)
            test(label + str(i), "inner lugs", swept, m.web(hand, -1).val())
    # Alternative B70 nuts at both ends would need access from both directions.
    # Report neighbouring geometry separately from the new shoulder-axle gates.
    alternatives = []
    for side in (-1, 1):
        socket = roll(
            tube(2.50, 17.75, 50, 1.61) if side > 0 else tube(2.50, -50, -17.75, 1.61), hand
        )
        for label, b in obstacles:
            if label == "inner lug 0":
                continue
            gap = socket.distance(b)
            volume = socket.intersect(b).Volume() if gap < 1.0e-5 else 0
            alternatives.append([side, label, round(gap, 6), round(volume, 7)])
        # New flat end on the through-drilled ear assumed. Check against its own stem too.
        # Remove the entire circumscribed hex cavity over the tool length.
        # This underestimates obstruction. Any common volume is in the wall.
        own = m.seat(hand,side,edge=.24).val()
        alternatives.append(
            [
                side,
                "own ear",
                round(socket.distance(own), 6),
                round(socket.intersect(own).Volume(), 7),
            ]
        )
    table(
        OUT / ("roller-nuts-" + HANDS[hand] + ".csv"),
        "end obstacle tool_gap_mm overlap_mm3".split(),
        alternatives,
    )
    print(HANDS[hand], len(rows), sum(not r[-1] for r in rows), flush=True)
    return rows


if __name__ == "__main__":
    audit()
    options()
    with ProcessPoolExecutor(2) as pool:
        rows = [r for batch in pool.map(checks, HANDS) for r in batch]
    table(
        OUT / "wheel-paths.csv",
        "hand motion obstacle method gap_mm intersection_mm3 negative_control pass".split(),
        rows,
    )
    assert all(r[-1] for r in rows)
