"""Screen as-measured wheel geometry. This report never qualifies a unit."""

import csv
import hashlib
import io
import json
import math
from pathlib import Path

WHEELS = ("FL", "FR", "RL", "RR")
DIMENSIONS = (
    "tool_land",
    "tool_recess",
    "tip_axis",
    "depth",
    "rim_min",
    "rim_max",
    "root_max",
    "side_min",
    "boss_min",
    "centre_1",
    "width_1",
    "centre_2",
    "width_2",
    "error_bound",
)
FIELDS = ["unit", "wheel", "record"] + [d + "_mm" for d in DIMENSIONS]


def screen(d):
    u = d["error_bound"]
    reasons = []

    def check(key, value, centre, tolerance):
        if abs(value - centre) + u > tolerance + 1e-10:
            reasons.append(key)

    check("tool land", d["tool_land"], 2.45, 0.01)
    check("tool recess", d["tool_recess"], 0.32, 0.01)
    if d["rim_min"] > d["rim_max"] or d["root_max"] >= d["rim_min"]:
        raise ValueError("Check min and max swept radii and slot root")
    check("disk minimum", d["rim_min"], 9.25, 0.13)
    check("disk maximum", d["rim_max"], 9.25, 0.13)
    # Worst extrema are separate. A rim can reach the floor at one angle
    # and leak light at the opposite angle. The raw radii include eccentricity.
    floor = d["tip_axis"] + d["depth"] - d["rim_max"]
    lower = dict(floor=floor - 3 * u, side=d["side_min"] - u, boss=d["boss_min"] - u)
    for name, value in lower.items():
        if value <= 0.10 + 1e-10:
            reasons.append(name)
    # Require the full common aperture to fall on the straight part of
    # the shutter. The two window centres share the same tip datum.
    near = []
    far = []
    for n in ("1", "2"):
        c = d["centre_" + n]
        w = d["width_" + n]
        check("foil " + n + " centre", c, 2.85, 0.09)
        check("foil " + n + " width", w, 1.80, 0.03)
        near.append(c - w / 2)
        far.append(c + w / 2)
    lower["window_overlap"] = min(far) - max(near) - 3 * u
    lower["rim_shadow"] = d["rim_min"] - d["tip_axis"] - min(far) - 3.5 * u
    lower["root_shadow"] = d["tip_axis"] + max(near) - d["root_max"] - 3.5 * u
    for name in ("window_overlap", "rim_shadow", "root_shadow"):
        if lower[name] <= 1e-10:
            reasons.append(name)
    return dict(
        floor_nominal_mm=round(floor, 6),
        conservative_mm={k: round(v, 6) for k, v in lower.items()},
        flags=reasons,
    )


def inspect(path):
    raw = Path(path).read_bytes()
    rows = csv.reader(io.StringIO(raw.decode("utf-8-sig")))
    if next(rows, None) != FIELDS:
        raise ValueError("Expected " + ",".join(FIELDS))
    unit = None
    wheels = {}
    for line, row in enumerate(rows, 2):
        if len(row) != len(FIELDS) or not all(s.strip() for s in row):
            raise ValueError(f"Complete every field on line {line}")
        uid, wheel, record, *numbers = [s.strip() for s in row]
        if unit is not None and uid != unit:
            raise ValueError("Use one file per unit")
        unit = uid
        if wheel not in WHEELS or wheel in wheels:
            raise ValueError(f"Invalid or repeated wheel on line {line}")
        d = dict(zip(DIMENSIONS, map(float, numbers), strict=True))
        if not all(math.isfinite(v) and v > 0 for v in d.values()):
            raise ValueError(
                f"Need finite, positive millimetres and a positive error bound on line {line}"
            )
        wheels[wheel] = dict(record=record, **screen(d))
    if set(wheels) != set(WHEELS):
        raise ValueError("Require FL, FR, RL and RR exactly once")
    return dict(
        unit=unit,
        sha256=hashlib.sha256(raw).hexdigest(),
        wheels=wheels,
        geometry_pass=all(not w["flags"] for w in wheels.values()),
        qualified=False,
    )


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("trace", type=Path)
    args = parser.parse_args()
    try:
        report = inspect(args.trace)
    except (ValueError, OSError, csv.Error) as exc:
        parser.error(str(exc))
    print(json.dumps(report, indent=2))
    raise SystemExit(0 if report["geometry_pass"] else 1)
