"""Counter phase sweep and same-token checks for a lost PCA9685 pulse.

The asynchronous cases are counterexamples, not a statistical prior on B05.
A 1.412 ms commanded width is an assumed decoder response to a cut edge.
"""

from collections import Counter
from itertools import product

import numpy as np

from design import OUT, save, table
from recovery_report import read
from recovery_study import MEMORY, QUIET, SEED, RELEASE_MS


def phases(mhz, dispatch_ms, delay_ms, policy):
    """All edge phases at one-counter-clock resolution for the nominal close pose."""
    tick = 122.0 / mhz
    phase = np.arange(4096, dtype=float)
    hard = 160000.0 / tick
    command = (dispatch_ms + delay_ms) * 1000.0 / tick
    when = hard
    if policy == "async":
        when = min(hard, command)
    elif policy == "frame":
        # Hypothesis only. No jaw output crosses rollover. A cutoff that
        # lands before the next update still follows the original deadline.
        when = np.minimum(hard, command + (-(phase + command)) % 4096)
    elif policy != "oe":
        raise ValueError(policy)
    counts = (phase + when) % 4096

    def lengths(ch, us):
        elapsed = (counts - ch * 1365) % 4096
        high = (us * 4096 + 10000) // 20000
        return np.where((elapsed > 1e-7) & (elapsed < high - 1e-7), elapsed * tick, 0.0)

    left = lengths(1, 1623)
    right = lengths(2, 1377)
    clipped = (left > 0) | (right > 0)
    # A test interval around the applied pulse stimulus. This band is
    # deliberately reported separately from the total count of cut pulses.
    plausible = (left >= 1380) & (left < 1500)
    return (
        int(clipped.sum()),
        int(plausible.sum()),
        round(160 - dispatch_ms - delay_ms - tick * 4.096, 4),
    )


def study():
    rows = []
    for f, age, delay, policy in product(
        (22.5, 25.0, 27.5),
        (100, 110, 120, 129),
        (1, 6, 15, 25),
        ("oe", "frame", "async"),
    ):
        rows.append([f, age, delay, policy, 4096, *phases(f, age, delay, policy)])
    table(
        OUT / "s-phase.csv",
        "clock_MHz dispatch_ms write_delay_ms model phases cut_count opening_band_count full_frame_slack_ms".split(),
        rows,
    )
    nominal = {p: phases(25, 100, 1, p) for p in ("oe", "frame", "async")}
    by_policy = {}
    for p in nominal:
        subset = [r for r in rows if r[3] == p]
        by_policy[p] = dict(
            points=len(subset),
            clipped=sum(r[5] for r in subset),
            band=sum(r[6] for r in subset),
            late=sum(r[7] < 0 for r in subset),
            nonlate_clipped=sum(r[5] for r in subset if r[7] >= 0),
        )
    cases = {}
    for source, variants in [("s-decoder", MEMORY), ("s-quiet", QUIET)]:
        all_rows = read(source)
        assert len(all_rows) == len(variants) * 32
        for name in variants:
            batch = [r for r in all_rows if r["group"] == name]
            assert [int(r["seed"]) for r in batch] == list(range(SEED, SEED + 32))
            assert all(
                r["timeout_ms"] == "160" and r["brake_ms"] == "250" for r in batch
            )
            early = sum(0 < float(r["first_drop_ms"]) <= RELEASE_MS for r in batch)
            cases[name] = dict(
                count=len(batch),
                early=early,
                retained=sum(int(r["retained"]) for r in batch),
                passed=sum(int(r["pass"]) for r in batch),
                torque_Nmm=max(float(r["peak_wait_Nmm"]) for r in batch),
                max_A=max(float(r["peak_pack_A"]) for r in batch),
                faults=dict(Counter(r["failures"] for r in batch if r["failures"])),
            )
    traces = [read("s-" + key) for key in ("broad", "cut100", "late", "async", "hold")]
    chart = []
    for a, b, c, d, e in zip(*traces, strict=True):
        t = int(float(a["time_ms"]))
        assert all(t == float(r["time_ms"]) for r in (b, c, d, e))
        if 3550 <= t <= 4250:
            chart.append(
                [
                    t,
                    *[float(r["z_mm"]) for r in (a, b, c, d)],
                    *[float(r["torque_Nmm"]) for r in (a, b, e)],
                    int(float(a["pulses"])),
                    int(float(c["pulses"])),
                ]
            )
    result = dict(cases=cases, counts=nominal, phases=by_policy, chart=chart)
    save("s-shutdown.json", result)
    print(nominal, by_policy)
    print({k: (v["early"], v["retained"], v["passed"]) for k, v in cases.items()})
    return result


if __name__ == "__main__":
    study()
