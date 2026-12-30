"""Aggregate all gates without reselecting parts after motion. Recheck the critical trajectories."""

from collections import defaultdict
from concurrent.futures import ProcessPoolExecutor
from dataclasses import replace
import sys
import numpy as np
from scipy.stats import beta
from design import OUT, table, save
import spring_trials as st
from spring_trials import h, LABELS, NEW, NEW_STREAM, START, STREAM, N, CORNERS
from spring_impact import solve


def refine_case(args):
    from grasp import trial
    from regulated import Supply

    seed, step = args
    idx = seed - NEW
    units, pickups = st.inputs(NEW, NEW_STREAM)
    _, fit, _, torque, *_ = units[idx]
    history = []
    source = Supply(seed, "installed")
    row = trial(
        seed,
        fit=fit,
        profile="washer",
        dt=step * 0.001,
        drag=tuple(t * 0.001 for t in torque),
        supply=source,
        pickups=pickups[idx],
        drive=replace(st.drive(seed), transitions=2),
        seat_trace=history,
    )
    force = np.asarray(history)
    assert len(force) == round(6250 / step)
    rows = []
    for k in CORNERS:
        for z in (0.05, 0.15, 0.3):
            runs = [
                st.metrics(force[:, i], q, p, k, z, step)
                for i, (q, p) in enumerate(zip(st.springs(seed), h.stack(seed), strict=True))
            ]
            values = np.max(runs, axis=0)
            ok = all(t[-1] for t in runs)
            rows.append(
                [
                    seed,
                    step,
                    k,
                    z,
                    row[4],
                    row[5],
                    row[6],
                    row[-1],
                    source.low,
                    source.high,
                    *np.round(values[:-1], 8),
                    int(ok),
                ]
            )
    return rows


def refine():
    # Selected stress set, not another random cohort. Four worst seats, bearings,
    # lifts, short strafes and VM minima, plus regular index probes.
    valid = [r for r in h.read("pulse-broad") if r["status"] != "insert"]
    summary = h.read("pulse-system")
    seeds = {int(r["seed"]) for r in valid[::40]}
    for rows, key in [
        (valid, "min_vm_V"),
        (valid, "strafe_m"),
        (summary, "seat_N"),
        (summary, "bearing_N"),
        (summary, "lift_mm"),
    ]:
        seeds.update(
            int(r["seed"])
            for r in sorted(
                (r for r in rows if r[key] and float(r[key]) > 0),
                key=lambda r: float(r[key]),
                reverse=key in ("seat_N", "bearing_N", "lift_mm"),
            )[:4]
        )
    with ProcessPoolExecutor(8) as pool:
        rows = [
            r
            for batch in pool.map(
                refine_case, [(s, t) for s in sorted(seeds) for t in (1, 0.5, 0.25)]
            )
            for r in batch
        ]
    table(
        OUT / "spring-refined.csv",
        [
            "seed",
            "step_ms",
            "k_N_mm",
            "zeta",
            "forward_m",
            "strafe_m",
            "yaw_rad",
            "status",
            "min_vm_V",
            "max_vm_V",
            *st.COLS,
        ],
        rows,
    )
    print("resolution cases", len(seeds), len(rows), flush=True)


def aggregate(prefix, start, stream):
    data = h.read(prefix + "-impacts")
    force = defaultdict(list)
    for r in data:
        force[int(r["seed"])].append(r)
    trials = h.read(prefix + "-joint")
    assert len(trials) == N
    summary = []
    wear = []
    for i, r in enumerate(trials):
        seed = start + i
        assert int(r["seed"]) == seed
        q = st.springs(seed)
        fit = []
        for label, s, p in zip(LABELS, q, h.stack(seed), strict=True):
            fit.append(st.fits(s, p))
            wear.append([seed, label, *np.round(list(s.values()), 7), p["set_mm"], int(fit[-1])])
        measured = all(fit)
        fixed = all(7.5 <= s["nominal_N"] <= 12.5 for s in q)
        group = force[seed]
        if group:
            combos = {(a["beam"], a["station"], float(a["stiffness_N_mm"])) for a in group}
            assert len(group) == len(combos) == 2 * len(LABELS) * len(CORNERS)
            peaks = [max(float(a[k]) for a in group) for k in st.COLS[:-1]]
            load = all(a["pass"] == "1" for a in group)
        else:
            peaks = [""] * 8
            assert r["joint"] == "0"
            load = False
        ok = r["joint"] == "1" and load and measured
        summary.append(
            [
                seed,
                int(fixed),
                int(measured),
                int(load),
                int(r["joint"]),
                int(ok),
                *peaks,
                r["failures"],
            ]
        )
    table(
        OUT / (prefix + "-dimensions.csv"),
        ["seed", "station", *st.springs(start)[0].keys(), "H_gap_mm", "pass"],
        wear,
    )
    table(
        OUT / (prefix + "-system.csv"),
        [
            "seed",
            "nominal_preload",
            "fit",
            "force",
            "prior",
            "combined",
            *st.COLS[:-1],
            "prior_failures",
        ],
        summary,
    )
    k = sum(r[5] for r in summary)
    summary = [r[:-1] for r in summary]
    active = [r for r in summary if r[6] != ""]
    stat = []
    for spring in CORNERS:
        subset = [r for r in data if float(r["stiffness_N_mm"]) == spring]
        bad = {r["seed"] for r in subset if r["pass"] == "0"}
        loose = {r["seed"] for r in subset if float(r["loose_max_N"]) > h.ALLOW}
        stat.append(
            [
                spring,
                len(loose),
                len(bad),
                *[max(float(a[key]) for a in subset) for key in st.COLS[:-1]],
            ]
        )
    _, fork = st.fork_fit.paired(stream, start)
    d = dict(
        start=start,
        n=N,
        active=len(active),
        fixed=sum(r[1] for r in summary),
        fit=sum(r[2] for r in summary),
        force=sum(r[3] for r in summary),
        prior=sum(r[4] for r in summary),
        passed=k,
        lower=float(beta.ppf(0.05, k, N - k + 1)),
        forks=fork,
        peaks=[max(r[i] for r in active) for i in range(6, 14)],
        seat_excess=sum(r[8] > h.ALLOW for r in active),
        lost_seat=sum(r[13] > 0 for r in active),
        chart=[[0 if x == "" else x for x in r] for r in summary],
        corners=stat,
    )
    print(prefix, {k: v for k, v in d.items() if k not in ("chart", "corners")}, flush=True)
    return d


def waveform():
    # Same excitation and moving mass for both contact models. Save the
    # high-stiffness event with the largest unrestrained impact for comparison.
    target = max(h.read("pulse-impacts"), key=lambda r: float(r["loose_max_N"]))
    seed = int(target["seed"])
    j = LABELS.index(target["station"])
    k = float(target["stiffness_N_mm"])
    f = st.history(seed, target["beam"])[:, j]
    p = h.stack(seed)[j]
    q = st.springs(seed)[j]
    _, loose = solve(f, k, 0.15, p["set_mm"], keep=True)
    _, cup = solve(f, k, 0.15, q["travel_mm"], q["preload_N"], q["rate_N_mm"], keep=True)
    i = np.argmax(np.abs(loose[:, 7]))
    rows = np.c_[loose[:, :3], loose[:, 7], cup[:, 2], cup[:, 4], cup[:, 5], cup[:, 7]]
    rows = np.round(rows[max(i - 500, 0) : i + 501], 7)
    table(
        OUT / "spring-impact-trace.csv",
        [
            "ms",
            "outward_N",
            "loose_mm",
            "loose_net_N",
            "seated_mm",
            "shoulder_N",
            "spring_N",
            "seated_net_N",
        ],
        rows,
    )
    table(
        OUT / "spring-excitation.csv",
        ["seed", "station", "beam", "k_N_mm", "ms", "N"],
        [[seed, LABELS[j], target["beam"], k, i + 1, v] for i, v in enumerate(f)],
    )


def report():
    a = aggregate("spring", START, STREAM)
    b = aggregate("pulse", NEW, NEW_STREAM)
    selection = []
    tuning = h.read("spring-transitions")
    for mode in range(4):
        rows = [r for r in tuning if int(r["mode"]) == mode]
        selection.append(
            [
                mode,
                len(rows),
                sum(int(r["pass"]) for r in rows),
                sum(int(r["seat_pass"]) for r in rows),
                sum(r["status"] == "ok" for r in rows),
                min(float(r["strafe_m"]) for r in rows),
            ]
        )
    first = h.read("spring-excitation")[0]
    trace = np.loadtxt(OUT / "spring-impact-trace.csv", skiprows=1, delimiter=",")
    fine = []
    for z in (0.05, 0.15, 0.30):
        for step in (1, 0.5, 0.25):
            group = [
                r
                for r in h.read("spring-refined")
                if float(r["zeta"]) == z and float(r["step_ms"]) == step
            ]
            by_seed = {r["seed"] for r in group}
            lost = {r["seed"] for r in group if r["pass"] == "0"}
            motion = {r["seed"] for r in group if r["status"] != "ok"}
            fine.append(
                [
                    z,
                    step,
                    len(by_seed),
                    len(lost),
                    len(motion),
                    len(lost | motion),
                    *[max(float(r[k]) for r in group) for k in ("seat_N", "bearing_N", "lift_mm")],
                ]
            )
    a.pop("chart")
    save(
        "preload.json",
        dict(
            initial=a, final=b, tuning=selection, refinement=fine, case=first, trace=trace.tolist()
        ),
    )
    print("replays", fine, flush=True)


if __name__ == "__main__":
    if "--trace" in sys.argv:
        aggregate("pulse", NEW, NEW_STREAM)
        waveform()
    if "--refine" in sys.argv:
        refine()
    report()
