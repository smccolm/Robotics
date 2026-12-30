"""TB-U01 electrical limits, last-frame sweep and matched motion results."""

from itertools import product
from math import exp, log
import re
import numpy as np

from design import OUT, ROOT, save, table
from meter import sample
from recovery_report import read
from recovery_study import SEED, RELEASE_MS
from window_trials import PLAN

# Read the actual register schedule. test_window also executes the header.
FW = {
    k: int(v)
    for k, v in re.findall(r"(\w+)=(\d+)", (ROOT / "src/window.h").read_text())
}
CLK = FW["clockOn"]
START = [FW["first"] + i * FW["spacing"] for i in range(3)]
TICK = (1 + FW["prescale"]) / 24.576  # microseconds
CL = 220  # uF, provisional bound for all three servos, board and harness


def delay_limits():
    # Candidate component screening box, not a manufacturer's 3.3 V guarantee.
    # Bound bias and leakage separately from the R and effective C tolerances.
    rmin, rmax = 24.9 * 0.99, 24.9 * 1.01
    lo, hi = rmin * 0.90, rmax * 1.10  # ms
    error = rmax * 0.005
    charge = 3.135 - 0.20 - error
    floor = 0.20 + error
    vmax = 3.465 + error
    fall = 0.85
    rise = 2.25
    # Even a shutdown immediately after /CLR rises must cross hysteresis.
    # Negative leakage accelerates discharge. Never assume the cap was full.
    shortest = lo * log((rise + error) / (rise - 0.46 + error))
    longest = hi * log((vmax - floor) / (fall - floor))
    fastest = lo * log((vmax - floor) / (vmax - 1.45))
    slowest = hi * log(charge / (charge - rise))
    decay = 253 * CL * 0.001 * log(5.02 / 0.5)
    return dict(
        t_min_ms=shortest,
        t_max_ms=longest,
        start_min_ms=fastest,
        start_max_ms=slowest,
        off_ms=longest + decay,
        decay_ms=decay,
        inrush_A=CL * 5.02 * 0.8 / 598.5,
    )


def sweep(delay_ms, ppm, widths, gate=True):
    """Request disable at every count since CLK. At clock coincidence allow
    the complete current frame (the alternate outcome suppresses it entirely).
    Also test /CLR with the next clock missing. All outputs are low at wrap.
    """
    us = TICK / (1 + ppm / 1e6)
    on = (np.asarray(START) - CLK) * us
    high = ((np.asarray(widths) * 4096 + 10000) // 20000) * us
    end = on + high
    t = np.arange(4096) * us
    clear = t + delay_ms * 1000
    # D goes low. Q falls on the earlier of the following clock and /CLR.
    q = np.minimum(clear, 4096 * us) if gate else t

    def clipped(stop):
        return int(
            np.count_nonzero(
                np.any((stop[:, None] > on) & (stop[:, None] < end), axis=1)
            )
        )

    return clipped(q), clipped(clear), float(max(end)), float(min(on))


def electrical(write=True):
    export = table if write else lambda *_: None
    d = delay_limits()
    cases = []
    for ppm, pose in product(
        (-50, 0, 50), [(1500, 1623, 1377), (1900, 1630, 1370), (1100, 1412, 1588)]
    ):
        for policy, ms in (
            ("sampled", d["t_min_ms"]),
            ("direct", 0),
            ("short_RC", 1.41),
        ):
            cases.append(
                [ppm, *pose, policy, 4096, *sweep(ms, ppm, pose, policy != "direct")]
            )
    export(
        OUT / "u-phase.csv",
        "ppm pan_us left_us right_us gate phases cut stopped_clock_cut last_us settle_us".split(),
        cases,
    )
    nominal = [r for r in cases if r[4] == "sampled"]
    d.update(
        phases=4096 * len(nominal),
        clipped=sum(r[6] for r in nominal),
        no_next_clock_cut=sum(r[7] for r in nominal),
        last_us=max(r[8] for r in nominal),
        settle_us=min(r[9] for r in nominal),
        direct=sum(r[6] for r in cases if r[4] == "direct"),
        short=sum(r[6] for r in cases if r[4] == "short_RC"),
    )
    # Nominal 1.412 ms cut stimulus at the left jaw. Compare two gates
    # on exactly the same raw input waveform and stop instant.
    edge = (START[1] - CLK) * TICK + 1412
    end = (START[1] - CLK + (1623 * 4096 + 10000) // 20000) * TICK
    start = (START[1] - CLK) * TICK
    pulses = [
        [t, int(t < edge), int(start <= t < end and t < edge), int(start <= t < end)]
        for t in sorted({*range(0, 3201, 10), start, edge, end})
    ]
    export(OUT / "u-edge.csv", "us allow direct sampled".split(), pulses)
    supply = []
    for ms in range(251):
        elapsed = max(ms - d["t_max_ms"], 0)
        supply.append(
            [
                ms,
                int(not elapsed),
                *(round(5.02 * exp(-elapsed / (0.253 * u)), 5) for u in (47, CL, 470)),
            ]
        )
    export(OUT / "u-decay.csv", "ms switch V47 V220 V470".split(), supply)
    rows = []
    for v, eff, setpoint, j in product(
        (7.4, 7.6, 8.4), (0.85, 0.90, 0.95), (4.98, 5.0, 5.02), range(4)
    ):
        b = (1.0,) * 3 if j == 3 else tuple(1.5 if i == j else 0.75 for i in range(3))
        vs, i, terminal, logic, *_, vin = sample(v, 1.54, 2.3, b, eff, setpoint)
        rows.append(
            [
                v,
                eff,
                setpoint,
                *b,
                vs,
                i,
                logic,
                vin,
                terminal,
                terminal - 3 * 0.025,
                terminal - 3 * PLAN["broad"][0].resistance,
            ]
        )
    export(
        OUT / "u-corners.csv",
        "ocv eff setpoint pan right left bus_V pack_A logic_V source_V base_V switch75_V switch90_V".split(),
        rows,
    )
    d.update(
        corners=len(rows),
        low75=min(r[-2] for r in rows),
        low90=min(r[-1] for r in rows),
        peak_A=max(r[7] for r in rows),
        min_logic=min(r[8] for r in rows),
        fails75=sum(r[-2] < 4.75 for r in rows),
        fails90=sum(r[-1] < 4.75 for r in rows),
    )
    return {k: round(v, 6) for k, v in d.items()}, pulses, supply


def spice():
    a = np.loadtxt(ROOT / "exports/u.dat", skiprows=1)

    def edges(i, v=1.65):
        return a[1:, 0][np.diff((a[:, i] > v).astype(int)) != 0] * 1000

    (stop,) = edges(1)
    (off,) = edges(8)
    (zero,) = edges(9, 0.5)
    (q,) = edges(4)
    direct, full = edges(6), edges(7)
    assert len(full) == len(direct) == 2 and q < off < zero
    assert abs(direct[1] - stop) < 0.002 and full[1] > stop
    assert np.allclose(full, edges(5)[:2], rtol=0, atol=0.002)
    values = dict(
        stop_ms=stop,
        clear_ms=q - stop,
        power_ms=off - stop,
        half_volt_ms=zero - stop,
        direct_us=1000 * (direct[1] - direct[0]),
        sampled_us=1000 * (full[1] - full[0]),
    )
    save("u-spice.json", {k: round(float(v), 6) for k, v in values.items()})
    # Compact trace with extra samples at every gate transition.
    keep = np.zeros(len(a), dtype=bool)
    keep[::500] = True
    for i in (1, 3, 4, 5, 6, 7, 8):
        transitions = np.where(np.diff((a[:, i] > 1.65).astype(int)) != 0)[0]
        keep[transitions] = keep[transitions + 1] = True
    table(
        OUT / "u-spice.csv",
        "s allow RC delay run raw direct pwm power VOUT".split(),
        a[keep].round(9),
    )


def report():
    limits, edge, decay = electrical()
    data = read("u-missions")
    assert len(data) == sum(n for _, n in PLAN.values())
    groups = {}
    for name, (profile, count) in PLAN.items():
        rows = [r for r in data if r["group"] == name]
        assert [int(r["seed"]) for r in rows] == list(range(SEED, SEED + count))
        assert all(
            int(r["frame_ms"]) == profile.phase
            and bool(int(r["pass"])) == (not r["failures"])
            and int(r["timeout_ms"]) == 160
            and int(r["brake_ms"]) == 250
            for r in rows
        )
        groups[name] = dict(
            count=count,
            passed=sum(int(r["pass"]) for r in rows),
            early=sum(0 < float(r["first_drop_ms"]) <= RELEASE_MS for r in rows),
            retained=sum(int(r["retained"]) for r in rows),
            low=min(float(r["min_servo_V"]) for r in rows),
            peak=max(float(r["peak_pack_A"]) for r in rows),
            torque=max(float(r["peak_wait_Nmm"]) for r in rows),
        )
    same = set.intersection(
        *[
            {int(r["seed"]) for r in data if r["group"] == group and r["pass"] == "1"}
            for group in ("broad", "narrow")
        ]
    )
    output = dict(limits=limits, groups=groups, edge=edge, decay=decay, both=len(same))
    save("u-window.json", output)
    print(limits)
    print("both", len(same), {k: v["passed"] for k, v in groups.items()})
    return output


if __name__ == "__main__":
    import sys

    if "--spice" in sys.argv:
        spice()
    else:
        report()
