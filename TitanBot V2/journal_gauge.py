"""Jig check for the assembled N wheel before fitting any rollers."""

import cadquery as cq
from hashlib import sha256
from design import OUT, save, table
from mecanum_cad import tube
from wheel_process import FOLDER, HANDS, spin, roll
from wheel_register import SEAT
from mecanum import positions

TOOL = FOLDER / "N04-mandrel.step"
END = SEAT - 33.55
RADIUS = 0.910


def blank(radius=RADIUS):
    shaft = tube(radius, END, SEAT).faces("<Z").edges().chamfer(0.05)
    stop = tube(1.59, SEAT, 17.56)
    neck = tube(1.10, 17.56, 24)
    handle = tube(3.10, 24, 35).edges("%Circle").fillet(0.35)
    return shaft.union(stop).union(neck).union(handle)


def envelope(radius=RADIUS):
    # Swept from the outboard side to the shoulder. Bound the chamfer and
    # grip radii by full cylinders. The shank also passes through the thread.
    return tube(radius, END, SEAT).union(tube(1.59, SEAT, 24)).union(tube(3.10, 24, 90))


def audit(rolling=False):
    folder, names, toolfile, radius, prefix = (
        FOLDER,
        ("N01", "N02"),
        TOOL,
        RADIUS,
        "journal",
    )
    if rolling:
        from rolling_cad import DEST

        folder, names, toolfile, radius, prefix = (
            DEST,
            ("O01", "O02"),
            DEST / "O06-mandrel.step",
            1.008,
            "rolling",
        )
    tool = blank(radius)
    cq.exporters.export(tool, str(toolfile))
    checked = cq.importers.importStep(str(toolfile)).val()
    assert checked.isValid() and len(checked.Solids()) == 1
    assert abs(checked.Volume() - tool.val().Volume()) < 1e-5
    path = envelope(radius)
    assert checked.cut(path.val()).Volume() < 1e-6
    rows = []

    def record(hand, i, against, shape, obstacle, negative=False):
        common = shape.intersect(obstacle).Volume()
        rows.append([HANDS[hand], i + 1, against, int(negative), round(common, 9)])
        assert common > 1e-4 if negative else abs(common) < 1e-6, rows[-1]

    bolt = cq.importers.importStep(str(FOLDER / "L08-screw.step")).val()
    bolts = cq.Compound.makeCompound(
        [bolt.translate((x, y, 0)) for x, y in positions()]
    )
    for hand, label in HANDS.items():
        a, b = [
            cq.importers.importStep(str(folder / (tag + "-" + label + ".step"))).val()
            for tag in names
        ]
        for i in range(9):
            sweep = spin(roll(path, hand), i)
            for name, part in ((names[0], a), (names[1], b), ("L08 set", bolts)):
                record(hand, i, name, sweep, part)
        record(
            hand, 0, "offset 40 um", roll(tool.translate((0.04, 0, 0)), hand), a, True
        )
        record(
            hand,
            0,
            "overlength 0.2 mm",
            roll(tool.translate((0, 0, -0.2)), hand),
            a,
            True,
        )
        print(label, len(rows), flush=True)
    table(
        OUT / (prefix + "-gauge.csv"),
        "hand station obstacle fault overlap_mm3".split(),
        rows,
    )
    save(
        prefix + "-gauge.json",
        dict(
            sha256=sha256(toolfile.read_bytes()).hexdigest(),
            checks=len(rows),
            faults=sum(r[3] for r in rows),
            diameter_mm=2 * radius,
            stop_mm=SEAT - END,
            bottom_allowance_mm=round(16.89 + END, 4),
        ),
    )


if __name__ == "__main__":
    import sys

    audit("--rolling" in sys.argv)
