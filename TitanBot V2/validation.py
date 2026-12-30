"""Recompute the L and M joint gates from raw measurements. No trial exclusions."""

from collections import defaultdict, Counter
from concurrent.futures import ProcessPoolExecutor
from functools import lru_cache
import sys
import numpy as np
from scipy.stats import beta
import acm_fit
from buffered import ROLLING, COHORTS, L, M, METERED, FIT, N, BEAMS, drive, forks
from regulated import specimens, Supply
import spring_trials as st
import pickup
import fork_lot
from seat_response import response, moving, PADS, O_PADS, O_DAMPING, inertia_case
from design import OUT, save, table
from thermal_guard import audit

read = st.h.read


def combine(prefix):
    start, stream = COHORTS[prefix]
    for beam in BEAMS:
        stem = prefix + "-" + beam
        acm_fit.run(stem, stem + "-acm", scheduled=True)
    sensors = (
        fork_lot.select(stream, prefix, start)
        if prefix in M or prefix in METERED
        else forks(prefix)
    )
    pickup.study(start, stream, prefix, lambda _: sensors)
    temperatures = defaultdict(list)
    for r in audit(prefix):
        temperatures[int(r[0])].append(r)
    forces = defaultdict(list)
    for r in read(prefix + "-impacts"):
        forces[int(r["seed"])].append(r)
    waveform = defaultdict(list)
    if prefix in ROLLING:
        for item in read(prefix + "-heat"):
            waveform[int(item["seed"])].append(item)
    joint = read(prefix + "-joint")
    old = read("pulse-system") if prefix in ("buffered", "matched") else None
    summary = []
    failed = Counter()
    for i, (m, j) in enumerate(zip(read(prefix + "-broad"), joint, strict=True)):
        seed = start + i
        assert seed == int(m["seed"]) == int(j["seed"])
        rows = forces[seed]
        heat = temperatures[seed]
        assert len(heat) == 3
        gates = j["failures"].split()
        if (prefix in M or prefix in METERED) and sensors["shortage"][i]:
            gates.append("fork_stock")
        if not all(a[-1] for a in heat):
            gates.append("thermal_bias")
        if prefix in ROLLING:
            curves = waveform[seed]
            if not curves or not all(r["pass"] == "1" for r in curves):
                gates.append("mission_heat")
            if curves:
                assert {(r["beam"], float(r["bias_C"])) for r in curves} == {
                    (b, z) for b in BEAMS for z in (-1.0, 0.0, 1.0)
                }
        if not rows or not all(r["pass"] == "1" for r in rows):
            gates.append("axle")
        if rows:
            cases = len(O_PADS) * len(O_DAMPING) if prefix in ROLLING else len(PADS)
            assert len(rows) == len(BEAMS) * len(st.LABELS) * len(st.CORNERS) * cases
        ok = int(j["joint"] == "1" and not gates)
        assert ok == int(not gates)
        failed.update(gates)

        def mx(k):
            return max((float(r[k]) for r in rows), default=0)

        reason = ""
        if old:
            assert int(old[i]["seed"]) == seed
            if old[i]["combined"] == "0":
                reason = {"motion": "insert", "heat": "heat", "": "shoulder"}[
                    old[i]["prior_failures"]
                ]
        summary.append(
            [
                seed,
                reason,
                m["pair"],
                m["status"],
                heat[0][2],
                heat[0][3],
                heat[0][5],
                mx("seat_N"),
                mx("cup_N"),
                mx("bearing_N"),
                mx("stroke_mm"),
                mx("compression_mm"),
                min((float(r["stop_gap_mm"]) for r in rows), default=0),
                int(j["joint"]),
                ok,
                " ".join(gates),
            ]
        )
    assert len(summary) == N
    head = "seed K_failure pair broad_status unguarded_C peak_C wait_s seat_N cup_N bearing_N stroke_mm crush_mm min_stop_gap_mm prior combined failures".split()
    table(OUT / (prefix + "-system.csv"), head, summary)
    if prefix == "buffered":
        table(OUT / "recovery.csv", head, [r for r in summary if r[1]])
    k = sum(x[-2] for x in summary)
    result = dict(
        start=start,
        n=N,
        passed=k,
        lower=float(beta.ppf(0.05, k, N - k + 1)) if k else 0.0,
        failures=dict(failed),
        recovered=sum(1 for r in summary if r[1] and r[-2]),
        pairs=dict(Counter(str(r[2]) for r in summary)),
        peak_C=max(r[5] for r in summary),
        max_pause_s=max(r[6] for r in summary),
        mean_pause_s=sum(r[6] for r in summary) / N,
        max_seat_N=max(r[7] for r in summary),
        min_stop_mm=min(r[12] for r in summary),
        loaded_mass_g=moving(inertia_case(prefix)),
        force_checks=sum(map(len, forces.values())),
        rows=[[r[0], r[7], r[8], r[9], r[-2]] for r in summary],
    )
    save(prefix + "-check.json", result)
    print(prefix, {k: v for k, v in result.items() if k != "rows"}, flush=True)


@lru_cache(None)
def setup(prefix, beam):
    start, _ = COHORTS[prefix]
    data = forks(prefix)
    from fit_station import station

    fit = station(start, N) if prefix in FIT or prefix in ROLLING else None
    return specimens(N, start, pairs=3, registration=fit), pickup.channels(
        data, pickup.measure(data, pickup.FINAL, BEAMS[beam])
    )


def replay(args):
    from grasp import trial

    prefix, seed, beam, dt = args
    units, sensors = setup(prefix, beam)
    i = seed - COHORTS[prefix][0]
    _, fit, pair, torque, *_ = units[i]
    assert pair is not None
    trace = []
    state = trial(
        seed,
        fit=fit,
        profile="washer",
        dt=dt * 0.001,
        drag=tuple(t * 0.001 for t in torque),
        supply=Supply(seed, "installed"),
        pickups=sensors[i],
        drive=drive(seed, prefix),
        seat_trace=trace,
    )
    f = np.asarray(trace)
    assert f.shape == (round(6250 / dt), 4)
    rows = []
    for z in O_DAMPING if prefix in ROLLING else (0.05, 0.15, 0.30):
        cases = [
            response(f[:, j], q, p, k, pad, z, dt, keyed=inertia_case(prefix))
            for j, (q, p) in enumerate(
                zip(st.springs(seed), st.h.stack(seed), strict=True)
            )
            for k in st.CORNERS
            for pad in (O_PADS if prefix in ROLLING else PADS)
        ]
        rows.append(
            [
                prefix,
                seed,
                beam,
                dt,
                z,
                *state[4:7],
                state[-1],
                max(r[1] for r in cases),
                max(r[6] for r in cases),
                min(r[8] for r in cases),
                int(all(r[-1] for r in cases)),
            ]
        )
    return rows


def refine(cohorts=L):
    jobs = []
    for prefix in cohorts:
        rows = read(prefix + "-system")
        seeds = {
            int(r["seed"]) for r in rows if r["K_failure"] or not int(r["combined"])
        }
        if prefix == "screened":
            seeds.update(
                int(r["seed"])
                for r in read("validation-system")
                if r["combined"] == "0"
            )
        if prefix == "rerun":
            seeds.add(920035)
        if prefix in ROLLING:
            # Retain the tightest locations found before adding the third cup length.
            seeds.add(
                {"o-match": 1250219, "o-trial": 1630209, "o-drag": 1630013}[prefix]
            )
        if prefix == "registered":
            seeds.update(
                int(r["seed"])
                for r in read("independent-system")
                if r["combined"] == "0"
            )
        if prefix in M or prefix in METERED:
            motion = read(prefix + "-broad")
            for key in ("forward_m", "strafe_m", "yaw_rad"):
                seeds.add(
                    int(
                        min((r for r in motion if r[key]), key=lambda r: float(r[key]))[
                            "seed"
                        ]
                    )
                )
            seeds = {
                s
                for s in seeds
                if rows[s - COHORTS[prefix][0]]["broad_status"] != "insert"
            }
        for key in ("seat_N", "min_stop_gap_mm", "peak_C"):
            seeds.add(
                int(
                    max(
                        rows,
                        key=lambda r: float(r[key])
                        * (-1 if key == "min_stop_gap_mm" else 1),
                    )["seed"]
                )
            )
        jobs.extend(
            (prefix, s, beam, t)
            for s in sorted(seeds)
            for beam in BEAMS
            for t in (1, 0.5, 0.25)
        )
    with ProcessPoolExecutor(8) as pool:
        results = [r for group in pool.map(replay, jobs) for r in group]
    table(
        OUT
        / (
            "buffered-refined.csv"
            if cohorts == L
            else "o-refined.csv"
            if cohorts == ROLLING
            else "meter-refined.csv"
            if "rerun" in cohorts
            else "lot-refined.csv"
        ),
        "series seed beam step_ms zeta forward_m strafe_m yaw_rad motion peak_N lift_mm stop_gap_mm axle_pass".split(),
        results,
    )
    print("replays", len(results), Counter((r[4], r[8], r[-1]) for r in results))


if __name__ == "__main__":
    for name in COHORTS:
        if name in sys.argv:
            combine(name)
    if "--refine" in sys.argv:
        refine()
    if "--lot-refine" in sys.argv:
        refine(M)
    if "--n-refine" in sys.argv:
        refine({k: v for k, v in METERED.items() if k not in ROLLING})
    if "--o-refine" in sys.argv:
        refine(ROLLING)
