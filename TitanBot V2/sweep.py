"""Matched design comparisons and disjoint holdout. All counts are conditional."""

import os

os.environ["OPENBLAS_NUM_THREADS"] = "1"
import sys
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from math import sqrt

from design import OUT, save, table
from rig import course


def lower(k, n, z=1.644854):
    p = k / n
    return (p + z * z / (2 * n) - z * sqrt((p * (1 - p) + z * z / (4 * n)) / n)) / (1 + z * z / n)


def execute(name, start, n, initial=False, burst=False, coast=False):
    with ProcessPoolExecutor(max_workers=min(6, os.cpu_count() or 1)) as pool:
        rows = list(
            pool.map(
                course,
                range(start, start + n),
                [initial] * n,
                [False] * n,
                [burst] * n,
                [coast] * n,
                chunksize=3,
            )
        )
    table(
        OUT / (name + ".csv"),
        [
            "seed",
            "forward_m",
            "strafe_m",
            "yaw_rad",
            "residual_m_s",
            "residual_rad_s",
            "min_V",
            "peak_winding_A",
            "lost_frames",
            "status",
        ],
        rows,
    )
    counts = Counter(r[-1] for r in rows)
    result = dict(
        n=n, passed=counts["ok"], lower=round(lower(counts["ok"], n), 5), statuses=dict(counts)
    )
    save(name + ".json", result)
    print(name, result, flush=True)


if __name__ == "__main__":
    if "--burst" in sys.argv:
        execute("burst", 29000, 200, burst=True)
    elif "--holdout" in sys.argv:
        execute("holdout", 23000, 160)
    else:
        execute("initial", 100, 48, True, coast=True)
        execute("coast", 100, 48, coast=True)
        execute("candidate", 100, 48)
