"""Check one local, four-station intake record. No qualification or ledger writes."""

from pathlib import Path
import csv
import json
import math
import sys
from mecanum import LABELS

FIELDS = "build,station,record,solid_rotor,load_face,free_rotation,lock_intact,no_damage,bore_mm,wall_mm,projection_mm,runout_clear_mm,initial_mm,final_mm,length_error_mm,torque_mNm,torque_error_mNm,proof_push_N,proof_pull_N,peak_push_N,peak_pull_N,force_error_N,cycles".split(
    ","
)


def inspect(path):
    with Path(path).open(encoding="utf-8-sig", newline="") as f:
        doc = csv.DictReader(f)
        if doc.fieldnames != FIELDS:
            raise ValueError("Use bench/retainer-template.csv headers")
        rows = list(doc)
    if len(rows) != 4:
        raise ValueError("Four stations required")
    result = {}
    build = None
    for row in rows:
        if None in row or not all(v and v.strip() for v in row.values()):
            raise ValueError("Missing or extra fields")
        row = {k: v.strip() for k, v in row.items()}
        station = row["station"]
        build = build or row["build"]
        if build != row["build"] or station not in LABELS or station in result:
            raise ValueError("Expected one FL, FR, RL and RR on one build")
        if row["record"].lower() in ("none", "pending", "n/a", "-", "unknown"):
            raise ValueError("Provide a reference to measured evidence")
        if any(row[k] not in ("yes", "no") for k in FIELDS[3:8]):
            raise ValueError("Use yes or no for each witnessed condition")
        flags = [k for k in FIELDS[3:8] if row[k] != "yes"]
        nums = {k: float(row[k]) for k in FIELDS[8:]}
        if (
            not all(math.isfinite(v) and v > 0 for v in nums.values())
            or not nums["cycles"].is_integer()
        ):
            raise ValueError("Expected positive finite data and bounds, integer cycles")
        e = nums["length_error_mm"]
        t = nums["torque_error_mNm"]
        f = nums["force_error_N"]

        def check(name, ok):
            if not ok:
                flags.append(name)

        for field, lo, hi in [
            ("bore_mm", 1.98, 2.02),
            ("wall_mm", 0.75, 1.85),
            ("projection_mm", 0.35, 5.6),
            ("runout_clear_mm", 0.70, 5.6),
            ("initial_mm", 0.10, 0.30),
            ("final_mm", 0.10, 0.30),
        ]:
            check(field, lo <= nums[field] - e and nums[field] + e <= hi)
        check("wall geometry", nums["wall_mm"] + nums["bore_mm"] / 2 <= 1.90 + 1.5 * e)
        check("thread span", nums["projection_mm"] + nums["runout_clear_mm"] + 2 * e <= 5.6 - 1.64)
        check("drift", abs(nums["initial_mm"] - nums["final_mm"]) + 2 * e <= 0.05)
        check("locking torque", t < nums["torque_mNm"] <= 20.0 - t)
        check("cycles", nums["cycles"] >= 10000)
        for key in ("push", "pull"):
            check("proof " + key, nums["proof_" + key + "_N"] - f >= 30.0)
            check("impact " + key, f < nums["peak_" + key + "_N"] <= 20.0 - f)
        result[station] = {"record": row["record"], "flags": flags}
    return {
        "build": build,
        "stations": result,
        "within_screen": not any(v["flags"] for v in result.values()),
        "release": False,
    }


if __name__ == "__main__":
    if len(sys.argv) != 2:
        raise SystemExit("Usage: retainer_inspect.py completed.csv")
    try:
        report = inspect(sys.argv[1])
    except (ValueError, OSError, csv.Error) as exc:
        raise SystemExit(str(exc))
    print(json.dumps(report, indent=2))
    raise SystemExit(0 if report["within_screen"] else 1)
