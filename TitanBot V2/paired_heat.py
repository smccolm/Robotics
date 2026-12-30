"""Paired Q01 sensor comparisons using the P load histories and C++ controller."""

import numpy as np
from design import OUT, save, table
from dataclasses import replace
from deck_heat import input_rows, CASES, front
from cooling_loop import losses, conductance
from airflow import point
from thermal_local import (
    profiles,
    adc,
    resistance,
    lagged,
    hottest_until,
    replay,
    controller,
    COMMANDS,
)


def signals(temp, ambient, gain=0.95, lag=1.5, corner=-1, backup=False):
    """All tolerances aligned. Only the two short B leads use smaller 3122 sensors."""
    head = lagged(temp, ambient, gain, lag)
    return codes(head, corner, backup)


def codes(head, corner, backup):
    small = np.array([backup, backup, False, False, False])
    if corner >= 0:
        r = resistance(head)
        head += 1000 * 3.465**2 * r / (r + 22000) ** 2 / np.where(small, 0.22, 0.35)
    return adc(head, corner, np.where(small, 0.03, 0.005), np.where(small, 24.0, 10.0))


def run_case(temp, ambient, a, b):
    stop, peak, last, state = replay(np.column_stack([a, b]))
    return [
        round(stop, 2),
        hottest_until(stop, temp),
        round(peak, 3),
        round(last, 3),
        state,
    ]


def fault_tests():
    rows = []
    for bank in range(2):
        for kind in (
            "open",
            "short",
            "hot",
            "frozen sensor",
            "stale mux",
            "bus",
            "alias",
            "bad word",
        ):
            for channel in range(
                5 if kind in ("open", "short", "hot", "frozen sensor") else 1
            ):
                for slot in range(8):
                    c = controller()
                    c.use_paired()
                    onset = 640 + slot * 10
                    for ms in range(0, 1000, 10):
                        ch = COMMANDS.index(c.local_command())
                        pair = (
                            [int(adc(44.0))] * 2
                            if ch < 5
                            else [(0, 4095, 0)[ch - 5], (4095, 4095, 0)[ch - 5]]
                        )
                        if ms >= onset:
                            if kind == "stale mux":
                                pair[bank] = 1810
                            if kind == "bus":
                                pair[bank] = -1
                            if kind == "alias":
                                pair[bank] = pair[1 - bank]
                            if kind == "bad word":
                                pair[bank] = 4096
                            if ch == channel:
                                pair[bank] = {
                                    "open": 4095,
                                    "short": 0,
                                    "hot": int(adc(64.0)),
                                    "frozen sensor": int(adc(26.0)),
                                }.get(kind, pair[bank])
                        c.paired_poll(ms, ms * 150 // 1000, *pair)
                        if ms == 500:
                            assert c.send(ms, 1)
                        if ms >= 500:
                            assert c.send(ms, 2, (0.4, 0, 0, 0, 0.3))
                        out = c.tick(ms, ticks=[ms] * 4)
                        if ms >= 500 and c.state != 1:
                            assert ms >= onset and not any(out) and not c.brake
                            break
                    assert c.state == 12 and ms - onset <= 70, (ms, c.state, kind)
                    rows.append(
                        [
                            bank,
                            kind,
                            channel
                            if kind in ("open", "short", "hot", "frozen sensor")
                            else -1,
                            slot,
                            ms - onset,
                            c.state,
                        ]
                    )
    table(OUT / "q-faults.csv", "bank case channel slot disable_ms trip".split(), rows)
    return dict(n=len(rows), max_ms=max(r[4] for r in rows))


def lift(q, g, channel, delay, ga, gb, ac, bc, trace, meter=None):
    """Exact step loss at delay. Sample each bank with the firmware mux."""
    # Analytical first-order response to the exponential package rise.
    # Continue from the old bead temperature at the instant contact changes.
    t = np.arange(0, 18001) * 0.01
    k = g / 9
    tau = 1.5
    heat = q / g * (-np.expm1(-k * t))
    response = (
        q / g * (1 - (np.exp(-k * t) - tau * k * np.exp(-t / tau)) / (1 - tau * k))
    )
    start = delay * 100

    def readings(gain, corner, bank):
        y = np.full((len(t), 5), 36.0)
        y[:, channel] += 0.95 * response
        y[start:, channel] += (gain - 0.95) * (
            response[start:] - response[start] * np.exp(-(t[start:] - delay) / tau)
        )
        return codes(y, corner, bank)

    a, b = readings(ga, ac, False), readings(gb, bc, True)
    c = controller()
    if meter is not None:
        c.use_response()
    else:
        c.use_paired()
    peak = 0
    for j in range(-50, len(t)):
        ch = COMMANDS.index(c.local_command())
        i = max(j, 0)
        x, y = (
            (int(a[i, ch]), int(b[i, ch]))
            if ch < 5
            else ((0, 4095), (4095, 4095), (0, 0))[ch - 5]
        )
        ms = j * 10
        c.paired_poll(ms, (j + 50) * 3 // 2, x, y)
        if j < 0:
            continue
        if not j:
            assert c.send(ms, 1)
        if j % 5 == 0:
            assert c.send(ms, 2, (0.4, 0, 0, 0, 0))
        if meter is not None:
            c.tick(ms, *meter, ticks=[ms] * 4)
        else:
            c.tick(ms, ticks=[ms] * 4)
        v = c.local_readings()
        peak = max(peak, max(v))
        if trace is not None and (j % 100 == 0 or (j >= start - 200 and ch == channel)):
            trace.append(
                [
                    round(t[i], 2),
                    round(36 + heat[i], 3),
                    round(v[channel], 3),
                    round(v[channel + 5], 3),
                    round(abs(v[channel] - v[channel + 5]), 3),
                ]
            )
        if c.state != 1:
            return [
                round(float(t[i]), 2),
                round(float(36 + heat[i]), 4),
                round(peak, 3),
                round(max(v), 3),
                c.state,
                *([*list(c.response().values())[:5]] if meter is not None else []),
            ]
    raise RuntimeError("contact loss went undetected during the fixture interval")


def inlet(watch=None):
    # Repeat the P obstruction trace on each individual location in turn.
    q = losses(1.38, 3.3, 0.85, 0.12, 0.39 * 1.38**2)
    g = conductance(point(free=0.12)["delivered"], 0.045)
    t = np.arange(1201)
    heat = q / g * (-np.expm1(-g * t / 9))
    data = []
    traces = []
    results = {}
    for channel in range(5):
        temp = np.full((len(t), 5), 36.0)
        temp[:, channel] += heat
        for mode, ga, gb, delay in [
            ("attached", 0.95, 0.95, 0),
            ("a_off", 0.25, 0.95, 0),
            ("b_off", 0.95, 0.25, 0),
            ("a_partial", 0.75, 0.95, 0),
            ("b_partial", 0.95, 0.75, 0),
            ("a_lifts", 0.25, 0.95, 100),
            ("b_lifts", 0.95, 0.25, 100),
            ("both_partial", 0.75, 0.75, 0),
            ("both_off", 0.25, 0.25, 0),
        ]:
            for ac, bc in [(-1, -1), (-1, 1), (1, -1), (1, 1)]:
                if delay:
                    record = (
                        traces
                        if channel == 0 and mode == "a_lifts" and ac == bc == -1
                        else None
                    )
                    row = lift(
                        q,
                        g,
                        channel,
                        delay,
                        ga,
                        gb,
                        ac,
                        bc,
                        record,
                        None if watch is None else watch.meter,
                    )
                else:
                    a = signals(temp, 36, ga, 1.5, ac)
                    b = signals(temp, 36, gb, 1.5, bc, True)
                    row = (
                        run_case(temp, 36, a, b)
                        if watch is None
                        else watch.inlet_run(temp, a, b)
                    )
                data.append([channel, mode, ac, bc, *row])
                if channel == 0 and ac == bc == -1:
                    results[mode] = dict(stop_s=row[0], hot_C=row[1], trip=row[4])
    if watch is not None:
        return data
    table(
        OUT / "q-inlet.csv",
        "location mode a_corner b_corner active_s guarded_C indicated_peak_C last_C trip".split(),
        data,
    )
    one = [r for r in data if not r[1].startswith("both")]
    print(
        "Inlet", results, "single or attached peak", max(r[5] for r in one), flush=True
    )
    return dict(
        samples=len(data),
        exposed=len(one),
        over=sum(r[5] > 67 for r in one),
        max_C=max(r[5] for r in one),
        right=results,
        chart=traces,
    )


def tile(spec, thickness, contact, ceramic=18.0):
    # K/W in series through the same effective area as P. The additional
    # interfacial penalty stays outside the bulk material calculation.
    assert 0 < thickness < spec.depth_mm
    layers = (spec.depth_mm - thickness) / spec.k + thickness / ceramic
    return replace(spec, k=spec.depth_mm / layers, pcb_K_W=spec.pcb_K_W + contact)


def sweep(ambient):
    data = []
    for group in ("epoxy", "corner", "poor_path", "one_board"):
        spec = CASES[group]
        for thickness in (0, 0.5, 0.635, 0.74, 0.76, 0.78):
            for contact in (0, 1, 2, 5, 10) if thickness else (0,):
                case = tile(spec, thickness, contact) if thickness else spec
                f, pad = front(case)
                peak = ambient + f[:, :2].max()
                data.append(
                    [
                        group,
                        thickness,
                        round(spec.depth_mm - thickness, 4),
                        contact,
                        round(pad, 4),
                        round(pad + case.pcb_K_W, 4),
                        round(peak.max(), 4),
                        int((peak > 67).sum()),
                    ]
                )
    table(
        OUT / "q-interface.csv",
        "case ceramic_mm adhesive_total_mm extra_K_W layers_K_W total_K_W peak_C exceeded".split(),
        data,
    )


def matrix(watch=None):
    seeds, ambient, g, eff = input_rows()
    if watch is None:
        sweep(ambient)
    table_rows = []
    cases = {}
    for group, spread, names in [
        ("epoxy", 4, ["local", "opposed"]),
        ("poor_path", 4, ["poor"]),
        (tile(CASES["epoxy"], 0.76, 1), 4, ["tile_local"]),
        (
            tile(CASES["corner"], 0.74, 1),
            10,
            ["tile_stress", "tile_both", "tile_a", "tile_b"],
        ),
        (tile(CASES["poor_path"], 0.74, 1), 4, ["tile_poor", "tile_poor_both"]),
        (
            "corner",
            10,
            [
                "stress",
                "a_right",
                "b_right",
                "a_mid",
                "a_half",
                "a_motor",
                "both_right",
                "all_off",
            ],
        ),
    ]:
        bodies = profiles(group, eff, g, spread)
        rows = {n: [] for n in names}
        for i, seed in enumerate(seeds):
            air = ambient[i]
            temp = bodies[:, i, :] + air
            peak = round(float(temp.max()), 4)
            a = signals(temp, air)
            b = signals(temp, air, backup=True)
            for label in names:
                name = {
                    "tile_both": "both_right",
                    "tile_poor_both": "both_right",
                    "tile_local": "local",
                    "tile_a": "a_right",
                    "tile_b": "b_right",
                }.get(label, label)
                aa, bb = a, b
                if name in ("local", "opposed"):
                    aa = signals(temp, air, 1.0, 0.8, 1)
                    if name == "local":
                        bb = signals(temp, air, 1.0, 0.8, 1, True)
                if name in (
                    "a_right",
                    "b_right",
                    "a_half",
                    "a_mid",
                    "a_motor",
                    "both_right",
                    "all_off",
                ):
                    gain = np.full_like(temp, 0.95)
                    gain[
                        240 if name == "a_mid" else 0 :, 4 if name == "a_motor" else 0
                    ] = 0.5 if name == "a_half" else 0.25
                    if name == "all_off":
                        gain[:] = 0.25
                    if name != "b_right":
                        aa = signals(temp, air, gain)
                    if name in ("b_right", "both_right", "all_off"):
                        bb = signals(temp, air, gain, backup=True)
                rows[label].append(
                    [
                        int(seed),
                        round(float(air), 4),
                        peak,
                        *(
                            run_case(temp, air, aa, bb)
                            if watch is None
                            else watch.schedule(temp, aa, bb, eff[i], i)
                        ),
                    ]
                )
        for name, r in rows.items():
            m = np.array(r)
            counts = dict(
                continuous=int(((m[:, 7] == 1) & (m[:, 4] <= 67)).sum()),
                stopped=int((m[:, 7] != 1).sum()),
                fault=int((m[:, 7] == 12).sum()),
                exceeded=int((m[:, 4] > 67).sum()),
                peak_C=float(m[:, 4].max()),
                first_s=float(m[:, 3].min()),
                free_C=float(m[:, 2].max()),
            )
            cases[name] = counts
            print(name, counts, flush=True)
            table_rows.extend([[name, *row] for row in r])
    if watch is not None:
        return table_rows, cases
    table(
        OUT / "q-schedules.csv",
        "case seed ambient_C unguarded_C active_s guarded_C indicated_peak_C last_C trip".split(),
        table_rows,
    )
    return len(seeds), cases


if __name__ == "__main__":
    faults = fault_tests()
    obstruction = inlet()
    n, cases = matrix()
    save("q-paired.json", dict(faults=faults, inlet=obstruction, n=n, cases=cases))
