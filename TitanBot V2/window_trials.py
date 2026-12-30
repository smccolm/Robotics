"""Matched U experiments with the original S jaw controller and fixed O specimens."""

from concurrent.futures import ProcessPoolExecutor
from collections import Counter
from typing import NamedTuple
import os
import sys

from design import OUT, table
from recovery_study import HEADER, SCOPE, run_one
from validation import setup


# Screen the fixed B21 under load. This is a selection criterion, not an
# adjustment on the module or a guarantee that a purchased unit qualifies.
SETPOINTS = (5.04, 5.06, 5.08)
SERVO_FLOOR = 4.8


class Window(NamedTuple):
    admit_ms: int = 40
    phase: int = 0
    memory_ms: int = 200
    cut_us: int | None = None
    logic: float = 0.040
    servo: float = SETPOINTS[1]
    floor: float = SERVO_FLOOR


# Bracket first valid edge (10..70 ms) on the 10 ms controller grid.
# The adverse controls intentionally defeat the pulse or power gate.
PLAN = {
    "lower": (Window(10, 10, 10), 32),
    "upper": (Window(60, 10), 32),
    "broad": (Window(), 320),
    "narrow": (Window(), 320),
    "forced": (Window(cut_us=1412, memory_ms=100), 32),
    "bypass": (Window(memory_ms=60000), 32),
}


def evaluate(args):
    return run_one(args, window=PLAN[args[0]][0])


def study(quick=False):
    by_beam = {b: setup("o-trial", b) for b in ("narrow", "broad")}
    jobs = []
    for group, (_, n) in PLAN.items():
        beam = "narrow" if group == "narrow" else "broad"
        units, pickups = by_beam[beam]
        jobs.extend(
            (group, beam, 1.0, units[i], pickups[i]) for i in range(1 if quick else n)
        )
    rows = []
    with ProcessPoolExecutor(max_workers=min(12, os.cpu_count() or 1)) as pool:
        for row, trace in pool.map(evaluate, jobs):
            rows.append(row)
            if trace or len(rows) % 100 == 0:
                print(
                    len(rows),
                    row[:2],
                    row[-4:],
                    Counter(r[-1] for r in rows),
                    flush=True,
                )
            if trace and not quick:
                # Terminal voltage is defined here only during pulse delivery.
                # The RC decay is a separate electrical trace.
                for values in trace:
                    if not values[3]:
                        values[SCOPE.index("servo_V")] = ""
                table(OUT / ("u-" + row[0] + ".csv"), SCOPE, trace)
    if not quick:
        table(OUT / "u-missions.csv", HEADER, rows)


if __name__ == "__main__":
    study("--quick" in sys.argv)
