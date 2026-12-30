"""TB-P01 pairs in assembly mm. Route with the existing A* grid, then check against O meshes."""

import json
import numpy as np
from scipy.spatial import cKDTree
from scipy.ndimage import gaussian_filter1d
from scipy.interpolate import CubicSpline
from design import OUT, table
from thermal_board import LOCATIONS, row
from wire_grid import Routing, sample
from surface_check import index_mesh, collisions
from registered_fit import surfaces, FILES


HARNESS = OUT / "harness.json"
FILES_P = FILES[:2] + ["fabrication/integrated/integration.bin"]
R = 0.185  # two 0.16 mm insulated wires on 0.18 centres, small assembly allowance
TIP = 0.25
POINTS = [
    (64.37, -14.51, 49.95),
    (64.82, 14.68, 49.95),
    (-99.27, -21.865, 51.85),
    (-99.27, 23.135, 51.85),
    (-99.27, 0.635, 51.85),
]


def controls(i):
    p = np.array(POINTS[i])
    if i < 2:
        left = [
            p + [1.15, 0, 0],
            p + [2.3, 0, 0],
            p + [3.4, 0, 0.65],
            p + [4.2, 0, 1.8],
        ]
    else:
        left = [
            p + [1.15, 0, 0],
            p + [2.65, 0, -0.20],
            p + [3.8, 0, -1.02],
            p + [5.2, 0, -1.25],
            p + [6.8, 0, -1.25],
        ]
    q = np.array([85.08, 8 - row(i) - 0.55, 49.0])
    dx = [0, 0, 0, -1.35, -0.35][i]
    right = [q + [dx, 0, 3.25], q + [0.5 * dx, 0, 2.25], q + [0, 0, 1.65]]
    return np.array(left), np.array(right)


def generate():
    data = json.loads(HARNESS.read_bytes())
    router = Routing(data["parts"])
    for w in data["wires"]:
        router.reserve(sample(w["points"], 0.18), w["width"])
    for i in range(5):
        for p in controls(i):
            router.reserve(sample(p, 0.15), R)
    paths = []
    for i in range(5):
        a, b = controls(i)
        mid = router.connect(a[-1], b[0], 0.61)
        paths.append([i, mid])
        router.reserve(sample(mid, 0.18), R + 0.18)
    (OUT / "p-knots.json").write_text(
        json.dumps([p.round(4).tolist() for _, p in paths], indent=2, allow_nan=False)
        + "\n",
        encoding="utf-8",
        newline="\n",
    )


def route(i, mid):
    a, b = controls(i)
    # Dress each approach before the ten separate eyelets. Route TP3 above
    # W098 and TP4 under the rear star edge before turning towards the deck.
    if i == 4:
        mid[:, 0] -= 0.305 * np.exp(-(((mid[:, 0] + 82.35) / 2.5) ** 2))
    ends = [
        [[84.75, 6.37, 53.75]],
        [[84.70, 4.05, 53.05], [85.08, 4.12, 52.52]],
        [[85.45, 1.92, 53.55]],
        [[83.9, 0.54, 53.93], [85.08, 0.62, 52.0]],
        [[84.28, -2.70, 52.68], [84.98, -2.61, 52.6]],
    ]
    n = [3, 5, 3, 2, 2][i]
    last = b[-1]
    prev = last + [0.0, 0.0, 0.95]
    if i == 3:
        prev[1] += 0.32
    return smooth(np.vstack((a, mid[:-n], ends[i], prev, b[-1])))


def smooth(raw):
    raw = sample(raw, 0.10)
    soft = gaussian_filter1d(raw, 11, axis=0, mode="nearest")
    blend = np.clip((np.arange(len(raw)) - len(raw) + 81) / 33, 0, 1)[:, None]
    aft = gaussian_filter1d(raw, 17, axis=0, mode="nearest")
    soft += blend * (aft - soft)
    path = np.vstack((raw[0], soft[16:-21:6], raw[-1]))
    d = np.r_[0, np.linalg.norm(np.diff(path, axis=0), axis=1).cumsum()]
    fit = CubicSpline(d, path, bc_type=((1, [1.0, 0.0, 0.0]), (1, [0.0, 0.0, -1.0])))
    path = fit(np.linspace(0, d[-1], int(d[-1] / 0.18) + 1))
    return path


def leads(p, half_spacing=0.09):
    # Minimal twist of the bifilar axis. Work backwards from the two
    # plated holes, where the split must be parallel to the y axis.
    tangent = np.gradient(p, axis=0)
    tangent[0] = [1, 0, 0]
    tangent[-1] = [0, 0, -1]
    tangent /= np.linalg.norm(tangent, axis=1)[:, None]
    axis = np.empty_like(p)
    axis[-1] = [0, 1, 0]
    for i in range(len(axis) - 2, -1, -1):
        v = axis[i + 1]
        q = v - tangent[i] * v.dot(tangent[i])
        axis[i] = q / np.linalg.norm(q)
    for sign in (1, -1):
        lead = p + sign * half_spacing * axis
        t = np.linspace(0, 1, 30)[1:]
        fork = (
            np.c_[
                t * 0, sign * (0.55 - half_spacing) * (3 * t**2 - 2 * t**3), -1.65 * t
            ]
            + lead[-1]
        )
        yield np.vstack([lead, fork])


def radius(p):
    u, v = np.diff(p, axis=0)[:-1], np.diff(p, axis=0)[1:]
    return (
        np.linalg.norm(u, axis=1)
        * np.linalg.norm(v, axis=1)
        * np.linalg.norm(u + v, axis=1)
        / np.maximum(1e-13, 2 * np.linalg.norm(np.cross(u, v), axis=1))
    )


def channel(i, p):
    # The mesh check removes the two dummy outer knots used by K.
    points = np.vstack((p[0], p, p[-1]))
    return dict(
        name="TP" + str(i),
        start=LOCATIONS[i],
        end=f"J{i + 2}",
        points=points.tolist(),
        width=R,
    )


def fitted():
    return [
        route(i, np.array(p))
        for i, p in enumerate(json.loads((OUT / "p-knots.json").read_text()))
    ]


def sources():
    for name, p, a in surfaces(FILES_P, True):
        if not name.startswith("TMP102 "):
            yield name, p, a


def test(paths):
    data = json.loads(HARNESS.read_bytes())
    wires = [channel(i, p) for i, p in enumerate(paths)]
    index = index_mesh(source=sources)
    endpoints = []
    for i, center in enumerate(POINTS):
        tip = channel(i, np.array(center) + np.array([[-1.15, 0, 0], [1.15, 0, 0]]))
        tip.update(name=f"TP{i}-bead", width=TIP)
        endpoints.append(tip)
        for j, lead in enumerate(leads(paths[i])):
            obj = channel(i, lead[-30:])
            obj.update(name=f"TP{i}-tail{j}", width=0.080)
            endpoints.append(obj)
    checks = collisions(dict(wires=wires + endpoints, parts=data["parts"]), index)
    for i, p in enumerate(paths):
        q = sample(p, 0.025)
        tree = cKDTree(q)
        for w in data["wires"] + wires[:i]:
            b = np.array(w["points"])
            if (
                np.linalg.norm(
                    np.maximum(0, np.maximum(b.min(0) - p.max(0), p.min(0) - b.max(0)))
                )
                > 3
            ):
                continue
            dist, k = tree.query(sample(b, 0.025))
            j = dist.argmin()
            gap = dist[j] - w["width"] - R
            if gap < 1:
                checks.append(
                    [
                        f"TP{i}",
                        LOCATIONS[i],
                        f"J{i + 2}",
                        w["name"],
                        *np.round([gap, *q[k[j]]], 4),
                    ]
                )
        radii = radius(p)
        print("lead bends", min(radius(q).min() for q in leads(p)))
        print(
            i,
            "radius",
            round(radii.min(), 3),
            p[radii.argmin() + 1].round(2),
            "length",
            round(np.linalg.norm(np.diff(p, axis=0), axis=1).sum(), 1),
        )
    for w in endpoints:
        q = sample(w["points"][1:-1], 0.025)
        tree = cKDTree(q)
        for other in data["wires"] + wires + endpoints:
            if other["name"][:3] == w["name"][:3]:
                continue
            b = np.array(other["points"])
            if (
                np.linalg.norm(
                    np.maximum(0, np.maximum(b.min(0) - q.max(0), q.min(0) - b.max(0)))
                )
                > 3
            ):
                continue
            dist, k = tree.query(sample(b, 0.025))
            j = dist.argmin()
            gap = dist[j] - w["width"] - other["width"]
            if gap < 1:
                checks.append(
                    [
                        w["name"],
                        w["start"],
                        w["end"],
                        other["name"],
                        *np.round([gap, *q[k[j]]], 4),
                    ]
                )
    contact = [
        "Bridge QFN 1",
        "Bridge QFN 2",
        "R2851 silicon 1",
        "R2851 silicon 2",
        "R2849 silicon 1",
    ]
    clearance = []
    for line in checks:
        i = int(line[0][2])
        bond = line[3] == contact[i] and "-tail" not in line[0]
        line.append(int(bond))
        if not bond:
            clearance.append(line)
    table(
        OUT / "p-gaps.csv",
        "pair start end obstacle gap_mm x_mm y_mm z_mm bonded".split(),
        checks,
    )
    closest = min(clearance, key=lambda r: r[4])
    print("closest", closest)
    assert closest[4] >= 0.426 and min(x[4] for x in checks) > 0.08
    assert all(
        any(r[0] == f"TP{i}-bead" and r[-1] and r[4] <= 0.105 for r in checks)
        for i in range(5)
    )
    assert min(radius(p).min() for path in paths for p in leads(path)) > 0.90
    return checks


if __name__ == "__main__":
    import sys

    if "--solve" in sys.argv:
        generate()
    paths = fitted()
    test(paths)
