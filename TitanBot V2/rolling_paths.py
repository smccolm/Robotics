"""Revision O roller insertion and service from the issued STEP solids."""

from concurrent.futures import ProcessPoolExecutor
import cadquery as cq
from design import OUT, table
from rolling_cad import DEST, HANDS, B, D, SEAT, START, LEAD, bearing
from wheel_process import FOLDER, roll, spin, roller_sweep, PLUNGE
from wheel_motion import driver
from mecanum_cad import tube, O, Y, Z, barrel
from mecanum import positions


def load(tag):
    return cq.importers.importStep(str(DEST / (tag + ".step"))).val()


def check(hand, load=load, bearing_solid=None, *, thread_start=START, seat=SEAT, head_radius=1.60, bit_tip=16.58):
    name = HANDS[hand]
    rows = []

    def test(label, a, target, b, bad=False):
        u, v = a.BoundingBox(), b.BoundingBox()
        gap = max(
            max(
                getattr(u, k + "min") - getattr(v, k + "max"),
                getattr(v, k + "min") - getattr(u, k + "max"),
            )
            for k in "xyz"
        )
        method = "bounds"
        if gap < 1e-5:
            gap = a.distance(b)
            method = "surface"
        volume = abs(a.intersect(b).Volume()) if gap < 1e-5 else 0.0
        ok = volume > 1e-5 if bad else volume < 1e-6
        rows.append(
            [
                name,
                label,
                target,
                method,
                round(gap, 8),
                round(volume, 9),
                int(bad),
                int(ok),
            ]
        )
        if not ok:
            print("failed", rows[-1], flush=True)

    a, b = [load(tag + "-" + name) for tag in ("O01", "O02")]
    shaft, core, tread = [load(tag) for tag in ("O03", "O04", "O05")]
    race = bearing_solid if bearing_solid is not None else bearing().val()
    rings = [race.translate((0, 0, i * B)) for i in (-1, 1)]
    test("overmould", core, "tread", tread)
    for side, ring in zip((-1, 1), rings):
        # Complete straight approach of the ring, plus an annular press
        # tool touching the exposed outer race only. Tool is withdrawn first.
        feed = tube(2.50, 11.40, 45, 1.0)
        press = tube(2.45, 13.90, 52, 2.30)
        for action, p in (("bearing", feed), ("outer pusher", press)):
            shape = p.val() if side > 0 else p.val().rotate(O, Y, 180)
            for tag, obj in (("O04", core), ("O05", tread)):
                test(action + str(side), shape, tag, obj)
        test(
            "bearing overtravel",
            ring.translate((0, 0, -0.10 * side)),
            "O04",
            core,
            True,
        )
        test("pin offset", shaft.translate((0.015, 0, 0)), "bearing", ring, True)

    group = cq.Compound.makeCompound([core, tread, *rings])
    pin_path = tube(D / 2, -16.55, 75).val()
    test("smooth shaft", pin_path, "roller", group)
    # The old full barrel covers the new core, tread and two rings,
    # including their central bore. Use this solid to bound the radial feed.
    solid = barrel().union(tube(1.25, -13.9, 13.9)).val()
    assert abs(group.cut(solid).Volume()) < 1e-6

    def mount(p):
        return p.rotate(O, Y, 45 * hand).translate((0, 24.8, 0))

    tool = driver(True, bit_tip)[0].val()
    test("hex", tool, "O03", shaft)
    test("hex skew", tool.rotate(O, Z, 30), "O03", shaft, True)
    # Use a local section of the reimported rim for the thread samples.
    eye = b.intersect(roll(tube(2.50, 13.95, 17.8), hand))
    for turn in (5, 4.625, 3.25, 2.5, 1.75, 0.125, 0):
        moving = shaft.rotate(O, Z, 360 * turn).translate((0, 0, LEAD * turn))
        test("drive " + str(turn), mount(moving), "O02 tapped ear", eye)
    test(
        "phase error",
        mount(shaft.translate((0, 0, LEAD / 2))),
        "O02 tapped ear",
        eye,
        True,
    )
    bolt = cq.importers.importStep(str(FOLDER / "L08-screw.step")).val()
    bolts = cq.Compound.makeCompound(
        [bolt.translate((x, y, 0)) for x, y in positions()]
    )
    installed = mount(solid)
    neighbours = [(f"roller {i + 1}", spin(installed, i)) for i in range(1, 9)] + [
        (f"O03 {i + 1}", spin(mount(shaft), i)) for i in range(1, 9)
    ]
    for op, p in [
        ("load start", installed.translate((0, PLUNGE, 0))),
        ("load bridge", roller_sweep(hand)),
        ("load end", installed),
        ("shaft", mount(pin_path)),
        ("thread", roll(tube(1.25, thread_start, 75), hand)),
        ("head", roll(tube(head_radius, seat, 75), hand)),
        ("hex shank", roll(tube(1.12, 20.85, 88), hand)),
        ("hex grip", roll(tube(3.60, 24, 100), hand)),
    ]:
        for label, part in [("O01", a), ("O02", b), ("L08", bolts), *neighbours]:
            if op == "thread" and label == "O02":
                continue  # addressed by phase check
            test(op, p, label, part)
    for side in (-1, 1):
        shifted = mount(group.translate((0, 0, 0.08 * side)))
        for label, part in [("O01", a), ("O02", b), ("O03", mount(shaft)), *neighbours]:
            test("float " + str(side), shifted, label, part)
        test(
            "excess float",
            mount(group.translate((0, 0, 0.10 * side))),
            "land",
            a if side < 0 else b,
            True,
        )
    print(name, len(rows), sum(r[-2] for r in rows), flush=True)
    return rows


if __name__ == "__main__":
    with ProcessPoolExecutor(2) as pool:
        rows = [r for batch in pool.map(check, HANDS) for r in batch]
    table(
        OUT / "rolling-paths.csv",
        "hand operation obstacle method gap_mm overlap_mm3 fault pass".split(),
        rows,
    )
    assert all(r[-1] for r in rows)
