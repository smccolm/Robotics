"""Run V with the same accepted O specimens and continuous payload as U."""

from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from dataclasses import replace
import os
import sys

from design import OUT, table
from recovery_study import HEADER, SCOPE, run_one
from validation import setup
from window_trials import Window
from verified_pwm import Timing

PLAN = {
    "broad": 320,
    "narrow": 320,
    "slow": 32,
    "fast": 32,
    "fault": 32,
    "release_bus": 32,
    "read_error": 32,
}
COLUMNS = (
    HEADER
    + "phase_us ppm bus_slack_us servo_setting_V delivered_pairs failed_at_ms mixed_pair max_error_us latched power_end torque_enabled_end".split()
)


def settings(group, i):
    # The two beams share the exact same clock origin and rail per specimen.
    t = Timing(
        phase_us=(i * 7733) % 20000,
        ppm=(-50, 0, 50)[i % 3],
        output=(5.04, 5.06, 5.08)[(i // 3) % 3],
    )
    if group == "slow":
        t = replace(
            t,
            source=2.81,
            sink=0.325,
            tau_us=27663,
            high=2.25,
            low=0.85,
            extra_us=1400,
            cutoff=2.0,
        )
    if group == "fast":
        t = replace(t, source=3.59, tau_us=22186, high=1.45, low=0.99, capacitance=47)
    if group == "release_bus":
        # Place a partial STOP after ALLOW sampling but before both jaw edges.
        t = replace(t, phase_us=2600, ppm=0)
    return t


def evaluate(job, bleed=False, *, foot=None, probe=None, stand_probe=None, dt=1., rear=False, level=None):
    group, i, unit, pickup = job
    timing = settings(group, i)
    if bleed:
        if bleed in ("drain","series","initial","loop","edge"):
            from drain_study import profile
        else:
            from bleed_study import profile
        timing = profile(group, i, timing)
    if rear=="ag_live":
        from ag_profile import timing_for
        timing=timing_for(timing,i)
    elif rear=="af_live":
        from ag_profile import with_bypass
        timing=with_bypass(timing)
    beam = "narrow" if group == "narrow" else "broad"
    # Terminate after left OFF_L during cruise or release. Must trip BUS,
    # even when a redundant command would have read back correctly.
    cut = {
        "fault": (2000, 7, None),
        "release_bus": (7200, 7, None),
        "read_error": (2000, 12, (i * 7) % 128),
    }.get(group)
    row, trace = run_one(
        (group, beam, dt, unit, pickup), foot=foot, probe=probe, stand_probe=stand_probe, rear=rear, level=level,
        window=Window(phase=timing.phase_us / 1000, servo=timing.output),
        timing=timing,
        interrupt=cut, three_series=bleed if bleed in ("initial","loop","edge") else bleed == "series",
    )
    return row, trace


def study(quick=False, bleed=False):
    from functools import partial
    tag = "aa" if bleed=="edge" else "z" if bleed=="loop" else "y-first" if bleed=="initial" else "y" if bleed == "series" else "x" if bleed == "drain" else "w" if bleed else "v"
    extra=["handoffs","truncated_left","truncated_right"] if bleed=="edge" else []
    inputs = {k: setup("o-trial", k) for k in ("narrow", "broad")}
    jobs = []
    for group, n in PLAN.items():
        units, probes = inputs["narrow" if group == "narrow" else "broad"]
        jobs.extend((group, i, units[i], probes[i]) for i in range(1 if quick else n))
    rows = []
    with ProcessPoolExecutor(max_workers=min(12, os.cpu_count() or 1)) as pool:
        for row, trace in pool.map(partial(evaluate, bleed=bleed), jobs):
            rows.append(row)
            if trace or len(rows) % 80 == 0:
                print(
                    len(rows),
                    row[:2],
                    row[-15:],
                    Counter(x[COLUMNS.index("failures")] for x in rows),
                    flush=True,
                )
            if trace and not quick:
                table(OUT / (tag + "-" + row[0] + ".csv"), SCOPE, trace)
    if not quick:
        table(OUT / (tag + "-missions.csv"), COLUMNS + extra, rows)


if __name__ == "__main__":
    from window_board import option
    study("--quick" in sys.argv, "initial" if "--initial-3s" in sys.argv else "series" if "--series" in sys.argv else option(sys.argv))
