"""Q01. Route secondary probes separately to a second ADC in the same plane."""

import json
import numpy as np
from scipy.spatial import cKDTree
from design import OUT, table
import thermal_route as base
from thermal_board import row
from wire_grid import Routing, sample
from surface_check import index_mesh, collisions

# Independent bond centers, mm. The two bridge backups are 223Fµ3122.
DY = (1.35, -1.30, 1.55, -1.55, -1.55)
POINTS = [
    (p[0], round(p[1] + dy, 3), round(p[2] - (0.1 if i < 2 else 0), 3))
    for i, (p, dy) in enumerate(zip(base.POINTS, DY))
]
KNOTS = OUT / "q-knots.json"


def tip(i):
    return (0.9, 0.15) if i < 2 else (1.15, 0.25)


def width(i):
    return 0.06 if i < 2 else 0.08


def paths(i, mid):
    left, right = controls(i)
    last = right[-1]
    raw = np.vstack((left, mid[:-2], right[:1], last + [0, 0, 1.25], last))
    return base.smooth(raw)


def controls(i):
    start = np.array(POINTS[i])
    front = [start + [tip(i)[0], 0, 0]]
    if i < 2:
        front.extend(start + p for p in [[1.95, 0, 0], [2.95, 0, 0.78], [3.9, 0, 2.12]])
    else:
        front.extend(
            start + p
            for p in [
                [2.64, 0, -0.2],
                [3.85, 0, -1.0],
                [5.2, 0, -1.25],
                [6.8, 0, -1.25],
            ]
        )
    target = np.array([101.08, 8 - row(i) - 0.55, 49.0])
    return np.array(front), np.array(
        [target + [0, 0, 4.15], target + [0, 0, 2.5], target + [0, 0, 1.65]]
    )


def secondary(i, path):
    return base.leads(path, width(i) + 0.01)


def generate():
    data = json.loads(base.HARNESS.read_bytes())
    router = Routing([*data["parts"], dict(at=[100, 0, 48.11], size=[32, 16, 4.22])])
    for w in data["wires"] + json.loads((OUT / "p-kit.json").read_bytes())["wires"]:
        router.reserve(sample(w["points"], 0.16), w["width"])
    for i in range(5):
        for p in controls(i):
            router.reserve(sample(p, 0.12), 0.18)
    midpoints = [None] * 5
    for i in [4, 2, 3, 0, 1]:
        a, b = controls(i)
        p = router.connect(a[-1], b[0], 0.65)
        print(i, len(p), flush=True)
        router.reserve(sample(p, 0.16), 0.32)
        midpoints[i] = p.round(4).tolist()
    KNOTS.write_text(
        json.dumps(midpoints, indent=2) + "\n", encoding="utf-8", newline="\n"
    )


def fitted():
    return [paths(i, np.array(a)) for i, a in enumerate(json.loads(KNOTS.read_bytes()))]


def check():
    data = json.loads(base.HARNESS.read_bytes())
    wires = []
    for i, p in enumerate(fitted()):

        def add(name, points, r):
            w = base.channel(i, points)
            w.update(name=f"B{i}" + name, width=r, end=f"J{i + 7}")
            wires.append(w)

        a, r = tip(i)
        add("-tip", np.array(POINTS[i]) + [[-a, 0, 0], [a, 0, 0]], r)
        for j, lead in enumerate(secondary(i, p)):
            bends = base.radius(lead)
            print(
                i, j, "bend", bends.min().round(4), lead[1 + np.argmin(bends)].round(3)
            )
            add("ab"[j], lead, width(i))
    index = index_mesh(source=base.sources)
    checks = collisions(dict(wires=wires, parts=data["parts"]), index)
    others = data["wires"] + json.loads((OUT / "p-kit.json").read_bytes())["wires"]
    for w in wires:
        p = sample(w["points"], 0.025)
        tree = cKDTree(p)
        for other in others:
            if other["name"].startswith(w["name"][:2]):
                continue
            b = np.array(other["points"])
            if (
                np.linalg.norm(
                    np.maximum(0, np.maximum(b.min(0) - p.max(0), p.min(0) - b.max(0)))
                )
                > 3
            ):
                continue
            dist, k = tree.query(sample(b, 0.025))
            j = np.argmin(dist)
            gap = dist[j] - w["width"] - other["width"]
            if gap < 1:
                checks.append(
                    [
                        w["name"],
                        w["start"],
                        w["end"],
                        other["name"],
                        *np.round([gap, *p[k[j]]], 4),
                    ]
                )
        others.append(w)
    contact = [
        "Bridge QFN 1",
        "Bridge QFN 2",
        "R2851 silicon 1",
        "R2851 silicon 2",
        "R2849 silicon 1",
    ]
    free = []
    for line in checks:
        i = int(line[0][1])
        bonded = line[3] == contact[i]
        line.append(int(bonded))
        if not bonded:
            free.append(line)
    table(
        OUT / "q-gaps.csv",
        "lead start end obstacle gap_mm x_mm y_mm z_mm bonded".split(),
        checks,
    )
    for r in sorted(free, key=lambda r: r[4])[:14]:
        print(r[0], r[3], *map(float, r[4:8]))
    assert min(r[4] for r in free) >= 0.426 and min(r[4] for r in checks) > 0.08
    assert all(
        any(r[0] == f"B{i}-tip" and r[-1] and r[4] <= 0.105 for r in checks)
        for i in range(5)
    )
    assert (
        min(
            base.radius(q).min()
            for i, p in enumerate(fitted())
            for q in secondary(i, p)
        )
        > 0.90
    )


if __name__ == "__main__":
    import sys

    if "--solve" in sys.argv:
        generate()
    check()
