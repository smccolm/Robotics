"""Offline scope screen for radio timeout during a constant loaded jaw command.

Input is a time-ordered digital change log with a final observation. Time zero
is the last accepted packet. Never adds to the physical qualification ledger.
"""

import argparse
import csv
import hashlib
import io
import json
import math
from pathlib import Path
from statistics import median

HEADER = "time_us enable oe left right".split()


def check(path, tolerance_us):
    if not math.isfinite(tolerance_us) or tolerance_us <= 0:
        raise ValueError("Supply the documented width tolerance in microseconds")
    payload = Path(path).read_bytes()
    src = csv.reader(io.StringIO(payload.decode("utf-8-sig")))
    if next(src, []) != HEADER:
        raise ValueError("Use the jaw scope template")
    rows = []
    for i, row in enumerate(src, 2):
        if len(row) != len(HEADER) or not set(row[1:]) <= {"0", "1"}:
            raise ValueError(f"Malformed logic values on row {i}")
        t = float(row[0])
        if not math.isfinite(t) or rows and rows[-1][0] >= t:
            raise ValueError(f"Invalid scope time on row {i}")
        rows.append((t, *map(int, row[1:])))
    if not rows or rows[0][0] > -80000 or rows[-1][0] < 500000:
        raise ValueError("Need coverage from -80 ms to +500 ms or longer")
    if rows[0][1:] != (1, 0, 0, 0) or any(rows[-1][3:]):
        raise ValueError(
            "Start enabled between pulses and end with both pulse lines low"
        )

    def edges(idx):
        return [(b[0], b[idx]) for a, b in zip(rows, rows[1:]) if a[idx] != b[idx]]

    errors = []
    inhibit = edges(2)
    bridge = edges(1)
    oe = inhibit[0][0] if inhibit else None
    off = bridge[0][0] if bridge else None
    if len(inhibit) != 1 or not 160000 <= oe <= 180000:
        errors.append("OE transitions or timing")
    if len(bridge) != 1 or oe is None or not 0 <= off - oe <= 270000:
        errors.append("ENABLE transitions or timing")
    if any((not enabled or disable) and (a or b) for _, enabled, disable, a, b in rows):
        errors.append("High signal during inhibit")
    data = {}
    for ix, key in enumerate(HEADER[3:], 3):
        changes = edges(ix)
        pulses = [
            (a[0], b[0] - a[0])
            for a, b in zip(changes[::2], changes[1::2], strict=True)
        ]
        ref = [w for t, w in pulses if t + w <= 0]
        if len(ref) < 3:
            raise ValueError(f"Missing steady reference pulses on {key}")
        baseline = median(ref)
        expected = 1623 if key == "left" else 1377
        if abs(baseline - expected) > tolerance_us:
            errors.append(key + " reference outside commanded width")
        anomalous = [
            [time, width]
            for time, width in pulses
            if abs(width - baseline) > tolerance_us
        ]
        if anomalous:
            errors.append(key + " pulse width")
        if any(not 15000 <= t[0] - s[0] <= 25000 for s, t in zip(pulses, pulses[1:])):
            errors.append(key + " frame period")
        end = sum(pulses[-1])
        if not 70000 <= end <= 180000:
            errors.append(key + " last edge")
        data[key] = dict(
            pulses=len(pulses),
            reference_us=baseline,
            last_width_us=pulses[-1][1],
            last_edge_us=end,
            outliers=anomalous,
        )
    return dict(
        sha256=hashlib.sha256(payload).hexdigest(),
        tolerance_us=tolerance_us,
        inhibit_us=oe,
        bridge_off_us=off,
        channels=data,
        findings=errors,
        scope="Timing screen only. Verify physical angle, torque and current separately.",
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("capture", type=Path)
    parser.add_argument("--tolerance-us", required=True, type=float)
    args = parser.parse_args()
    result = check(args.capture, args.tolerance_us)
    print(json.dumps(result, indent=2))
    raise SystemExit(int(bool(result["findings"])))
