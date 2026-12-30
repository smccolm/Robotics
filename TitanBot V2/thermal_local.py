"""P01. Probe transfer, ADC corners and metered controller replay. No hardware I/O."""

import ctypes as ct
import math
from itertools import product
import numpy as np
from scipy.signal import lfilter
from control import API, Controller
from design import OUT, save, table
from deck_heat import front, rear, input_rows, CASES
from cooling_loop import losses, conductance
from airflow import point
from power import cycle

# Manufacturer's zero-power table with the specified 37 C anchor.
DEG = np.array([-10, 0, 10, 20, 30, 37, 40, 50, 60, 70], float)
OHMS = np.array(
    [100300, 62920, 40560, 26820, 18160, 14015, 12580, 8892, 6407, 4700], float
)
COMMANDS = (0x84, 0xC4, 0x94, 0xD4, 0xA4, 0xE4, 0xB4, 0xF4)
FP = ct.POINTER(ct.c_float)


def resistance(t):
    return np.exp(np.interp(-1 / (273.15 + t), -1 / (273.15 + DEG), np.log(OHMS)))


def adc(t, corner=0, tolerance=0.005, lead=10):
    # Reference, supply and pull-up share the 3V3 net. +1 reads hot.
    # At the hot end, inflate R tolerances coherently, including drift
    # and up to 10 ohms series lead resistance for the cold-reading bound.
    v = 3.135
    spread = tolerance + np.abs(1 / (273.15 + t) - 1 / 310.15) * 34.54
    r = resistance(t) * (1 - corner * spread) + (lead if corner < 0 else 0)
    pull = 22000 * (1 + corner * 0.0025)
    shifted = 4096 * r / (r + pull)
    # 9 counts static plus up to 2 counts mux kick (thermal_analog.py).
    return shifted - corner * (11 + 4096 * (pull * r / (pull + r)) * 1e-6 / v)


def convert(code):
    return API.local_temp(None, int(code))


def controller():
    c = Controller()
    c.use_metered()
    c.transitions(10)
    c.use_local()
    return c


def replay(analog):
    values = np.require(analog, dtype=np.float32, requirements=["C"])
    assert (
        values.ndim == 2
        and values.shape[1] in (5, 10)
        and len(values) >= 2
        and np.isfinite(values).all()
    )
    out = (ct.c_float * 3)()
    run = API.replay_paired if values.shape[1] == 10 else API.replay_local
    ticks = run(values.ctypes.data_as(FP), len(values) - 1, out)
    return ticks * 0.01, float(out[0]), float(out[1]), int(out[2])


def lagged(temp, ambient, gain, lag):
    # Exact first-order lag for linear interpolation over 1 second.
    decay = math.exp(-1 / lag)
    k = lag * (1 - decay)
    body = lfilter([1 - k, k - decay], [1, -decay], gain * (temp - ambient), axis=0)
    return body + ambient


def readback(temp, ambient, gain, lag, corner):
    bead = lagged(temp, ambient, gain, lag)
    r = resistance(bead)
    warm = 1000 * 3.465**2 * r / (r + 22000) ** 2 / 0.35 if corner >= 0 else 0.0
    return adc(bead + warm, corner)


def hottest_until(t, temp):
    i = int(t)
    peak = temp[: i + 1].max()
    if i < len(temp) - 1:
        peak = max(peak, ((1 - (t - i)) * temp[i] + (t - i) * temp[i + 1]).max())
    return round(float(peak), 4)


def profiles(name, eff, g, spread):
    # [time, builds, five packages]. The three buck stations share a
    # rear node. Add a first-order package-to-node gradient per station.
    f, _ = front(CASES[name] if isinstance(name, str) else name)
    back = rear(g, eff)
    heat = np.zeros((1200, len(g), 3))
    for i in range(1200):
        motor, servo = cycle(i % 60)
        heat[i, :, 0] = 0.90 * 5 * (1 / 0.89 - 1)
        heat[i, :, 1] = servo * 5 * (1 / 0.88 - 1)
        heat[i, :, 2] = motor * 3.3 * (1 / eff - 1)
    a = math.exp(-1 / 6.0)
    temp = np.zeros((1201, len(g), 5))
    temp[1:, :, :2] = f[:, None, :2]
    temp[1:, :, 2:] = back[:, :, None] + spread * lfilter(
        [1 - a], [1, -a], heat, axis=0
    )
    return temp


def obstruction():
    rows = []
    results = {}
    # Replay the previous externally imposed heat trace against P. A
    # single affected package prevents a cold adjacent node masking heat.
    sec = np.arange(1201, dtype=float)
    q = losses(1.38, 3.3, 0.85, 0.12, 0.39 * 1.38**2)
    for inlet, gain, lag in [
        ("clear", 1.0, 0.8),
        ("blocked", 1.0, 0.8),
        ("bond", 0.95, 1.5),
        ("slow", 0.95, 8.0),
        ("weak", 0.75, 1.5),
        ("lifted", 0.25, 1.5),
    ]:
        g = conductance(
            point(free=1.0 if inlet == "clear" else 0.12)["delivered"], 0.045
        )
        hot = 36 + q / g * (-np.expm1(-g * sec / 9))
        temp = np.full((len(sec), 5), 36.0)
        temp[:, 0] = hot
        for corner in (-1, 1):
            analog = readback(temp, 36, gain, lag, corner)
            stop, peak, reading, state = replay(analog)
            limit = hottest_until(stop, temp)
            key = inlet + ("_low" if corner < 0 else "_high")
            results[key] = dict(
                stop_s=round(stop, 2),
                hot_C=limit,
                indicated_C=round(reading, 4),
                trip=state,
            )
            for j in range(int(stop) + 1):
                rows.append(
                    [
                        key,
                        j,
                        round(hot[j], 4),
                        round(convert(analog[j, 0]), 4),
                        int(analog[j, 0]),
                    ]
                )
    table(OUT / "p-inlet.csv", "case second hot_C indicated_C code".split(), rows)
    return results, [r[1:] for r in rows if r[0] == "bond_low"]


def matrix():
    seeds, ambient, g, eff = input_rows()
    data = []
    cases = {}
    for name, path, spread, coupling, lag, corner in [
        ("shared", "epoxy", 0, 1.0, 0.8, 1),
        ("local", "epoxy", 4, 1.0, 0.8, 1),
        ("lower", "epoxy", 4, 0.95, 1.5, -1),
        ("split", "one_board", 4, 0.95, 1.5, -1),
        ("gradient", "epoxy", 10, 1.0, 0.8, 1),
        ("poor", "poor_path", 4, 0.95, 1.5, -1),
        ("stress", "corner", 10, 0.95, 1.5, -1),
        ("loose_right", "corner", 10, [0.25, 0.95, 0.95, 0.95, 0.95], 1.5, -1),
        ("loose_motor", "corner", 10, [0.95, 0.95, 0.95, 0.95, 0.25], 1.5, -1),
        ("lifted", "corner", 10, 0.25, 1.5, -1),
    ]:
        bodies = profiles(path, eff, g, spread)
        results = []
        for i, seed in enumerate(seeds):
            temp = bodies[:, i, :] + ambient[i]
            analog = readback(temp, ambient[i], coupling, lag, corner)
            stop, peak, last, state = replay(analog)
            hottest = hottest_until(stop, temp)
            results.append(
                [
                    int(seed),
                    round(float(ambient[i]), 4),
                    round(float(temp.max()), 4),
                    round(stop, 2),
                    hottest,
                    round(peak, 3),
                    round(last, 3),
                    state,
                ]
            )
        m = np.array(results)
        stats = dict(
            continuous=int(((m[:, 7] == 1) & (m[:, 4] <= 67)).sum()),
            stopped=int((m[:, 7] != 1).sum()),
            exceeded=int((m[:, 4] > 67).sum()),
            peak_C=float(m[:, 4].max()),
            free_C=float(m[:, 2].max()),
            first_s=float(m[:, 3].min()),
            gain=coupling,
            lag_s=lag,
            corner=corner,
            spread=spread,
        )
        print(name, stats, flush=True)
        cases[name] = stats
        data.extend([[name, *r] for r in results])
    table(
        OUT / "p-schedules.csv",
        "case seed ambient_C unguarded_C active_s guarded_C indicated_peak_C last_C trip".split(),
        data,
    )
    return len(seeds), cases


def faults():
    data = []
    # Phase a fault through all eight slots at each speed. Keep the
    # actual controller armed with a fresh command and encoder counts.
    for kind, ch in [(k, j) for k in ("open", "short", "hot") for j in range(5)] + [
        (k, -1) for k in ("frozen", "bus", "upper bits", "no tach", "healthy")
    ]:
        for rpm, offset in product((3825, 4500, 5175), range(8)):
            c = controller()
            onset = 640 + 10 * offset
            last = 0
            first = None
            for ms in range(0, 1010, 10):
                bad = ms >= onset
                if not bad or kind != "no tach":
                    last = ms * rpm // 30000
                i = COMMANDS.index(c.local_command())
                code = 1810 if i < 5 else 4095 if i == 6 else 0
                if bad and (i == ch or ch == -1):
                    code = {
                        "open": 4095,
                        "short": 0,
                        "hot": 765,
                        "frozen": 1810,
                        "bus": -1,
                        "upper bits": 4096,
                    }.get(kind, code)
                c.local_poll(ms, last, code)
                if ms == 500:
                    assert c.send(ms, 1)
                if ms >= 500 and first is None:
                    c.send(ms, 2, (0.4, 0, 0, 0, 0.3))
                output = c.tick(ms, ticks=[ms] * 4)
                if ms >= 500 and c.state != 1:
                    assert ms >= onset and not any(output) and not c.brake
                    if first is None:
                        first = ms
            assert c.state == {"healthy": 1, "no tach": 11, "hot": 9}.get(kind, 12), (
                kind,
                ch,
                rpm,
                offset,
                c.state,
            )
            data.append(
                [
                    kind,
                    ch,
                    rpm,
                    offset,
                    first - onset if first is not None else None,
                    c.state,
                ]
            )
    table(OUT / "p-faults.csv", "case channel rpm slot disable_ms trip".split(), data)
    return len(data), {
        k: max(r[-2] for r in data if r[0] == k)
        for k in sorted({r[0] for r in data} - {"healthy"})
    }


def run():
    n_fault, delay = faults()
    fault, chart = obstruction()
    print(fault, flush=True)
    n, cases = matrix()
    save(
        "p-local.json",
        dict(cases=cases, n=n, delays=delay, trials=n_fault, inlet=fault, chart=chart),
    )


if __name__ == "__main__":
    run()
