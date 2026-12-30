"""Check a V dummy-load interruption trace. Never writes the physical ledger."""

import argparse
import csv
import hashlib
import io
import json
import math
from pathlib import Path
from statistics import median

HEADER = "time_us permit sample run left right power vout_V".split()


def check(path, tolerance_us):
    # This fixture alternates offsets 96 and 100. The right commands differ
    # by a single tick. Resolve them separately before assigning a result.
    if not math.isfinite(tolerance_us) or not 0 < tolerance_us < 20000 / 4096 / 2:
        raise ValueError("Specify a positive timing uncertainty below half a PWM tick")
    payload = Path(path).read_bytes()
    src = csv.reader(io.StringIO(payload.decode("utf-8-sig")))
    if next(src, []) != HEADER:
        raise ValueError("Use the verified-template.csv columns")
    rows = []
    for i, line in enumerate(src, 2):
        if len(line) != len(HEADER) or not set(line[1:-1]) <= {"0", "1"}:
            raise ValueError(f"Invalid state at line {i}")
        t, v = float(line[0]), float(line[-1])
        if not math.isfinite(t) or not math.isfinite(v) or rows and t <= rows[-1][0]:
            raise ValueError(f"Invalid time or voltage at line {i}")
        rows.append((t, *map(int, line[1:-1]), v))
    if not rows or rows[0][1:7] != (1, 0, 1, 0, 0, 1) or any(rows[-1][1:7]):
        raise ValueError("Start enabled between frames and end with all signals low")

    def edges(k, state):
        return [b[0] for a, b in zip(rows, rows[1:]) if a[k] != b[k] and b[k] == state]

    def fall(k):
        ts = edges(k, 0)
        if len(ts) != 1 or edges(k, 1):
            raise ValueError(f"Expected one falling {HEADER[k]} edge")
        return ts[0]

    stop = fall(1)
    off = fall(3)
    power = fall(6)
    if stop - rows[0][0] < 80000 or rows[-1][0] - stop < 250000:
        raise ValueError("Provide 80 ms before inhibit and 250 ms after")
    clocks = edges(2, 1)
    if (
        len(clocks) < 15
        or clocks[0] - rows[0][0] > 20010
        or rows[-1][0] - clocks[-1] > 20010
    ):
        raise ValueError("Missing clock reference")
    periods = [b - a for a, b in zip(clocks, clocks[1:])]
    period = median(periods)
    if any(abs(p - 20000) > 1.01 + 2 * tolerance_us for p in periods):
        raise ValueError("Reference beyond 50 ppm plus stated uncertainty")
    tick = period / 4096
    findings = set()
    for a, b in zip(clocks, edges(2, 0), strict=True):
        if abs(b - a - 16 * tick) > tolerance_us:
            findings.add("sample width")
    # At coincidence either complete frame can be accepted. A hold
    # terminates on the next reference edge or on asynchronous clear.
    next_clock = next(t for t in clocks if t >= stop + tolerance_us)
    if not stop - tolerance_us <= off <= min(power, next_clock) + tolerance_us:
        findings.add("gate timing")
    if not stop + 4774 - tolerance_us <= power <= stop + 50600 + tolerance_us:
        findings.add("power timing")
    if any(
        v > 6 or v < 0 or ((left or right) and v < 4.8)
        for _, _, _, _, left, right, _, v in rows
    ):
        findings.add("sampled rail")
    end = [(t, v) for t, *_, v in rows if t >= stop + 180000]
    if not end or end[0][0] > stop + 200000 or any(v > 0.5 for _, v in end):
        findings.add("residual voltage")
    pairs = []
    for idx in (4, 5):
        pulses = list(zip(edges(idx, 1), edges(idx, 0), strict=True))
        if len(pulses) < 3:
            raise ValueError("Insufficient completed reference pulses")
        pairs.append(pulses)
    if len(pairs[0]) != len(pairs[1]):
        findings.add("orphan jaw")
    # Require exactly one pair for each clock that samples a high permit.
    expected = [
        t + 128 * tick
        for t in clocks
        if t < stop - tolerance_us
        or (t <= stop + tolerance_us and off > t + 128 * tick)
    ]
    if any(len(seq) != len(expected) for seq in pairs):
        findings.add("frame count")
    widths = []
    for ref, (l0, l1), (r0, r1) in zip(expected, *pairs):
        left, right = l1 - l0, r1 - r0
        widths.append((round(left, 6), round(right, 6)))
        if max(abs(l0 - r0), abs(l0 - ref), abs(r0 - ref)) > tolerance_us:
            findings.add("jaw start")
        if max(l1, r1) > off + tolerance_us:
            findings.add("late edge")
        # Independently calculated expected endpoints. Either byte can
        # retain its prior value on the final interrupted transaction.
        for actual, sign in [(left, 1), (right, -1)]:
            offsets = (96, 100) if ref == expected[-1] else (96,)
            error = min(
                abs(actual - round((1500 + sign * w) * 4096 / 20000) * tick)
                for w in offsets
            )
            if error > tolerance_us:
                findings.add("unexpected pulse")
    return dict(
        sha256=hashlib.sha256(payload).hexdigest(),
        period_us=period,
        pairs=len(widths),
        widths_us=widths,
        gate_us=off - stop,
        power_us=power - stop,
        tolerance_us=tolerance_us,
        findings=sorted(findings),
    )


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("csv", type=Path)
    cli.add_argument("--tolerance-us", type=float, required=True)
    args = cli.parse_args()
    report = check(args.csv, args.tolerance_us)
    print(json.dumps(report, indent=2))
    raise SystemExit(bool(report["findings"]))
