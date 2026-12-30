"""Screen synchronized fixture thermocouples against the proposed O rise rule.

Read only. Never writes the unit ledger or enables a controller.
"""

import argparse
import csv
import json
from math import isfinite
from pathlib import Path

COLUMNS = "ms ambient_C probe_C left_C right_C logic_C servo_C motor_C rpm".split()
DURATION = 1200000
LIMIT = 67
TRIP = 61
ENTRY = 58.5


def inspect(path, uncertainty):
    """uncertainty covers the difference between the hottest channel and estimate."""
    if not isfinite(uncertainty) or uncertainty <= 0:
        raise ValueError("Supply a positive combined uncertainty in deg C")
    start = None
    previous = -1
    base = 36.0
    hottest = largest_gap = highest_estimate = entry = -float("inf")
    min_rpm = low = float("inf")
    max_rpm = high = 0.0
    last_estimate = -float("inf")
    with Path(path).open(encoding="utf-8-sig", newline="") as stream:
        rows = csv.reader(stream)
        if next(rows, None) != COLUMNS:
            raise ValueError("Expected the thermal-template.csv header")
        for i, row in enumerate(rows, 2):
            if len(row) != len(COLUMNS):
                raise ValueError(f"Missing or extra field at line {i}")
            ms = int(row[0])
            values = list(map(float, row[1:]))
            ambient, probe, *locations, rpm = values
            if any(not isfinite(v) for v in values) or not all(
                -40 <= v <= 125 for v in values[:-1]
            ):
                raise ValueError(f"Invalid measurement at line {i}")
            if (
                (start is None and ms != 0)
                or not previous < ms <= previous + 1000
                or ms > DURATION
            ):
                raise ValueError(
                    f"Expected 0 to 1200000 ms with gaps at most 1000 ms, line {i}"
                )
            if start is None:
                start = ambient
                if max(abs(t - start) for t in values[1:-1]) > 1:
                    raise ValueError(
                        "Need independent cold-start readings within 1 C of ambient"
                    )
            if not 15 <= ambient <= 36 or abs(ambient - start) > 1:
                raise ValueError(f"Ambient outside fixture conditions at line {i}")
            hot = max(locations)
            base = min(base, probe)
            estimate = probe + max(0.0, probe - base)
            gap = hot - estimate
            if gap > largest_gap:
                largest_gap = gap
                worst_ms = ms
                channel = COLUMNS[3 + locations.index(hot)]
            hottest = max(hottest, hot)
            highest_estimate = max(highest_estimate, estimate)
            # Bound admission using adjacent samples around each minute.
            if previous // 60000 < ms // 60000 and ms < DURATION:
                entry = max(entry, estimate, last_estimate)
            last_estimate = estimate
            min_rpm = min(min_rpm, rpm)
            max_rpm = max(max_rpm, rpm)
            low = min(low, ambient)
            high = max(high, ambient)
            previous = ms
    if previous != DURATION or high - low > 1 or hottest - start < 10:
        raise ValueError(
            "Need 20 min, at most 1 C ambient span and at least 10 C hot spot rise"
        )
    return dict(
        samples=i - 1,
        hottest_C=hottest,
        estimate_peak_C=highest_estimate,
        estimate_entry_C=entry,
        worst_ms=worst_ms,
        worst_channel=channel,
        max_underread_C=largest_gap,
        combined_uncertainty_C=uncertainty,
        protection_margin_C=LIMIT - TRIP - largest_gap - uncertainty,
        coupling_screen=largest_gap + uncertainty <= LIMIT - TRIP,
        temperature_screen=hottest + uncertainty <= LIMIT,
        uninterrupted_screen=highest_estimate < TRIP and entry <= ENTRY,
        speed_screen=min_rpm >= 3300 and max_rpm <= 5700,
    )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("trace", type=Path)
    parser.add_argument(
        "--uncertainty-C", type=float, required=True, dest="uncertainty"
    )
    args = parser.parse_args()
    try:
        result = inspect(args.trace, args.uncertainty)
    except (ValueError, OSError, csv.Error) as exc:
        parser.error(str(exc))
    print(json.dumps(result, indent=2))
    return 0 if all(v for k, v in result.items() if k.endswith("_screen")) else 1


if __name__ == "__main__":
    raise SystemExit(main())
