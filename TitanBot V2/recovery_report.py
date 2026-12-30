"""Reconcile the continuous jaw trial records to the O specimens and two scope traces."""

import csv
from collections import Counter

from design import OUT, save
from recovery_study import CASES, HEADER, SEED, SCOPE, ARM_MS, RELEASE_MS


def read(name):
    with (OUT / (name + ".csv")).open(encoding="utf8", newline="") as f:
        return list(csv.DictReader(f))


def report():
    records = read("s-missions")
    assert list(records[0]) == HEADER and len(records) == sum(CASES.values())
    batches = {}
    summary = {}
    for key, n in CASES.items():
        rows = [r for r in records if r["group"] == key]
        assert [int(r["seed"]) for r in rows] == list(range(SEED, SEED + n))
        for r in rows:
            assert r["beam"] == ("narrow" if key == "narrow" else "broad")
            assert float(r["step_ms"]) == (0.5 if key == "fine" else 1.0)
            assert int(r["frame_ms"]) == (10 if key == "phase" else 0)
            assert bool(int(r["pass"])) == (not r["failures"])
            if r["pass"] == "1":
                assert key != "previous" and r["retained"] == r["opened"] == "1"
                assert int(r["timeout_ms"]) == 160 and int(r["brake_ms"]) == 250
                assert float(r["peak_pwm"]) == 0 and float(r["peak_wait_Nmm"]) == 0
                assert RELEASE_MS < float(r["first_drop_ms"]) <= RELEASE_MS + 1000
                assert float(r["jaw_deg"]) < 5 and float(r["final_z_mm"]) < -25
                assert r["final_trip"] == "0" and r["final_phase"] == "1"
        batches[key] = rows
        times = [
            float(r["first_drop_ms"]) for r in rows if float(r["first_drop_ms"]) > 0
        ]
        start = ARM_MS if key == "previous" else RELEASE_MS
        summary[key] = dict(
            count=n,
            passed=sum(int(r["pass"]) for r in rows),
            retained=sum(int(r["retained"]) for r in rows),
            early=sum(t <= RELEASE_MS for t in times),
            open_count=sum(int(r["opened"]) for r in rows),
            first_ms=[int(min(times) - start), int(max(times) - start)]
            if times
            else [],
            errors=dict(Counter(r["failures"] for r in rows if r["failures"])),
        )
    # Do not give credit for two independent builds when only the pickup
    # beam width changes. Check that the continuous trial reproduces travel.
    combined = 0
    for beam in ("broad", "narrow"):
        previous = read("o-trial-" + beam)
        for old, new in zip(previous, batches[beam], strict=True):
            assert all(old[k] == new[k] for k in ("seed", "forward_m", "strafe_m"))
            assert old["loss_dz_mm"] == new["loss_z_mm"]
            assert old["yaw_rad"] == new["turn_rad"]
    for a, b in zip(batches["broad"], batches["narrow"], strict=True):
        combined += int(a["pass"] == "1" and b["pass"] == "1")
    normal = batches["broad"] + batches["narrow"]
    extreme = {
        k: fn(float(r[k]) for r in normal)
        for fn, names in [
            (
                min,
                "min_bus_V min_vm_V min_servo_V min_logic_V min_input_margin_V forward_m strafe_m turn_rad",
            ),
            (
                max,
                "peak_pack_A peak_servo_A peak_surface_C energy_J peak_pwm peak_wait_Nmm peak_open_Nmm jaw_deg max_shift_mm",
            ),
        ]
        for k in names.split()
    }
    scopes = []
    for key in ("previous", "broad"):
        samples = read("s-" + key)
        assert list(samples[0]) == SCOPE
        assert [float(r["time_ms"]) for r in samples] == list(range(10, 8201, 10))
        first = next(r for r in samples if float(r["z_mm"]) < -25)
        assert float(first["time_ms"]) == float(batches[key][0]["first_drop_ms"])
        scopes.append([{k: float(v) for k, v in r.items()} for r in samples])
    curve = []
    for a, b in zip(*scopes, strict=True):
        if a["time_ms"] <= ARM_MS:
            assert all(a[k] == b[k] for k in SCOPE if k != "phase")
        if a["time_ms"] >= 6000:
            curve.append(
                [
                    int(a["time_ms"]),
                    a["z_mm"],
                    b["z_mm"],
                    a["torque_Nmm"],
                    b["torque_Nmm"],
                    int(b["pulses"]),
                    b["servo_A"],
                    b["servo_V"],
                    b["offset_us"],
                    b["left_deg"],
                    b["right_deg"],
                ]
            )
    data = dict(
        cases=summary,
        combined=combined,
        limits=extreme,
        seed=SEED,
        arm_ms=ARM_MS,
        release_ms=RELEASE_MS,
        chart=curve,
    )
    save("s-recovery.json", data)
    print(summary, combined, extreme)
    return data


if __name__ == "__main__":
    report()
