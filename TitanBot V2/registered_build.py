"""Build revision N or O at chassis datums, and check every installed screw axle."""

import cadquery as cq
import mechanics as m
from wheel_process import HANDS, spin, roll
from wheel_register import axle
from design import ROOT, OUT, table

DEST = ROOT / "fabrication/registered"


def installed(a, rolling=False):
    journal = axle
    if rolling:
        from rolling_cad import pin as journal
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
            nominal = spin(roll(journal(), hand), station).moved(loc)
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
        OUT / ("o-installed.csv" if rolling else "keyed-installed.csv"),
        "wheel hand instance local_station head_abs_y_mm max_vertex_error_mm".split(),
        rows,
    )


def build(rolling=False):
    dest = ROOT / "fabrication/integrated" if rolling else DEST
    rev = "O" if rolling else "N"
    dest.mkdir(exist_ok=True)
    a = m.build(seated=True, keyed=True, rolling=rolling)
    print("Assembled", len(a.items), flush=True)
    installed(a, rolling)
    if rolling:
        cartridges(a)
    overlay = m.Assembly()
    overlay.keyed = True
    overlay.items = [
        q
        for q in a.items
        if q[0].startswith(("Hub ", "Rim ", "Wheel pin ", "Wheel screw ", "Monitor "))
        or (
            rolling
            and q[0].startswith(
                ("Roller ", "Core ", "Blind bearing ", "Outer bearing ", "Axle cup ")
            )
        )
    ]
    m.export(overlay, target=dest / "integration.bin")
    full = cq.Assembly(name="Titan_V2_" + rev)
    for name, p, loc, finish, *_ in a.items:
        full.add(p, name=name.replace(" ", "_"), loc=loc, color=cq.Color(m.C[finish]))
    target = dest / f"Titan-V2-{rev}.step"
    full.export(str(target))
    print("Exported", target.stat().st_size, flush=True)
    result = m.inspect(a, seated=True, keyed=True)
    print("Clashes", result["clashes"], flush=True)
    assert not result["clashes"]
    shape = cq.importers.importStep(str(target)).val()
    count = sum(len(p.Solids()) for _, p, *_ in a.items)
    print("Round trip", len(shape.Solids()), count, flush=True)
    assert len(shape.Solids()) == count and shape.isValid()
    if rolling:
        from hashlib import sha256
        from design import save

        save(
            "o-roundtrip.json",
            dict(
                solids=count,
                items=len(a.items),
                valid=True,
                assembly_sha256=sha256(target.read_bytes()).hexdigest(),
                overlay_sha256=sha256(
                    (dest / "integration.bin").read_bytes()
                ).hexdigest(),
            ),
        )


def cartridges(a):
    from rolling_cad import pieces
    from mecanum_cad import O, Y
    import mecanum as g

    refs = {tag: p for tag, p, _ in pieces()}
    tags = {
        "Core": "O04",
        "Roller": "O05",
        "Blind bearing": "B74A",
        "Outer bearing": "B74B",
    }
    rows = []
    for label, hand in zip(g.LABELS, g.HAND):
        loc = next(t for name, _, t, *_ in a.items if name == "Hub " + label + " 1")
        for name, obj, t, _, layer, _ in a.items:
            kind, _, n = name.rpartition(" ")
            if layer != label or kind[:-3] not in tags:
                continue
            tag = tags[kind[:-3]]
            station = ((int(n) - 1) * (1 if label.endswith("L") else -1)) % 9
            ref = refs[tag].rotate(O, Y, 45 * hand).translate((0, 24.8, 0))
            ref = spin(ref, station).moved(loc)
            s = obj.moved(t)
            error = max(
                (x.Center() - y.Center()).Length
                for x, y in zip(s.Vertices(), ref.Vertices(), strict=True)
            )
            rows.append([label, station + 1, tag, round(error, 8)])
            assert error < 1e-5, rows[-1]
    assert len(set(tuple(r[:3]) for r in rows)) == 144
    table(
        OUT / "o-cartridges.csv", "wheel station part max_vertex_error_mm".split(), rows
    )


if __name__ == "__main__":
    import sys

    build("--rolling" in sys.argv)
