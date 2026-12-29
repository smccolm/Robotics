"""Tolerance study of the passive drag insert. All shop priors require measurement."""

import numpy as np

from design import OUT, save, table


def sample(n=12000, seed=606):
    rng = np.random.default_rng(seed)

    def u(lo, hi):
        return rng.uniform(lo, hi, (n, 2, 1))

    # Uniform pressure over a compressed annulus. Approximate combined axial
    # compliance of facing and backing as a linear spring over the small stroke.
    ri = u(3.65, 3.75)
    ro = u(5.75, 5.85)
    radius = 2 / 3 * (ro**3 - ri**3) / (ro**2 - ri**2)
    seat = u(0.87, 0.93)
    free = u(0.97, 1.03)
    axial = u(0.00, 0.06)
    rate = u(105, 140)
    mu = u(0.25, 0.39)
    shaft = u(0.5, 3.5)

    def evaluate(step):
        shims = np.arange(0, 0.25001, step)
        comp = np.maximum(0, free + shims - seat - axial)
        thrust = rate * comp
        torque = mu * thrust * radius + shaft
        # Only an assumed 20 N budget. Use measured thrust limits before building.
        margin = np.minimum(torque * 0.925 - 20, 30 - torque * 1.075)
        ok = (margin >= 0) & (thrust <= 20) & (comp <= 0.20)
        choice = np.argmax(np.where(ok, margin, -1e6), axis=2, keepdims=True)
        pair = np.all(ok.any(axis=2), axis=1)

        def pick(array):
            return np.take_along_axis(array, choice, axis=2)[:, :, 0]

        return pair, shims[choice[:, :, 0]], pick(torque), pick(thrust), np.all(ok[:, :, 0], axis=1)

    fine, *_ = evaluate(0.0125)
    medium, shim, torque, thrust, bare = evaluate(0.025)
    coarse, *_ = evaluate(0.05)
    return dict(
        bare=bare, coarse=coarse, medium=medium, fine=fine, shim=shim, torque=torque, thrust=thrust
    )


def run():
    import csv

    draws = sample()
    rows = []
    for label in ["bare", "coarse", "medium", "fine"]:
        rows.append([label, len(draws[label]), int(draws[label].sum())])
    table(OUT / "insert-yield.csv", ["fitting", "n", "pairs"], rows)
    good = draws["medium"]
    result = dict(
        n=len(good),
        selected_increment_mm=0.025,
        bare=rows[0][2],
        coarse=rows[1][2],
        medium=rows[2][2],
        fine=rows[3][2],
        thrust_p95_N=round(float(np.quantile(draws["thrust"][good], 0.95)), 4),
        shim_range_mm=[round(float(op(draws["shim"][good])), 4) for op in (np.min, np.max)],
    )
    table(
        OUT / "insert-shims.csv",
        ["backing_mm", "joints"],
        [
            [round(float(h), 4), int(n)]
            for h, n in zip(*np.unique(draws["shim"][good], return_counts=True))
        ],
    )
    # Preassign the first independent pair to each holdout case. Angular
    # dynamics span the acceptance band independently of the fit samples.
    with (OUT / "grip-final.csv").open() as stream:
        cases = list(csv.DictReader(stream))
    with (OUT / "grip-release.csv").open() as stream:
        releases = list(csv.DictReader(stream))
    assert [r["seed"] for r in cases] == [r["seed"] for r in releases]
    joint = []
    for i, (case, opening) in enumerate(zip(cases, releases)):
        passed = bool(good[i] and case["status"] == "ok" and int(opening["opened"]))
        values = []
        for k in ["shim", "torque", "thrust"]:
            values += np.round(draws[k][i], 4).tolist() if good[i] else ["", ""]
        joint.append(
            [case["seed"], int(good[i]), *values, case["status"], opening["opened"], int(passed)]
        )
    table(
        OUT / "payload-joint.csv",
        [
            "seed",
            "insert_pair",
            "left_shim_mm",
            "right_shim_mm",
            "left_mNm",
            "right_mNm",
            "left_load_N",
            "right_load_N",
            "run_status",
            "released",
            "pass",
        ],
        joint,
    )
    from scipy.stats import beta

    n = len(joint)
    k = sum(row[-1] for row in joint)
    result.update(
        joint_n=n, joint_passed=k, lower=float(beta.ppf(0.05, k, n - k + 1)) if k else 0.0
    )
    save("insert-fit.json", result)
    print(result)


if __name__ == "__main__":
    run()
