"""Revision F. Pair the two beam profiles, ambient current and four motors on one build.
The original two cohorts can be compared against E. Only the fresh cohort feeds
its own four threshold pairs into the loaded mission. No physical evidence.
"""

import csv
import sys
from collections import Counter
from dataclasses import dataclass
import numpy as np
from scipy.stats import beta

import axle as g
from optics import Encoder
from optical_study import optical_inputs
from design import OUT, save, table

N = 320
START = 260000
STREAM = 470003
CASES = ("dim", "broad", "narrow", "bright", "narrow_bright", "excess")
# Pin leakage is an adverse sensitivity assumption, independent of optical current.
INPUT = 5e-6
DARK = 0.1e-6
TARGET = 30e-6


@dataclass(frozen=True)
class Plan:
    name: str
    pull: float
    width: float
    tip: bool


ORIGINAL = Plan("E", 47000, 1.15, False)
RESISTOR = Plan("pull_only", g.PULL, 1.15, False)
FINAL = Plan("F", g.PULL, g.WINDOW, True)


def draw(seed, *, parts=None):
    rng = np.random.default_rng(seed)
    (
        location,
        stack,
        tip,
        centre,
        bottom,
        disk,
        axial,
        v,
        pull_error,
        current,
        stray,
        placement,
        loss,
    ) = optical_inputs(N, rng, parts=parts)

    def delta(amp):
        return rng.uniform(-amp, amp, (N, 4))

    # Location, nominal fixture, slot depth, disk and source draws shared with E.
    # A different registration error and etch tolerance on each of the foil edges.
    return dict(
        err=0.25 * location,
        tip=tip,
        centre=centre,
        bottom=bottom,
        disk=disk,
        axial=axial,
        v=v,
        pull_error=pull_error,
        current=current,
        stray=stray,
        loss=loss,
        placement=(placement, delta(0.08)),
        etch=(delta(0.03), delta(0.03)),
        gauge=delta(0.01),
        projection=delta(0.01),
        radial=np.abs(delta(0.1)),
        slot=g.SLOT + delta(0.03),
        rise=1.90 + delta(0.25),
        fall=1.05 + delta(0.25),
    )


def measure(d, plan, case):
    half = 0.4 if case.startswith("narrow") else 1.8
    # The 30 uA gate has to pass across light changes. Check the open level at
    # zero stray current and the opaque level at the full requested exposure.
    ambient = {"bright": TARGET, "narrow_bright": TARGET, "excess": 50e-6, "dim": 0.0}.get(
        case, d["stray"]
    )
    err = d["err"] + d["gauge"]
    axis = g.AXIS + err + d["centre"]
    floor = g.FLOOR + err + d["tip"] - d["bottom"]
    # Common clear field of opposing windows. Endpoint rays parallel to shaft.
    mid = (g.READ_RADIUS + err - d["projection"]) if plan.tip else floor - 1.90
    low, top = axis - half, axis + half
    for delta, width_err in zip(d["placement"], d["etch"]):
        w = 0.5 * (plan.width + width_err)
        low = np.maximum(low, mid + delta - w)
        top = np.minimum(top, mid + delta + w)
    rim = d["disk"] - d["radial"]
    root = g.ROOT_RADIUS + 0.27 + d["radial"]
    leak = np.maximum(0, top - np.maximum(low, rim)) / (2 * half)
    flux = np.maximum(0, np.minimum(top, rim) - np.maximum(low, root)) / (2 * half)
    # Worst-case full illumination and worst-case rim leakage are bounded
    # separately. The source gain is common across those two conditions.
    photo = d["current"] * flux * d["loss"]
    bias = DARK + ambient + leak * d["current"]
    pull = plan.pull * (1 + d["pull_error"])
    v = d["v"]
    opened = np.maximum(0.4, v - (photo - INPUT) * pull)
    blocked = np.maximum(0.4, v - (bias + INPUT) * pull)
    margin = np.minimum(0.70 - opened, blocked - 2.40)
    edge = (
        g.MOTOR_X - g.TIP + err - g.PROJECTION - d["projection"]
        if plan.tip
        else floor - g.MASK_LENGTH
    )
    gaps = {
        "floor": floor - d["disk"] - d["radial"],
        "side": d["axial"] - 0.15,
        "boss": edge - 4 - d["radial"],
    }
    clearance = np.minimum.reduce(list(gaps.values()))
    # One tick is a complete slot-to-tooth transition. Do not credit motion
    # for a channel whose collector never traverses both thresholds.
    ok = (clearance > 0.1) & (margin > 0)
    return dict(
        ok=ok.all(axis=1),
        lv=opened.max(axis=1),
        hv=blocked.min(axis=1),
        clearance=clearance.min(axis=1),
        gaps=gaps,
        margin=margin.min(axis=1),
        radius=0.5 * (low + top),
        current=photo,
        bias=bias,
        pull=pull,
    )


def channels(d, m):
    return [
        [
            Encoder(
                float(m["radius"][i, j]),
                float(d["disk"][i, j]),
                dark=float(m["bias"][i, j]),
                current=float(m["current"][i, j]),
                pull=float(m["pull"][i, j]),
                rail=float(d["v"][i, j]),
                width=float(d["slot"][i, j]),
                rise=float(d["rise"][i, j]),
                fall=float(d["fall"][i, j]),
            )
            for j in range(4)
        ]
        for i in range(N)
    ]


def mission(start=START, stream=STREAM, prefix="pickup", drives=None, prepare=draw):
    from regulated import holdout
    from acm_fit import run

    data = prepare(stream)
    for beam, case in [("broad", "bright"), ("narrow", "narrow_bright")]:
        stem = prefix + "-" + beam
        sensors = channels(data, measure(data, FINAL, case))
        holdout("wide", optical=(stem, start, sensors), drives=drives)
        run(stem, stem + "-acm")


def bases(stem):
    with (OUT / (stem + ".csv")).open() as f:
        rows = [r for r in csv.DictReader(f) if r["process"] == "finished"]
    assert len(rows) == N
    return rows


def study(first_seed=START, optical_stream=STREAM, prefix="pickup", prepare=draw):
    candidates = [ORIGINAL, RESISTOR, FINAL]
    for pull in (15000, 18000, 20000, 22000, 24000, 27000, 33000, 47000):
        for w in (1.15, 1.5, 1.8):
            candidates.append(Plan(f"{pull}-{w}", pull, w, True))
    pairs = []
    for stream, stem in [(9608, "acm-fit"), (730294, "axle-acm")]:
        d = draw(stream)
        prior = np.array([int(row["passed"]) for row in bases(stem)], bool)
        for p in candidates:
            cases = [measure(d, p, case)["ok"] for case in CASES]
            combined = prior & np.logical_and.reduce(cases[:-1])
            pairs.append(
                [
                    stream,
                    p.name,
                    p.pull,
                    p.width,
                    "tip" if p.tip else "floor",
                    *[int((ok & prior).sum()) for ok in cases],
                    int(combined.sum()),
                ]
            )
    table(
        OUT / "pickup-comparison.csv",
        ["seed", "revision", "ohms", "width_mm", "datum", *CASES, "joint_excluding_excess"],
        pairs,
    )
    # A third, independent population, with both full motion replays.
    d = prepare(optical_stream)
    first, second = [bases(f"{prefix}-" + name + "-acm") for name in ("broad", "narrow")]
    assert (
        [int(r["seed"]) for r in first]
        == [int(r["seed"]) for r in second]
        == list(range(first_seed, first_seed + N))
    )
    prior = np.array([int(a["passed"]) and int(b["passed"]) for a, b in zip(first, second)], bool)
    rows = []
    results = {}
    chart = [[first_seed + i, int(p)] for i, p in enumerate(prior)]
    joint = prior.copy()
    failures = [
        set(a["failed_gates"].split() + b["failed_gates"].split()) for a, b in zip(first, second)
    ]
    for plan, case in [(ORIGINAL, "bright"), (RESISTOR, "bright"), *((FINAL, k) for k in CASES)]:
        m = measure(d, plan, case)
        code = f"{plan.name}_{case}"
        joint_case = plan == FINAL and case != "excess"
        flags = prior & m["ok"]
        if joint_case:
            joint &= m["ok"]
        results[code] = dict(
            optics=int(m["ok"].sum()),
            passed=int(flags.sum()),
            min_high=round(float(m["hv"].min()), 5),
            max_low=round(float(m["lv"].max()), 5),
        )
        for i in range(N):
            rows.append(
                [
                    first_seed + i,
                    code,
                    int(prior[i]),
                    int(m["ok"][i]),
                    int(flags[i]),
                    *[round(float(m[k][i]), 6) for k in ["clearance", "margin", "lv", "hv"]],
                ]
            )
            if joint_case:
                if m["clearance"][i] <= 0.10:
                    failures[i].add("clearance")
                if m["margin"][i] <= 0:
                    failures[i].add("contrast")
            if code in ("E_bright", "pull_only_bright", "F_excess"):
                chart[i].append(int(flags[i]))
    for i, row in enumerate(chart):
        row.append(int(joint[i]))
    k = int(joint.sum())
    assert all(not failures[i] if passed else bool(failures[i]) for i, passed in enumerate(joint))
    gaps = measure(d, FINAL, "bright")["gaps"]
    table(
        OUT / f"{prefix}-gaps.csv",
        ["seed", "channel", "floor_mm", "side_mm", "boss_mm"],
        [
            [first_seed + i, j + 1, *[round(float(matrix[i, j]), 6) for matrix in gaps.values()]]
            for i in range(N)
            for j in range(4)
        ],
    )
    report = dict(
        gaps={
            name: dict(
                minimum_mm=round(float(matrix.min()), 6),
                builds_below_limit=int((matrix.min(axis=1) <= 0.1).sum()),
            )
            for name, matrix in gaps.items()
        },
        start=first_seed,
        stream=optical_stream,
        n=N,
        pre=int(prior.sum()),
        passed=k,
        lower=float(beta.ppf(0.05, k, N - k + 1)) if k else 0.0,
        negative_control_uA=50,
        failures=dict(Counter(key for f in failures for key in sorted(f))),
        cases=results,
        charts=chart,
        matched=[r for r in pairs if r[1] in ["E", "pull_only", "F"]],
    )
    table(
        OUT / f"{prefix}-screen.csv",
        [
            "seed",
            "case",
            "motion_and_cooling",
            "optical_gate",
            "combined",
            "min_clearance_mm",
            "min_margin_V",
            "max_open_V",
            "min_blocked_V",
        ],
        rows,
    )
    table(
        OUT / f"{prefix}-joint.csv",
        [
            "seed",
            "both_missions_and_cooling",
            "old_30uA",
            "resistor_only_30uA",
            "excess_50uA",
            "joint",
            "failures",
        ],
        [[*row, " ".join(sorted(why))] for row, why in zip(chart, failures)],
    )
    save(f"{prefix}.json", report)
    print({k: v for k, v in report.items() if k not in ("charts", "cases")})
    return report


if __name__ == "__main__":
    if "--mission" in sys.argv:
        mission()
    study()
