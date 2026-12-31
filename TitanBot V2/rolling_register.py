"""Inspect the keyed joint and rim drive on both exported O wheel hands."""

from concurrent.futures import ProcessPoolExecutor
from math import pi
import cadquery as cq
from design import OUT, table
from mecanum import LAND, positions
from mecanum_cad import O, Z, tube
from rolling_cad import HANDS
from rolling_paths import load
from wheel_motion import driver, screw, ORDER
from wheel_process import FOLDER


def check(hand, load=load):
    name = HANDS[hand]
    a, b = load("O01-" + name), load("O02-" + name)
    bolt = cq.importers.importStep(str(FOLDER / "L08-screw.step")).val()
    rows = []

    def compare(op, station, pose, first, second, expected=0.0):
        common = abs(first.intersect(second).Volume())
        ok = common > 1e-5 if expected is None else abs(common - expected) < 1e-6
        rows.append(
            [
                name,
                op,
                station,
                pose,
                round(common, 8),
                round(expected, 8) if expected is not None else "",
                int(expected is None),
                int(ok),
            ]
        )
        if not ok:
            print("Failed", rows[-1], flush=True)

    # Isolate the actual projecting annulus. The rest of the wheel can
    # interfere at a wrong index and obscure whether the key worked.
    lip = a.intersect(tube(19, 0, 1.12, 16.30).val())
    pocket = b.intersect(tube(19.2, 0, 1.35, 16.0).val())
    for depth in (1.25, 0.75, 0.25, 0.0):
        compare("register", 0, depth, lip, pocket.translate((0, 0, depth)))
    for angle in (72, 144, 216, 288):
        compare("wrong index", 0, angle, lip.rotate(O, Z, angle), pocket, None)
    compare("pilot offset", 0, 0.25, lip.translate((0.25, 0, 0)), pocket, None)
    bit = driver(False)[0].val()
    compare("cross fit", 0, 0, bit, bolt)
    compare("cross misaligned", 0, 30, bit.rotate(O, Z, 30), bolt, None)
    for station, (x, y) in enumerate(positions(), 1):
        # Require both bosses to fill the whole witness annulus to the
        # split plane. A nominally collision-free joint could still have a gap.
        for side, part in ((-1, a), (1, b)):
            gauge = (
                tube(2.15, min(0, side * 0.05), max(0, side * 0.05), 1.30)
                .val()
                .translate((x, y, 0))
            )
            compare(
                "boss face", station, side, gauge, part, pi * (2.15**2 - 1.30**2) * 0.05
            )
        for op, r, z in (
            ("grip", 3.60, -18.0),
            ("head", 1.87, -LAND),
            ("thread passage", 1.0, 0.0),
        ):
            compare(op, station, z, tube(r, -95, z).val().translate((x, y, 0)), a)
        # Compare the film's actual right-hand motion with each tapped
        # socket in the issued part. Crop away the remote lobes for speed.
        thread = b.intersect(tube(1.5, -0.01, 5.3).val().translate((x, y, 0)))
        start = 7 + ORDER.index(station - 1) * 5.8 + 1.05
        for turns in (0.0, 0.25, 3.5, 8.125, 12.75, 13.0):
            pose = screw(start + 4.25 * turns / 13, station - 1)
            assert abs(pose.z - (turns - 13) * 0.40) < 1e-8 and pose.clearance < 1e-8
            compare(
                "rim drive",
                station,
                turns,
                bolt.rotate(O, Z, pose.degrees).translate((x, y, pose.z)),
                thread,
            )
        compare(
            "no rotation", station, -0.20, bolt.translate((x, y, -0.20)), thread, None
        )
    print(name, len(rows), sum(1 - r[-1] for r in rows), flush=True)
    return rows


if __name__ == "__main__":
    with ProcessPoolExecutor(2) as pool:
        rows = [r for group in pool.map(check, HANDS) for r in group]
    table(
        OUT / "o-register.csv",
        "hand operation station pose common_mm3 required_mm3 fault pass".split(),
        rows,
    )
    assert all(r[-1] for r in rows)
