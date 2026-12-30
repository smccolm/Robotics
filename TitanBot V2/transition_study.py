"""Direction-change comparison on the same seated wheel builds."""

import os

os.environ["OPENBLAS_NUM_THREADS"] = "1"
from dataclasses import replace
from concurrent.futures import ProcessPoolExecutor
import numpy as np
from spring_trials import START, STREAM, inputs, drive, metrics, springs, h, CORNERS, history
from design import table, OUT


def compare(task):
    seed, mode = task
    from regulated import compare, HEAD

    idx = seed - START
    units, pickups = inputs(START, STREAM)
    key = f"tune-{mode}"
    row = compare(("wide", units[idx], pickups[idx], replace(drive(seed), transitions=mode), key))
    mapping = dict(zip(HEAD[:12] + ["status"], row[:12] + [row[-1]], strict=True))
    from spring_trials import CACHE

    force = np.load(CACHE / f"{key}-{seed}.npy", allow_pickle=False)
    return measure(mapping, mode, force)


def measure(r, mode, force):
    seed = int(r["seed"])
    ok = r["status"] == "ok"
    trials = [
        metrics(force[:, j], q, p, k, 0.15)
        for j, (q, p) in enumerate(zip(springs(seed), h.stack(seed), strict=True))
        for k in CORNERS
    ]
    seat = all(m[-1] for m in trials)
    peak = np.max(trials, axis=0)
    return [
        seed,
        mode,
        r["forward_m"],
        r["strafe_m"],
        r["yaw_rad"],
        r["peak_coil_A"],
        r["max_vm_V"],
        r["status"],
        *np.round(peak[[2, 3, 4, 7]], 7),
        int(seat),
        int(ok and seat),
    ]


def study():
    trials = h.read("spring-broad")
    failed = {int(r["seed"]) for r in trials if "motion" in r["status"]}
    failed.update(int(r["seed"]) for r in h.read("spring-impacts") if r["pass"] == "0")
    seeds = sorted(failed | {int(r["seed"]) for r in trials[::16] if r["status"] == "ok"})
    rows = [measure(trials[s - START], 0, history(s, "broad")) for s in seeds]
    with ProcessPoolExecutor(8) as pool:
        rows += list(pool.map(compare, [(s, m) for m in [1, 2, 3] for s in seeds]))
    table(
        OUT / "spring-transitions.csv",
        [
            "seed",
            "mode",
            "forward_m",
            "strafe_m",
            "yaw_rad",
            "peak_coil_A",
            "max_vm_V",
            "status",
            "seat_N",
            "cup_N",
            "bearing_N",
            "lift_mm",
            "seat_pass",
            "pass",
        ],
        rows,
    )
    for m in range(4):
        batch = [r for r in rows if r[1] == m]
        print(
            m,
            len(batch),
            sum(r[-1] for r in batch),
            sum(r[-2] for r in batch),
            sum(r[7] == "ok" for r in batch),
            min(float(r[3]) for r in batch),
            max(float(r[6]) for r in batch),
            max(r[8] for r in batch),
            flush=True,
        )


if __name__ == "__main__":
    study()
