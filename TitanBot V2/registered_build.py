"""Build revision N at chassis datums, and check every installed screw axle."""

import cadquery as cq
import mechanics as m
from wheel_process import HANDS, spin, roll
from wheel_register import axle
from design import ROOT, OUT, table

DEST = ROOT / "fabrication/registered"


def installed(a):
    rows = []
    for label, hand in [("FL", -1), ("FR", 1), ("RL", 1), ("RR", -1)]:
        loc = next(
            loc for name, obj, loc, *_ in a.items if name == "Hub " + label + " 1"
        )
        side = 1 if label.endswith("L") else -1
        pins = [
            (obj.moved(t), int(name.split()[-1]) - 1)
            for name, obj, t, *_ in a.items
            if name.startswith("Wheel pin " + label + " ")
        ]
        for actual, i in pins:
            station = (i * side) % 9
            nominal = spin(roll(axle(), hand), station).moved(loc)
            # Compare the vertices of the socket, head, thread and journal against
            # the installed wheel datum, including clocking about the journal.
            error = max(
                (u.Center() - v.Center()).Length
                for u, v in zip(actual.Vertices(), nominal.Vertices(), strict=True)
            )
            b = actual.BoundingBox()
            edge = side * (b.ymax if side > 0 else b.ymin)
            rows.append(
                [
                    label,
                    HANDS[hand],
                    i + 1,
                    station + 1,
                    round(edge, 5),
                    round(error, 8),
                ]
            )
            assert error < 1e-5, rows[-1]
    assert len(rows) == 36
    table(
        OUT / "keyed-installed.csv",
        "wheel hand instance local_station head_abs_y_mm max_vertex_error_mm".split(),
        rows,
    )


def build():
    DEST.mkdir(exist_ok=True)
    a = m.build(seated=True, keyed=True)
    print("Assembled", len(a.items), flush=True)
    installed(a)
    overlay = m.Assembly()
    overlay.keyed = True
    overlay.items = [
        q
        for q in a.items
        if q[0].startswith(("Hub ", "Rim ", "Wheel pin ", "Wheel screw ", "Monitor "))
    ]
    m.export(overlay, target=DEST / "integration.bin")
    full = cq.Assembly(name="Titan_V2_N")
    for name, p, loc, finish, *_ in a.items:
        full.add(p, name=name.replace(" ", "_"), loc=loc, color=cq.Color(m.C[finish]))
    target = DEST / "Titan-V2-N.step"
    full.export(str(target))
    print("Exported", target.stat().st_size, flush=True)
    result = m.inspect(a, seated=True, keyed=True)
    print("Clashes", result["clashes"], flush=True)
    assert not result["clashes"]
    shape = cq.importers.importStep(str(target)).val()
    count = sum(len(p.Solids()) for _, p, *_ in a.items)
    print("Round trip", len(shape.Solids()), count, flush=True)
    assert len(shape.Solids()) == count and shape.isValid()


if __name__ == "__main__":
    build()
