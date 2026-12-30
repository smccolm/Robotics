"""R controller, replay, live fixture and retained negative examples."""

from hashlib import sha256
import json
import math
import unittest

import capture
from design import OUT, ROOT
from lab import Bench
from pilot import Pilot, REPORT_BYTES
from response_study import CAUSES
from test_thermal import result, read_rows
from thermal_local import COMMANDS, adc, controller


class ResponseChecks(unittest.TestCase):
    def test_live_double_lift(self):
        for rail in ("paired", "response"):
            b = Bench()
            peer = object()
            b.command(peer, dict(op="supply", mode=rail))
            b.command(peer, dict(op="arm"))
            self.assertTrue(b.r.armed)
            b.command(peer, dict(op="fault", name="both_lift"))
            self.assertEqual(b.fault, "both_lift")
            for _ in range(600):
                b.r.step()
            self.assertEqual(b.r.armed, rail == "paired")
            if rail == "response":
                self.assertEqual(b.r.ctrl.state, 15)
                self.assertFalse(any(b.r.out))
                self.assertFalse(b.r.ctrl.brake)
                self.assertEqual(b.r.state()["guard"]["cause"], 3)
                self.assertGreaterEqual(b.r.ctrl.response()["fall_C"], 4)
                b.command(peer, dict(op="fault", name="clear"))
                self.assertFalse(b.r.arm())
                b.command(peer, dict(op="reset"))
                self.assertTrue(b.r.arm())

    def monitored(self):
        c = controller()
        c.use_response()
        raw = int(adc(32))

        def feed(i, cur=0.6, delta=0):
            # Start close enough to wrap millis() during the test.
            t = (0xFFFFFB00 + i * 10 + delta) & 0xFFFFFFFF
            ch = COMMANDS.index(c.local_command())
            a, b = (raw, raw) if ch < 5 else [(0, 4095), (4095, 4095), (0, 0)][ch - 5]
            c.paired_poll(t, (i + 50) * 3 // 2, a, b)
            if i == 0:
                self.assertTrue(c.send(t, 1))
            if i >= 0:
                c.send(t, 2, (0.3, 0, 0, 0, 0))
                c.tick(t, v=7.8, a=cur, ticks=[i] * 4)
            return t

        for i in range(-50, 1):
            feed(i)
        return c, feed

    def test_energy_power_and_early_response(self):
        for current, cause, limit in [(2.4, 1, 1500), (1.25, 2, 2000), (0.95, 7, 5501)]:
            c, feed = self.monitored()
            for i in range(1, limit + 1):
                t = feed(i, current)
                if c.state != 1:
                    break
            self.assertEqual(c.response()["cause"], cause)
            self.assertEqual(c.state, 15 if cause == 2 else 14)
            self.assertFalse(any(c.out))
            self.assertFalse(c.brake)
            self.assertTrue(c.send(t, 0))
            self.assertFalse(c.send(t, 1))
            if cause != 1:
                self.assertEqual(i, limit)
            else:
                upper_mw = math.ceil((7.8 + 0.05) * (current + 0.05) * 1000)
                self.assertEqual(i, math.ceil(120000000 / (10 * (upper_mw - 10400))))

    def test_idle_debt_wrap_gaps_and_regeneration(self):
        c, feed = self.monitored()
        for i in range(1, 1401):
            feed(i, 0.6)
        w = c.response()["energy_J"]
        self.assertAlmostEqual(w, 14 * 7.85 * 0.65, delta=0.02)
        self.assertEqual(c.state, 1)
        self.assertTrue(c.send(feed(1401), 0))
        t = feed(1402, -0.7)
        self.assertGreaterEqual(c.response()["energy_J"], w)
        self.assertTrue(c.send(t, 1))
        for i in range(1403, 7001):
            feed(i)
        self.assertEqual(c.state, 1)
        self.assertAlmostEqual(c.response()["energy_J"], 60 * 7.85 * 0.65, delta=0.1)
        feed(7001, delta=22)
        self.assertEqual(c.response()["cause"], 4)
        self.assertFalse(any(c.out))
        self.assertFalse(c.send(80000, 1))

    def test_capture_and_rearm(self):
        from test_lab import CaptureTests

        sample = CaptureTests().report(
            1500,
            local_C=[35.0] * 10,
            cool_req=1,
            rpm=4500,
            cool_ok=1,
            temp_ok=1,
            rise_C=35.0,
            guard=[3, 26.0, 22.0, 12.0, 5.0, 0.9, 2, 0.0],
            trip=15,
        )
        self.assertTrue(capture.validate(sample))
        self.assertLess(len(json.dumps(sample)), REPORT_BYTES)
        self.assertGreaterEqual(REPORT_BYTES, 680)
        p = Pilot()
        self.assertTrue(p.report(0, sample))
        p.arm(0.02)
        self.assertIsNone(p.requested)
        for key, value in ((0, 9), (1, -0.1), (2, float("nan")), (6, 3), (7, 56)):
            d = sample["guard"].copy()
            d[key] = value
            self.assertFalse(capture.validate({**sample, "guard": d}))
        self.assertFalse(capture.validate({**sample, "trip": 1}))
        self.assertFalse(capture.validate({**sample, "guard": [0]}))

    def test_pulse_cannot_prove_mount(self):
        p = result("r-pulse")
        source = (
            (ROOT / "electronics/response/pulse.cir")
            .read_bytes()
            .replace(b"\r\n", b"\n")
        )
        self.assertEqual(p["sha256"], sha256(source).hexdigest())
        self.assertLess(p["max_delta_counts"], 0.001)
        self.assertEqual(*p["pulse_C"][:2])
        self.assertGreater(p["final_C"][0] - p["final_C"][1], 13.0)
        self.assertGreater(p["pulse_C"][2], p["pulse_C"][0] * 3)
        self.assertEqual(len(read_rows(OUT / "r-pulse.csv")), len(p["chart"]))

    def test_reference_failures_and_alternatives(self):
        q = result("q-paired")["cases"]
        r = result("r-matched")
        cases = r["cases"]
        self.assertEqual(len(cases), 18)
        self.assertEqual(set(cases), set(q))
        self.assertEqual(len(read_rows(OUT / "r-schedules.csv")), 11520)
        for name in ("tile_local", "tile_stress"):
            self.assertEqual(cases[name]["continuous"], q[name]["continuous"])
        for name in ("both_right", "tile_poor_both", "all_off"):
            self.assertGreater(q[name]["exceeded"], 0)
            self.assertEqual(cases[name]["exceeded"], 0)
            self.assertEqual(cases[name]["causes"]["response"], 640)
        self.assertEqual(r["inlet"]["stopped"], 180)
        self.assertEqual(len(read_rows(OUT / "r-inlet.csv")), 180)
        self.assertFalse(result("firmware-response")["upload"])

    def test_stress_summary_recomputed(self):
        rows = read_rows(OUT / "r-challenge.csv")
        s = result("r-challenge")["cases"]
        self.assertEqual(len(rows), 544)
        for name, report in s.items():
            batch = [r for r in rows if r["case"] == name]
            self.assertEqual(report["count"], len(batch))
            self.assertEqual(
                report["exceeded"], sum(float(r["guarded_C"]) > 67 for r in batch)
            )
            for j, cause in enumerate(CAUSES):
                self.assertEqual(
                    report["causes"][cause], sum(int(r["cause"]) == j for r in batch)
                )
        self.assertEqual(sum(v["exceeded"] for v in s.values()), 0)
        self.assertEqual(sum(v["q_over"] for v in s.values()), 100)
        self.assertEqual(sum(v["first"]["exceeded"] for v in s.values()), 48)
        self.assertEqual(sum(v["second"]["exceeded"] for v in s.values()), 2)
        self.assertEqual(s["poor_path_gradual"]["causes"]["drift"], 32)
        self.assertEqual(s["corner_warm"]["continuous"], 0)

    def test_view_factors(self):
        v = result("r-view")
        rows = read_rows(OUT / "r-view.csv")
        self.assertEqual(v["rays"], 65536)
        self.assertEqual(v["rays"], sum(int(r["rays"]) for r in rows))
        for row in rows:
            self.assertLess(int(row["box_clear"]), int(row["installed_clear"]))
            self.assertLess(int(row["installed_clear"]), int(row["subset_clear"]))
        self.assertGreater(v["installed_triangles"], v["simple_triangles"])
        self.assertEqual(v["columns"], ["box", "subset", "installed"])
        for side, stats in v["faces"].items():
            faces = [row for row in rows if row["face"] == side]
            for key, mean in zip(v["columns"], stats["mean"]):
                direct = sum(int(row[key + "_clear"]) for row in faces)
                total = sum(int(row["rays"]) for row in faces)
                self.assertAlmostEqual(direct / total, mean, delta=0.000001)
        self.assertAlmostEqual(v["one_face_mm2"], 21794.2381, delta=1.0)
        for area, gain in zip(v["area_m2"], v["extra_W_K"]):
            self.assertAlmostEqual(gain, area * 0.86 * v["black_W_m2K"], delta=0.00001)

    def test_fresh_histories_separate_from_calibration(self):
        records = read_rows(OUT / "r-validation.csv")
        self.assertEqual(len(records), 1920)
        r = result("r-validation")
        cohorts = {}
        for key, report in r.items():
            rows = [w for w in records if w["group"] == key]
            self.assertEqual(
                report["r_finish"],
                sum(int(w["trip"]) == 1 and float(w["guarded_C"]) <= 67 for w in rows),
            )
            self.assertEqual(
                report["soak_over"],
                sum(float(w["idle_peak_C"] or 0) > 67 for w in rows),
            )
            self.assertTrue(
                all(bool(w["idle_peak_C"]) == (int(w["trip"]) != 1) for w in rows)
            )
            self.assertEqual(len(report["running"]), 121)
            for index, count in enumerate(report["running"]):
                self.assertEqual(
                    count,
                    sum(
                        int(w["trip"]) == 1 or float(w["active_s"]) > index * 10
                        for w in rows
                    ),
                )
            if key.startswith("finish_"):
                view = result("r-view")
                index = view["columns"].index(key.split("_")[1])
                self.assertEqual(report["finish_W_K"], view["extra_W_K"][index])
            cohorts[key] = {w["seed"] for w in rows}
            self.assertEqual(len(cohorts[key]), 160)
        for scheme in ["finish_box", "finish_subset", "finish_installed"]:
            self.assertEqual(cohorts[scheme], cohorts["fresh_normal"])
            self.assertEqual(cohorts[scheme + "_adverse"], cohorts["fresh_adverse"])
        self.assertFalse(cohorts["normal"] & cohorts["fresh_normal"])
        self.assertFalse(cohorts["adverse"] & cohorts["fresh_adverse"])
        self.assertEqual(cohorts["fresh_normal"], cohorts["deck"])
        self.assertEqual(cohorts["fresh_normal"], cohorts["joint"])
        self.assertGreater(r["fresh_adverse"]["q_over"], 0)
        self.assertEqual(r["fresh_adverse"]["r_over"], 0)
        self.assertLess(r["fresh_normal"]["r_finish"], r["fresh_normal"]["q_finish"])
        self.assertGreater(r["deck"]["r_finish"], r["fresh_normal"]["r_finish"])
