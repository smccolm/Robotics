"""L. Twenty complete 60 s blocks. Keep the original work and losses per block.
Only cool between blocks after a commanded stop. No credit for bridge sleep.
"""

import numpy as np
from airflow import CFM, RHO, CP
from power import cycle, dissipation
from design import OUT, table

ENTRY = 58.5
LIMIT = 65.0


def scheduled(flow, eps, ambient, eff, *, bias=0.0, blocks=20, logic=0.70):
    g = 1 / 36 + eps * flow * CFM * RHO * CP
    # Step exactly as acm_fit. Inhibit servos while parked, retain full fan,
    # receiver and idling bridge loss. Round pauses UP to a whole second.
    decay = 1 - g / 9
    rest = ambient + dissipation(0, 0, logic, eff) / g
    hot = peak = ambient.copy()
    wait = np.zeros_like(hot)
    stops = np.zeros_like(hot)
    for _ in range(blocks):
        need = hot + bias > ENTRY
        possible = rest + bias < ENTRY
        a = np.where(possible & need, ENTRY - bias - rest, 1.0)
        b = np.where(possible & need, hot - rest, 1.0)
        pause = np.ceil(np.log(a / b) / np.log(decay))
        wait += pause
        stops += need
        hot = np.where(need, rest + (hot - rest) * decay**pause, hot)
        # No equilibrium below the admission threshold is a rejection.
        hot = np.where(need & ~possible, np.inf, hot)
        for tick in range(60):
            motor, servo = cycle(tick)
            hot = hot + (dissipation(motor, servo, logic, eff) - (hot - ambient) * g) / 9
            peak = np.maximum(peak, hot)
    return peak, wait, stops


def audit(prefix):
    import acm_fit
    from buffered import ROLLING
    from retention_study import read

    data = read(prefix + "-broad")
    draws = [acm_fit.fit(int(r["seed"]), 0.08, 0.08)[1][3:] for r in data]
    inputs = np.array(draws).T
    logic = .90 if prefix in ROLLING else .70
    base = acm_fit.peak_temp(*inputs, logic=logic)
    rows = []
    for bias in (0.0, -1.0, 1.0):
        peak, wait, n = scheduled(*inputs, bias=bias, logic=logic)
        for r, p, q, w, count in zip(data, base, peak, wait, n, strict=True):
            ok = np.isfinite(q) and q <= 67 and q + bias < LIMIT
            rows.append(
                [r["seed"], bias, round(p, 5), round(q, 5), 1200, int(w), int(count), int(ok)]
            )
    table(
        OUT / (prefix + "-thermal.csv"),
        [
            "seed",
            "sensor_bias_C",
            "original_C",
            "scheduled_C",
            "work_s",
            "cooling_s",
            "pauses",
            "pass",
        ],
        rows,
    )
    return rows
