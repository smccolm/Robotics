"""Screen a single U7 start/stop trace from the W01 or X01 dummy-load fixture."""

import argparse
import csv
import io
import hashlib
import json
import math
from pathlib import Path

import numpy as np

HEADER = "time_us permit power vs_V vout_V switch_A".split()


def screen(path, time_us, voltage_mv, current_ma, *, drain=False):
    if not all(math.isfinite(v) and v > 0 for v in (time_us, voltage_mv, current_ma)):
        raise ValueError("Provide positive measurement uncertainties")
    payload = Path(path).read_bytes()
    src = csv.reader(io.StringIO(payload.decode("utf-8-sig")))
    if next(src, []) != HEADER:
        raise ValueError("Use bench/bleed-template.csv")
    data = np.asarray(list(src), dtype=float)
    if data.ndim != 2 or data.shape[1] != 6 or not np.isfinite(data).all():
        raise ValueError("Missing or non-finite samples")
    t, permit, power, vs, vout, current = data.T
    if not np.all(np.diff(t) > 0):
        raise ValueError("Time must increase")

    def bounds(signal):
        if (
            not np.isin(signal, [0, 1]).all()
            or signal[0]
            or signal[-1]
            or np.count_nonzero(np.diff(signal)) != 2
        ):
            raise ValueError("Require one complete high interval per digital channel")
        return t[np.where(np.diff(signal) != 0)[0] + 1]

    start, stop = bounds(permit)
    on, off = bounds(power)
    if t[0] > start - 1000 or stop - start < 100000 or t[-1] < stop + 250000:
        raise ValueError(
            "Capture 1 ms before start, 100 ms enabled, 250 ms after inhibit"
        )
    if (
        max(np.diff(t)) > 500
        or max(np.diff(t)[(t[:-1] >= on - 500) & (t[:-1] < on + 5000)], default=np.inf)
        > 10
    ):
        raise ValueError("Sample within 10 us during startup and 500 us elsewhere")
    problems = []
    dv, di = voltage_mv / 1000, current_ma / 1000
    if (
        abs(on - start) > 2 * time_us
        or not 4774 + 2 * time_us <= off - stop <= 50600 - 2 * time_us
    ):
        problems.append("power timing")
    if vs.min() - dv < 5.04 or vs.max() + dv > 5.08:
        problems.append("B21 outside screen")
    if (
        vout.min() - dv < -0.05
        or max(vout - vs) + 2 * dv > 0.05
        or max(vout[t < start]) + dv > 0.5
    ):
        problems.append("baseline or overshoot")
    limit_A, minimum, maximum = (1.625, 2100, 3500) if drain else (1.815, 1500, 2400)
    if max(current) + di > limit_A or min(current) - di < -0.02:
        problems.append("switch current")

    # Envelope crossings bracket the true 10-90 rise using sampled points
    # immediately before and after each threshold. Include voltage error
    # on both channels and timing uncertainty at both crossings.
    def edge(frac):
        indices = []
        for sign in (-1, 1):
            idx = np.flatnonzero(
                (t >= on) & (t < stop) & (vout >= frac * vs + sign * (1 + frac) * dv)
            )
            if not len(idx):
                raise ValueError("No complete rise")
            indices.append(idx[0])
        return t[indices[0] - 1] - time_us, t[indices[1]] + time_us

    a, b = edge(0.1)
    c, d = edge(0.9)
    rise = (c - b, d - a)
    if rise[0] < minimum or rise[1] > maximum or b - on + time_us - rise[0] / 8 > 500:
        problems.append("rise or extrapolated delay")
    stable = (t >= on + 500 + 1.25 * maximum) & (t < off)
    if not stable.any() or np.any(vout[stable] - dv < 4.8):
        problems.append("rail plateau")
    # Require an actual below-threshold sample by the deadline and check
    # the whole remainder for rebound or sustained backfeed.
    high = np.flatnonzero(vout + dv > 0.5)
    k = high[-1] + 1
    half = None if k == len(t) else float(t[k] - stop + 2 * time_us)
    if half is None or half > 180000:
        problems.append("residual voltage")
    return dict(
        sha256=hashlib.sha256(payload).hexdigest(),
        samples=len(t),
        rise_us=[float(x) for x in rise],
        peak_A=float(max(current)),
        hold_us=float(off - stop),
        settled_by_us=half,
        uncertainty=[time_us, voltage_mv, current_ma],
        findings=problems,
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("csv", type=Path)
    for flag in ("time-us", "voltage-mv", "current-ma"):
        parser.add_argument("--" + flag, type=float, required=True)
    parser.add_argument("--drain", action="store_true", help="Use X01 ramp and U7 peak limits")
    args = parser.parse_args()
    out = screen(args.csv, args.time_us, args.voltage_mv, args.current_ma, drain=args.drain)
    print(json.dumps(out, indent=2))
    raise SystemExit(bool(out["findings"]))
