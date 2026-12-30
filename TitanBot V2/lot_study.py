"""Encoder and drive comparison. Includes the stall event and finer dynamics."""

from dataclasses import replace
from concurrent.futures import ProcessPoolExecutor
import sys
from collections import Counter
from design import OUT, table, save
from buffered import M, drive
from validation import read, setup
from grasp import trial
from protocol import TRIPS
from regulated import Supply
from mecanum import LABELS


def compare(args):
    series, index, mode, dt = args
    units, channels = setup(series, "broad")
    seed, fit, pair, torques, *_ = units[index]
    assert pair is not None
    log = []
    out = trial(
        seed,
        fit=fit,
        profile="washer",
        drag=[t * 0.001 for t in torques],
        pickups=channels[index],
        dt=dt * 0.001,
        supply=Supply(seed, "installed"),
        drive=replace(drive(seed, series), transitions=mode),
        control_trace=log,
    )
    previous = last = [0] * 4
    worst = [0] * 4
    traces = []
    for now, counts, pwm, speed, state in log:
        last = [
            now if c != p or abs(u) < 0.36 else prior
            for c, p, u, prior in zip(counts, previous, pwm, last, strict=True)
        ]
        age = [now - t for t in last]
        worst = [max(w, a) for w, a in zip(worst, age, strict=True)]
        previous = counts
        if 2500 <= now <= 3750 and index == 111:
            traces.append(
                [
                    series,
                    seed,
                    mode,
                    dt,
                    now,
                    TRIPS[state],
                    *counts,
                    *age,
                    *[round(float(x), 7) for x in (*speed, *pwm)],
                ]
            )
        if state != 1:
            break
    return [series, seed, mode, dt, *out[4:7], *worst, now, TRIPS[state], out[-1]], traces


def pilot():
    # Screen on development cases only. Vary controller while holding forks fixed.
    jobs = []
    for tag, baseline in (("matched", "buffered"), ("screened", "validation")):
        data = read(baseline + "-broad")
        cases = {
            min(range(len(data)), key=lambda i: float(data[i][k]))
            for k in ("forward_m", "strafe_m", "yaw_rad")
        }
        cases.update(i for i, d in enumerate(data) if d["status"] != "ok")
        jobs.extend(
            (tag, i, m, t)
            for i in sorted(cases)
            for m in (1, 2, 3, 4, 5, 6)
            for t in (1, 0.5, 0.25)
        )
    jobs.extend(("validation", 111, 2, t) for t in (1, 0.5, 0.25))
    with ProcessPoolExecutor(5) as pool:
        rows, frames = zip(*pool.map(compare, jobs), strict=True)
    table(
        OUT / "lot-turns.csv",
        "series seed profile step_ms forward_m strafe_m yaw_rad".split()
        + [k + "_age_ms" for k in LABELS]
        + ["ms", "trip", "status"],
        rows,
    )
    table(
        OUT / "lot-turn-traces.csv",
        "series seed profile step_ms ms trip".split()
        + [k + "_" + unit for unit in ("ticks", "age_ms", "rad_s", "previous_pwm") for k in LABELS],
        [r for f in frames for r in f],
    )
    print(Counter((r[2], r[-1]) for r in rows if r[0] != "validation"))


def summary():
    summary = {}
    pairs = []
    for prefix, (start, _) in M.items():
        incoming = read(prefix + "-lot")
        groups = Counter(r["seed"] for r in incoming)
        chosen = Counter(r["seed"] for r in incoming if int(r["accepted"]))
        runs = read(prefix + "-system")
        screen = [
            r for r in read(prefix + "-screen") if r["case"] in ("F_bright", "F_narrow_bright")
        ]
        assert len(groups) == len(runs) == 320 and len(screen) == 640
        previously = {"matched": "buffered", "screened": "validation"}.get(prefix)
        if previously:
            before = read(previously + "-system")
            for a, b in zip(before, runs, strict=True):
                assert a["seed"] == b["seed"]
                if a["combined"] != "1" or b["combined"] != "1" or a["K_failure"]:
                    pairs.append(
                        [
                            b["seed"],
                            a["K_failure"],
                            a["combined"],
                            a["failures"],
                            b["combined"],
                            b["failures"],
                        ]
                    )
        for i, r in enumerate(runs):
            assert int(r["seed"]) == start + i
            assert (chosen[r["seed"]] < 4) == ("fork_stock" in r["failures"])
        summary[prefix] = dict(
            n=len(runs),
            passed=sum(int(r["combined"]) for r in runs),
            used=len(incoming),
            max_lot=max(groups.values()),
            lot_sizes=dict(sorted(Counter(groups.values()).items())),
            short=sum(chosen[k] < 4 for k in groups),
            min_clearance_mm=min(float(r["min_clearance_mm"]) for r in screen),
            max_open_V=max(float(r["max_open_V"]) for r in screen),
            min_blocked_V=min(float(r["min_blocked_V"]) for r in screen),
        )
    save("lot-comparison.json", summary)
    table(
        OUT / "lot-comparison.csv", "seed K_reason L_pass L_reason M_pass M_reason".split(), pairs
    )
    print(summary)


if __name__ == "__main__":
    if "--pilot" in sys.argv:
        pilot()
    if "--summary" in sys.argv:
        summary()
