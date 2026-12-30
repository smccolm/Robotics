"""Recompute the cross-discipline screens. No fabricated measurements."""

import csv
import json
import math
from xml.etree import ElementTree as ET

import numpy as np
from scipy.stats import beta
from sexpdata import Symbol, loads

from control import TRIPS, Controller, frame
from design import ASSEMBLY_SCREWS, CLEARANCE, OUT, ROOT, save, table
from rig import link


def parity(permit=False, *, thermal=False, paired=False):
    name = "Paired" if paired else "Thermal" if thermal else "Permit" if permit else "Titan"
    prefix = "" if name == "Titan" else name.lower() + "-"
    stem = name if not prefix else name.lower() + "/" + name
    sch = {}
    for net in ET.parse(OUT / (name + ".xml")).findall("nets/net"):
        for node in net.findall("node"):
            name = net.get("name").lstrip("/")
            if not name.startswith("unconnected-"):
                sch[node.get("ref"), node.get("pin")] = name

    def fields(lst, key):
        return [x for x in lst if isinstance(x, list) and x[0] == Symbol(key)]

    pcb = {}
    for fp in fields(loads((ROOT / f"electronics/{stem}.kicad_pcb").read_text()), "footprint"):
        ref = fp[1].split(":")[-1]
        for pad in fields(fp, "pad"):
            net = fields(pad, "net")
            if net:
                pcb[ref, pad[1]] = net[0][2]
    assert sch == pcb and len(pcb) == (104 if paired else 54 if thermal else 32 if permit else 82), sch.items() ^ pcb.items()
    drc = (OUT / (prefix + "drc.txt")).read_text()
    erc = (OUT / (prefix + "erc.txt")).read_text()
    assert "0 DRC violations" in drc and "0 unconnected pads" in drc and "Errors 0  Warnings 0" in erc
    return dict(connected_pads=len(pcb), nets=len(set(pcb.values())), erc=0, drc=0)


def interlocks():
    rows = []
    for tag, change, expect in [
        ("drop", {}, 2),
        ("UV", dict(v=6.3), 3),
        ("OV", dict(v=8.6), 3),
        ("amps", dict(a=5.3), 4),
        ("lid", dict(flags=6), 5),
        ("bridge", dict(flags=5), 6),
        ("I2C", dict(flags=3), 7),
        ("NaN", dict(temp=math.nan), 7),
        ("range", dict(cm=10), 10),
        ("no echo", dict(cm=0), 10),
        ("stall", {}, 8),
        ("temperature", dict(temp=74), 9),
    ]:
        c = Controller()
        old = c.session
        assert c.send(0, 1)
        for t in range(0, 700, 10):
            if t % 20 == 0 and (t < 200 or tag != "drop"):
                c.send(t, 2, (1, 0, 0, 0, 0))
            u = c.tick(t, **(change if t >= 200 else {}))
            if c.state != 1:
                break
        assert c.state == expect and max(map(abs, u)) == 0 and c.session != old, tag
        assert not c.rx(t + 1, frame(old, 999, 1))
        if tag in ("drop", "range", "no echo"):
            assert t == (340 if tag == "drop" else 200) and c.brake
            for k in range(t + 10, t + 251, 10):
                c.tick(k)
            assert not c.brake
        else:
            assert not c.brake
        rows.append([tag, t, TRIPS[c.state]])
    # Trace the exact controller on a reversible drive request and radio interruption.
    data = []
    c = Controller()
    c.send(0, 1)
    for t in range(0, 1300, 10):
        rx = t < 800 and t % 20 == 0
        if rx:
            c.send(t, 2, ((1 if t < 400 else -1), 0, 0, 0.7, 0.5))
        u = c.tick(t, ticks=[t // 30] * 4)
        data.append(
            [t, int(rx), int(c.state == 1), int(c.brake), *map(lambda x: round(x, 4), u), c.state]
        )
    table(
        OUT / "logic.csv",
        ["ms", "rx", "armed", "brake", "fl", "fr", "rl", "rr", "pan", "grip", "trip"],
        data,
    )
    save("logic.json", {"faults": rows, "samples": data})
    return rows


def rf(seed=853):
    # Dynamic shadowing with 200 ms coherence plus independent packet errors.
    rng = np.random.default_rng(seed)
    rows = []
    for tag, loss in [("inside", 16), ("outside", 2)]:
        for d in (1, 3, 5, 8, 10, 15, 20, 25, 30, 40, 50):
            block = rng.normal(3, 4, (700, 50)).repeat(10, axis=1)
            rssi = link(d, 0, excess=loss)[0] - block - rng.normal(0, 2, block.shape)
            lost = rng.random(block.shape) < 1 / (1 + np.exp((rssi + 78) / 2.3))
            # Worst phase: eighth missed refresh reaches 160 ms after the last accepted packet.
            pos = np.arange(lost.shape[1]) + 1
            age = pos - np.maximum.accumulate(np.where(lost, 0, pos), axis=1)
            rows.append(
                [
                    tag,
                    d,
                    round(float(rssi.mean()), 2),
                    round(float(lost.mean()), 5),
                    round(float((age.max(axis=1) >= 8).mean()), 5),
                ]
            )
    table(OUT / "rf.csv", ["pose", "m", "mean_dBm", "loss", "timeout_10s"], rows)
    save("rf.json", rows)
    return rows


def tolerances(seed=972, n=12000, return_mask=False, *, detail=False):
    # Shop priors are assumptions. Draw the dimensions again for every build.
    rng = np.random.default_rng(seed)

    def u(c, r, shape=(n,)):
        return rng.uniform(c - r, c + r, shape)

    hole = u(CLEARANCE, 0.05)
    offset = np.sqrt((rng.normal(0, 0.080, (n, ASSEMBLY_SCREWS, 2)) ** 2).sum(axis=2)).max(axis=1)
    radial = (hole - 3) / 2 - offset
    rail = u(51.4, 0.22) - u(50, 0.28) - u(0.25, 0.20)
    ble = u(25.6, 0.12) - u(25, 0.16)
    from design import MOTOR_Y, WHEEL_WIDTH

    wheel = u(MOTOR_Y, 0.45) - u(WHEEL_WIDTH / 2, 0.45) - u(43, 0.2) - u(0.5, 0.35)
    # Estimated actuator geometry and a 50 g object. Worst gap with both tips closed.
    angle = np.deg2rad(u(11.7, 0.8))
    gap = 2 * (u(22, 0.28) - u(57, 0.45) * np.sin(angle) - u(6.5, 0.28) * np.cos(angle))
    force = u(0.15, 0.03) * u(0.54, 0.08) / 0.057
    lift = 2 * force * u(0.52, 0.12) / 9.81
    # First-order board temperature, forced airflow and its obstruction case.
    q = u(1.6, 0.42)
    amb = u(27, 11)
    temp = amb + q * u(11, 3) * (1 - np.exp(-900 / (u(11, 3) * u(9, 2))))
    hot = amb + q * u(34, 5)
    # Static stability under a longitudinal 0.5g brake on level ground.
    margin = u(60.4, 0.3) - u(9, 6) - u(47, 8) * 0.5 - 50 * 170 / u(1650, 200)
    # 3.3 V rail and 5V echo. Probe breakouts before attaching to the controller.
    cap = u(140, 38)
    bus_ns = 0.8473 * u(3300, 33) * cap / 1000
    lower = u(15000, 150)
    v = u(5, 0.2) * lower / (lower + u(10000, 100))
    # Compare both boards with identical kerf, pad and registration draws.
    # Include the outward kerf at the perimeter of each board as well.
    cutter = u(0.22, 0.05) + u(0.05, 0.03)
    growth = u(0, 0.035)
    error = u(0.055, 0.025)
    stock = {}
    for prefix in ("", "permit-"):
        layout = json.loads((OUT / (prefix + "isolation.json")).read_text())
        stock[prefix] = (
            layout["min_copper_gap_mm"] - growth - cutter - 2 * error,
            layout["min_edge_mm"] - growth / 2 - cutter - error,
        )
    metrics = {
        "screw_radial_mm": (radial, 0.025, None),
        "head_bearing_mm": ((5.5 - hole) / 2 - offset, 0.35, None),
        "sled_mm": (rail, 0.3, None),
        "radio_slot_mm": (ble, 0.18, None),
        "wheel_gap_mm": (wheel, 2, None),
        "closed_jaws_mm": (gap, 2, 12),
        "grip_kg": (lift, 0.05, None),
        "hotspot_C": (temp, None, 67),
        "tip_margin_mm": (margin, 10, None),
        "I2C_ns": (bus_ns, None, 1000),
        "echo_V": (v, 2.55, 3.30),
        "isolation_mm": (stock[""][0], 0.08, None),
        "permit_isolation_mm": (stock["permit-"][0], 0.08, None),
        "carrier_perimeter_mm": (stock[""][1], 0.08, None),
        "permit_perimeter_mm": (stock["permit-"][1], 0.08, None),
    }
    if detail:
        return metrics
    ok = np.ones(n, dtype=bool)
    rows = []
    for name, (arr, lo, hi) in metrics.items():
        passes = np.ones(n, dtype=bool)
        if lo is not None:
            passes &= arr >= lo
        if hi is not None:
            passes &= arr <= hi
        ok &= passes
        rows.append(
            [name, lo, hi, *np.quantile(arr, [0.01, 0.5, 0.99]).round(5).tolist(), int((~passes).sum())]
        )
    if return_mask:
        return ok
    trials = []
    for name, width in [("first_permit", 0.485), ("permit", layout["min_copper_gap_mm"])]:
        gap_left = width - growth - cutter - 2 * error
        trials.append(
            [
                name,
                width,
                n,
                int((gap_left >= 0.08).sum()),
                round(float(np.quantile(gap_left, 0.01)), 5),
            ]
        )
    table(OUT / "permit-routing.csv", ["version", "nominal_mm", "n", "passed", "p01_mm"], trials)
    table(OUT / "build_mc.csv", ["screen", "lo", "hi", "p01", "median", "p99", "fail_n"], rows)
    # Deliberately widen process assumptions. Same offsets and trial order
    # isolate position error from changes in the random population.
    sensitivity = []
    for sigma in [0.038, 0.06, 0.08, 0.10, 0.12]:
        for diameter in [3.6, CLEARANCE]:
            trial = hole - CLEARANCE + diameter
            os = offset * sigma / 0.080
            radial2 = (trial - 3) / 2 - os
            bearing = (5.5 - trial) / 2 - os
            sensitivity.append(
                [
                    sigma,
                    diameter,
                    int(((radial2 >= 0.025) & (bearing >= 0.35)).sum()),
                    n,
                    float(np.quantile(radial2, 0.01)),
                ]
            )
    table(OUT / "drilling.csv", ["per_axis_sigma_mm", "hole_mm", "passed", "n", "p01_mm"], sensitivity)
    result = dict(
        n=n,
        passed=int(ok.sum()),
        seed=seed,
        metrics=rows,
        drilling=sensitivity,
        blocked_air_above_72=float((hot > 72).mean()),
    )
    save("build_mc.json", result)
    return result


def physical(path):
    # Count one row per independent, instrumented build completing one predeclared mission.
    with path.open(encoding="utf-8-sig", newline="") as stream:
        rows = list(csv.DictReader(stream))
    seen = set()
    records = set()
    passes = 0
    for trial in rows:
        label = trial["unit"].strip().casefold()
        evidence = trial["evidence"].strip().casefold()
        if evidence in records:
            raise ValueError("Duplicate physical observation")
        records.add(evidence)
        if not label or label in seen or not trial["evidence"].strip():
            raise ValueError("Each physical unit needs a unique identifier and traceable evidence")
        seen.add(label)
        verdict = [trial[k] for k in ["fit", "power", "control", "mission", "stop"]]
        if not set(verdict) <= {"pass", "fail"}:
            raise ValueError("Only pass or fail permitted")
        passes += int(all(x == "pass" for x in verdict))
    n = len(rows)
    low = float(beta.ppf(0.05, passes, n - passes + 1)) if passes else 0.0
    return dict(n=n, passed=passes, lower=low if n else None, above_target=low > 0.9)


def main():
    checks = parity()
    faults = interlocks()
    radio = rf()
    built = tolerances()
    report = dict(
        board=checks,
        permit=parity(True),
        faults=len(faults),
        build_yield=built["passed"] / built["n"],
        physical=physical(ROOT / "bench/units.csv"),
        rf_15m=[r for r in radio if r[1] == 15],
    )
    print(report)
    save("evidence.json", report)


if __name__ == "__main__":
    main()
