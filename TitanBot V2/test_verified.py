"""V register, timing, closed-loop, fault, scope and reproducibility checks."""

import csv
import json
import tempfile
import unittest
from pathlib import Path
from collections import defaultdict

from control import API
from design import OUT, ROOT
from lab import Bench
from protocol import CHECK, NORMAL
from permit_trial import study as stall, HEADER as STALL_HEADER
from validation import setup
from verified_capture import HEADER, check
from verified_pwm import Gate, Timing, TICK, CHECK as READ_END, bank, width
from verified_study import sweep, phases, edge
from verified_trials import evaluate, COLUMNS, PLAN


class VerifiedTests(unittest.TestCase):
    def test_permit_expiration(self):
        # Armed for 19 ms, rejected even when the interrupt itself is late.
        self.assertEqual(API.deadline_probe(0, 19000, 19000, 20000, 0), -1)
        self.assertEqual(API.deadline_probe(0, 10000, 28999, 29000, 0), 4)
        self.assertEqual(API.deadline_probe(0, 10000, 28999, 28999, 0), 2)
        self.assertEqual(API.deadline_probe(0, 10000, 30000, 600000, 1), 2)
        self.assertEqual(API.deadline_probe(0, 10000, 29000, 29000, 0), 5)

    def test_stalled_task(self):
        results, runs = stall()
        self.assertEqual(results, json.loads((OUT / "v-stall.json").read_text()))
        with (OUT / "v-stall.csv").open() as f:
            self.assertEqual(
                list(csv.reader(f)),
                [STALL_HEADER]
                + [["" if v is None else str(v) for v in r] for r in runs],
            )
        self.assertEqual(results["phase_checks"], 8000)
        self.assertEqual(results["max_revoke_us"], 21999)
        self.assertLess(results["run_low_us"], 42000)
        self.assertLess(results["half_volt_us"], results["full_charge_bound_ms"] * 1000)
        self.assertLess(results["full_charge_bound_ms"], 250)
        self.assertEqual(results["oversize_over_250ms"], 320)
        self.assertLessEqual(results["extra_pairs"], 2)
        self.assertGreaterEqual(runs[0][-1], 5)
        self.assertGreaterEqual(runs[0][-2], 49)

    def test_prefix_search(self):
        scan, rows = sweep()
        self.assertEqual(len(rows), 26)
        u, v = scan["U"], scan["V"]
        self.assertEqual(u["jaw"], 12580)
        self.assertEqual(u["pan"], 801**2)
        self.assertEqual(v["jaw_pairs"], 219**2)
        self.assertEqual(v["pan_pairs"], 1602**2)
        self.assertEqual((v["pan"], v["jaw"]), (0, 0))
        self.assertGreater(v["mixed"], 0)
        self.assertLessEqual(v["max_sum_error_ticks"], 3)
        self.assertEqual(scan["readback_bits"], 128)
        saved = json.loads((OUT / "v-control.json").read_text())
        self.assertEqual({key: saved[key] for key in scan}, scan)
        self.assertEqual(saved["phases"], phases())
        self.assertEqual(saved["phases"]["split"], 128)
        old, new = edge()[0]
        self.assertTrue(2650 < old[-1] < 2652)
        self.assertEqual(new[-1], new[1])

    def test_register_bounds_and_readback(self):
        for x in (-89, 131):
            with self.assertRaises(ValueError):
                bank(1500, x)
        for x in (1099, 1901):
            with self.assertRaises(ValueError):
                bank(x, 10)
        for pan in (1100, 1500, 1900):
            for off in range(-88, 131):
                sent, buf = bank(pan, off)
                self.assertEqual(sent, off)
                for i, target in enumerate([pan, 1500 + off, 1500 - off]):
                    self.assertLessEqual(abs(width(buf, i) * TICK - target), TICK / 2)
                self.assertEqual(buf[12:], bytes([32, 0, 48, 0]))
                self.assertEqual(buf[4:6], buf[8:10])
                self.assertTrue(API.verify_bank(buf, buf, 16))
                self.assertFalse(API.verify_bank(buf, buf, 15))
                self.assertEqual(bank(1500, off, True, off, buf[2])[1][:3], buf[:3])
        self.assertEqual(bank(1500, 130, False, -88)[0], -80)
        self.assertEqual(bank(1500, -88, False, 130)[0], 122)
        self.assertEqual(READ_END, 5220)
        for off in (30, 2**32 - 5):
            for dt in (0, 249, 250, 251):
                self.assertEqual(API.verify_dwell(off + dt, off, 0), dt >= 250)

    def test_native_bus_fault_and_reset(self):
        owner = object()
        for fault in ("pwm_stop", "pwm_flip"):
            b = Bench()
            b.command(owner, dict(op="supply", mode="verified"))
            r = b.r
            self.assertEqual(r.ctrl.jaw_phase, CHECK)
            self.assertFalse(r.arm())
            b.command(owner, dict(op="inspect", session=r.ctrl.session))
            self.assertEqual(r.ctrl.jaw_phase, NORMAL)
            b.command(owner, dict(op="arm"))
            self.assertTrue(r.armed)
            r.axes = [0, 0, 0, 0.35, 0.7]
            for _ in range(60):
                r.step()
            self.assertGreater(r.gate.accepted, 20)
            self.assertGreater(r.gate.voltage, 4.8)
            self.assertTrue(r.drive_supply.window_board)
            b.command(object(), dict(op="fault", name=fault))
            self.assertIsNone(r.gate.inject)
            b.command(owner, dict(op="fault", name=fault))
            r.step()
            self.assertEqual(r.ctrl.state, 7)
            self.assertFalse(r.armed)
            self.assertFalse(any(r.out))
            for _ in range(28):
                r.step()
            self.assertTrue(r.gate.latched)
            self.assertFalse(r.gate.power)
            self.assertLess(r.gate.voltage, 0.5)
            self.assertFalse(r.arm())
            b.command(owner, dict(op="reset"))
            self.assertFalse(b.r.gate.latched)
            self.assertEqual(b.r.ctrl.jaw_phase, CHECK)

    def test_admission_dwell_and_stored_charge(self):
        for c in (47, 220, 470):
            g = Gate(Timing(capacitance=c), True)
            for now in range(0, 350, 10):
                self.assertTrue(g.command(now, now < 100, 1500, 96, False))
                if now == 0:
                    self.assertFalse(g.q)
                    self.assertAlmostEqual(g.charge, c * 5.06 / 10000)
                if now == 10:
                    self.assertIsNone(g.drive)
                if now == 90:
                    self.assertIsNotNone(g.drive)
                if now == 160:
                    self.assertFalse(g.power)
            self.assertEqual(g.voltage < 0.5, c != 470)
            self.assertTrue(g.command(350, True, 1500, 100, False))
            self.assertIsNone(g.drive)
        g = Gate()
        g.command(0, True, 1500, 96, False)
        g.command(10, False, 1500, 96, False)
        self.assertFalse(g.command(20, True, 1500, 96, False))
        self.assertEqual(g.failure, "dwell")
        self.assertFalse(g.power)
        self.assertFalse(g.latched)

    def test_real_capture_format_with_synthetic_edges(self):
        events = defaultdict(dict)
        for t in range(-80200, 260000, 20000):
            events[t][1] = 1
            events[t + 16 * TICK][1] = 0
            if t < 0:
                start = t + 128 * TICK
                for i, sign in [(3, 1), (4, -1)]:
                    n = round((1500 + sign * (96 if t < -200 else 100)) / TICK)
                    events[start][i] = 1
                    events[start + n * TICK][i] = 0
        events[0][0] = 0
        events[19800][2] = 0
        events[28000][5] = 0
        for t in (-85000, 180000, 260000):
            events[t]
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "logic.csv"

            def run():
                state = [1, 0, 1, 0, 0, 1]
                with path.open("w", newline="") as f:
                    writer = csv.writer(f)
                    writer.writerow(HEADER)
                    for t, changes in sorted(events.items()):
                        for i, v in changes.items():
                            state[i] = v
                        writer.writerow([t, *state, 5 if t < 28000 else 0.1])
                return check(path, 1)

            self.assertEqual(run()["findings"], [])
            events[start + 287 * TICK].pop(4)
            events[start + 543 * TICK][4] = 0
            self.assertIn("unexpected pulse", run()["findings"])
            events[start + 543 * TICK][4] = 2
            with self.assertRaises(ValueError):
                run()
            with self.assertRaises(ValueError):
                check(ROOT / "bench/verified-template.csv", 1)

    def test_closed_loop_replay(self):
        with (OUT / "v-missions.csv").open() as f:
            rows = list(csv.DictReader(f))
        self.assertEqual(len(rows), sum(PLAN.values()))
        d = json.loads((OUT / "v-control.json").read_text())
        self.assertEqual(d["both"], 320)
        self.assertEqual(d["trials"], len(rows))
        fw = json.loads((OUT / "firmware-verified.json").read_text())
        self.assertEqual(fw["environment"], "verified_3v3")
        self.assertFalse(fw["upload"])
        units, probes = setup("o-trial", "broad")
        for group, n in PLAN.items():
            subset = [r for r in rows if r["group"] == group]
            self.assertEqual(len({r["seed"] for r in subset}), n)
            injected = group in ("fault", "read_error", "release_bus")
            self.assertTrue(all(int(r["pass"]) == int(not injected) for r in subset))
            if injected:
                for r in subset:
                    self.assertEqual(
                        (
                            r["final_trip"],
                            r["latched"],
                            r["power_end"],
                            r["torque_enabled_end"],
                        ),
                        ("7", "1", "0", "0"),
                    )
            if group == "release_bus":
                self.assertTrue(all(int(r["mixed_pair"]) == 1 for r in subset))
            if group in ("broad", "release_bus"):
                actual, _ = evaluate((group, 0, units[0], probes[0]))
                self.assertEqual(dict(zip(COLUMNS, map(str, actual))), subset[0])
