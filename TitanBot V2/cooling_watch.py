"""Replay B20 tach and TMP102 faults through the compiled O controller."""

from collections import Counter
from math import exp, floor, expm1
from itertools import product
from control import Controller, TRIPS
from cooling_loop import Sensors, conductance, losses
from airflow import point
from design import save, table, OUT

CASES = (
    "healthy",
    "open FG",
    "fan power",
    "slow fan",
    "extra edges",
    "stale OS",
    "probe I/O",
    "overheat",
    "inlet",
)
RPM = (3825, 4500, 5175)
PERIOD = (10, 10, 12, 9, 14, 11, 10, 12, 9, 10)


def test_case(case, rpm, offset, phase):
    c = Controller()
    c.use_metered()
    c.transitions(10)
    s = Sensors(c, 34.0)
    trace = []
    # The qualification starts from rest. Use a 180 ms motor time constant.
    t = 0
    first = detected = armed = None
    edges = phase
    speed = 0.0
    count = 0
    epoch = 0xFFFFFC00
    while t < 2600:
        now = (epoch + t) & 0xFFFFFFFF
        fault = t >= 1200 + offset
        dt = PERIOD[count % len(PERIOD)]
        count += 1
        if fault and first is None:
            first = t
        if fault:
            s.stuck = case == "stale OS"
            s.unplugged = case == "probe I/O"
            s.edge_failure = case == "open FG"
            if case == "overheat":
                s.body = 66.0
        temp = 66.0 if fault and case == "overheat" else 34.0
        s.step(now, floor(edges), temp, 34.0)
        info = c.cooling_status(now)
        if armed is None and info["tach_ok"] and info["probe_ok"] and c.send(now, 1):
            armed = t
        if armed is not None and detected is None:
            c.send(now, 2, (0.4, 0, 0, 0.25, 0.3))
        out = c.tick(now, temp=temp, ticks=[count] * 4)
        if armed is not None and c.state != 1 and detected is None:
            assert first is not None, (case, rpm, offset, t)
            detected = t
        if detected is not None:
            assert not any(out) and not c.brake and c.state != 1
        if rpm == 4500 and offset == 0 and phase == 0:
            trace.append(
                [
                    case,
                    t,
                    round(speed),
                    info["rpm"],
                    int(info["tach_ok"]),
                    int(info["probe_ok"]),
                    info["reading_C"],
                    round(out[0], 4),
                    c.state,
                    int(fault),
                ]
            )
        target = (
            0
            if fault and case == "fan power"
            else 2300
            if fault and case == "slow fan"
            else rpm
        )
        step = exp(-dt / 180)
        turns = (target * dt + (speed - target) * 180 * (1 - step)) / 30000
        edges += turns * (2 if fault and case == "extra edges" else 1)
        speed = target + (speed - target) * step
        t += dt
    expected = {
        "healthy": 1,
        "inlet": 1,
        "stale OS": 12,
        "probe I/O": 12,
        "overheat": 9,
    }.get(case, 11)
    assert armed is not None and armed < 1200 and c.state == expected, (
        case,
        rpm,
        offset,
        phase,
        armed,
        c.state,
    )
    delay = detected - first if detected is not None else None
    return [case, rpm, offset, phase, armed, first, delay, TRIPS[c.state]], trace


def thermal(blocked, coupling, previous=False):
    """Demand heat under an obstructed inlet, with the rotor still running.
    Test the 60 second admission rule and the separate overtemperature trip.
    """
    ctrl = Controller()
    ctrl.use_metered()
    ctrl.transitions(9 if previous else 10)
    ambient = 36.0
    t = ambient
    s = Sensors(ctrl, ambient, bias=-1.0, coupling=coupling)
    s.settle(t, ambient)
    assert ctrl.send(0, 1)
    g = conductance(point(free=0.12 if blocked else 1.0)["delivered"], 0.045)
    course = []
    for ms in range(0, 1200000, 10):
        s.step(ms, ms * 150 // 1000, t, ambient)
        if ms % 50 == 0:
            ctrl.send(ms, 2, (0.4, 0, 0, 0, 0.3))
        reading = ctrl.cooling_status(ms)
        ctrl.tick(ms, temp=reading["reading_C"], ticks=(ms,) * 4)
        if ms % 1000 == 0 or ctrl.state != 1:
            course.append(
                [
                    ms / 1000,
                    round(t, 4),
                    reading["reading_C"],
                    ctrl.state,
                    round(reading["rise_C"], 4),
                ]
            )
        if ctrl.state != 1:
            break
        v = 1.38
        q = losses(v, 3.3, 0.85, 0.12, 0.39 * v**2)
        t += ((ambient - t) + q / g) * (-expm1(-g * 0.01 / 9))
    return course


def run():
    data = []
    events = []
    for args in product(CASES, RPM, range(0, 200, 10), (0.0, 0.5)):
        row, trace = test_case(*args)
        data.append(row)
        events.extend(trace)
    table(
        OUT / "cooling-faults.csv",
        "case rpm onset_offset_ms phase arm_ms onset_ms disable_ms state".split(),
        data,
    )
    table(
        OUT / "cooling-events.csv",
        "case ms shaft_rpm indicated_rpm tach_ok temp_ok reading_C duty state fault".split(),
        events,
    )
    delay = {
        key: max(p[-2] for p in data if p[0] == key and p[-2] is not None)
        for key in CASES
        if key not in ("healthy", "inlet")
    }
    heat = {
        name: thermal(blocked, gain)
        for name, blocked, gain in [
            ("clear", False, 1.0),
            ("blocked", True, 1.0),
            ("remote", True, 0.50),
            ("weak", True, 0.25),
        ]
    }
    heat["previous"] = thermal(True, 0.50, previous=True)
    table(
        OUT / "cooling-obstruction.csv",
        "case s hot_C indicated_C state rise_C".split(),
        [[k, *r] for k, group in heat.items() for r in group],
    )
    summary = dict(
        counts=Counter(r[0] for r in data),
        max_ms=delay,
        last={k: r[-1] for k, r in heat.items()},
        max_arm_ms=max(r[4] for r in data),
    )
    print(summary, flush=True)
    save(
        "cooling-watch.json",
        dict(
            **summary,
            coast=[r[1:] for r in events if r[0] == "fan power"],
            blocked=heat["blocked"],
            remote=heat["remote"],
        ),
    )


if __name__ == "__main__":
    run()
