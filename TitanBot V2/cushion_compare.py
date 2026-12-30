"""D062 versus a rigid spacer fitted to the same seated stack, O broad trials."""

import csv
import sys
from concurrent.futures import ThreadPoolExecutor
from itertools import product

import numpy as np

from buffered import O_NEW
from design import OUT, table
from seat_response import CUP_ERROR, O_DAMPING, moving, select_o, solve, st

PAD = 45.0  # N/mm at preload, midpoint of the proposed screen
CORNERS = tuple(product(st.CORNERS, O_DAMPING))


def replay(seed):
    path = st.CACHE / f"o-trial-broad-{seed}.npy"
    if not path.exists():
        raise FileNotFoundError("Generate the O histories with python buffered.py o-trial")
    force = np.load(path, allow_pickle=False)
    assert force.shape == (6250, 4)
    mass = moving("rolling")
    rows = []
    for j, (wheel, spring) in enumerate(zip(st.LABELS, st.springs(seed), strict=True)):
        q = select_o(spring, CUP_ERROR)[1]
        drive = np.ascontiguousarray(force[:, j])

        def response(k, zeta):
            peaks, _ = solve(drive, k, zeta, q["travel_mm"], q["preload_N"],
                             q["rate_N_mm"], dt=1, h=.01, mass=mass)
            return peaks[0], peaks[3] - peaks[2], peaks[5]

        for k, zeta in CORNERS:
            # Same installed position, force record, preload, spring rate, moving
            # mass and damping ratio. Only change the series compliance.
            stiff = response(k, zeta)
            soft = response(k * PAD / (k + PAD), zeta)
            rows.append([seed, wheel, k, zeta, *np.round([*stiff, *soft], 8)])
    return rows


def verify(rows):
    # Independently saved O results constrain the load histories and seat setup.
    with (OUT / "o-trial-impacts.csv").open(newline="") as f:
        saved = {(int(r["seed"]), r["station"], float(r["stiffness_N_mm"]), float(r["zeta"])):
                 [float(r[key]) for key in ("seat_N", "stroke_mm", "stop_N")]
                 for r in csv.DictReader(f) if r["beam"] == "broad" and float(r["pad_N_mm"]) == PAD}
    expected = set(product(range(O_NEW[0], O_NEW[0] + st.N), st.LABELS, st.CORNERS, O_DAMPING))
    assert len(rows) == len(expected) and set(saved) == expected
    assert {tuple(r[:4]) for r in rows} == expected
    np.testing.assert_allclose([r[7:] for r in rows], [saved[tuple(r[:4])] for r in rows],
                               rtol=0, atol=1e-6)
    values = np.array([r[4:] for r in rows])
    assert np.isfinite(values).all() and np.all(values >= 0)
    print("Cases with smaller peak force", int(sum(values[:, 3] < values[:, 0])), "of", len(rows))
    print("Rigid / silicone median force and stroke", np.median(values, axis=0))
    for k, zeta in CORNERS:
        a = np.array([r[4:] for r in rows if r[2:4] == [k, zeta]])
        print(k, zeta, "lower peaks", int(sum(a[:, 3] < a[:, 0])), "of", len(a),
              "median seat N", np.median(a[:, [0, 3]], axis=0),
              "maximum stroke mm", a[:, [1, 4]].max(axis=0))


if __name__ == "__main__":
    if "--check" in sys.argv:
        with (OUT / "o-cushion.csv").open(newline="") as f:
            reader = csv.reader(f)
            next(reader)
            verify([[int(seed), wheel, *map(float, data)] for seed, wheel, *data in reader])
        sys.exit(0)
    moving("rolling")
    with ThreadPoolExecutor(max_workers=8) as pool:
        rows = [r for batch in pool.map(replay, range(O_NEW[0], O_NEW[0] + st.N)) for r in batch]
    verify(rows)
    table(OUT / "o-cushion.csv",
          "seed wheel support_N_mm zeta rigid_seat_N rigid_stroke_mm rigid_stop_N "
          "D062_seat_N D062_stroke_mm D062_stop_N".split(), rows)
