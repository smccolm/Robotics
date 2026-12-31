"""S • continuous grip, drive, radio timeout, return, neutral arm and release.

This study runs MuJoCo and the compiled controller without reconstructing any
state between pickup and release. Time labels denote the end of a 10 ms tick.
"""

import math
import os
import sys
from collections import Counter
from concurrent.futures import ProcessPoolExecutor

import numpy as np

from buffered import O_NEW, drive
from design import OUT, table
from grasp import trial
from local_plant import LocalPlant
from protocol import CHECK, HELD, INSPECTED, OPEN_JAWS, READY
from regulated import Supply
from validation import setup

SEED = O_NEW[0]
ARM_MS = 6400
RELEASE_MS = 7100
HEADER = (
    "group seed beam step_ms frame_ms forward_m strafe_m turn_rad timeout_ms brake_ms "
    "max_shift_mm loss_z_mm arm_z_mm waiting_z_mm first_drop_ms final_z_mm jaw_deg "
    "peak_pwm peak_wait_Nmm peak_open_Nmm min_bus_V min_vm_V min_servo_V min_logic_V "
    "min_input_margin_V peak_pack_A peak_servo_A peak_surface_C energy_J final_trip final_phase "
    "retained opened pass failures"
).split()
SCOPE = "time_ms trip phase pulses offset_us left_deg right_deg z_mm torque_Nmm servo_A servo_V bus_V pack_A speed_m_s energy_J temp_C".split()


# Assumed decoder memory after the last pulse. Include a 1.412 ms
# truncated final pulse on the jaw with positive width polarity.
MEMORY = {
    "hold": (60000, None),
    "lag": (500, None),
    "cut20": (20, 1412),
    "cut100": (100, 1412),
    "cut500": (500, 1412),
    "cut_hold": (60000, 1412),
}


# Delay from the T write request to the end of the last complete pulse.
# "async" deliberately takes the other interpretation of full-off timing.
QUIET = {
    "early": (0, None, 0),
    "late": (0, None, 30),
    "late_hold": (60000, None, 30),
    "async": (100, 1412, 0),
    "late_lag": (100, None, 30),
}


def run_one(args, *, window=None, timing=None, interrupt=None, three_series=False, probe=None, foot=None, stand_probe=None, rear=False, level=None):
    group, beam, dt, unit, pickups = args
    seed, fit, pair, torque, *_ = unit
    assert pair is not None
    mode_s = group != "previous"
    record = seed == SEED and group in (
        "previous",
        "broad",
        "hold",
        "cut100",
        "cut_hold",
        "late",
        "async",
    )
    if window is not None:
        record = seed == SEED
    trace, rigs = [], []
    last, lost, brake_off = None, None, None
    max_temp = peak_servo = peak_pwm = peak_wait = peak_open = 0.0
    drop = None
    frame = 10 if group == "phase" else 0
    if window is not None:
        frame = window.phase

    def prepare(r):
        rigs.append(r)
        r.sensors = r.local = LocalPlant(r.ctrl, r.ambient, True, compact=r.compact)
        r.local.watch = True
        r.tool.wide_open = True
        r.tool.stand_probe = stand_probe
        r.tool.frame_phase = frame
        r.tool.memory_ms, r.tool.cut_us = MEMORY.get(group, (0, None))
        if window is not None:
            r.tool.startup_ms = window.admit_ms if timing is None else 0
            r.tool.memory_ms = window.memory_ms if timing is None else 0
            r.tool.cut_us = window.cut_us
            r.drive_supply.window_board = True
            r.drive_supply.servo_setting = window.servo
            r.drive_supply.extra_logic_A = window.logic
            if timing is not None:
                from verified_pwm import install
                install(r,timing,edge=three_series=="edge")
        if group in QUIET:
            r.tool.memory_ms, r.tool.cut_us, r.tool.quiet_delay = QUIET[group]
        if mode_s:
            r.ctrl.use_recovery()
            if three_series:
                from series_pack import install
                install(r, baseline=three_series=="initial",loop=three_series in ("loop","edge"))
                if isinstance(rear,tuple):
                    r.ctrl.use_mobile_panel(False,*rear)
                elif rear in ("tuned","final"):
                    r.ctrl.use_mobile_panel(rear=="tuned",0.,80)
                elif rear in ("balanced","guard","af_live","ag_live"):
                    r.ctrl.use_mobile_panel()
            assert r.ctrl.send(0, INSPECTED)
        else:
            r.ctrl.use_response()

    def observe(r):
        nonlocal \
            last, \
            lost, \
            brake_off, \
            max_temp, \
            peak_servo, \
            peak_pwm, \
            peak_wait, \
            peak_open, \
            drop
        # The packet and controller run at the start of the step, qpos and
        # rail readings are taken after integrating that same step.
        now = r.now - 10
        if probe is not None:
            probe(r)
        if interrupt and r.now==interrupt[0]:
            r.gate.inject=interrupt[1:]
        if now < 3600 and now % 20 == 0 and r.gap == 0 and r.armed:
            last = now
        if lost is None and r.ctrl.state == 2:
            lost = now
        if lost is not None and brake_off is None and not r.ctrl.brake:
            brake_off = now
        jaw = r.tool
        force = 1000 * max(abs(r.d.actuator_force[4:]))
        if now >= ARM_MS:
            peak_pwm = max(
                peak_pwm, max(abs(v) for v in r.out[:4]), float(r.ctrl.shorted)
            )
            if now < RELEASE_MS:
                peak_wait = max(peak_wait, force)
            else:
                peak_open = max(peak_open, force)
        if jaw.final_z < -25 and drop is None:
            drop = r.now
        max_temp = max(max_temp, r.temp)
        peak_servo = max(peak_servo, jaw.amps)
        if record:
            trace.append(
                [
                    r.now,
                    r.ctrl.state,
                    r.ctrl.jaw_phase,
                    int(jaw.pulses),
                    jaw.offset if jaw.pulses else 0,
                    *np.degrees(r.d.qpos[jaw.joints]),
                    jaw.final_z,
                    force,
                    jaw.amps,
                    jaw.rail if window is None or jaw.pulses else np.nan,
                    r.volts,
                    r.amps,
                    math.hypot(*r.d.qvel[:2]),
                    r.ctrl.response()["energy_J"],
                    r.temp,
                ]
            )

    supply = Supply(seed, "installed")
    from dataclasses import replace
    wheels = drive(seed, "o-trial")
    if level:
        wheels = replace(wheels,level=level)
    if three_series:
        wheels = replace(wheels, three_series=True)
    motion = trial(
        seed,
        fit=fit,
        profile="washer",
        dt=dt * 0.001,
        drag=tuple(t * 0.001 for t in torque),
        supply=supply,
        pickups=pickups,
        drive=wheels,
        prepare=prepare,
        observe_tick=observe,
        foot=foot, rear=rear,
    )
    r = rigs[0]
    assert r.now == 6250
    loss_z = r.tool.final_z
    held = not mode_s or r.ctrl.jaw_phase == HELD
    r.signal = True
    # U can coast through output capacitance after the commanded stop.
    while r.now < RELEASE_MS + (1300 if window is not None else 1100):
        if r.now == ARM_MS:
            arm_z = r.tool.final_z
            armed = r.arm()
        if r.now == RELEASE_MS:
            wait_z = r.tool.final_z
            shift = r.tool.stop_shift.copy()
            ready = r.ctrl.jaw_phase == READY
            requested = mode_s and r.ctrl.send(r.now, OPEN_JAWS)
        r.step()
        r.tool.observe(r, False)
        observe(r)
    angle = max(abs(np.degrees(r.d.qpos[r.tool.joints])))
    bus, vs, logic, margin = supply.minima
    delay = lost - last if lost is not None and last is not None else -1
    duration = brake_off - lost if brake_off is not None else -1
    retained = bool(np.all(shift <= [6, 4, 5]) and (drop is None or drop > RELEASE_MS))
    opened = bool(
        requested
        and drop is not None
        and RELEASE_MS < drop <= RELEASE_MS + 1000
        and angle < 5
        and r.tool.final_z < -25
    )
    failures = [
        name
        for name, fail in [
            (motion[-1], motion[-1] != "ok"),
            ("timeout", delay != 160 or duration != 250),
            ("retain", not retained),
            ("arm", not held or not armed),
            ("unrequested", peak_wait > 1e-6 or peak_pwm > 0),
            ("open", mode_s and (not ready or not opened or peak_open == 0)),
            (
                "idle_check" if timing is not None else "inhibit",
                mode_s
                and (r.ctrl.state != 0 or r.ctrl.jaw_phase != CHECK or r.tool.enabled),
            ),
            ("contact", r.collision or r.tool.hit_support),
            (
                "rails",
                bus < (10.05 if three_series else 6.70)
                or logic < 4.75
                or vs < (window.floor if window is not None else 4.75)
                or margin < 0
                or r.max_a > 4.5
                or peak_servo > 3,
            ),
            ("vm", supply.high > 6 or supply.low < 3 or supply.peak_a > supply.limit),
            ("heat", max_temp > 67 or r.ctrl.response()["cause"] != 0),
        ]
        if fail
    ]
    values = [
        max(shift),
        loss_z,
        arm_z,
        wait_z,
        drop or -1,
        r.tool.final_z,
        angle,
        peak_pwm,
        peak_wait,
        peak_open,
        bus,
        supply.low,
        vs,
        logic,
        margin,
        r.max_a,
        peak_servo,
        max_temp,
        r.ctrl.response()["energy_J"],
    ]
    row = [
        group,
        seed,
        beam,
        dt,
        frame,
        *motion[4:7],
        delay,
        duration,
        *(round(float(v), 6) for v in values),
        r.ctrl.state,
        r.ctrl.jaw_phase,
        int(retained),
        int(opened),
        int(not failures),
        "+".join(failures),
    ]
    assert len(row) == len(HEADER)
    if timing is not None:
        row.extend([timing.phase_us,timing.ppm,timing.extra_us,timing.output,
                    r.gate.accepted,r.gate.failed_at if r.gate.failed_at is not None else -1,
                    r.gate.mixed,round(r.gate.max_error_us,5),int(r.gate.latched),
                    int(r.gate.power),int(r.tool.enabled)])
        if r.gate.paired_jaws:
            row.extend([r.gate.handoffs,r.gate.partial_left,r.gate.incomplete])
    return row, np.round(trace, 6).tolist()


CASES = {"previous": 64, "broad": 320, "narrow": 320, "phase": 32, "fine": 16}


def study(quick=False):
    batches = []
    corner = "--memory" in sys.argv
    quiet = "--quiet" in sys.argv
    plan = {k: 32 for k in MEMORY} if corner else CASES
    if quiet:
        plan = {k: 32 for k in QUIET}
    for group, n in plan.items():
        beam = "narrow" if group == "narrow" else "broad"
        units, pickups = setup("o-trial", beam)
        dt = 0.5 if group == "fine" else 1.0
        for i in range(1 if quick else n):
            batches.append((group, beam, dt, units[i], pickups[i]))
    rows = []
    with ProcessPoolExecutor(max_workers=min(12, os.cpu_count() or 1)) as pool:
        for row, trace in pool.map(run_one, batches):
            rows.append(row)
            if len(rows) % 25 == 0 or quick or len(rows) == 1:
                print(len(rows), row, Counter(q[-1] for q in rows), flush=True)
            if trace and not quick:
                table(OUT / ("s-" + row[0] + ".csv"), SCOPE, trace)
    if not quick:
        table(
            OUT
            / (
                "s-quiet.csv"
                if quiet
                else "s-decoder.csv"
                if corner
                else "s-missions.csv"
            ),
            HEADER,
            rows,
        )


if __name__ == "__main__":
    study("--quick" in sys.argv)
