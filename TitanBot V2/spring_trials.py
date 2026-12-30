"""Wheel seating option. Screening inputs are independent of mission outcomes."""

import os

os.environ["OPENBLAS_NUM_THREADS"] = "1"
from dataclasses import replace
from functools import lru_cache
import random
import sys
import numpy as np

import retention_study as h
import pickup
import fork_fit
from design import ROOT, OUT, table
from mecanum import LABELS
from concurrent.futures import ProcessPoolExecutor

START = 630000
STREAM = 20261019
NEW = 720000
NEW_STREAM = 2777831
RATE = 13.993
TARGET = 9.8
CACHE = ROOT / ".cache/spring-forces"
CORNERS = (100.0, 500.0, 1500.0, 4762.0)
N = pickup.N


def springs(seed):
    rng = random.Random(1817773 + seed)
    e = lambda a: rng.uniform(-a, a)

    def one(p):
        # Published free length and OD tolerances. Rate, metrology and
        # contact drag distributions are prototype assumptions.
        free = 5.50 + e(0.19)
        od = 3.83 + e(0.15)
        rate = RATE * (1 + e(0.085))
        depth = 4.51 + e(0.02)
        base = 1 + e(0.025)
        mu = rng.uniform(0.05, 0.24)
        # Compare a fixed cup position to one measured per spring.
        gauge = free + e(0.01) - TARGET / (rate * (1 + e(0.02)))
        installed = max(4.68, min(4.92, gauge)) + e(0.02)
        preload = (free - installed) * rate
        rigid = (free - 4.80) * rate
        projection = p["rod_mm"] + 5.6 - p["nut_mm"] - p["grip_mm"] - base - installed
        return dict(
            free_mm=free,
            OD_mm=od,
            rate_N_mm=rate,
            depth_mm=depth,
            base_mm=base,
            nominal_N=rigid,
            installed_mm=installed,
            preload_N=preload,
            travel_mm=installed - depth,
            bottom_N=(free - depth) * rate,
            projection_mm=projection,
            runout_mm=5.6 - p["nut_mm"] - projection,
            mu=mu,
            drag_mNm=preload * mu * 2.0,
        )

    return [one(p) for p in h.stack(seed)]


def drive(seed, friction=None):
    d = h.drive(seed)
    return replace(
        d,
        seated=True,
        wheels=tuple(
            replace(
                w, travel=0.0, friction=(q["drag_mNm"] * 0.001 if friction is None else friction)
            )
            for w, q in zip(d.wheels, springs(seed), strict=True)
        ),
    )


def cache_forces(stem, seed, trace):
    CACHE.mkdir(exist_ok=True, parents=True)
    f = np.asarray(trace)
    assert f.shape == (6250, 4) and np.isfinite(f).all()
    np.save(CACHE / f"{stem}-{seed}.npy", f, allow_pickle=False)


@lru_cache(None)
def inputs(first, stream):
    from regulated import specimens

    d = fork_fit.screen(stream)
    sensors = pickup.channels(d, pickup.measure(d, pickup.FINAL, "bright"))
    return specimens(N, first), sensors


def replay(args):
    from grasp import trial
    from regulated import Supply

    seed, step, friction = args
    units, sensors = inputs(h.START, h.STREAM)
    idx = seed - h.START
    _, fit, _, torque, *_ = units[idx]
    trace = []
    row = trial(
        seed,
        fit=fit,
        profile="washer",
        dt=step * 0.001,
        drag=tuple(t * 0.001 for t in torque),
        supply=Supply(seed, "installed"),
        pickups=sensors[idx],
        drive=drive(seed, friction),
        seat_trace=trace,
    )
    force = np.asarray(trace)
    assert force.shape == (round(6250 / step), 4)
    CACHE.mkdir(exist_ok=True, parents=True)
    name = "fit" if friction is None else ("dry" if friction else "free")
    np.save(CACHE / f"pilot-{seed}-{step}-{name}.npy", force, allow_pickle=False)
    return [seed, step, name, row[4], row[5], row[6], row[-1], -force.min(), force.max()]


def pilot():
    seeds = sorted({int(r["seed"]) for r in h.read("retainer-step")})
    tasks = [
        (s, step, drag)
        for s in seeds
        for step, drag in [(1, None), (0.5, None), (0.25, None), (1, 0.0), (1, 0.005)]
    ]
    with ProcessPoolExecutor(7) as pool:
        rows = list(pool.map(replay, tasks))
    table(
        OUT / "spring-pilot.csv",
        [
            "seed",
            "step_ms",
            "friction",
            "forward_m",
            "strafe_m",
            "yaw_rad",
            "status",
            "push_N",
            "pull_N",
        ],
        rows,
    )
    print("pilot", len(rows), flush=True)


def mission(final=False):
    start, stream, prefix, mode = (
        (NEW, NEW_STREAM, "pulse", 2) if final else (START, STREAM, "spring", 0)
    )
    drives = [replace(drive(i), transitions=mode) for i in range(start, start + N)]
    pickup.mission(start, stream, prefix, drives, fork_fit.screen)
    pickup.study(start, stream, prefix, fork_fit.screen)


# Predeclared gates. Peak seat and outer reactions include preload.
def fits(q, p):
    margins = h.margins(p, "set_mm")
    return (
        7.5 <= q["preload_N"] <= 12.5
        and 0.10 <= q["travel_mm"] <= 0.58
        and q["bottom_N"] <= 21.829 - 3.03
        and q["depth_mm"] >= 3.94
        and q["projection_mm"] >= 0.35
        and q["runout_mm"] >= 0.70
        and margins["passage"] >= 0
        and margins["bottom"] >= 0
        and q["OD_mm"] <= 3.98
        and q["OD_mm"] - 1.26 > 1.6
    )


def history(seed, beam, step=1, friction="fit"):
    if beam == "pilot":
        key = f"pilot-{seed}-{step}-{friction}"
    else:
        key = ("pulse" if seed >= NEW else "spring") + f"-{beam}-{seed}"
    return np.load(CACHE / (key + ".npy"), allow_pickle=False)


def metrics(f, q, p, k, zeta, dt=1.0, step=0.01):
    from spring_impact import solve

    prev = solve(f, k, zeta, p["set_mm"], dt=dt, h=step)[0]
    now = solve(f, k, zeta, q["travel_mm"], q["preload_N"], q["rate_N_mm"], dt, step)[0]
    stroke = now[3] - now[2]
    lift = max(0.0, now[3] - q["preload_N"] / k)
    acceptable = (
        max(now[0], now[1], now[4]) <= h.ALLOW
        and lift == 0
        and now[5] == 0
        and now[6] <= 21.829 - 3.03
        and stroke <= 0.58
        and q["installed_mm"] - now[3] >= 3.94
    )
    return [max(prev[:2]), prev[4], now[0], now[1], now[4], now[5], stroke, lift, int(acceptable)]


COLS = [
    "loose_max_N",
    "loose_bearing_N",
    "seat_N",
    "cup_N",
    "bearing_N",
    "stop_N",
    "stroke_mm",
    "lift_mm",
    "pass",
]


def impact_case(args):
    seed, beam, expected = args
    if expected["status"] == "insert":
        return []
    f = history(seed, beam)
    assert f.shape == (6250, 4)
    rows = []
    for j, (label, q, p) in enumerate(zip(LABELS, springs(seed), h.stack(seed), strict=True)):
        assert abs(float(expected[label + "_push_N"]) + f[:, j].min()) < 0.000001
        assert abs(float(expected[label + "_pull_N"]) - f[:, j].max()) < 0.000001
        for k in CORNERS:
            m = metrics(f[:, j], q, p, k, 0.15)
            rows.append([seed, beam, label, k, *np.round(m[:-1], 8), m[-1]])
    return rows


def impacts(prefix="spring"):
    todo = []
    for beam in ("broad", "narrow"):
        for r in h.read(prefix + "-" + beam):
            todo.append((int(r["seed"]), beam, r))
    assert len(todo) == 2 * N
    with ProcessPoolExecutor(8) as pool:
        rows = [row for batch in pool.map(impact_case, todo, chunksize=2) for row in batch]
    table(
        OUT / (prefix + "-impacts.csv"), ["seed", "beam", "station", "stiffness_N_mm", *COLS], rows
    )
    print("force cases", len(rows), flush=True)


def pilot_case(r):
    seed = int(r["seed"])
    dt = float(r["step_ms"])
    name = r["friction"]
    f = history(seed, "pilot", r["step_ms"], name)
    rows = []
    for k in CORNERS:
        for zeta in [0.05, 0.15, 0.30] if name == "fit" else [0.15]:
            for step in [0.01, 0.005] if dt == 0.25 and name == "fit" and zeta == 0.15 else [0.01]:
                results = [
                    metrics(f[:, i], q, p, k, zeta, dt, step)
                    for i, (q, p) in enumerate(zip(springs(seed), h.stack(seed), strict=True))
                ]
                values = np.max(results, axis=0)
                rows.append(
                    [
                        seed,
                        dt,
                        name,
                        k,
                        zeta,
                        step,
                        *np.round(values[:-1], 8),
                        min(r[-1] for r in results),
                    ]
                )
    return rows


def sensitivity():
    with ProcessPoolExecutor(6) as pool:
        rows = [r for batch in pool.map(pilot_case, h.read("spring-pilot")) for r in batch]
    table(
        OUT / "spring-sensitivity.csv",
        ["seed", "step_ms", "friction", "stiffness_N_mm", "damping_ratio", "integration_ms", *COLS],
        rows,
    )
    print("pilot sensitivities", len(rows), flush=True)


if __name__ == "__main__":
    if "--final" in sys.argv:
        mission(True)
        impacts("pulse")
    if "--pilot" in sys.argv:
        pilot()
    if "--mission" in sys.argv:
        mission()
    if "--sensitivity" in sys.argv:
        sensitivity()
    if "--impact" in sys.argv:
        impacts()
