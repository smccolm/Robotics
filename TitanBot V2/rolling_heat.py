"""Apply integrated drive loss histories to the cooling model. C, W, s."""

import numpy as np
import sys
import acm_fit
from design import OUT, table
from buffered import ROLLING, BEAMS, N
from spring_trials import CACHE
from regulated import Supply
from thermal_guard import CFM, CP, RHO, ENTRY, LIMIT, scheduled, dissipation

CHANNELS = "motor_A servo_A bridge_bound_W pack_A monitor_V servo_V logic_V max_drag_Nmm max_end_N".split()


def blocks(heat, g, ambient, bias, count=20):
    # Exact piecewise constant 10 ms response. Compute one block once from
    # ambient and superpose each new initial temperature via exp(-Gt/C).
    dt = 0.010
    a = np.exp(-g * dt / 9)
    delta = -np.expm1(-g * dt / 9) / g
    curve = np.empty((6000, len(g)))
    theta = np.zeros_like(g)
    for i in range(len(curve)):
        theta = a * theta + delta * heat[i % len(heat)]
        curve[i] = theta
    decay = a[None, :] ** np.arange(1, 6001)[:, None]
    rest = dissipation(0, 0, 0.90) / g
    rise = np.zeros_like(g)
    peak = ambient.copy()
    wait = np.zeros(len(g), dtype=int)
    for _ in range(count):
        limit = ENTRY - ambient - bias
        need = rise > limit
        possible = rest < limit
        pause = np.zeros(len(g), dtype=int)
        idx = need & possible & np.isfinite(rise)
        pause[idx] = np.ceil(
            9 / g[idx] * np.log((rise[idx] - rest[idx]) / (limit[idx] - rest[idx]))
        ).astype(int)
        wait += pause
        rise = np.where(need, rest + (rise - rest) * np.exp(-pause * g / 9), rise)
        rise = np.where(need & ~possible, np.inf, rise)
        peak = np.maximum(peak, ambient + np.max(curve + decay * rise[None, :], axis=0))
        rise = curve[-1] + decay[-1] * rise
    return peak, wait


def replay(prefix, beam):
    from journal_study import rows

    start = ROLLING[prefix][0]
    seeds = list(range(start, start + N))
    logs = rows(prefix + "-" + beam)
    assert [int(q["seed"]) for q in logs] == seeds
    seeds = [s for s, q in zip(seeds, logs) if q["status"] != "insert"]
    values = np.stack(
        [
            np.load(CACHE / f"{prefix}-{beam}-{s}-loads.npy", allow_pickle=False)
            for s in seeds
        ],
        axis=1,
    )
    assert values.shape == (780, len(seeds), len(CHANNELS))
    vm, servo, bridge, amps, volts, vs, vl, tau, ends = values.transpose(2, 0, 1)
    flow, eps, ambient, eff = np.array(
        [acm_fit.fit(s, 0.08, 0.08)[1][3:] for s in seeds]
    ).T
    sources = [Supply(s, "installed") for s in seeds]
    for i, s in enumerate(seeds):
        row = logs[s - start]
        for k, signal in (
            ("min_monitor_V", volts),
            ("min_servo_V", vs),
            ("min_logic_V", vl),
        ):
            assert abs(float(row[k]) - signal[:, i].min()) < 0.0007
        assert abs(float(row["peak_pack_A"]) - max(amps[:625, i])) < 0.0007
    # Keep the conservative electronics idle term. Use the worse of the
    # cooling-study and actual source efficiencies. Assume no bridge sleep.
    eta = np.minimum(eff, [s.eff for s in sources])
    heat = (
        dissipation(0, servo, 0.90)
        + bridge
        + vm * np.array([s.setpoint for s in sources]) * (1 / eta - 1)
    )
    g = 1 / 36 + eps * flow * CFM * RHO * CP
    assert np.isfinite(heat).all() and (heat > 0).all()
    rows_out = []
    reference = scheduled(flow, eps, ambient, eff, logic=0.70)[0]
    design = scheduled(flow, eps, ambient, eff, logic=0.90)[0]
    nominal = None
    for bias in (-1.0, 0.0, 1.0):
        peak, wait = blocks(heat, g, ambient, bias)
        if not bias:
            nominal = peak
        for j, s in enumerate(seeds):
            ok = np.isfinite(peak[j]) and peak[j] <= 67 and peak[j] + bias < LIMIT
            rows_out.append(
                [
                    s,
                    beam,
                    bias,
                    *np.round(
                        [
                            flow[j],
                            ambient[j],
                            g[j],
                            heat[:, j].mean(),
                            heat[:, j].max(),
                            max(tau[:, j]),
                            max(ends[:, j]),
                            max(amps[:, j]),
                            min(volts[:, j]),
                            min(vs[:, j]),
                            min(vl[:, j]),
                            reference[j],
                            design[j],
                            peak[j],
                        ],
                        7,
                    ),
                    wait[j],
                    int(ok),
                ]
            )
    # Save a full waveform from the hottest simulated O specimen.
    hot = int(nominal.argmax())
    table(
        OUT / (prefix + "-" + beam + "-wave.csv"),
        ["seed", "ms", *CHANNELS, "heat_W"],
        [
            [seeds[hot], 10 * (i + 1), *np.round(v, 7), round(heat[i, hot], 7)]
            for i, v in enumerate(values[:, hot])
        ],
    )
    return rows_out


if __name__ == "__main__":
    for prefix in ROLLING:
        if prefix in sys.argv:
            result = [r for beam in BEAMS for r in replay(prefix, beam)]
            table(
                OUT / (prefix + "-heat.csv"),
                "seed beam bias_C flow_cfm ambient_C conductance_W_K mean_W peak_W max_drag_Nmm max_end_N max_pack_A low_bus_V low_servo_V low_logic_V legacy_C design_C replay_C wait_s pass".split(),
                result,
            )
            print(
                prefix,
                len(result),
                max(r[-3] for r in result),
                sum(not r[-1] for r in result),
                flush=True,
            )
