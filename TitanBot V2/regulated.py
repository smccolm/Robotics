"""Paired VM study. Bench references plus installed wiring trial. Selectable in the live twin."""

import csv
import math
import os
import random
from collections import Counter
from concurrent.futures import ProcessPoolExecutor

from scipy.stats import beta

from cassette import copper
from acceptance import specimens
from design import OUT, PWM, save, table
from grasp import trial, release
from rig import winding


def slow(duty, omega, v, R=4.0, K=0.205, L=190e-6):
    """Periodic RL current with active low-side recirculation, preserving current sign."""
    if not duty:
        return 0.0, 0.0, 0.0  # Coast when no command. Braking is handled in Rig.
    s = math.copysign(1, duty)
    # Same path resistance during drive and recirculation (two FETs).
    r = R + 0.36
    d = abs(duty)
    t = d / PWM
    emf = omega * K * s
    i_on, i_off = (v - emf) / r, -emf / r
    a = math.exp(-t * r / L)
    b = math.exp(-(1 - d) * r / (L * PWM))
    i0 = (i_on * (1 - a) * b + i_off * (1 - b)) / (1 - a * b)
    i1 = i_on + (i0 - i_on) * a
    q = i_on * t + (i0 - i_on) * (1 - a) * L / r
    return s * (v * d - emf) / r, q * PWM, max(abs(i0), abs(i1))


def hot_bridge(duty, omega, v, R=4.0, K=0.205, L=190e-6):
    # TI DRV8833 Rev E, electrical characteristics at VM=2.7 V, TJ=85 C.
    # Use this high resistance corner as a sensitivity case for the entire run.
    if not duty:
        return 0.0, 0.0, 0.0
    sign = math.copysign(1, duty)
    emf = omega * K * sign
    ton, toff = abs(duty) / PWM, (1 - abs(duty)) / PWM
    ra, rb = R + 0.350 + 0.300, R + 2 * 0.300
    ia, ib = (v - emf) / ra, -emf / rb
    a, b = math.exp(-ton * ra / L), math.exp(-toff * rb / L)
    i0 = (ia * (1 - a) * b + ib * (1 - b)) / (1 - a * b)
    i1 = ia + (i0 - ia) * a
    q_on = ia * ton + (i0 - ia) * (1 - a) * L / ra
    q_off = ib * toff + (i1 - ib) * (1 - b) * L / rb
    return sign * (q_on + q_off) * PWM, q_on * PWM, max(abs(i0), abs(i1))


class Supply:
    """First-order loaded rail with no active sinking and explicit returned charge."""

    def __init__(self, seed, mode):
        u = random.Random(430000 + seed).uniform
        self.installed = mode == "installed"
        self.brake_r = 0.60 if mode in ("hot", "installed") else 0.36
        self.setpoint = u(3.168, 3.432) if mode in ("low", "hot", "installed") else u(4.80, 5.20)
        self.limit = 2.5 if mode in ("low", "hot", "installed") else 5.0
        self.eff = u(0.85, 0.95)
        self.resistance = u(0.032, 0.060)
        self.dropout = u(0.8, 1.3)
        self.cap = 940e-6 * u(0.8, 1.2)
        if mode == "installed":
            # Add a full 22 AWG cut loop at 80 C and a 20 mOhm branch/termination budget
            # on top of the earlier regulator model. Impose the hot FET corner throughout.
            self.resistance += copper(80) + 0.020
        self.coil_model = {
            "installed": hot_bridge,
            "fast": winding,
            "slow": slow,
            "low": slow,
            "hot": hot_bridge,
        }[mode]
        self.low = self.high = self.vm = self.setpoint
        self.peak_a = 0.0
        self.vin = None
        self.minima = [float("inf")]*4

    def coil(self, u, omega, r, k):
        return self.coil_model(u, omega, self.vm, r, k)

    def draw(self, vin, current, dt):
        # Piecewise constant mean load over one mechanics interval. Negative
        # current charges the reservoir, then the next load discharges it first.
        v0 = self.vm
        target = min(self.setpoint, vin - self.dropout)
        if v0 > target or current < 0:
            unclamped = v0 - current * dt / self.cap
            self.vm = max(unclamped, target - self.resistance * max(0.0, current))
        else:
            self.vm = target - self.resistance * current
        source = max(0.0, current + self.cap * (self.vm - v0) / dt)
        self.low = min(self.low, self.vm)
        self.high = max(self.high, self.vm)
        self.source = source
        self.peak_a = max(self.peak_a, source)
        return (source * self.vm) / (vin * self.eff)


def compare(args):
    mode, (seed, fit, choice, torque, shim, axial), *extra = args
    pickups = extra[0] if extra else None
    drive = extra[1] if len(extra) > 1 else None
    observe = drive is not None and drive.retained
    reactions=[] if observe else None
    seated = bool(drive and drive.seated)
    trace = [] if seated and len(extra)>2 else None
    metered = bool(drive and drive.metered)
    if choice is None:
        return [seed, mode, *[""] * 10, *([""]*16 if observe else []), *([""]*4 if metered else []), "insert"]
    t = tuple(a * 0.001 for a in torque)
    supply_mode = "installed" if mode == "wide" else mode
    source = Supply(seed, supply_mode)
    record = trace is not None and drive.rolling
    if record:
        source.loss_trace = []
    m = trial(seed, fit=fit, profile="washer", drag=t, supply=source, pickups=pickups, drive=drive, reactions=reactions, seat_trace=trace)
    if trace is not None:
        from spring_trials import cache_forces
        cache_forces(extra[2],seed,trace)
    # Identical stationary opening control. No motor command, fresh initial conditions.
    release_supply = Supply(seed, supply_mode)
    if record:
        release_supply.loss_trace = []
    opened = release(
        seed, drag=t, supply=release_supply, wide=mode == "wide", drive=drive
    )[-1]
    if record:
        import numpy as np
        from spring_trials import CACHE
        profile = np.asarray(source.loss_trace + release_supply.loss_trace)
        assert profile.shape == (780,9) and profile[-1,7] > 0
        np.save(CACHE/f"{extra[2]}-{seed}-loads.npy", profile, allow_pickle=False)
    status = [] if m[-1] == "ok" else m[-1].split(",")
    minima = []
    if metered:
        minima = [round(min(x,y),6) for x,y in zip(source.minima, release_supply.minima, strict=True)]
        if any(x < threshold for x, threshold in zip(minima,(6.70,4.75,4.75,0.),strict=True)):
            status.append("harness")
    if not opened:
        status.append("release")
    if source.high > 6 or source.low < 3 or source.peak_a > source.limit:
        status.append("VM")
    return [
        seed,
        mode,
        choice + 1,
        *(
            round(float(x), 6)
            for x in (m[4], m[5], m[6], m[14], m[15], m[16], source.low, source.high, source.peak_a)
        ),
        *(reactions or []), *minima,
        "+".join(status) or "ok",
    ]


HEAD = [
    "seed",
    "mode",
    "pair",
    "forward_m",
    "strafe_m",
    "yaw_rad",
    "peak_coil_A",
    "peak_pack_A",
    "loss_dz_mm",
    "min_vm_V",
    "max_vm_V",
    "peak_out_A",
    "status",
]


def holdout(mode="low", axle=False, optical=None, drives=None, *, pairs=2, registration=None):
    # Lock the 3.3 V candidate and both fitting policies before new specimens.
    key = "motor-hot" if mode == "hot" else "motor-holdout"
    n, start = 320, 93000
    if mode == "installed":
        key, start = "motor-installed", 127000
    if mode == "wide":
        key, start = "motor-wide", 159000
    if axle:
        assert mode == "wide"
        key, start = "axle-motion", 204000
    if optical:
        assert mode == "wide" and not axle
        key, start, channels = optical
        assert len(channels) == n
    todo = specimens(n, start, pairs=pairs, registration=registration)
    with ProcessPoolExecutor(max_workers=min(8, os.cpu_count() or 1)) as pool:
        args = (
            (mode, case, channels[i] if optical else None, drives[i] if drives else None, key)
            for i, case in enumerate(todo)
        )
        rows = list(pool.map(compare, args, chunksize=2))
    fields = list(HEAD)
    if drives and drives[0].retained:
        fields[-1:-1]=[station+"_"+tag for station in ("FL","FR","RL","RR") for tag in ("push_N","pull_N","low_mm","high_mm")]
    if drives and drives[0].metered:
        fields[-1:-1]=["min_monitor_V","min_servo_V","min_logic_V","min_input_margin_V"]
    expanded = []
    for r, unit in zip(rows, todo, strict=True):
        seed, fit, choice, torque, shim, axial = unit
        assert seed == r[0] and len(r) == len(fields)
        if choice is not None:
            assert all(0 <= x <= 0.17501 for x in shim)
        extra = (
            [round(float(v), 5) for v in (*torque, *shim, *axial)]
            if choice is not None
            else [""] * 6
        )
        expanded.append([*r, int(fit), *extra])
    table(
        OUT / (key + ".csv"),
        [
            *fields,
            "chassis_fit",
            "left_mNm",
            "right_mNm",
            "left_shim_mm",
            "right_shim_mm",
            "left_thrust_N",
            "right_thrust_N",
        ],
        expanded,
    )
    valid = [r for r in rows if r[-1] != "insert"]
    result = dict(
        first_seed=start,
        n=n,
        status=dict(Counter(r[-1] for r in rows)),
        replacement_attempts=sum(r[2] != 1 for r in rows),
        peak_coil_A=max(r[6] for r in valid),
        peak_pack_A=max(r[7] for r in valid),
        peak_output_A=max(r[11] for r in valid),
        min_vm_V=min(r[9] for r in valid),
        min_forward_m=min(r[3] for r in valid),
        min_strafe_m=min(r[4] for r in valid),
    )
    for name, spares in (("first_pair", 0), ("one_spare", 1)):
        k = sum(r[-1] == "ok" and r[2] <= spares + 1 for r in rows)
        result[name] = dict(passed=k, lower=float(beta.ppf(0.05, k, n - k + 1)) if k else 0.0)
    save(key + ".json", result)
    print(result, flush=True)


def run(n=240):
    with (OUT / "acceptance.csv").open() as f:
        control = list(csv.DictReader(f))[:n]
    todo = specimens(240)[:n]
    assert all(
        a[0] == int(b["seed"]) and (a[2] + 1 if a[2] is not None else 0) == int(b["pair_number"])
        for a, b in zip(todo, control, strict=True)
    )
    study = ("fast", "low", "slow")
    with ProcessPoolExecutor(max_workers=min(8, os.cpu_count() or 1)) as pool:
        rows = list(pool.map(compare, ((m, unit) for unit in todo for m in study), chunksize=2))
    summary = {}
    for m in study:
        group = [r for r in rows if r[1] == m]
        valid = [r for r in group if r[-1] != "insert"]
        k = sum(r[-1] == "ok" for r in group)
        summary[m] = dict(
            n=n,
            passed=k,
            status=dict(Counter(r[-1] for r in group)),
            lower=float(beta.ppf(0.05, k, n - k + 1)) if k else 0.0,
            lost_vs_control=sum(
                r[-1] != "ok" and b["status"] == "ok" for r, b in zip(group, control)
            ),
            gained_vs_control=sum(
                r[-1] == "ok" and b["status"] != "ok" for r, b in zip(group, control)
            ),
            min_forward_m=min(r[3] for r in valid),
            min_strafe_m=min(r[4] for r in valid),
            peak_coil_A=max(r[6] for r in valid),
            peak_pack_A=max(r[7] for r in valid),
            min_vm_V=min(r[9] for r in valid),
            max_vm_V=max(r[10] for r in valid),
            peak_output_A=max(r[11] for r in valid),
        )
    print(summary, flush=True)
    if n == 240:
        assert len(rows) == n * 3
        table(OUT / "regulated.csv", HEAD, rows)
        save("regulated.json", summary)


if __name__ == "__main__":
    import sys

    if "--axle" in sys.argv:
        holdout("wide", axle=True)
        import acm_fit

        acm_fit.run("axle-motion", "axle-acm")
        raise SystemExit
    if "--wide" in sys.argv:
        holdout("wide")
        raise SystemExit
    if "--installed" in sys.argv:
        holdout("installed")
        raise SystemExit
    if "--hot" not in sys.argv:
        if "--holdout" not in sys.argv:
            run()
        holdout()
    holdout("hot")
    holdout("installed")
    holdout("wide")
