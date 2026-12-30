"""Paired driving studies against F and a disjoint replay of the coupled gates."""

from dataclasses import replace
import sys
import math
import csv
from concurrent.futures import ProcessPoolExecutor
from collections import Counter
import numpy as np
from design import table, save, OUT
from regulated import specimens, compare, HEAD
from wheel_drive import sample
import pickup
import mecanum as g

PROFILES = {
    "rigid": (11, 0.0),
    "lash": (11, 0.0),
    "trim": (11, 0.08),
    "high": (11, 0.16),
    "fine": (21, 0.16),
}


def job(args):
    code, unit = args
    drive = sample(unit[0])
    if code == "rigid":
        drive = replace(drive, wheels=tuple(replace(w, free=0) for w in drive.wheels))
    count, reserve = PROFILES[code]
    return [code, *compare(("wide", unit, None, replace(drive, count=count, reserve=reserve)))]


def resolution_trial(args):
    count,unit=args
    drive=replace(sample(unit[0]), count=count, reserve=.16)
    return [count,*compare(("wide",unit,None,drive))]


def resolution():
    # Recheck the same cohort with denser roller contact discretizations.
    # Preserve the original 11/21 station evidence and score conservatively.
    cohort=specimens(320,260000)[:64]
    with ProcessPoolExecutor(6) as pool:
        rows=list(pool.map(resolution_trial,((n,u) for n in (31,41) for u in cohort)))
    table(OUT/"wheel-resolution.csv",["stations",*HEAD],rows)
    by_seed={u[0]:[] for u in cohort}
    with (OUT/"wheel-paired.csv").open() as f:
        for row in csv.DictReader(f):
            if row["profile"] in ("high","fine"):
                by_seed[int(row["seed"])].append(row["status"])
    for n,seed,*values in rows:
        by_seed[seed].append(values[-1])
    assert all(len(x)==4 for x in by_seed.values())
    result=dict(stations=[11,21,31,41],n=len(cohort),
        passes=[sum(x[i]=="ok" for x in by_seed.values()) for i in range(4)],
        all_pass=sum(all(q=="ok" for q in x) for x in by_seed.values()),
        mixed={str(k):x for k,x in by_seed.items() if len(set(x))>1})
    save("wheel-resolution.json",result)
    print(result,flush=True)


def compare_motion():
    cohort = specimens(320, 260000)[:64]
    rows = []
    with ProcessPoolExecutor(8) as pool:
        for code in PROFILES:
            batch = list(pool.map(job, ((code, u) for u in cohort), chunksize=2))
            rows.extend(batch)
            table(OUT / "wheel-paired.csv", ["profile", *HEAD], rows)
            print(
                code,
                Counter(r[-1] for r in batch),
                np.percentile([r[5] for r in batch], [0, 50]),
                max(r[7] for r in batch),
                flush=True,
            )


START = 340000
STREAM = 610031


def fresh():
    builds = [sample(seed) for seed in range(START, START + pickup.N)]
    pickup.mission(START, STREAM, "drive", builds)


def report():
    # Keep raw random draws alongside the results for substitution by lot data.
    samples = []
    for seed in range(START, START + pickup.N):
        for label, w in zip(g.LABELS, sample(seed).wheels, strict=True):
            samples.append(
                [seed, label, math.degrees(w.free), w.offset, w.dr, math.degrees(w.phase)]
            )
    table(
        OUT / "wheel-samples.csv",
        ["seed", "wheel", "half_play_deg", "eccentricity_mm", "radius_change_mm", "index_deg"],
        samples,
    )
    with (OUT / "wheel-paired.csv").open() as f:
        rows = list(csv.DictReader(f))
    summary = {}
    chart = [[260000 + i] for i in range(64)]
    for code, (count, reserve) in PROFILES.items():
        batch = [r for r in rows if r["profile"] == code]
        assert [int(r["seed"]) for r in batch] == [row[0] for row in chart]
        distances = [round(float(r["strafe_m"]) * 1000, 3) for r in batch]
        for row, dist in zip(chart, distances, strict=True):
            row.append(dist)
        summary[code] = dict(
            stations=count,
            reserve=reserve,
            outcomes=dict(Counter(r["status"] for r in batch)),
            max_coil_A=max(float(r["peak_coil_A"]) for r in batch),
            strafe_mm=np.percentile(distances, [0, 50, 95]).tolist(),
        )
    with (OUT / "wheel-contact.csv").open() as f:
        contact = [
            [float(r[k]) for k in ("degrees", "F_7_um", "G_11_um", "G_21_um")]
            for r in list(csv.DictReader(f))[::4]
        ]
    before, after = [[r for r in rows if r["profile"] == code] for code in ("high", "fine")]
    disagreements = [
        int(a["seed"]) for a, b in zip(before, after, strict=True) if a["status"] != b["status"]
    ]
    save(
        "traction.json",
        dict(
            n=len(chart),
            profiles=summary,
            charts=chart,
            contact=contact,
            disagreements=disagreements,
        ),
    )


if __name__ == "__main__":
    if "--compare" in sys.argv:
        compare_motion()
    if "--compare" in sys.argv or "--resolution" in sys.argv:
        resolution()
    if "--mission" in sys.argv:
        fresh()
    if "--mission" in sys.argv or len(sys.argv) == 1:
        pickup.study(START, STREAM, "drive")
    report()
