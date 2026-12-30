"""N incoming inspection. Select before running the mission, without looking at motion."""

import numpy as np
from qualify import tolerances
from design import OUT, table, MOTOR_Y, WHEEL_WIDTH, save

# Expanded direct reading error assumed for each minimum, mm.
ERROR = 0.02
KEYS = ["screw_radial_mm", "head_bearing_mm", "wheel_gap_mm"]
LIMITS = np.array([0.025, 0.35, 2.0, 2.0, 2.0, 2.0])
FEATURES = KEYS[:2] + ["wheel_" + k + "_mm" for k in ("FL", "FR", "RL", "RR")]


def station(start, n, tag=None):
    # The original fit draw represents the FL station. Keep that entire row
    # and draw the three other gaps from the same dimensional ranges.
    metrics = tolerances(start + 553, n, detail=True)
    fixed = np.ones(n, dtype=bool)
    for key, (x, lo, hi) in metrics.items():
        if key not in KEYS:
            if lo is not None:
                fixed &= x >= lo
            if hi is not None:
                fixed &= x <= hi

    trials = []
    for j in range(2):
        stock = metrics if not j else tolerances(start + 913552, n, detail=True)
        rng = np.random.default_rng(start + 36279 + 3769 * j)
        more = (
            MOTOR_Y
            + rng.uniform(-0.45, 0.45, (n, 3))
            - WHEEL_WIDTH / 2
            - rng.uniform(-0.45, 0.45, (n, 3))
            - 43
            - rng.uniform(-0.2, 0.2, (n, 3))
            - rng.uniform(0.15, 0.85, (n, 3))
        )
        actual = np.column_stack([*(stock[key][0] for key in KEYS), more])
        measured = actual + rng.uniform(-ERROR, ERROR, actual.shape)
        good = (measured - ERROR >= LIMITS).all(axis=1)
        assert np.all(actual[good] >= LIMITS)
        trials.append((actual, measured, good))
    a, b = trials
    # Reject mismatched frames as a set. Wheel stations must clear in that
    # same set. No cherry-picking corners across the two registrations.
    choice = np.where(a[2], 1, np.where(b[2], 2, 0))
    ok = fixed & (choice > 0)
    if tag:
        rows = []
        for i in range(n):
            for j, (actual, measured, good) in enumerate(trials, 1):
                if j == 2 and choice[i] == 1:
                    continue
                rows.append(
                    [
                        start + i,
                        j,
                        *actual[i].round(6),
                        *measured[i].round(6),
                        int(good[i]),
                        int(fixed[i]),
                        int(ok[i]),
                    ]
                )
        table(
            OUT / (tag + "-registration.csv"),
            [
                "seed",
                "set",
                *FEATURES,
                *["read_" + k for k in FEATURES],
                "accepted",
                "other_fit",
                "final_fit",
            ],
            rows,
        )
        result = dict(
            n=n,
            first=int(a[2].sum()),
            second=int((choice == 2).sum()),
            shortage=int((choice == 0).sum()),
            other_fit_fail=int((~fixed).sum()),
            passed=int(ok.sum()),
        )
        print(tag, result)
        save(tag + "-registration.json", result)
    return ok


if __name__ == "__main__":
    station(1460000, 12000, "process")
