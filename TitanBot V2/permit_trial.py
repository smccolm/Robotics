"""Compare a frozen task with and without V's timed renewal on TB-U01."""

import re
from dataclasses import replace
from heapq import heappop
from itertools import product
from math import log

from control import API
from design import OUT, ROOT, save, table
from verified_pwm import CHECK, Gate, Timing
from window_study import delay_limits

DEADLINE, POLL = map(
    int,
    re.search(
        r"interval=(\d+), poll=(\d+)", (ROOT / "src/verified.h").read_text()
    ).groups(),
)
LAGS = (0, 50, 500, 2000)
HEADER = "case phase_us irq_lag_us revoke_us run_low_us power_off_us half_volt_us pairs_after_freeze end_V".split()


def probe():
    # Test expiration at each integer-us phase of the 1 ms alarm, including
    # a counter rollover while the control task is stuck.
    checked = 0
    for last, phase, delay in product((10000, 2**32 - 15000), range(POLL), LAGS):
        due = last + DEADLINE + phase
        # The last on-time call before expiry must leave renewal possible.
        if API.deadline_probe(last - 10000, last, due - POLL, due - POLL, 0) != 2:
            raise AssertionError("early expiry")
        if API.deadline_probe(last - 10000, last, due + delay, last + 1000000, 0) != 5:
            raise AssertionError("stale permit or renewal after expiry")
        checked += 1
    return checked


def freeze(case, timing, delay, revoke):
    g = Gate(timing, record=True)
    for now in range(0, 300, 10):
        if not g.command(now, True, 1500, 96, False):
            raise AssertionError("failed to prime the gate")
    last = 290000 + CHECK
    if not (g.power and g.q and g.accepted):
        raise AssertionError("freeze must begin with an active output")
    end = last + 1000000
    if revoke is not None:
        g.schedule(last + revoke, "permit", False)
    # No further task, bus or host updates. The PCA keeps clocking.
    while g.events and g.events[0][0] < end:
        at, _, what, data = heappop(g.events)
        g.advance(at)
        g.event(what, data)
    g.advance(end)
    pairs = sum(row[0] >= last and row[1] == "pair" for row in g.trace)
    if revoke is None:
        if not (g.q and g.power):
            raise AssertionError("unexpected shutdown of the comparison case")
        return [case, timing.phase_us, None, None, None, None, None, pairs, g.rail(end)]
    if g.q or g.power:
        raise AssertionError("permit removal did not clear the gate")
    run_low = next(row[0] for row in g.trace if row[0] >= last and not row[3])
    decay = timing.resistance * timing.capacitance * log(timing.output / 0.5)
    return [
        case,
        timing.phase_us,
        delay,
        revoke,
        round(run_low - last, 4),
        round(g.off - last, 4),
        round(g.off - last + decay, 4),
        pairs,
        round(g.rail(end), 6),
    ]


def study():
    checks = probe()
    slow = Timing(
        tau_us=24900 * 1.01 * 1.1,
        source=3.465 + 24.9 * 1.01 * 0.005,
        sink=0.2 + 24.9 * 1.01 * 0.005,
        low=0.85,
        high=2.25,
        output=5.08,
    )
    rows = [freeze("unprotected", Timing(), None, None)]
    for phase, lag in product(range(0, 20000, 250), LAGS):
        for name, t in (
            ("nominal", Timing()),
            ("slow", slow),
            ("oversize", replace(slow, capacitance=470)),
        ):
            rows.append(
                freeze(name, replace(t, phase_us=phase), lag, DEADLINE + POLL - 1 + lag)
            )
    screened = [r for r in rows if r[0] in ("nominal", "slow")]
    bound = (DEADLINE + POLL - 1 + max(LAGS)) / 1000 + delay_limits()["off_ms"]
    return dict(
        phase_checks=checks,
        expiry_us=DEADLINE,
        poll_us=POLL,
        worst_assumed_lag_us=max(LAGS),
        max_revoke_us=max(r[3] for r in screened),
        run_low_us=max(r[4] for r in screened),
        power_off_us=max(r[5] for r in screened),
        half_volt_us=max(r[6] for r in screened),
        full_charge_bound_ms=round(bound, 6),
        extra_pairs=max(r[7] for r in screened),
        oversize_over_250ms=sum(r[0] == "oversize" and r[6] > 250000 for r in rows),
    ), rows


if __name__ == "__main__":
    summary, rows = study()
    table(OUT / "v-stall.csv", HEADER, rows)
    save("v-stall.json", summary)
    print(summary)
