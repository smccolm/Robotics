"""Summarize installed O trials and compare stop margins on identical loads."""

from collections import defaultdict
import csv
import json
import math

from buffered import ROLLING, BEAMS
from design import OUT, save, table
from journal_study import rows


def comparison(prefix):
    cups = {(r["seed"], r["station"]): r for r in rows(prefix + "-cups")}
    gaps = defaultdict(lambda: math.inf)
    with (OUT / (prefix + "-impacts.csv")).open() as f:
        for r in csv.DictReader(f):
            # Only compare unimpeded excursions. Contact would change the response.
            if float(r["stop_N"]) or int(r["pass"]) != 1:
                raise ValueError(
                    f"{prefix} seat failed or contacted the stop at {r['seed']}"
                )
            key = r["seed"], r["station"]
            gaps[key] = min(gaps[key], float(r["stop_gap_mm"]))
    if gaps.keys() != cups.keys():
        raise ValueError(f"{prefix} mismatched cup and impact stations")
    for key, c in cups.items():
        excursion = float(c["min_travel_mm"]) - gaps[key]
        old = float(c["old_travel_mm"]) - excursion
        if old <= 0:
            raise ValueError(f"{prefix} requires old stop contact replay at {key}")
        yield [
            prefix,
            *key,
            c["part"],
            round(excursion, 8),
            round(old, 8),
            round(float(c["travel_mm"]) - excursion, 8),
            gaps[key],
        ]


def summarize(prefix, paired):
    frame = json.loads((OUT / (prefix + "-registration.json")).read_bytes())
    motion = [r for b in BEAMS for r in rows(prefix + "-" + b)]
    thermal = rows(prefix + "-thermal")
    heat = rows(prefix + "-heat")
    if not all(int(p["pass"]) for p in heat + thermal):
        raise ValueError(prefix + " thermal screen failed")
    system = rows(prefix + "-system")
    return dict(
        first_frames=frame["first"],
        first_pairs=sum(r["pair"] == "1" for r in system),
        strafe_mm=round(min(float(r["strafe_m"]) for r in motion) * 1000, 4),
        servo_V=min(float(r["min_servo_V"]) for r in motion),
        peak_C=max(float(r["scheduled_C"]) for r in thermal),
        wait_s=max(int(r["cooling_s"]) for r in thermal),
        replay_C=max(float(r["replay_C"]) for r in heat),
        replay_wait_s=max(int(r["wait_s"]) for r in heat),
        legacy_C=max(float(r["legacy_C"]) for r in heat),
        design_C=max(float(r["design_C"]) for r in heat),
        max_end_N=max(float(r["max_end_N"]) for r in heat),
        max_drag_Nmm=max(float(r["max_drag_Nmm"]) for r in heat),
        max_bottom_N=max(float(r["max_bottom_N"]) for r in rows(prefix + "-cups")),
        old_below_0_1=sum(p[-3] < 0.1 for p in paired),
        old_min_mm=min(p[-3] for p in paired),
        new_min_mm=min(p[-1] for p in paired),
        new_below_0_1=sum(p[-1] < 0.1 for p in paired),
    )


def main():
    series = {}
    pairs = []
    for prefix in ROLLING:
        result = list(comparison(prefix))
        pairs.extend(result)
        series[prefix] = summarize(prefix, result)
    table(
        OUT / "o-cup-comparison.csv",
        "series seed station nominal_part excursion_mm old_mm nominal_mm worst_mm".split(),
        pairs,
    )
    passing = [
        {p["seed"] for p in rows(prefix + "-system") if p["combined"] == "1"}
        for prefix in ("o-trial", "o-drag")
    ]
    hot = max(
        (r for r in rows("o-drag-heat") if not float(r["bias_C"])),
        key=lambda r: float(r["replay_C"]),
    )
    wave = rows("o-drag-" + hot["beam"] + "-wave")
    if {r["seed"] for r in wave} != {hot["seed"]}:
        raise ValueError("Wrong scope source")
    channels = "ms motor_A servo_A monitor_V servo_V pack_A".split()
    scope = [[int(r["ms"]), *[float(r[k]) for k in channels[1:]]] for r in wave]
    table(OUT / "o-scope.csv", channels, scope)
    fine = rows("o-refined")
    result = dict(
        series=series,
        physical_tests=0,
        matched_fresh_passes=len(set.intersection(*passing)),
        refined_rows=len(fine),
        refined_gap_mm=min(float(p["stop_gap_mm"]) for p in fine),
        seed=int(hot["seed"]),
        beam=hot["beam"],
        scope_bus_V=min(p[3] for p in scope),
        scope_servo_V=min(p[4] for p in scope),
    )
    print(result)
    save("o-summary.json", dict(**result, scope=scope))


if __name__ == "__main__":
    main()
