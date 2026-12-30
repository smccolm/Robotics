"""Offline screen for five independent, synchronized heat-transfer sweeps."""

import argparse
import csv
import json
import numpy as np
from scipy.optimize import least_squares
from thermal_board import LOCATIONS

HEADER = "channel ms ambient_C ref_C t0_C t1_C t2_C t3_C t4_C".split()


def response(time, ref, gain, tau):
    # First-order response to a piecewise-linear reference. Avoid assuming
    # that a fixture changes temperature instantaneously or at a fixed rate.
    dt = np.diff(time)
    a = np.exp(-dt / tau)
    k = -tau * np.expm1(-dt / tau) / dt
    b = gain * ((k - a) * ref[:-1] + (1 - k) * ref[1:])
    y = np.empty_like(time, dtype=float)
    y[0] = 0.0
    for i, (decay, f) in enumerate(zip(a, b)):
        y[i + 1] = decay * y[i] + f
    return y


def analyze(path):
    with open(path, encoding="utf-8-sig", newline="") as f:
        reader = csv.reader(f)
        header = next(reader, None)
        paired = header == HEADER + [f"t{i}_C" for i in range(5, 10)]
        if header != HEADER and not paired:
            raise ValueError(
                "expected probes-template.csv or pairs-template.csv headings"
            )
        data = np.array(list(reader), float)
    if data.ndim != 2 or data.shape[1] != len(header) or not np.isfinite(data).all():
        raise ValueError("need complete, finite records")
    if set(data[:, 0]) != set(range(5)):
        raise ValueError("need individual fixture sweeps 0 to 4")
    rows = []
    for index, name in enumerate(LOCATIONS * (2 if paired else 1)):
        i = index % 5
        series = data[data[:, 0] == i]
        ms, ambient, ref = series[:, 1:4].T
        time = (ms - ms[0]) * 0.001
        target = series[:, 4 + index]
        others = np.delete(series[:, 4:], [i, i + 5] if paired else [i], axis=1)
        mismatch = np.abs(series[:, 4 + i] - series[:, 9 + i]).max() if paired else 0.0
        if (
            time[-1] < 40
            or np.any(np.diff(ms) <= 0)
            or np.any(np.diff(ms) > 100)
            or np.ptp(ambient) > 0.5
            or ambient.min() < 15
            or ambient.max() > 35
            or series[:, 3:].min() < -10
            or series[:, 3:].max() > 70
        ):
            raise ValueError(f"channel {i} timing, room stability or range")
        cold, hot = time <= 5, time >= time[-1] - 10
        if (
            np.max(np.abs(ref[cold] - ambient[cold])) > 1
            or np.ptp(ref[cold]) > 0.5
            or np.ptp(ref[hot]) > 0.5
            or ref[hot].mean() - ref[cold].mean() < 20
            or ref[hot].mean() < 50
            or ref.max() > 63
        ):
            raise ValueError(f"channel {i} requires a cold baseline, rise and plateau")
        # Require a resolved rising edge to distinguish lag from static gain.
        delta = ref - ref[cold].mean()
        rise = delta[hot].mean()
        if (
            time[np.argmax(delta > 0.8 * rise)] - time[np.argmax(delta > 0.2 * rise)]
            > 25
        ):
            raise ValueError(f"channel {i} excitation too slow")
        observed = target - target[cold].mean()

        def residual(x):
            return response(time, delta, *x) - observed

        fit = least_squares(residual, [1.0, 1.0], bounds=([0.0, 0.01], [2.0, 60.0]))
        gain, tau = fit.x
        cross = np.max(np.abs(others - others[cold].mean(axis=0)))
        rmse = np.sqrt(np.mean(fit.fun**2))
        miss = np.max(ref - target)
        baseline = np.max(np.abs(series[cold, 4:] - ambient[cold, None]))
        passed = bool(
            fit.success
            and 0.95 <= gain <= 1.05
            and tau <= 1.5
            and mismatch < 8
            and cross <= 3
            and rmse <= 0.5
            and miss <= 4
            and baseline <= 2
            and np.max(target - ref) <= 2
        )
        rows.append(
            dict(
                channel=index,
                pair_delta_C=float(mismatch),
                location=name,
                gain=float(gain),
                lag_s=float(tau),
                max_under_C=float(miss),
                max_other_change_C=float(cross),
                rmse_C=float(rmse),
                cold_error_C=float(baseline),
                passes_screen=passed,
            )
        )
    return rows


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("path")
    args = parser.parse_args()
    try:
        rows = analyze(args.path)
    except (OSError, ValueError) as exc:
        parser.error(str(exc))
    print(json.dumps(rows, indent=2, allow_nan=False))
    raise SystemExit(0 if all(r["passes_screen"] for r in rows) else 1)
