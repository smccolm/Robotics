"""Use the same wheel reaction histories for the rigid and compliant shoulders.
All masses are drawn from the part ledger. Effective stiffness is in N/mm.
"""

from concurrent.futures import ProcessPoolExecutor
from functools import lru_cache
import sys
import numpy as np
from design import OUT, table
from spring_impact import solve
import spring_trials as st
from buffered import BEAMS, COHORTS

# Lot requirements for dynamic compression, not catalog properties.
PADS = (45.0, 55.0)


def fitted_cup(q):
    # Select from measured installed length before any drive trial.
    # Keep the spring land, nut and drawbar datums fixed. Remove only the
    # rim of the stationary guide so the moving cap can travel farther.
    if q["installed_mm"] >= 4.78:
        return q
    return dict(
        q,
        depth_mm=q["depth_mm"] - 0.12,
        travel_mm=q["travel_mm"] + 0.12,
        bottom_N=q["bottom_N"] + 0.12 * q["rate_N_mm"],
    )


@lru_cache(None)
def moving(keyed=False):
    # Drawbar, cup, sleeve and lock stay with the shaft. A third of a
    # distributed linear spring's mass moves at the end velocity equivalently.
    total = 0.0
    for row in st.h.read("keyed-mass" if keyed else "cushion-mass"):
        part = row["component"]
        if part.startswith("Axle ") and not part.startswith(
            ("Axle cap", "Axle spring", "Axle cushion")
        ):
            continue
        ratio = 1 / 3 if part.startswith(("Axle spring", "Axle cushion")) else 1.0
        total += ratio * float(row["grams"])
    return total


def response(f, q, p, k, pad, zeta=0.15, dt=1.0, step=0.01, *, keyed=False):
    # Linearization at preload. D062 in series with the original support.
    # Damping is a system ratio. Give no credit for increased damping.
    q = fitted_cup(q)
    ke = k * pad / (k + pad)
    pre = q["preload_N"]
    # Installed D062 changes the measured position of the hub. Cup length
    # is set AFTER seating. Account for projection and thread clearance.
    offset = 0.20 - pre / pad
    values, _ = solve(f, ke, zeta, q["travel_mm"], pre, q["rate_N_mm"], dt, step, mass=moving(keyed))
    seat, cup, x0, x1, bearing, stop, coil = values[:7]
    stroke = x1 - x0
    lift = max(0.0, x1 - pre / ke)
    crush = (pre / ke - x0) * ke / pad
    projection = q["projection_mm"] - offset
    runout = q["runout_mm"] + offset
    reserve = q["travel_mm"] - x1
    fit = (
        st.fits(q, p)
        and projection >= 0.35
        and runout >= 0.70
        and p["bottom_mm"] + offset + x0 > 0.1
    )
    passed = (
        fit
        and max(seat, cup, bearing) <= st.h.ALLOW
        and lift == 0
        and stop == 0
        and coil <= 21.829 - 3.03
        and stroke <= 0.58
        and q["installed_mm"] - x1 >= 3.94
        and crush <= 0.5
        and reserve > 0
    )
    return [
        ke,
        seat,
        cup,
        bearing,
        stop,
        stroke,
        lift,
        crush,
        reserve,
        projection,
        runout,
        int(fit),
        int(passed),
    ]


COLS = "effective_N_mm seat_N cup_N bearing_N stop_N stroke_mm lift_mm compression_mm stop_gap_mm projection_mm runout_mm fit pass".split()


def impacts(args):
    prefix, beam, row = args
    seed = int(row["seed"])
    if row["status"] == "insert":
        return []
    f = np.load(st.CACHE / f"{prefix}-{beam}-{seed}.npy", allow_pickle=False)
    assert f.shape == (6250, 4)
    rows = []
    for j, (wheel, q, p) in enumerate(
        zip(st.LABELS, st.springs(seed), st.h.stack(seed), strict=True)
    ):
        assert abs(float(row[wheel + "_push_N"]) + min(f[:, j])) < 1e-6
        assert abs(float(row[wheel + "_pull_N"]) - max(f[:, j])) < 1e-6
        for k in st.CORNERS:
            for pad in PADS:
                m = response(f[:, j], q, p, k, pad,keyed=prefix=="keyed")
                rows.append([seed, beam, wheel, k, pad, *np.round(m[:-2], 8), *m[-2:]])
    return rows


def run(prefix):
    fitting = []
    start, _ = COHORTS[prefix]
    for seed in range(start, start + st.N):
        for j, q in enumerate(st.springs(seed)):
            chosen = fitted_cup(q)
            fitting.append(
                [
                    seed,
                    st.LABELS[j],
                    "D059" if chosen is q else "D063",
                    q["installed_mm"],
                    chosen["depth_mm"],
                    chosen["travel_mm"],
                    chosen["bottom_N"],
                ]
            )
    table(
        OUT / (prefix + "-cups.csv"),
        "seed station part installed_mm depth_mm travel_mm bottom_N".split(),
        fitting,
    )
    todo = [(prefix, beam, r) for beam in BEAMS for r in st.h.read(prefix + "-" + beam)]
    with ProcessPoolExecutor(8) as pool:
        rows = [r for group in pool.map(impacts, todo, chunksize=2) for r in group]
    print(prefix, moving(prefix=="keyed"), len(rows), len(set(x[0] for x in rows if not x[-1])), flush=True)
    table(
        OUT / (prefix + "-impacts.csv"),
        ["seed", "beam", "station", "stiffness_N_mm", "pad_N_mm", *COLS],
        rows,
    )


if __name__ == "__main__":
    for prefix in COHORTS:
        if prefix in sys.argv:
            run(prefix)
