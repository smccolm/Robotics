"""Screen privately recorded spring and joint measurements. No release authority."""

import csv
from pathlib import Path
import sys
import math
import json
from mecanum import LABELS

FIELDS = "unit,station,serial,record,rotor_ok,seat_ok,free_rotation,witness_intact,undamaged,no_lift,bore_mm,wall_mm,free_mm,od_mm,force_510_N,force_450_N,installed_mm,depth_mm,projection_mm,runout_mm,load_before_N,load_after_N,seat_peak_N,bearing_peak_N,max_stroke_mm,min_length_mm,proof_N,lock_mNm,length_error_mm,force_error_N,torque_error_mNm,cycles".split(
    ","
)


def inspect(path):
    with Path(path).open(newline="", encoding="utf-8-sig") as f:
        source = csv.DictReader(f)
        if source.fieldnames != FIELDS:
            raise ValueError("Expected spring-template.csv columns")
        rows = list(source)
    if len(rows) != 4:
        raise ValueError("Four stations required")
    results = {}
    ids = set()
    unit = None
    for r in rows:
        if None in r or not all(v and v.strip() for v in r.values()):
            raise ValueError("Check missing and extra fields")
        row = {k: v.strip() for k, v in r.items()}
        unit = unit or row["unit"]
        station = row["station"]
        serial = row["serial"]
        if row["unit"] != unit or station not in LABELS or station in results or serial in ids:
            raise ValueError("One unit, four distinct stations and spring serials required")
        ids.add(serial)
        if row["record"].lower() in ("n/a", "none", "unknown", "pending", "-"):
            raise ValueError("Provide evidence reference")
        if any(row[k] not in ("yes", "no") for k in FIELDS[4:10]):
            raise ValueError("Use yes or no")
        flags = [k for k in FIELDS[4:10] if row[k] != "yes"]
        d = {k: float(row[k]) for k in FIELDS[10:]}
        if not all(math.isfinite(x) and x > 0 for x in d.values()) or not d["cycles"].is_integer():
            raise ValueError("Enter positive finite bounds and measurements, and whole cycles")

        def check(key, ok):
            if not ok:
                flags.append(key)

        e = d["length_error_mm"]
        n = d["force_error_N"]
        t = d["torque_error_mNm"]
        if e >= 0.05 or n >= 1:
            raise ValueError("Uncertainty too large for this screen")
        for field, lo, hi in [
            ("bore_mm", 1.98, 2.02),
            ("wall_mm", 0.75, 1.1),
            ("free_mm", 5.31, 5.69),
            ("od_mm", 3.68, 3.98),
            ("installed_mm", 4.66, 4.94),
            ("depth_mm", 4.49, 4.53),
            ("projection_mm", 0.35, 5.6),
            ("runout_mm", 0.7, 5.6),
        ]:
            check(field, lo <= d[field] - e and d[field] + e <= hi)
        check("thread", d["projection_mm"] + d["runout_mm"] + 2 * e <= 3.96)
        diff = d["force_450_N"] - d["force_510_N"]
        if diff <= 2 * n:
            raise ValueError("Spring rate indeterminate")
        low = (diff - 2 * n) / (0.60 + 2 * e)
        high = (diff + 2 * n) / (0.60 - 2 * e)
        rate = diff / 0.60
        check("spring force", n < d["force_510_N"] and d["force_450_N"] + n <= 18.799)
        check("rate", low >= 13.993 * 0.915 and high <= 13.993 * 1.085)
        # Direct length/force measurement avoids treating a nominal spring rate as calibration.
        suggested = 5.1 - (9.8 - d["force_510_N"]) / rate
        gauge = min(4.92, max(4.68, suggested))
        check("setting", abs(d["installed_mm"] - gauge) + e <= 0.02)
        gap = d["installed_mm"] - d["depth_mm"]
        check(
            "stroke",
            0.10 <= gap - 2 * e and gap + 2 * e <= 0.58 and d["max_stroke_mm"] + 3 * e < gap,
        )
        check(
            "stroke consistency",
            d["installed_mm"] - d["min_length_mm"] <= d["max_stroke_mm"] + 3 * e,
        )
        check(
            "bottom", d["force_450_N"] + n + high * max(0.0, 4.50 - d["depth_mm"] + 2 * e) <= 18.799
        )
        check(
            "load",
            all(7.5 <= d[k] - n and d[k] + n <= 12.5 for k in ["load_before_N", "load_after_N"]),
        )
        check("drift", abs(d["load_before_N"] - d["load_after_N"]) + 2 * n <= 0.75)
        check(
            "service",
            n < min(d["seat_peak_N"], d["bearing_peak_N"])
            and max(d["seat_peak_N"], d["bearing_peak_N"]) + n <= 20.0,
        )
        check(
            "bind",
            d["min_length_mm"] - e >= 3.94
            and d["min_length_mm"] - e > d["depth_mm"] + e
            and d["min_length_mm"] <= d["installed_mm"] + 2 * e,
        )
        check("proof", d["proof_N"] - n >= 30.0)
        check("torque", t < d["lock_mNm"] <= 20.0 - t)
        check("cycles", d["cycles"] >= 10000)
        results[station] = dict(
            serial=serial,
            record=row["record"],
            flags=flags,
            rate_N_mm=round(rate, 4),
            target_mm=round(gauge, 4),
            gap_mm=round(gap, 4),
        )
    return dict(
        unit=unit,
        stations=results,
        within_screen=not any(r["flags"] for r in results.values()),
        release=False,
    )


if __name__ == "__main__":
    if len(sys.argv) != 2:
        raise SystemExit("Usage: spring_inspect.py completed.csv")
    try:
        report = inspect(sys.argv[1])
    except (ValueError, OSError, csv.Error) as exc:
        raise SystemExit(str(exc))
    print(json.dumps(report, indent=2))
    raise SystemExit(0 if report["within_screen"] else 1)
