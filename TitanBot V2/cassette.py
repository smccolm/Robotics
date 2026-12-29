"""Conductor routing for the converter cassette. Distances in mm, resistance in ohms."""

import math
from functools import lru_cache
from itertools import combinations

from design import ROOT, save, table

# Alpha 3051, 7/30 tinned Cu. B44. Tinned conductor and maximum jacket radii.
JACKET = 0.064 * 25.4 / 2
WIRE = 0.030 * 25.4 / 2
DCR = 16.2 / 304800
POLY = 0.00393
STATIONS = (("logic", 2851, -22.5), ("motor", 2849, 0), ("servo", 2851, 22.5))
LENGTH = {2849: 17.78, 2851: 20.32}
PINS = ("EN", "VIN", "GND", "GND", "VOUT")


def world(code, cy, u, v):
    return round(-98 + LENGTH[code] / 2 - v, 5), round(cy + u - 8.89, 5)


def shape(a, b):
    # Cubic smoothstep in y,z vs x. Max curvature at the ends <= 6*rise/run².
    x, y, z = a
    dx, dy, dz = [v - u for u, v in zip(a, b)]
    rise = math.hypot(dy, dz)
    radius = dx**2 / (6 * rise) if rise else 1e6
    pts = []
    for i in range(math.ceil(dx) + 1):
        t = i / math.ceil(dx)
        g = t * t * (3 - 2 * t)
        pts.append((x + t * dx, y + dy * g, z + dz * g))
    return pts, radius


@lru_cache(None)
def wires():
    out = []
    for name, code, cy in STATIONS:
        for i, net in enumerate(("IN+", "IN-", "OUT-", "OUT+"), 1):
            x, y = world(code, cy, 5.715 + 2.54 * i, 1.27)
            y += 0.32 + WIRE
            p = (x, y, 59.6)
            start = (x + 3.5, y, p[2])
            if i <= 2:
                # Harness break immediately before the control deck, keeping
                # the disconnect on the bench until its location is proven.
                knots = [start, (-51, y, 63)]
            elif name == "logic":
                knots = [
                    start,
                    (-51, y, 65),
                    (-14, -18.4 if i == 4 else -21.2, 77),
                    (24.13 if i == 4 else 26.67, -26.4 if i == 4 else -29.2, 77),
                ]
            else:
                y1 = y - (5 if name == "servo" else 0)
                knots = [start, (-51, y1, 57.55), (-27, y1, 54), (23, y1, 54), (51, y1, 54)]
            pts = [p]
            radii = []
            for a, b in zip(knots, knots[1:]):
                line, r = shape(a, b)
                pts.extend(line if len(pts) == 1 else line[1:])
                radii.append(r)
            length = sum(math.dist(a, b) for a, b in zip(pts, pts[1:]))
            cut = math.ceil((length + 25) / 5) * 5
            assert min(radii) >= 20 * JACKET, (name, radii)
            out.append(
                dict(
                    name=name + "-" + net,
                    station=name,
                    positive=net.endswith("+"),
                    pad=i + 1,
                    points=pts,
                    radius=min(radii),
                    length=length,
                    cut=cut,
                )
            )
    return out


@lru_cache(None)
def loop():
    return sum(w["cut"] for w in wires() if w["name"].startswith("motor-OUT"))


def copper(temperature):
    return loop() * DCR * (1 + POLY * (temperature - 20))


def audit():
    import numpy as np
    from scipy.spatial.distance import cdist

    pairs = []
    for a, b in combinations(wires(), 2):
        # 1 mm discretization. Use exact segment distances separately for inspection.
        d = cdist(np.array(a["points"]), np.array(b["points"])).min() - 2 * JACKET
        pairs.append((float(d), a["name"], b["name"]))
    assert min(pairs)[0] > 0, min(pairs)
    # Keep qualification at the full rough-cut impedance, and constrain the
    # installed harness to shorter final lengths with a defined service allowance.
    trim = 160
    outputs = [w for w in wires() if w["name"].startswith("motor-OUT")]
    assert len(outputs) == 2 and all(w["length"] + 15 <= trim <= w["cut"] for w in outputs)
    table(
        ROOT / "electronics/motor-trim.csv",
        ["id", "path_mm", "rough_cut_mm", "finished_max_mm", "allowance_mm"],
        [
            [w["name"], round(w["length"], 3), w["cut"], trim, round(trim - w["length"], 3)]
            for w in outputs
        ],
    )
    target = copper(80) * 2 * trim / loop() + 0.020
    assert target < 0.042
    result = dict(
        finished_loop_mm=2 * trim,
        finished_80_with_branches_ohm=target,
        closest_sample_mm=min(pairs),
        copper_loop_mm=loop(),
        DCR_20_ohm=copper(20),
        DCR_80_ohm=copper(80),
        minimum_bend_mm=min(w["radius"] for w in wires()),
        required_mm=20 * JACKET,
    )
    save("cassette.json", result)
    return result


if __name__ == "__main__":
    print(audit())
