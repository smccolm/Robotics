"""Read a sampled scope CSV. Never contact a device or change the qualification ledger."""

import csv
import hashlib
import io
import json
import math
from pathlib import Path
from statistics import median

from axle import SLOTS

FIELDS = ["us", "index_V", "collector_V", "gpio_V"]


def inspect(path):
    raw = Path(path).read_bytes()
    rows = csv.reader(io.StringIO(raw.decode("utf-8-sig")))
    if next(rows, None) != FIELDS:
        raise ValueError("Expected " + ",".join(FIELDS))
    last = None
    previous_index = previous_out = None
    dt = []
    revolutions = []
    start = None
    faults = set()
    edges = []
    plateau = []
    crossing = None
    weak_count = 0
    widths = []

    def latch(v, old):
        return True if v >= 2.40 else False if v <= 0.70 else old

    for line, row in enumerate(rows, 2):
        if len(row) != 4:
            raise ValueError(f"Row {line} requires four columns")
        t, idx, q, y = map(float, row)
        if not all(map(math.isfinite, (t, idx, q, y))) or (last is not None and t <= last):
            raise ValueError(f"Nonfinite or out of sequence sample at {line}")
        if last is not None:
            dt.append(t - last)
        index, out = latch(idx, previous_index), latch(y, previous_out)
        rise = previous_index is False and index is True
        if start is not None:
            # Attribute events coincident with an index to the new turn.
            if not (-0.3 <= q <= 3.6 and -0.3 <= y <= 3.6):
                faults.add("rail excursion")
            if previous_out is not None and previous_out != out and crossing is not None:
                widths.append(t - crossing)
                if max(plateau) < 2.40 if previous_out else min(plateau) > 0.70:
                    weak_count += 1
            if rise:
                n = sum(level for _, level in edges)
                if n != SLOTS or len(edges) != 2 * SLOTS:
                    faults.add("pulse count")
                if weak_count:
                    faults.add("collector swing")
                if not widths or min(widths) < 10 * max(dt):
                    faults.add("short or undersampled pulse")
                revolutions.append(
                    dict(
                        start_us=start,
                        rpm=round(60e6 / (t - start), 3),
                        rises=n,
                        transitions=len(edges),
                        weak_plateaus=weak_count,
                        min_complete_width_us=min(widths, default=None),
                    )
                )
        if rise:
            start = t
            edges = []
            widths = []
            weak_count = 0
        if start is not None:
            if previous_out is None or out is None:
                faults.add("ambiguous output")
            elif previous_out != out:
                edges.append((t, out))
                crossing = t
                plateau = []
            plateau.append(q)
        previous_out, previous_index, last = out, index, t
    if not revolutions:
        raise ValueError("Need two rising edges of an independent once-per-turn reference")
    if max(dt) > 1.5 * median(dt):
        faults.add("sample gap")
    return dict(
        sha256=hashlib.sha256(raw).hexdigest(),
        turns=revolutions,
        max_step_us=max(dt),
        flags=sorted(faults),
        qualified=False,
    )


if __name__ == "__main__":
    import argparse

    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("csv", type=Path)
    report = inspect(p.parse_args().csv)
    print(json.dumps(report, indent=2))
    raise SystemExit(1 if report["flags"] else 0)
