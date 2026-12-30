"""X01 discharge, branch latency, simultaneous pack demand and fault screens."""

from collections import Counter
from dataclasses import replace
from itertools import product
from math import inf, log, exp
import csv
import hashlib
import json
import sys

import numpy as np

from design import OUT, ROOT, table, save
from harness_check import pulse_test
from meter import ERROR, quantize, sample, PAIR, TRIPLE
from protocol import TRIPS
from verified_pwm import Timing
from window_study import delay_limits

# Supplier timing is conditional. The 250 us addition is a proposed
# allowance for logic, threshold and measurement uncertainty on each edge.
CLOSE = 1.25
BREAK = 3.25
HOLD = delay_limits()["t_max_ms"] + .5
LED_MAX = 3*(5.08-.9)/489
LED_MIN = (4.84-1.5-.55)/509
RMAX = 52.0   # 48 ohm hot R, 3.5 ohm switch and 0.5 ohm copper allowance
RMIN = 46.0


def profile(group="live", i=0, t=Timing()):
    x = replace(t, capacitance=470, bleeders=(48.25,)*3, led_A=.023,
                ramp_us=3375, delay_us=250, tail_us=150,
                open_us=900, close_us=210)
    if group == "slow":
        # No QOD. Two unavailable paths plus injected current.
        return replace(x, capacitance=564, resistance=inf, backfeed_mA=7,
                       bleeders=tuple(RMAX if k == i%3 else inf for k in range(3)),
                       ramp_us=4375, delay_us=500, tail_us=500,
                       open_us=3250, close_us=1250, led_A=LED_MAX)
    if group == "fast":
        return replace(x, capacitance=564, bleeders=(RMIN,)*3,
                       ramp_us=2625, delay_us=0, tail_us=0,
                       open_us=3250, close_us=1250, led_A=LED_MAX)
    return x


def discharge(n, cap, feed, r=RMAX, latency=CLOSE):
    # Conservatively start closure delay after U7 turns off, even though
    # U8 is driven concurrently. No QOD or load current credited.
    start = 5.08 + feed*latency/cap
    if not n:
        return None, start, 5.08 + (180-HOLD)*feed/cap, None
    eq = r/n
    floor = feed * eq / 1000
    tau = eq * cap / 1000
    crossing = (None if floor >= .5 else
                HOLD + latency + tau * log((start-floor)/(.5-floor)))
    end = floor + (start-floor) * exp(-(180-HOLD-latency)/tau)
    return crossing, start, end, floor


def sweep(*, three_series=False, loop=False):
    for ocv, eff, vs, split in product(
            (11.1, 11.4, 12.6) if three_series else (7.4, 7.6, 8.4), (.85, .90, .95), (5.04, 5.06, 5.08), range(4)):
        shares = ((1/3,)*3 if split == 3 else
                  tuple(.50 if k == split else .25 for k in range(3)))
        for mode, amps, vm, closed in (
            ("steady", 1.80, 2.30, 0),
            ("initial33", .8*564*vs/1500+.20, 2.30, 3),
            ("startup", .8*564*vs/2100+.20, 2.30, 3),
            ("stress", 3.00, 2.30, 0),
            ("parked", 3.00, .10, 0),
            ("limited", 3.00, .50, 0),
            ("stuck", 1.80, 2.30, 1),
            ("dark", 1.80, 2.30, 3),
        ):
            demand = tuple(amps*s for s in shares)
            bank = tuple(vs/9800 + (vs/RMIN if i < closed else .000001) for i in range(3))
            opto = 0 if mode == "dark" else LED_MAX
            bus, i, term, logic, vl, motor, servo = sample(
                ocv, 1.544 if loop=="edge" else 1.543 if loop else 1.54, vm, demand, eff, vs, window=True, bleed=bank, opto=opto, loop=loop,
                source=TRIPLE if three_series else PAIR)
            draw = amps + sum(bank) + opto
            margin = servo - max(6, 5.75+.16*draw+vs-5)
            for dv, di in product((-ERROR, ERROR),repeat=2):
                when, state = pulse_test(
                    {"shunt_V": quantize(bus+dv), "pack_A": quantize(i+di)}, metered=True,
                    three_series=three_series)
                yield [mode, ocv, eff, vs, split, dv, di, vm, amps, sum(bank), opto, draw,
                       bus, i, term, logic, margin, term-.012*draw, when, TRIPS[state]]


def run():
    cases = list(sweep())
    table(OUT/"x-loads.csv",
          "mode ocv eff setting split bias_V bias_A vm_A load_A bank_A led_A converter_A bus_V pack_A terminal_V logic_V margin_V extra12_V disable_ms state".split(), cases)
    modes = {}
    for mode in dict.fromkeys(r[0] for r in cases):
        group = [r for r in cases if r[0] == mode]
        modes[mode] = dict(states=Counter(r[-1] for r in group),
                           pack_A=max(r[13] for r in group), terminal_V=min(r[14] for r in group),
                           logic_V=min(r[15] for r in group), bus_V=min(r[12] for r in group),
                           dropout_V=min(r[16] for r in group), extra12_V=min(r[17] for r in group))
        print(mode, modes[mode]["states"], round(modes[mode]["pack_A"],3))
    rows = []
    for n, cap, mA, latency in product((3,2,1,0), (47,220,470,564,680), (0,1,7,10), (CLOSE,5)):
        ms, peak, end, floor = discharge(n, cap, mA, latency=latency)
        rows.append([n, cap, mA, latency, floor, ms, peak, end, int(end < .5)])
    table(OUT/"x-discharge.csv",
          "paths uF backfeed_mA close_ms floor_V half_ms floating_peak_V at180_V pass".split(), rows)
    save("x-electric.json", dict(modes=modes, hold_ms=HOLD, LED_min_mA=LED_MIN*1000,
         LED_max_mA=LED_MAX*1000/3, challenge=discharge(1,564,7)))


def spice():
    w = np.loadtxt(ROOT/"exports/x.dat", skiprows=1)
    t = w[:,0]*1000
    assert np.all(np.diff(t)>0) and t[-1] >= 325
    w[:,[8,14]] *= -1
    raw = (ROOT/"electronics/drain/drain.cir").read_bytes().replace(b"\r\n",b"\n")
    results = dict(sha256=hashlib.sha256(raw).hexdigest(),
                   turn_on_A=w[:,8].max(), fault_ms=t[w[:,12]>1.65][0]-1,
                   closed_V=w[:,10].max())
    crossings = []
    for i in (1,2,3,4):
        y = w[:,2+i]
        j = np.flatnonzero((t>70) & (y<.5))
        if i == 4:
            assert not len(j)
            break
        k = j[0]
        when = np.interp(.5, y[k-1:k+1][::-1], t[k-1:k+1][::-1])-70
        assert abs(discharge(i,564,7)[0]-when)<.01
        crossings.append(when)
    results["crossings"] = crossings
    # Use adaptive points above for verification. Fixed intervals only for display.
    axis = np.unique(np.r_[np.arange(0,7,.01), np.arange(7,325.1,.1)])
    scope = np.column_stack([axis] + [np.interp(axis,t,v) for v in w.T[1:]])
    table(OUT/"x-scope.csv",
          "ms req delay one two three overload ramp startup_A stuck D1 D2 latched power fault_A".split(),
          scope.round(6).tolist())
    save("x-spice.json", results)
    print(results)


def records(name):
    with (OUT / name).open() as f:
        return list(csv.DictReader(f))


def report():
    rows = records("x-missions.csv")
    old = records("w-missions.csv")
    delta = []
    for a,b in zip(rows, old, strict=True):
        assert all(a[key]==b[key] for key in
                   ("seed","group","beam","phase_us","ppm","servo_setting_V","bus_slack_us"))
        if a["group"] in ("narrow","broad"):
            delta.append(float(a["energy_J"])-float(b["energy_J"]))
    normal = [r for r in rows if r["group"] in ("narrow","broad","slow","fast")]
    faults = [r for r in rows if r not in normal]
    missions = dict(passed=sum(int(r["pass"]) for r in normal), total=len(normal),
                    units=len({r["seed"] for r in normal}), faults=len(faults),
                    off=sum(r["latched"]=="1" and r["power_end"]==r["torque_enabled_end"]=="0"
                            for r in faults), median_J=float(np.median(delta)),
                    peak_A=max(float(r["peak_pack_A"]) for r in normal),
                    min_V=min(float(r["min_servo_V"]) for r in normal))
    scope = np.loadtxt(OUT/"x-scope.csv", delimiter=",", skiprows=1)
    def display(origin, length, spacing, cols):
        ms = np.arange(0,length+.001,spacing)
        return np.column_stack([ms] + [np.interp(ms+origin,scope[:,0],scope[:,i])
                                      for i in cols]).round(5).tolist()

    def hot(suffix):
        return [r for r in records("x-pulse"+suffix+".csv")
                if r["pitch_mm"]=="0.25" and r["closed"]=="3"]
    pulse = [[round(float(a["ms"]),4), float(a["max_pad_C"]), float(b["max_pad_C"]),
              70] for a,b in zip(hot("-first"),hot(""),strict=True)]
    data = dict(electric=json.loads((OUT/"x-electric.json").read_bytes()),
                spice=json.loads((OUT/"x-spice.json").read_bytes()),
                decay=display(70,245,.25,[3,4,5,6]), fault=display(0,100,.1,[1,2,9,10,11,12,13]),
                startup=display(0,7,.01,[7,8]), pulse=pulse, missions=missions,
                prior_C=max(r[1] for r in pulse), peak_C=max(r[2] for r in pulse))
    save("x-study.json", data)
    print(missions)


if __name__ == "__main__":
    if "--spice" in sys.argv:
        spice()
    elif "--report" in sys.argv:
        report()
    else:
        run()
