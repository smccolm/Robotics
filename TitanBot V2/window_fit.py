"""Check TB-U01 against O, K and Q in the same installed coordinate system."""

import csv
import json
import hashlib
import numpy as np
from vtkmodules.vtkCommonCore import reference

from design import ROOT, OUT, table, save
from registered_fit import FILES, surfaces
from window_board import variant, option
from surface_check import index_mesh
from wire_grid import meshes, sample

INPUTS = [
    ROOT / f
    for f in (
        *FILES[:2],
        "fabrication/integrated/integration.bin",
        "results/harness.json",
        "results/q-kit.json",
        "fabrication/window/window.bin",
    )
]


def box(center, size):
    return np.array(center) + np.array([[-0.5], [0.5]]) * np.array(size)


def limits(points):
    return np.array([points.min(0), points.max(0)])


def compare(bounds, old):
    clear = []
    seat = []
    for name, part in bounds.items():
        for label, other in old.items():
            sep = np.maximum(part[0] - other[1], other[0] - part[1])
            if sep.max() > 3:
                continue
            if name.startswith(("U01 film ", "W01 film ", "X01 film ", "Z01 film ", "AA01 film ")) and label == "Bridge 1":
                assert abs(sep.max()) < 1e-5
                seat.append(name)
                continue
            clear.append(
                [name, label, round(float(np.linalg.norm(np.maximum(sep, 0))), 5)]
            )
    assert len(seat) == 2
    return sorted(clear, key=lambda a: a[2])


def endpoint_map(bleed=False):
    directory, _, _ = variant(bleed)
    with (directory / "ports.csv").open() as f:
        return {
            r["endpoint"]: (
                r["ref"] + "." + r["pin"],
                [float(r[t + "_mm"]) for t in "XYZ"],
            )
            for r in csv.DictReader(f)
        }


def exits(data, bounds, ports, fixtures, prefix="U01 ", bias=None):
    # The swept jacket begins at the face, not one radius behind it.
    # Check the straight mating lengths with enclosing boxes, independently
    # of the tessellation used for the free cable. Only exempt the actual seat.
    rows = []

    def sweep(wire, key, points, radius, seat):
        segment = limits(np.array(points))
        segment += np.array([[-1], [1]]) * radius
        distances = []
        for label, part in bounds.items():
            if label in seat:
                continue
            sep = np.maximum(part[0] - segment[1], segment[0] - part[1])
            distances.append((float(np.linalg.norm(np.maximum(sep, 0))), label))
        gap, name = min(distances)
        rows.append([wire, key, name, round(gap, 5), radius])

    for wire in data:
        for key, pts in (("start", wire["points"]), ("end", wire["points"][::-1])):
            endpoint = wire[key]
            if endpoint not in ports:
                continue
            ref, p = ports[endpoint]
            normal = (-1, 0, 0) if ref.startswith("J3.") else (0, 0, 1)
            np.testing.assert_allclose(
                pts[:2], [p, p + 2 * np.array(normal)], atol=1e-5
            )
            if ref.startswith("J3."):
                seat = {prefix + "J3 1"}
                assert wire["width"] + 0.4 <= 1.21
            elif ref.startswith(("J1.", "J7.")):
                seat = {prefix + "land " + ref + " 1", prefix + "laminate 1"}
                assert wire["width"] + 0.4 <= 0.85
            else:
                seat = {prefix + "contact " + ref + " 1"}
            sweep(wire["name"], endpoint, pts[:2], wire["width"], seat)
    # Enclose all of the proposed J2 bend from the +Y end of the axial
    # pull-up through its bend allowance to the land. No wire number in K.
    low, high = fixtures["fixture OE 10k"]
    start = (low + high) * 0.5
    start[1] = high[1]
    _, land = ports["R_OE.2"]
    sweep(
        "B31",
        "R_OE.2",
        bias["paths"][1] if bias else [start, [start[0], 30.5, start[2]], land],
        0.251 if bias else 0.25,
        {prefix + "laminate 1", prefix + "land J2.1 1"},
    )
    assert sorted(p[1] for p in rows) == sorted(ports)
    return sorted(rows, key=lambda p: p[3])


def clearance(data, parts, ports):
    loc, names, ends = index_mesh(source=lambda: parts)
    rows = []
    for w in data:
        knots = w["points"]
        ends_at = [
            (key, knots[i]) for key, i in (("start", 0), ("end", -1)) if w[key] in ports
        ]
        if ends_at:
            for key, q in ends_at:
                np.testing.assert_allclose(q, ports[w[key]][1], atol=1e-5)
                # Remove only the mating lead-out at U. Check all other
                # segments including the far terminal and the first bend.
                knots = knots[1:] if key == "start" else knots[:-1]
        path = sample(knots, 0.025)
        # Use an AABB lower bound for the far portions only.
        delta = np.maximum(0, np.abs(path - [61, 0, 57.5]) - [12.7, 31.115, 11.5])
        lo = np.linalg.norm(delta, axis=1) - w["width"]
        near = path[lo < 3]
        if not len(near):
            rows.append(
                [
                    w["name"],
                    "outside 3 mm",
                    round(float(lo.min()), 5),
                    *path[lo.argmin()].round(5),
                ]
            )
            continue
        point = [0.0, 0.0, 0.0]
        cid, sid, d = reference(0), reference(0), reference(0.0)
        best = [w["name"], "outside 3 mm", 3.0, *path[lo.argmin()].round(5)]
        for xyz in near:
            loc.FindClosestPoint(xyz, point, cid, sid, d)
            gap = float(d) ** 0.5 - w["width"]
            if gap < best[2]:
                best = [
                    w["name"],
                    names[np.searchsorted(ends, int(cid), side="right")],
                    round(gap, 6),
                    *xyz.round(5),
                ]
        rows.append(best)
    return sorted(rows, key=lambda r: r[2])


def check(bleed=False):
    inputs = list(INPUTS)
    directory, _, rev = variant(bleed)
    prefix, tag = rev + " ", rev[:-2].lower()
    inputs[-1] = ROOT / "fabrication" / directory.name / (directory.name + ".bin")
    harness, kit = [json.loads(f.read_bytes()) for f in inputs[3:5]]
    if bleed in ("loop","edge"):
        from loop_fit import revision
        harness = revision()
        inputs.extend((OUT/"z-leads.json", OUT/"y-leads.json"))
    current = list(meshes(inputs[5]))
    bounds = {name: limits(p) for name, p, _ in current}
    rigid = {
        n: limits(p)
        for n, p, _ in surfaces(
            [*FILES[:2], "fabrication/integrated/integration.bin"], True
        )
        if not n.startswith(("PCA", "Driver bond ", "TMP102 "))
    }
    for obj in harness["parts"] + kit["parts"]:
        rigid["fixture " + obj["name"]] = box(obj["at"], obj["size"])
    cables = harness["wires"] + kit["wires"]
    bias = None
    if bleed:
        from bleed_bias import verify, STEP
        bias = verify(harness, cables, rigid, bounds, tag)
        inputs.extend([STEP, OUT / (tag + "-bias.json")])
    gaps = compare(bounds, rigid)
    ports = endpoint_map(bleed)
    # A mating contact must land at the surface of the matching component.
    for key, (pin, p) in ports.items():
        if pin.startswith("J3."):
            name = prefix + "J3 1"
        elif pin[:2] in ("J1", "J2", "J7"):
            name = prefix + "land " + pin + " 1"
        else:
            name = prefix + "contact " + pin + " 1"
        low, high = bounds[name]
        if pin.startswith("J3."):
            assert abs(low[0] - p[0]) < 1e-4
            assert (
                abs(bounds[prefix + "J3 post " + pin[-1] + " 1"][:, 1].mean() - p[1]) < 1e-4
            )
        else:
            np.testing.assert_allclose(
                [*(low + high)[:2] * 0.5, high[2]], p, atol=0.0001, rtol=0
            )
    starts = exits(cables, bounds, ports, rigid, prefix, bias)
    print("Exits", starts[:2], flush=True)
    table(
        OUT / (tag + "-exits.csv"), "wire endpoint obstacle gap_mm radius_mm".split(), starts
    )
    assert starts[0][3] >= 0.40
    rows = clearance(cables, current, ports)
    print("bodies", gaps[:4], "cables", rows[:3], flush=True)
    table(OUT / (tag + "-jackets.csv"), "wire obstacle gap_mm x_mm y_mm z_mm".split(), rows)
    table(OUT / (tag + "-body.csv"), "feature object gap_mm".split(), gaps)
    save(
        tag + "-fit.json",
        dict(
            assets={
                str(f.relative_to(ROOT).as_posix()): hashlib.sha256(
                    f.read_bytes()
                ).hexdigest()
                for f in inputs
            },
            parts=len(bounds),
            obstacles=len(rigid),
            contacts=len(ports),
            wires=len(rows),
            closest=rows[0],
            exit_gap=starts[0],
            rigid=gaps[0],
            lower_mm=round(rows[0][2] - 0.01251, 6),
        ),
    )
    assert gaps[0][2] > 0
    assert rows[0][2] >= 0.41251


if __name__ == "__main__":
    import sys
    check(option(sys.argv))
