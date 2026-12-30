"""Fresh integrated cohort, using the actual sampled drag at both joints.
The same physical realization is used for both simulations. Never retry motion.
"""

import os
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
import numpy as np
from scipy.stats import beta
from design import OUT, table, save
from grasp import trial, release
from washer import sample
from qualify import tolerances


def test_unit(args):
    seed, fit, choice, torque, shim, axial = args
    if choice is None:
        return [seed, int(fit), 0, *[""] * 10, "insert", 0, 0]
    t = tuple(a * 0.001 for a in torque)
    hand = trial(seed, fit=fit, profile="washer", drag=t)
    opening = release(seed, drag=t)
    passed = int(hand[-1] == "ok" and opening[-1])
    status = hand[-1] if hand[-1] != "ok" or passed else "release"
    return [
        seed,
        int(fit),
        choice + 1,
        *np.round(torque, 4),
        *np.round(shim, 4),
        *np.round(axial, 4),
        hand[16],
        opening[2],
        hand[12],
        hand[15],
        status,
        int(passed and choice == 0),
        passed,
    ]


def specimens(n=240, start=85000, *, pairs=2, registration=None):
    fit = tolerances(seed=start + 553, n=n, return_mask=True) if registration is None else registration
    assert len(fit) == n
    banks = [sample(n, start + 1122 + 1003*j) for j in range(pairs)]
    todo = []
    for i in range(n):
        choice = next((j for j, b in enumerate(banks) if b["medium"][i]), None)
        b = banks[choice or 0]
        todo.append((start + i, bool(fit[i]), choice, b["torque"][i], b["shim"][i], b["thrust"][i]))
    return todo


def run(n=240):
    todo = specimens(n)
    with ProcessPoolExecutor(max_workers=min(8, os.cpu_count() or 1)) as pool:
        rows = list(pool.map(test_unit, todo, chunksize=2))
    head = [
        "seed",
        "fit",
        "pair_number",
        "left_mNm",
        "right_mNm",
        "left_shim_mm",
        "right_shim_mm",
        "left_thrust_N",
        "right_thrust_N",
        "loss_dz_mm",
        "release_dz_mm",
        "min_servo_V",
        "peak_pack_A",
        "status",
        "passed_one_pair",
        "passed_with_spare",
    ]
    assert all(len(r) == len(head) for r in rows)
    table(OUT / "acceptance.csv", head, rows)
    result = {
        "n": n,
        "first_seed": 85000,
        "failures_and_passes": dict(Counter(row[-3] for row in rows)),
        "second_pairs": sum(r[2] != 1 for r in rows),
    }
    for label, col in [("first_pair", -2), ("one_spare", -1)]:
        k = sum(r[col] for r in rows)
        result[label] = dict(passed=k, lower=float(beta.ppf(0.05, k, n - k + 1)) if k else 0.0)
    save("acceptance.json", result)
    print(result)


if __name__ == "__main__":
    run()
