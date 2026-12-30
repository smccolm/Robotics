"""Revision H incoming dimensions, assembly method and two loaded replays."""

from dataclasses import replace
import csv
import sys
import numpy as np
import random
from scipy.stats import beta

import wheel_drive
import fork_fit
import pickup
from design import save, OUT, table
from mecanum import LABELS

START = 520000
STREAM = 1367011
PROOF = 30.0
ALLOW = PROOF / 1.5
# Integrated response at 1 ms. Also check selected trajectories at shorter steps.
N = pickup.N


def stack(seed):
    # Same build for both methods. Error model is in mm, uniform except
    # where we explicitly combine two independent observations.
    r = random.Random(1913000 + seed)

    def e(x):
        return r.uniform(-x, x)

    def one():
        tip = e(0.10)
        length = 36.6 + tip + e(0.10)
        gauge = 7.40 + e(0.035)
        hub = 23.8 + e(0.20)
        cap = 1.6 + e(0.03)
        grip = length + gauge + hub + cap
        rod = 72.40 + e(0.06)
        nut = 1.70 + e(0.06)
        fixed = 69.60 + e(0.05) - grip
        # Control by indicated free travel. Readback and adjustment errors.
        gap = 0.20 + e(0.02) + e(0.025)
        return dict(
            shaft_mm=length,
            hub_mm=hub,
            grip_mm=grip,
            rod_mm=rod,
            nut_mm=nut,
            fixed_mm=fixed,
            set_mm=gap,
            seat_mm=tip + gauge - 7.40 + e(0.08),
            bottom_mm=1.07 + e(0.18) + e(0.04),
            bore_mm=2 + e(0.02),
            rod_OD_mm=1.52 + e(0.015),
            # Relative radial errors include straightness, runout, coaxiality.
            offset_mm=abs(e(0.04)) + abs(e(0.06)) + abs(e(0.035)),
        )

    return [one() for _ in LABELS]


def margins(row, method):
    gap = row[method]
    projected = row["rod_mm"] - row["nut_mm"] - row["grip_mm"] - gap
    return dict(
        free=gap - 0.10,
        loose=0.30 - gap,
        projection=projected - 0.35,
        runout=5.6 - row["nut_mm"] - projected - 0.70,
        # Governed by passage of the M1.6 tip, then by the shank.
        passage=(row["bore_mm"] - max(row["rod_OD_mm"], 1.6)) / 2 - row["offset_mm"],
        bottom=row["bottom_mm"] - 0.25,
    )


def drive(seed):
    d = wheel_drive.sample(seed, True)
    return replace(
        d,
        wheels=tuple(
            replace(w, seat=row["seat_mm"], travel=row["set_mm"])
            for w, row in zip(d.wheels, stack(seed), strict=True)
        ),
    )


def mission():
    drives = [drive(i) for i in range(START, START + N)]
    pickup.mission(START, STREAM, "retained", drives, fork_fit.screen)


def refine(args):
    from grasp import plant, command
    from regulated import Supply, specimens

    seed, step = args
    idx = seed - START
    d = fork_fit.screen(STREAM)
    sensors = pickup.channels(d, pickup.measure(d, pickup.FINAL, "bright"))[idx]
    torques = specimens(N, START)[idx][3]
    r = plant(
        seed,
        profile="washer",
        dt=step * 0.001,
        drag=tuple(v * 0.001 for v in torques),
        drive=drive(seed),
    )
    r.drive_supply = Supply(seed, "installed")
    r.encoders = sensors
    r.axle_trace = []
    r.arm()
    marks = []
    for tick in range(625):
        if tick < 425:
            command(r)
        r.step()
        r.tool.observe(r, False)
        if tick in (159, 259, 359):
            marks.append(r.pose())
    trace = np.asarray(r.axle_trace)
    i, j = np.unravel_index(trace[:, 5:].argmax(), trace[:, 5:].shape)
    if seed == 520275 and step == 1:
        table(
            OUT / "retainer-trace.csv",
            ["ms", *[k + "_mm" for k in LABELS], *[k + "_N" for k in LABELS]],
            np.round(trace, 7),
        )
    return [
        seed,
        step,
        *np.round(
            [marks[1][1] - marks[0][1], -trace[:, 5:].min(), trace[i, 5 + j], trace[i, 0]], 7
        ),
        LABELS[j],
    ]


def convergence():
    from concurrent.futures import ProcessPoolExecutor

    # Extreme stop reactions and borderline motion at 1 ms, plus one index control.
    with (OUT / "retained-broad.csv").open() as f:
        trials = [r for r in csv.DictReader(f) if r["FL_pull_N"]]
    seeds = {START, *[int(r["seed"]) for r in trials if "motion" in r["status"]]}
    for field in ("push_N", "pull_N"):
        ranked = sorted(trials, key=lambda r: max(float(r[k + "_" + field]) for k in LABELS))
        seeds.update(int(r["seed"]) for r in ranked[-3:])
    # Retain the historical trace even if a revised mass changes the extreme set.
    seeds.add(520275)
    with ProcessPoolExecutor(6) as pool:
        rows = list(
            pool.map(refine, [(seed, step) for seed in sorted(seeds) for step in (1, 0.5, 0.25)])
        )
    table(
        OUT / "retainer-step.csv",
        ["seed", "step_ms", "strafe_m", "push_N", "pull_N", "at_ms", "station"],
        rows,
    )
    print(rows, flush=True)


def read(stem):
    with (OUT / (stem + ".csv")).open() as f:
        return list(csv.DictReader(f))


def mechanics():
    # Wrench torque is a verification limit, not a recommended tightening
    # torque. Use the smaller runout (1.08 mm) for combined stress.
    import math

    dia = 1.08
    tension = PROOF / (math.pi * dia**2 / 4)
    torque = 20.0
    shear = 16 * torque / (math.pi * dia**3)
    combined = 2 * math.hypot(tension, math.sqrt(3) * shear)
    assert combined < 725.0
    # Recover the relative speed immediately before crossing a stop.
    # v [mm/ms] = m/s. Bracket undamped energy using the full moving
    # mass; the axial spring of the bar alone is the stiff endpoint.
    trace = np.loadtxt(OUT / "retainer-trace.csv", skiprows=1, delimiter=",")
    v = np.diff(trace[:, 1:5], axis=0) / np.diff(trace[:, 0, None], axis=0)
    speed = float(np.abs(v).max())
    mass = wheel_drive.mass()["assembly_g"] / 1000
    rod_k = 190000 * math.pi * 1.52**2 / 4 / 72.4
    impact = []
    for k in [100, 250, 500, 1000, 2000, rod_k]:
        peak = speed * math.sqrt(1000 * k * mass)
        impact.append([round(k, 4), round(peak, 5), round(peak / k, 6)])
    table(OUT / "axle-impact.csv", ["stiffness_N_mm", "peak_N", "stroke_mm"], impact)
    return dict(
        proposed_proof_N=PROOF,
        torque_screen_mNm=torque,
        nominal_tension_MPa=tension,
        combined_MPa=combined,
        bar_yield_ratio=725 / combined,
        cap_pressure_MPa=PROOF / (math.pi * (3**2 - 1.72**2)),
        bearing_shear_MPa=PROOF / (math.pi * 1.25 * 0.5 * (1.2 - 0.35)),
        speed_m_s=speed,
        energy_mJ=500 * mass * speed**2,
        limit_stiffness_N_mm=PROOF**2 / (1000 * mass * speed**2),
        impact=impact,
    )


def study():
    d = pickup.study(START, STREAM, "retained", fork_fit.screen)
    fork_rows, fork = fork_fit.paired(STREAM, START)
    table(
        OUT / "retained-selection.csv",
        ["seed", *LABELS, "spare", "replace", "before", "after"],
        fork_rows,
    )
    rows = read("retained-joint")
    beams = [read("retained-" + p) for p in ("broad", "narrow")]
    assert len(rows) == N
    cases = []
    samples = []
    push_max = pull_max = 0.0
    lag = 0.0
    for i, original in enumerate(rows):
        seed = START + i
        assert all(int(r["seed"]) == seed for r in [original, beams[0][i], beams[1][i]])
        fixed = adjust = load = True
        push = pull = 0.0
        for station, p, w in zip(LABELS, stack(seed), drive(seed).wheels, strict=True):
            a = min(margins(p, "fixed_mm").values()) >= 0
            b = min(margins(p, "set_mm").values()) >= 0
            fixed &= a
            adjust &= b
            samples.append(
                [
                    seed,
                    station,
                    *np.round(list(p.values()), 7),
                    w.free,
                    w.offset,
                    w.dr,
                    w.phase,
                    int(a),
                    int(b),
                ]
            )
            for cohort in beams:
                r = cohort[i]
                if r["status"] == "insert":
                    load = False
                    continue
                push = max(push, float(r[station + "_push_N"]))
                pull = max(pull, float(r[station + "_pull_N"]))
                lag = max(
                    lag,
                    -float(r[station + "_low_mm"]),
                    float(r[station + "_high_mm"]) - p["set_mm"],
                )
        load &= max(pull, push) <= ALLOW
        push_max = max(push, push_max)
        pull_max = max(pull, pull_max)
        passed = original["joint"] == "1" and adjust and load
        cases.append(
            [
                seed,
                int(fixed),
                int(adjust),
                int(load),
                int(original["joint"]),
                int(passed),
                push,
                pull,
                original["failures"],
            ]
        )
    table(
        OUT / "retained-dimensions.csv",
        [
            "seed",
            "station",
            *stack(START)[0].keys(),
            "free_rad",
            "wheel_eccentricity_mm",
            "dr_mm",
            "phase_rad",
            "fixed_pass",
            "set_pass",
        ],
        samples,
    )
    table(
        OUT / "retained-system.csv",
        [
            "seed",
            "all_fixed",
            "all_adjusted",
            "load_pass",
            "both_missions_thermal_optical",
            "combined",
            "push_N",
            "pull_N",
            "prior_failures",
        ],
        cases,
    )
    k = sum(r[5] for r in cases)
    checks = read("retainer-step")
    summary = []
    for step in ("1", "0.5", "0.25"):
        batch = [r for r in checks if float(r["step_ms"]) == float(step)]
        summary.append(
            [
                float(step),
                len(batch),
                max(float(r["push_N"]) for r in batch),
                max(float(r["pull_N"]) for r in batch),
                sum(float(r["strafe_m"]) < 0.075 for r in batch),
            ]
        )
    window = np.loadtxt(OUT / "retainer-trace.csv", skiprows=1, delimiter=",")
    t = window[np.argmax(window[:, 7]), 0]
    report = dict(
        forks=fork,
        n=N,
        passed=k,
        lower=float(beta.ppf(0.05, k, N - k + 1)) if k else 0.0,
        fixed=sum(r[1] for r in cases),
        set=sum(r[2] for r in cases),
        push_N=push_max,
        pull_N=pull_max,
        threshold_N=ALLOW,
        stop_penetration_mm=lag,
        negative_control=d["cases"]["F_excess"]["passed"],
        step=summary,
        mechanics=mechanics(),
        trace=window[abs(window[:, 0] - t) <= 25].tolist(),
        chart=[r[:8] for r in cases],
    )
    save("retention.json", report)
    print({k: v for k, v in report.items() if k not in ("chart", "trace")}, flush=True)


if __name__ == "__main__":
    if "--mission" in sys.argv:
        mission()
    if "--refine" in sys.argv:
        convergence()
    study()
