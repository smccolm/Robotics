"""Byte-prefix fault analysis for the U register schedule and proposed V writer."""

from ctypes import c_int, c_void_p, create_string_buffer
from collections import Counter
import csv
import sys

import numpy as np

from control import API
from design import OUT, table, save
from verified_pwm import bank, width, Gate, Timing, TICK, CHECK


def original(pan, offset, opening=False):
    API.frame_window.argtypes = [c_void_p, c_int, c_int, c_int]
    API.frame_window.restype = c_int
    buf = create_string_buffer(16)
    assert API.frame_window(buf, pan, offset, opening) == 119
    return buf.raw


def sweep():
    result = {}
    rows = []
    for rev in ("U", "V"):
        new = rev == "V"
        pan = API.pan_prefix_failures(int(new))
        base = [
            (bank(1500, o)[1] if new else original(1500, o)) for o in range(-88, 131)
        ]
        prior = np.array([list(b) for b in base], dtype=int)[:, None, :]
        if new:
            req = np.array(
                [
                    [list(bank(1500, x, False, y)[1]) for x in range(-88, 131)]
                    for y in range(-88, 131)
                ],
                dtype=int,
            )
        else:
            req = np.broadcast_to(prior.transpose(1, 0, 2), (219, 219, 16))

        def decode(x):
            return (
                (x[..., 6:12:4] + 256 * x[..., 7:12:4])
                - (x[..., 4:12:4] + 256 * x[..., 5:12:4])
            ) % 4096

        old, next_pair = decode(prior), decode(req)
        outliers = mixed = skew = 0
        for n in range(13):
            got = decode(np.where(np.arange(16) < n, req, prior))
            bad = np.any((got != old) & (got != next_pair), axis=2)
            split = (
                (~bad) & np.any(got != old, axis=2) & np.any(got != next_pair, axis=2)
            )
            mismatch = int(np.max(abs(got.sum(axis=2) - round(3000 / TICK))))
            outliers += int(bad.sum())
            mixed += int(split.sum())
            skew = max(skew, mismatch)
            rows.append(
                [
                    rev,
                    n,
                    pan if n == 3 else 0,
                    int(bad.sum()),
                    int(split.sum()),
                    int(got.min()),
                    int(got.max()),
                    mismatch,
                ]
            )
        # A corrupt received byte must fail the same comparator used by Wire.
        ref = base[70]
        detected = 0
        for bit in range(128):
            buf = bytearray(ref)
            buf[bit // 8] ^= 1 << (bit % 8)
            detected += int(not API.verify_bank(ref, bytes(buf), len(buf)))
        result[rev] = dict(
            pan=pan,
            jaw=outliers,
            mixed=mixed,
            max_sum_error_ticks=skew,
            pan_pairs=1602**2,
            jaw_pairs=len(base) ** 2,
        )
    result["readback_bits"] = detected
    result["prefixes"] = 13
    result["wire_us"] = CHECK
    result["report_us"] = CHECK + 3 * 5 * 90
    return result, rows


def edge():
    # Normal 4 us close request crosses 0x1ff in U. The 12th data byte
    # does not arrive. Model an immediate STOP after the 11 acknowledged bytes.
    sets = []
    for encode in (original, lambda p, o: bank(p, o)[1]):
        a, b = encode(1500, 96), encode(1500, 100)
        sets.append([width(v, 2) * TICK for v in (a, b, b[:11] + a[11:])])
    u, v = sets
    t = sorted({*range(-200, 2901, 5), *u, *v})
    # Align rising edges for width comparison. The permit has already
    # been sampled so the current frame can finish after the command error.
    return sets, [[x, *[int(0 <= x < w) for w in [u[0], u[1], u[2], v[2]]]] for x in t]


def phases():
    # Clock at count 32, common jaw launch at 160. Change the left
    # channel only with STOP after its low byte while the gate was enabled.
    # Vary the oscillator origin, including the two edge coincidences.
    counts = Counter()
    max_skew = 0
    for i in range(4096):
        g = Gate(Timing(phase_us=i * TICK))
        g.command(0, True, 1500, 96, False)
        for now in range(10, 80, 10):
            g.command(now, True, 1500, 96, False)
        g.inject = (7, None)
        assert not g.command(80, True, 1500, 100, False)
        g.command(90, False, 1500, 0, False)
        g.command(100, False, 1500, 0, False)
        assert g.latest and g.failed_at == 80
        previous = bank(1500, 96)[1]
        n = bank(1500, 100)[1]
        a, b = g.latest
        assert a in (width(previous, 1), width(n, 1)) and b == width(previous, 2)
        counts["split" if a != width(previous, 1) else "unchanged"] += 1
        max_skew = max(max_skew, abs(a + b - 3000 / TICK))
    return dict(counts, max_error_us=round(max_skew * TICK, 6))


def scopes():
    gate = Gate(record=True)
    for t in range(0, 360, 10):
        if t == 100:
            gate.inject = (12, 95)
        gate.command(t, t <= 100, 1500, 96, False)
    table(
        OUT / "v-events.csv",
        "us edge permit run schmitt power RC_V discharge_V pan_ticks left_ticks right_ticks delivered".split(),
        gate.trace,
    )
    assert gate.failed_at == 100 and not gate.drive
    return gate.trace


def report():
    d, rows = sweep()
    table(
        OUT / "v-prefix.csv",
        "version bytes pan_invalid jaw_invalid mixed_pairs min_ticks max_ticks sum_error_ticks".split(),
        rows,
    )
    d["widths"], d["scope"] = edge()
    table(
        OUT / "v-edge.csv",
        "us previous requested U_after_stop V_after_stop".split(),
        d["scope"],
    )
    d["phases"] = phases()
    scopes()
    print({k: v for k, v in d.items() if k != "scope"}, flush=True)
    if "--logic" in sys.argv:
        return
    with (OUT / "v-missions.csv").open() as f:
        missions = list(csv.DictReader(f))
    passed = []
    d["groups"] = {}
    for name in sorted(set(r["group"] for r in missions)):
        cohort = [r for r in missions if r["group"] == name]

        def values(key):
            return [float(r[key]) for r in cohort]

        success = {int(r["seed"]) for r in cohort if r["pass"] == "1"}
        if name in ("broad", "narrow"):
            passed.append(success)
        d["groups"][name] = dict(
            n=len(cohort),
            passed=len(success),
            detected=sum(t >= 0 for t in values("failed_at_ms")),
            latched=int(sum(values("latched"))),
            mixed=int(sum(values("mixed_pair"))),
            peak_error_us=max(values("max_error_us")),
            still_on=sum(
                float(r["power_end"]) > 0 or float(r["torque_enabled_end"]) > 0
                for r in cohort
            ),
            retained=sum(values("retained")),
            lowest=min(values("min_servo_V")),
            peak=max(values("peak_pack_A")),
            drop_ms=[min(values("first_drop_ms")), max(values("first_drop_ms"))],
            failures=dict(Counter(r["failures"] for r in cohort if r["failures"])),
        )
    d["both"] = len(set.intersection(*passed))
    d["trials"] = len(missions)
    with (OUT / "v-broad.csv").open() as f:
        d["motion"] = [
            [
                float(r[k]) if r[k] != "nan" else None
                for k in (
                    "time_ms",
                    "pulses",
                    "left_deg",
                    "right_deg",
                    "z_mm",
                    "servo_A",
                    "pack_A",
                )
            ]
            for r in csv.DictReader(f)
        ]
    save("v-control.json", d)
    print(d["groups"], flush=True)


if __name__ == "__main__":
    report()
