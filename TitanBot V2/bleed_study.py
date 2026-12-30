"""TB-W01 model, matched to the V drive trajectories on TB-U01."""

from dataclasses import replace
from collections import Counter
from itertools import product
from math import inf, log, exp
import csv
import json
import hashlib
import sys
import numpy as np
from design import OUT, ROOT, table, save
from harness_check import pulse_test
from meter import sample, ERROR, quantize
from protocol import TRIPS
from window_study import delay_limits
from verified_pwm import Timing


def profile(group="live", i=0, t=Timing()):
    # 10-90% rise is 80% of the linear ramp. Delay and slope are measured
    # acceptance targets. Include board, harness and all servo capacitance.
    w = replace(
        t, capacitance=470, bleeders=(240,) * 4, ramp_us=2375, delay_us=250, tail_us=150
    )
    if group == "slow":
        # Combined challenge. No internal discharge, one of four branches
        # open, plus backfeed. Rotate the location of the open terminal.
        return replace(
            w,
            capacitance=564,
            bleeders=tuple(inf if k == i % 4 else 245 for k in range(4)),
            resistance=inf,
            backfeed_mA=1,
            ramp_us=3000,
            delay_us=500,
            tail_us=500,
        )
    if group == "fast":
        return replace(
            w, capacitance=564, bleeders=(235,) * 4, ramp_us=1875, delay_us=0, tail_us=0
        )
    return w


def decay(r, count, cap, feed, qod):
    # ms from permit falling. Worst covered RC and switch delay combined.
    effective = 1 / (count / r + 1 / qod)
    residual = effective * feed / 1000
    hold = delay_limits()["t_max_ms"] + 0.5
    if residual >= 0.5:
        half = None
    else:
        half = hold + effective * cap / 1000 * log((5.08 - residual) / (0.5 - residual))
    return (
        effective,
        residual,
        half,
        residual + (5.08 - residual) * exp(-(180 - hold) * 1000 / (effective * cap)),
    )


def corners():
    rows = []
    # R limits are incoming screens, inclusive of operating temperature.
    cases = [
        ("U", 1, 0, 0, 253),
        ("270", 276, 3, 1, inf),
        ("four", 245, 4, 1, inf),
        ("open", 245, 3, 1, inf),
        ("double", 245, 2, 1, inf),
        ("feed", 245, 3, 7, inf),
    ]
    for name, r, n, feed, qod in cases:
        for cap in (47, 220, 470, 564, 680):
            eq, residual, half, end = decay(r, n, cap, feed, qod)
            rows.append(
                [
                    name,
                    cap,
                    r if n else None,
                    n,
                    feed,
                    eq,
                    residual,
                    half,
                    end,
                    int(end <= 0.5),
                ]
            )
    return rows


def stress():
    rows = []
    screen = []
    for ocv, eff, vs, j in product(
        (7.4, 7.6, 8.4), (0.85, 0.9, 0.95), (5.04, 5.06, 5.08), range(4)
    ):
        for mode, amps in (
            ("steady", 1.8),
            ("stress", 3.0),
            ("startup", 0.8 * 564 * vs / 1500 + 0.20),
        ):
            shares = (
                (1 / 3,) * 3
                if j == 3
                else tuple(0.50 if k == j else 0.25 for k in range(3))
            )
            demand = tuple(amps * f for f in shares)
            # Full bleed current at source set point overstates local losses.
            extra = (vs / 235,) * 4
            bus, i, term, logic, a, b, c = sample(
                ocv, 1.54, 2.3, demand, eff, vs, window=True, bleed=extra
            )
            load = amps + sum(extra)
            margin = c - max(6, 5.75 + 0.16 * load + vs - 5)
            trips = []
            for dv, di in product((-ERROR, ERROR), repeat=2):
                t, s = pulse_test(
                    {"shunt_V": quantize(bus + dv), "pack_A": quantize(i + di)},
                    metered=True,
                )
                screen.append([mode, ocv, eff, vs, j, dv, di, bus, i, t, TRIPS[s]])
                trips.append(s)
            rows.append(
                [
                    mode,
                    ocv,
                    eff,
                    vs,
                    j,
                    *demand,
                    sum(extra),
                    load,
                    bus,
                    i,
                    logic,
                    term,
                    term - 0.012 * load,
                    margin,
                    sum(s != 1 for s in trips),
                ]
            )
    return rows, screen


def spice():
    # Interpolate only for the plot. Compute minima and crossings on the
    # original transient, including adaptive points near the switch edges.
    w = np.loadtxt(ROOT / "exports/w.dat", skiprows=1)
    t = w[:, 0] * 1000
    assert np.all(np.diff(t) > 0) and t[-1] >= 399
    off = t[np.where((w[1:, 1] < 1.65) & (w[:-1, 1] >= 1.65))[0][0] + 1]
    assert abs(off - 20) < 0.001
    cases = [
        ("u", 1, 0, 470, 0, 253),
        ("fast", 235, 4, 564, 0, inf),
        ("first", 276, 3, 564, 1, inf),
        ("open1", 245, 3, 564, 1, inf),
        ("open2", 245, 2, 564, 1, inf),
    ]
    d = {}
    for k, (key, r, count, cap, feed, qod) in enumerate(cases, 3):
        x = w[:, k]
        half = t[(t > off) & (x < 0.5)][0] - off
        upper = decay(r, count, cap, feed, qod)[2]
        if abs(half - upper) > 0.08:
            raise ValueError((key, half, upper))
        d[key] = dict(
            half_ms=round(float(half), 5),
            bound_ms=round(upper, 5),
            at180_V=round(float(np.interp(off + 180, t, x)), 6),
        )
    d["peak_A"] = [round(float(i), 6) for i in (-w[:, -2:]).max(axis=0)]
    d["data_sha256"] = hashlib.sha256(
        (ROOT / "electronics/bleed/bleed.cir").read_bytes().replace(b"\r\n", b"\n")
    ).hexdigest()
    save("w-spice.json", d)
    for name, axis in (
        ("rise", np.arange(0, 6.001, 0.01)),
        ("decay", np.arange(0, 340.001, 0.25)),
    ):
        start = 0 if name == "rise" else off
        series = np.array(
            [np.interp(axis + start, t, w[:, j]) for j in range(1, w.shape[1])]
        ).T
        series[:, -2:] *= -1
        table(
            OUT / f"w-{name}.csv",
            "ms permit switch U470 Wfast first open1 open2 U_A W_A".split(),
            np.round(np.column_stack([axis, series]), 6).tolist(),
        )
    print(d, flush=True)


def electrical():
    raw = corners()
    table(
        OUT / "w-discharge.csv",
        "case load_uF R_ohm count feed_mA effective_ohm floor_V half_ms at180_V pass".split(),
        raw,
    )
    loads, monitor = stress()
    table(
        OUT / "w-loads.csv",
        "mode ocv eff setting split pan_A right_A left_A bleed_A output_A bus_V pack_A logic_V terminal_V extra12_V dropout_margin_V trips".split(),
        loads,
    )
    table(
        OUT / "w-protection.csv",
        "mode ocv eff setting split bias_V bias_A bus_V pack_A disable_ms state".split(),
        monitor,
    )
    out = {}
    for name in ("steady", "startup", "stress"):
        group = [x for x in loads if x[0] == name]
        response = [x for x in monitor if x[0] == name]
        out[name] = dict(
            n=len(group),
            max_pack_A=max(x[11] for x in group),
            min_terminal_V=min(x[13] for x in group),
            extra12_V=min(x[14] for x in group),
            reserve_V=min(x[15] for x in group),
            max_output_A=max(x[9] for x in group),
            monitor_states=dict(Counter(x[-1] for x in response)),
        )
    out["watt_each"] = 5.08**2 / 235
    out["power_W"] = 4 * out["watt_each"]
    out["latest_low_ms"] = decay(245, 3, 564, 1, inf)[2]
    out["stall_ms"] = (
        out["latest_low_ms"]
        + json.loads((OUT / "v-stall.json").read_text())["max_revoke_us"] / 1000
    )
    out["startup_clear_ms"] = delay_limits()["start_min_ms"] - 3.5
    save("w-electric.json", out)
    print(out, flush=True)


def report():
    def rows(path):
        with (OUT / path).open() as f:
            return list(csv.DictReader(f))

    baseline = rows("v-missions.csv")
    trial = rows("w-missions.csv")
    if len(trial) != len(baseline):
        raise ValueError("missing matched trials")
    paired = []
    for a, b in zip(baseline, trial, strict=True):
        if any(
            a[key] != b[key]
            for key in (
                "group",
                "seed",
                "phase_us",
                "ppm",
                "beam",
                "servo_setting_V",
                "bus_slack_us",
            )
        ):
            raise ValueError("specimen or timing mismatch")
        paired.append(
            [
                a["group"],
                a["seed"],
                int(a["pass"]),
                int(b["pass"]),
                *[
                    round(float(b[key]) - float(a[key]), 6)
                    for key in (
                        "energy_J",
                        "first_drop_ms",
                        "peak_pack_A",
                        "min_servo_V",
                        "max_shift_mm",
                    )
                ],
            ]
        )
    table(
        OUT / "w-pairs.csv",
        "group seed V_ok W_ok delta_J delta_drop_ms delta_peak_A delta_min_V delta_shift_mm".split(),
        paired,
    )
    faults = {"release_bus", "fault", "read_error"}
    ok = [r for r in trial if r["group"] not in faults]
    failed = [r for r in trial if r["group"] in faults]
    stats = dict(
        intended=len(ok),
        passes=sum(int(r["pass"]) for r in ok),
        unique=len({r["seed"] for r in ok}),
        injected=len(failed),
        tripped=sum(
            r["latched"] == "1"
            and r["final_trip"] == "7"
            and r["power_end"] == "0"
            and r["torque_enabled_end"] == "0"
            for r in failed
        ),
        mixed=sum(int(r["mixed_pair"]) for r in failed),
        peak=max(float(r["peak_pack_A"]) for r in ok),
        min_servo=min(float(r["min_servo_V"]) for r in ok),
        min_bus=min(float(r["min_bus_V"]) for r in ok),
        peak_temp=max(float(r["peak_surface_C"]) for r in ok),
        median_extra_j=float(
            np.median([r[4] for r in paired if r[0] in ("broad", "narrow")])
        ),
        release_ms=[
            f(float(r["first_drop_ms"]) - 7100 for r in ok) for f in (min, max)
        ],
        groups={
            name: sum(int(r["pass"]) for r in trial if r["group"] == name)
            for name in sorted({r["group"] for r in trial})
        },
    )
    info = {"missions": stats}
    for key in ("spice", "electric"):
        info[key] = json.loads((OUT / ("w-" + key + ".json")).read_text())
    for key in ("rise", "decay"):
        info[key] = [
            list(map(float, row.values())) for row in rows("w-" + key + ".csv")
        ]
    info["carry"] = [
        [float(row[k]) for k in ("time_ms", "z_mm", "servo_A", "pack_A", "bus_V")]
        for row in rows("w-broad.csv")
    ]
    save("w-study.json", info)
    print(stats, flush=True)


if __name__ == "__main__":
    if "--spice" in sys.argv:
        spice()
    else:
        electrical()
        report()
