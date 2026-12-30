"""Pair each saved motor-wide specimen with one new ACM tolerance and cooling draw.
No motion retries. Compare manufacturing routes using the same deviations.
"""

import csv
from collections import Counter
from itertools import combinations
import numpy as np
from scipy.stats import beta
from airflow import CFM, CP, RHO, GAP, RATED, point
from power import cycle, dissipation
from design import OUT, save, table


def common_bore(centres, radii):
    """Can one straight screw centre fit all projected hole disks?"""

    def inside(q):
        return all(np.linalg.norm(q - c) <= r + 1e-10 for c, r in zip(centres, radii))

    if min(radii) < 0:
        return False
    if any(inside(c) for c in centres):
        return True
    for i, j in combinations(range(len(centres)), 2):
        a, b = centres[i], centres[j]
        u, v = radii[i], radii[j]
        d = np.linalg.norm(b - a)
        if d < 1e-10 or d > u + v or d < abs(u - v):
            continue
        unit = (b - a) / d
        x = (u * u - v * v + d * d) / (2 * d)
        h = max(0, u * u - x * x) ** 0.5
        normal = np.array([-unit[1], unit[0]])
        if any(inside(a + x * unit + s * h * normal) for s in (-1, 1)):
            return True
    return False


def fit(seed, hole, finish):
    rng = np.random.default_rng(852000 + seed)

    def dev(*size):
        return rng.uniform(-1, 1, size or None)

    def pair(n, diameter, screw):
        positions = hole * dev(2, n, 2)
        clear = (diameter - screw + hole * dev(2, n)) / 2
        return all(common_bore(c, r) for c, r in zip(positions, clear))

    locks = pair(3, 2.5, 2)
    flange = pair(2, 3.8, 3)
    offset = np.linalg.norm(0.30 * dev(2, 2) - hole * dev(2, 2), axis=1)
    ear = (4.5 + 0.2 * dev(2) + 5.2 + hole * dev(2) - 8) / 2 - offset
    posts = np.linalg.norm(0.08 * dev(4, 2) - hole * dev(4, 2), axis=1)
    support = np.all(posts <= (0.8 + hole * dev(4)) / 2)
    mast = 6.6 + hole * dev() >= 6.35
    # Conditions apply to room-temperature envelope gauges, before coatings.
    width, height, length = 13 + 0.10 * dev(), 2.2 + 0.12 * dev(), 26.9 + 0.10 * dev()
    clear = np.array(
        [
            25.6 + finish * dev() - (25 + finish * dev()) - 0.15,
            2.5 + finish * dev() - (2 + finish * dev()) - 0.15,
            13.8 + finish * dev() - width - 0.20,
            2.55 + finish * dev() - height - 0.10,
            27.5 + finish * dev() - length - 0.15,
            23 + finish * dev() - (22 + finish * dev()) - 0.20,
        ]
    )
    gap = GAP + 0.5 * dev() + finish * dev()
    # Reference mating faces against a fixture. Compute rectangle overlap,
    # including the effect of independent outlet and throat offsets.
    port = np.array([16.8, 12.8]) + 0.5 * dev(2)
    throat = np.array([17.8, 13.6]) + finish * dev(2)
    misalignment = abs(0.3 * dev(2) + finish * dev(2))
    overlap = np.prod(
        np.maximum(0, np.minimum(np.minimum(port, throat), (port + throat) / 2 - misalignment))
    ) / np.prod(port)
    gates = dict(
        posts=bool(support),
        mast=bool(mast),
        fan=bool(ear.min() >= 0),
        flange=flange,
        locks=locks,
        slide=bool(clear.min() >= 0),
        port=bool(gap >= 0.1 - 1e-9 and overlap >= 0.95),
    )
    rpm = RATED * (1 + 0.15 * dev())
    p = point(
        gap=max(gap, 0),
        rpm=rpm,
        k_eye=3.5 + 2.5 * dev(),
        k_entry=0.725 + 0.375 * dev(),
        cd=0.625 + 0.175 * dev(),
    )
    return gates, [
        float(clear.min()),
        float(overlap),
        float(gap),
        float(p["delivered"] * overlap),
        float(0.0475 + 0.0325 * dev()),
        float(30.5 + 5.5 * dev()),
        float(0.9 + 0.05 * dev()),
    ]


def peak_temp(flow, eps, ambient, eff, seconds=1200, *, logic=0.70):
    # Same converter/driver loss cycle as power.endurance(fitted=True).
    g = 1 / 36 + eps * flow * CFM * RHO * CP
    hot = peak = ambient
    for t in range(seconds):
        motor, servo = cycle(t % 60)
        q = dissipation(motor, servo, logic, eff)
        hot = hot + (q - (hot - ambient) * g) / 9
        peak = np.maximum(peak, hot)
    return peak


def run(source="motor-wide", destination="acm-fit", *, scheduled=False):
    with (OUT / (source + ".csv")).open() as f:
        trial = list(csv.DictReader(f))
    n = len(trial)
    assert n == 320 and len({r["seed"] for r in trial}) == n
    traces = []
    report = {}
    chart = [[int(r["seed"]), int(r["status"] == "ok")] for r in trial]
    for mode, hole, finish in [
        ("printed", 0.30, 0.30),
        ("bored", 0.08, 0.30),
        ("finished", 0.08, 0.08),
    ]:
        rows = [fit(int(r["seed"]), hole, finish) for r in trial]
        dims = np.array([v for _, v in rows])
        if scheduled:
            from thermal_guard import scheduled as replay
            from buffered import ROLLING
            peaks = replay(*dims[:, 3:].T, logic=.90 if source.rsplit("-",1)[0] in ROLLING else .70)[0]
        else:
            peaks = peak_temp(*dims[:, 3:].T)
        fail = Counter()
        for i, ((gates, vals), r, hot) in enumerate(zip(rows, trial, peaks)):
            gates["heat"] = bool(hot <= 67)  # require 5 K reserve to the 72 C cutoff
            if scheduled:
                gates["run"] = bool(hot < 65.)
            gates["motion"] = r["status"] == "ok"
            issues = [k for k, ok in gates.items() if not ok]
            fail.update(issues)
            passed = int(not issues)
            chart[i].append(passed)
            traces.append(
                [
                    r["seed"],
                    mode,
                    r["status"],
                    r["pair"],
                    *np.round(vals, 6),
                    round(hot, 4),
                    passed,
                    " ".join(issues),
                ]
            )
        k = sum(r[-1] for r in chart)
        report[mode] = dict(
            passed=k,
            n=n,
            no_reserve=sum(
                1 for r in traces if r[1] == mode and r[-1] in ("heat", "") and r[-3] <= 72
            ),
            lower=float(beta.ppf(0.05, k, n - k + 1)) if k else 0,
            peak_C=round(float(max(peaks)), 3),
            rejections=dict(fail),
        )
    save(destination + ".json", dict(routes=report, rows=chart))
    table(
        OUT / (destination + ".csv"),
        [
            "seed",
            "process",
            "mission",
            "pair",
            "min_slide_reserve_mm",
            "port_overlap",
            "gap_mm",
            "effective_cfm",
            "effectiveness",
            "ambient_C",
            "efficiency",
            "hot_C",
            "passed",
            "failed_gates",
        ],
        traces,
    )
    print(report)


if __name__ == "__main__":
    run()
