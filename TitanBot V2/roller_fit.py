"""Unpowered dimensional inspection for one four-wheel O set. Units mm."""

import csv
import sys
import math
from design import ROOT, table
from mecanum import LABELS

FIELDS = "wheel station shaft_min shaft_max left_id_min left_id_max right_id_min right_id_max left_od right_od left_pocket right_pocket end_float O06 thread free".split()
TEMPLATE = ROOT / "bench/roller-template.csv"
SITES = {(wheel, str(i)) for wheel in LABELS for i in range(1, 10)}


def inspect(line):
    faults = []
    for field in ("O06", "thread", "free"):
        if line.get(field) != "yes":
            faults.append(field)
    try:
        v = {k: float(line[k]) for k in FIELDS[2:-3]}
    except (KeyError, TypeError, ValueError):
        return ["incomplete"]
    if not all(math.isfinite(x) for x in v.values()):
        return ["nonfinite"]
    if not 1.990 <= v["shaft_min"] <= v["shaft_max"] <= 1.992:
        faults.append("shaft")
    if not 0.10 <= v["end_float"] <= 0.20:
        faults.append("float")
    for side in ("left", "right"):
        lo = v[side + "_id_min"]
        hi = v[side + "_id_max"]
        if not (
            lo <= hi
            and lo - v["shaft_max"] >= 0.004 - 1e-10
            and hi - v["shaft_min"] <= 0.010 + 1e-10
        ):
            faults.append(side + " bore")
        od = v[side + "_od"]
        if not (
            4.992 <= od <= 5.0
            and 0.001 - 1e-10 <= od - v[side + "_pocket"] <= 0.003 + 1e-10
        ):
            faults.append(side + " pocket")
    return faults


def assess(lines):
    seen = set()
    issues = []
    for row in lines:
        key = row.get("wheel"), row.get("station")
        if key not in SITES or key in seen:
            issues.append((key, ["invalid or duplicate position"]))
        seen.add(key)
        failures = inspect(row)
        if failures:
            issues.append((key, failures))
    issues.extend((k, ["missing"]) for k in sorted(SITES - seen))
    return issues


if __name__ == "__main__":
    if sys.argv[1:] == ["--template"]:
        table(
            TEMPLATE, FIELDS, [[*k, *([""] * (len(FIELDS) - 2))] for k in sorted(SITES)]
        )
    else:
        if len(sys.argv) != 2:
            sys.exit("Provide an inspection CSV for all 36 rollers.")
        with open(sys.argv[1], encoding="utf-8-sig", newline="") as f:
            problems = assess(csv.DictReader(f))
        for site, faults in problems:
            print(site, ", ".join(faults))
        print(
            "Hold"
            if problems
            else "Dimensional screen only. Mechanical qualification outstanding."
        )
        sys.exit(bool(problems))
