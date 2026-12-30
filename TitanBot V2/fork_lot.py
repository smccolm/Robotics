"""M. B04 incoming inspection, bounded by 12 serials per build. No motion feedback."""

import csv
import json
import math
import sys
from pathlib import Path
import numpy as np

import pickup
from design import OUT, table
from mecanum import LABELS

DEPTH = 4.52
CURRENT = 0.600
UD, UI = 0.020, 0.010
CAP = 12


def accepted(depth, ma, ud=UD, ui=UI):
    if not all(math.isfinite(v) for v in (depth, ma, ud, ui)) or not (
        0 < depth < 7 and 0 <= ma < 20 and 0 < ud <= UD and 0 < ui <= UI
    ):
        raise ValueError("Invalid depth, collector current or error bound")
    return depth - ud >= DEPTH - 1e-12 and ma - ui >= CURRENT - 1e-12


def bench(path):
    with Path(path).open(encoding="utf-8-sig", newline="") as src:
        rows = list(csv.DictReader(src))
    if not 4 <= len(rows) <= CAP:
        raise ValueError("Supply 4 to 12 readings in fixed serial order")
    builds, seen, usable = set(), set(), []
    for row in rows:
        build, serial, record = [row[k].strip() for k in ("build", "sensor", "record")]
        if not all([build, serial, record]) or serial in seen:
            raise ValueError("Missing build, serial, evidence or duplicate serial")
        builds.add(build)
        seen.add(serial)
        if accepted(
            *(
                float(row[k])
                for k in ("depth_mm", "current_mA", "depth_error_mm", "current_error_mA")
            )
        ):
            usable.append(serial)
    if len(builds) != 1:
        raise ValueError("Mixed builds")
    enough = len(usable) >= 4
    return dict(
        build=build,
        status="incoming only" if enough else "hold",
        stations=dict(zip(LABELS, usable[:4], strict=True)) if enough else {},
        accepted=usable,
        powered_release=False,
    )


def select(stream, prefix=None, start=None):
    # First four sensors and the first spare match the earlier supply stream.
    groups = []
    for k in range(CAP // 4):
        parts = {}
        d = pickup.draw(stream + 104729 * k, parts=parts)
        groups.append({**d, **parts})
    base = groups[0].copy()

    def bank(name):
        return np.hstack([q[name] for q in groups])

    # Retain the five earlier depth measurement errors in the matched replay.
    rng = np.random.default_rng(stream + 811)
    err = np.hstack([rng.uniform(-UD, UD, (pickup.N, n)) for n in (5, CAP - 5)])
    depths = 4.8 + bank("tip") - bank("bottom") + err
    ma = 1000 * bank("at20") + rng.uniform(-UI, UI, depths.shape)
    order = []
    records = []
    shortages = []
    for i in range(pickup.N):
        chosen = []
        for k in range(CAP):
            good = accepted(depths[i, k], ma[i, k])
            if good:
                chosen.append(k)
            if prefix:
                records.append(
                    [
                        start + i,
                        k + 1,
                        round(depths[i, k], 10),
                        round(ma[i, k], 10),
                        int(good),
                        LABELS[len(chosen) - 1] if good else "",
                    ]
                )
            if len(chosen) == 4:
                break
        shortages.append(len(chosen) < 4)
        # On shortage retain the unsorted four for diagnostic simulation only.
        # Always fail that row in the combined result.
        order.append(chosen if len(chosen) == 4 else list(range(4)))
    if prefix:
        table(
            OUT / (prefix + "-lot.csv"),
            "seed serial depth_mm current_mA accepted station".split(),
            records,
        )
    for key in ("tip", "bottom", "centre", "at20", "vf"):
        base[key] = np.take_along_axis(bank(key), np.asarray(order), axis=1)
    # Each station keeps its own rail and series resistor. Source and detector move together.
    base["current"] = base["at20"] * (base["v"] - base["vf"]) / (0.02 * base["resistance"])
    base["shortage"] = np.asarray(shortages)
    return base


if __name__ == "__main__":
    print(json.dumps(bench(sys.argv[1]), indent=2))
