"""Compare both opening profiles on identical fitted specimens, including observed jams."""

import csv
import os
from concurrent.futures import ProcessPoolExecutor
import math
from acceptance import specimens
from design import OUT, save, table
from grasp import plant
from regulated import Supply


def run_case(unit):
    seed, fit, choice, torque, *_ = unit
    assert choice is not None
    row = [seed]
    traces = []
    for wide in (False, True):
        r = plant(seed, "washer", drag=torque * 0.001)
        r.drive_supply = Supply(seed, "installed")
        r.tool.wide_open = wide
        r.arm()
        peak_angle = 0
        peak_speed = 0
        peak = 0
        for i in range(155):
            r.axes = [0, 0, 0, 0, 0.96 if i < 80 else 0]
            r.step()
            t = r.tool
            t.observe(r, False)
            if i == 79:
                before = t.final_z
            left, right = [math.degrees(r.d.qpos[j]) for j in t.joints]
            peak_angle = max(peak_angle, -left, -right)
            peak_speed = max(
                peak_speed,
                *(
                    abs(math.degrees(r.d.qvel[r.m.jnt_dofadr[r.m.joint(f"jaw{j}").id]]))
                    for j in (0, 1)
                ),
            )
            peak = max(peak, t.amps)
            if seed == 127034:
                traces.append(
                    [
                        int(wide),
                        r.now,
                        r.ctrl.jaw_width(wide),
                        round(left, 4),
                        round(right, 4),
                        round(t.final_z, 4),
                        round(t.amps, 4),
                        round(t.rail, 4),
                    ]
                )
        ok = r.armed and abs(before) < 5 and max(abs(left), abs(right)) < 5 and t.final_z < -25
        row.extend(
            [
                int(ok),
                round(t.final_z, 5),
                round(peak_angle, 5),
                round(peak_speed, 4),
                round(peak, 4),
                round(t.min_rail, 4),
            ]
        )
    return row, traces


def run():
    with (OUT / "motor-installed.csv").open() as f:
        ref = list(csv.DictReader(f))
    with ProcessPoolExecutor(max_workers=min(8, os.cpu_count() or 1)) as pool:
        results = list(pool.map(run_case, specimens(320, 127000), chunksize=3))
    rows = [row for row, _ in results]
    cols = ["release", "final_z_mm", "max_open_deg", "peak_deg_s", "peak_A", "min_V"]
    table(
        OUT / "opening.csv", ["seed"] + [m + "_" + s for m in ("base", "wide") for s in cols], rows
    )
    table(
        OUT / "opening-trace.csv",
        ["wide", "time_ms", "width_us", "L_deg", "R_deg", "z_mm", "servo_A", "servo_V"],
        [p for _, trace in results for p in trace],
    )
    assert all(
        int(rec["seed"]) == row[0] and bool(row[1]) == ("release" not in rec["status"])
        for row, rec in zip(rows, ref, strict=True)
    )
    summary = dict(
        n=len(rows),
        standard=sum(r[1] for r in rows),
        wide=sum(r[7] for r in rows),
        recovered=[r[0] for r in rows if r[7] and not r[1]],
        lost=[r[0] for r in rows if r[1] and not r[7]],
        max_open_deg=max(r[9] for r in rows),
        peak_deg_s=max(r[10] for r in rows),
        peak_A=max(r[11] for r in rows),
        min_V=min(r[12] for r in rows),
    )
    save("opening.json", summary)
    print(summary)


if __name__ == "__main__":
    run()
