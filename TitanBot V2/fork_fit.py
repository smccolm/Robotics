"""Incoming B04 selection on slot depth. No knowledge of motion or light results.
Four installed, one unpopulated spare. Measurements and sims are kept separate.
"""

import csv
import json
import math
import sys
from pathlib import Path
import numpy as np
import pickup
import wheel_trials
import wheel_drive
from design import OUT, table, save
from mecanum import LABELS

START = 420000
STREAM = 830077
GOAL = 4.48
ERROR = 0.020


def select(depths, u=ERROR):
    if len(depths) != 5 or not all(math.isfinite(v) and 0 < v < 7 for v in depths):
        raise ValueError("Need five usable slot depths in mm")
    if not 0 < u <= ERROR:
        raise ValueError("A positive error bound up to 0.020 mm is required")
    axis = min(range(4), key=depths.__getitem__)
    # Require non-overlap of measurement intervals. Leave a tie in place.
    if depths[axis] - u < GOAL - 1e-10 and depths[4] - u > depths[axis] + u + 1e-10:
        return axis
    return None


def assign(stream):
    original = pickup.draw(stream)
    spare = pickup.draw(stream + 104729)

    def depth(d):
        return 4.8 + d["tip"] - d["bottom"]

    observed = np.column_stack([depth(original), depth(spare)[:, 0]]) + np.random.default_rng(
        stream + 811
    ).uniform(-ERROR, ERROR, (pickup.N, 5))
    replacements = [select(row) for row in observed]
    # Substitute the same physical sensor's body, emitter response, axis and
    # detector. Leave the resistors, supply, fixture, disk and masks in place.
    for i, axis in enumerate(replacements):
        if axis is not None:
            for key in ("tip", "bottom", "centre", "current"):
                original[key][i, axis] = spare[key][i, 0]
    return original, observed, replacements


def screen(stream):
    return assign(stream)[0]


def paired(stream, start):
    screened, observed, replacements = assign(stream)
    sets = []
    for d in [pickup.draw(stream), screened]:
        checks = [pickup.measure(d, pickup.FINAL, case) for case in pickup.CASES[:-1]]
        sets.append(np.logical_and.reduce([m["ok"] for m in checks]))
    before, after = sets
    rows = [
        [
            start + i,
            *np.round(row, 8),
            LABELS[j] if j is not None else "",
            int(before[i]),
            int(after[i]),
        ]
        for i, (row, j) in enumerate(zip(observed, replacements, strict=True))
    ]
    return rows, dict(
        stream=stream,
        first=start,
        n=len(rows),
        original=int(before.sum()),
        selected=int(after.sum()),
        changed=sum(j is not None for j in replacements),
        lost=int((before & ~after).sum()),
        gained=int((~before & after).sum()),
    )


def summary():
    table(
        OUT / "sorted-wheels.csv",
        ["seed", "wheel", "half_play_deg", "eccentricity_mm", "radius_change_mm", "index_deg"],
        [
            [seed, name, math.degrees(w.free), w.offset, w.dr, math.degrees(w.phase)]
            for seed in range(START, START + pickup.N)
            for name, w in zip(LABELS, wheel_drive.sample(seed).wheels, strict=True)
        ],
    )
    pairs = []
    counts = []
    for stream, start in [
        (pickup.STREAM, pickup.START),
        (wheel_trials.STREAM, wheel_trials.START),
        (STREAM, START),
    ]:
        rows, stats = paired(stream, start)
        pairs.extend(rows)
        counts.append(stats)
    table(
        OUT / "fork-selection.csv",
        [
            "seed",
            *["read_" + key + "_mm" for key in (*LABELS, "spare")],
            "replace",
            "base_optical",
            "selected_optical",
        ],
        pairs,
    )
    save("fork-selection.json", dict(cohorts=counts, error_mm=ERROR, goal_mm=GOAL))
    print(counts)
    return counts


def bench(path):
    with Path(path).open(encoding="utf-8-sig", newline="") as src:
        rows = list(csv.DictReader(src))
    if len(rows) != 5 or {r["station"] for r in rows} != set((*LABELS, "spare")):
        raise ValueError("Provide FL FR RL RR and spare")
    rows = sorted(rows, key=lambda r: (*LABELS, "spare").index(r["station"]))
    for field in ["build", "sensor", "record", "depth_mm", "error_bound_mm"]:
        if not all(r[field].strip() for r in rows):
            raise ValueError("Missing " + field)
    if (
        len({r["build"].strip() for r in rows}) != 1
        or len({r["sensor"].strip() for r in rows}) != 5
    ):
        raise ValueError("Provide one build with five uniquely labeled sensors")
    depths = [float(r["depth_mm"]) for r in rows]
    u = [float(r["error_bound_mm"]) for r in rows]
    if not all(0 < v <= ERROR for v in u):
        raise ValueError("Missing or excessive error bound")
    j = select(depths, max(u))
    pos = [4 if j == i else i for i in range(4)]
    return dict(
        build=rows[0]["build"],
        install={k: rows[i]["sensor"] for k, i in zip(LABELS, pos, strict=True)},
        unused=rows[j if j is not None else 4]["sensor"],
        below_target=[
            k for k, i in zip(LABELS, pos, strict=True) if depths[i] - max(u) < GOAL - 1e-10
        ],
        next="Check actual floor, radial and optical clearance on all four stations before operation.",
    )


if __name__ == "__main__":
    if "--bench" in sys.argv:
        print(json.dumps(bench(sys.argv[sys.argv.index("--bench") + 1]), indent=2))
        raise SystemExit
    if "--mission" in sys.argv:
        pickup.mission(
            START,
            STREAM,
            "sorted",
            [wheel_drive.sample(i) for i in range(START, START + pickup.N)],
            screen,
        )
    summary()
    if "--compare" not in sys.argv:
        pickup.study(START, STREAM, "sorted", screen)
