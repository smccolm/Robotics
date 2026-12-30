"""Regression gates for the O drive cutoff, rig faults and heat paths."""

import csv
import json
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
import thermal_fit

import numpy as np

import capture
from control import Controller
from cooling_loop import Sensors
from deck_heat import Case, network, front
from design import OUT, ROOT


def rolling():
    controller = Controller()
    controller.use_metered()
    controller.transitions(10)
    return controller


class BlowerTests(unittest.TestCase):
    def test_two_windows_then_loss_and_recovery(self):
        c = rolling()
        s = Sensors(c, 30)
        for t in range(0, 401, 10):
            s.step(t, t * 150 // 1000, 30, 30)
            self.assertEqual(c.send(t, 1), t == 400)
        before = c.session
        self.assertTrue(c.send(400, 2, (0.3, 0, 0, 0, 0.5)))
        self.assertTrue(any(c.tick(400)))
        s.edge_failure = True
        for t in range(410, 481, 10):
            s.step(t, t * 150 // 1000, 30, 30)
            output = c.tick(t)
        self.assertEqual(c.state, 11)
        self.assertNotEqual(before, c.session)
        self.assertFalse(c.brake or any(output))
        self.assertFalse(c.send(480, 1))
        s.edge_failure = False
        for t in range(490, 1001, 10):
            s.step(t, t * 150 // 1000, 30, 30)
            self.assertFalse(any(c.tick(t)))
            if t < 880:
                self.assertFalse(c.send(t, 1))
        self.assertFalse(c.send(1000, 2))
        self.assertTrue(c.send(1000, 1))

    def test_probe_register_freshness(self):
        for config, reading, ms, valid in [
            (0xE1A0, 31 * 256, 20, True),
            (0xE180, -10 * 256, 50, True),
            (0x61A0, 30 * 256, 20, False),
            (0xFFFF, 31 * 256, 20, False),
            (0xE1B0, 31 * 256, 20, False),
            (0xE180, 31 * 256 + 1, 20, False),
            (0xE180, 126 * 256, 20, False),
            (0xE180, 30 * 256, 51, False),
            (-1, 30 * 256, 20, False),
        ]:
            with self.subTest(config=config, reading=reading, ms=ms):
                c = rolling()
                c.cooling_poll(0, 0, 0xE180, 0)
                self.assertFalse(c.probe_waiting)
                c.cooling_poll(0, 0, 0x61A0, 0)
                self.assertTrue(c.probe_waiting)
                c.cooling_poll(ms, 3, config, reading)
                self.assertEqual(c.cooling_status(150)["probe_ok"], valid)
                self.assertFalse(c.cooling_status(151)["probe_ok"])

    def test_no_hot_rearm_after_stop(self):
        c = rolling()
        s = Sensors(c, 30, lag=0)
        s.settle(30, 30)
        self.assertTrue(c.send(0, 1))
        for t in (0, 10, 20):
            s.step(t, t * 150 // 1000, 46, 30)
            c.tick(t)
        self.assertEqual(c.cooling_status(20)["rise_C"], 62)
        self.assertEqual(c.state, 13)
        self.assertTrue(c.send(30, 0))
        self.assertFalse(c.send(30, 1))
        for t in range(30, 121, 10):
            s.step(t, t * 150 // 1000, 31, 30)
            self.assertFalse(any(c.tick(t)))
        self.assertEqual(c.cooling_status(120)["rise_C"], 32)
        self.assertFalse(c.send(120, 2))
        self.assertTrue(c.send(120, 1))

    def test_live_fault_injection(self):
        from lab import Bench

        b = Bench()
        client = object()
        for fault, reason in (("probe", 12), ("tach", 11), ("fan", 11), ("inlet", 1)):
            with self.subTest(fault=fault):
                b.command(client, dict(op="reset"))
                b.command(client, dict(op="arm"))
                self.assertTrue(b.r.armed)
                normal = b.r.flow
                b.command(client, dict(op="fault", name=fault))
                for _ in range(65):
                    b.r.step()
                self.assertEqual(b.r.ctrl.state, reason)
                if fault == "inlet":
                    self.assertLess(b.r.flow, normal / 2)
                    self.assertTrue(b.r.ctrl.cooling_status(b.r.now)["tach_ok"])
                else:
                    self.assertFalse(b.r.armed or any(b.r.out))

    def test_preserve_capture_format(self):
        from test_lab import CaptureTests

        old = CaptureTests().report(100)
        self.assertTrue(capture.validate(old))
        self.assertFalse(capture.validate(old | {"cool_req": 1}))
        extra = dict(cool_req=1, rpm=4500, cool_ok=1, temp_ok=1, rise_C=33.0)
        self.assertTrue(capture.validate(old | extra))
        for wrong in (dict(cool_ok=2), dict(rpm=-3), dict(rise_C=float("nan"))):
            self.assertFalse(capture.validate(old | extra | wrong))

    def test_fault_sweep_and_weak_response(self):
        d = json.loads((OUT / "cooling-watch.json").read_text())
        self.assertEqual(sum(d["counts"].values()), 1080)
        self.assertLessEqual(d["max_ms"]["open FG"], 40)
        self.assertLessEqual(d["max_ms"]["fan power"], 400)
        self.assertLessEqual(d["max_ms"]["stale OS"], 120)
        for case in ("previous", "weak"):
            self.assertGreater(d["last"][case][1], 67)
        self.assertLess(d["last"]["remote"][1], 61)
        self.assertLess(d["last"]["remote"][0], d["last"]["previous"][0])


class FixtureTests(unittest.TestCase):
    def test_measured_trace_screen(self):
        with TemporaryDirectory() as tmp:
            path = Path(tmp) / "fixture.csv"

            def fixture(gain):
                with path.open("w", newline="") as f:
                    writer = csv.writer(f)
                    writer.writerow(thermal_fit.COLUMNS)
                    for t in range(1201):
                        rise = min(20, t / 10)
                        writer.writerow(
                            [
                                1000 * t,
                                30,
                                30 + gain * rise,
                                30 + rise,
                                30,
                                30,
                                30,
                                30,
                                4500,
                            ]
                        )
                return thermal_fit.inspect(path, 1)

            data = fixture(0.5)
            self.assertTrue(all(v for k, v in data.items() if k.endswith("_screen")))
            self.assertEqual(data["samples"], 1201)
            self.assertTrue(data["temperature_screen"])
            weak = fixture(0.25)
            self.assertFalse(weak["coupling_screen"])
            self.assertEqual(weak["worst_channel"], "left_C")
            self.assertFalse(fixture(1)["uninterrupted_screen"])
            source = path.read_text()
            for bad in (
                source.replace("1000,30,", "0,30,", 1),
                source.replace("30.1", "NaN", 1),
                source.rsplit("\n", 2)[0],
                source.replace("30,30.0,", "30,33.0,", 1),
            ):
                self.assertNotEqual(source, bad)
                path.write_text(bad)
                with self.assertRaises(ValueError):
                    thermal_fit.inspect(path, 1)
        with self.assertRaises(ValueError):
            thermal_fit.inspect(ROOT / "bench/thermal-template.csv", 1)


class DeckTests(unittest.TestCase):
    def test_equilibrium_and_step_convergence(self):
        spec = Case()
        a, b, k, c, pad = network(spec, 1)
        heat = np.array([0.7, 0.3, 0.5])
        t = np.linalg.solve(k, heat)
        np.testing.assert_allclose(t, a @ t + b @ heat, atol=1e-12)
        self.assertAlmostEqual(t[2] * spec.plate_W_K, heat.sum())
        self.assertAlmostEqual(c[2], 158.17, places=2)
        self.assertAlmostEqual(pad, 12.59763, places=5)
        np.testing.assert_allclose(
            front(spec)[0], front(spec, 0.1)[0][9::10], atol=1e-9
        )

    def test_supplier_and_path_sensitivity(self):
        with (ROOT / "fabrication/integrated/buy.csv").open(encoding="utf-8") as f:
            self.assertIn(
                "8349TFM-45ML", next(row for row in csv.reader(f) if row[0] == "B75")
            )
        d = json.loads((OUT / "o-bond.json").read_text())
        cases = d["cases"]
        self.assertEqual(d["n"], 640)
        self.assertGreater(cases["reference"]["board_C"], 67)
        self.assertEqual(cases["epoxy"]["cool"], 640)
        self.assertLess(cases["poor_path"]["cool"], 640)
        self.assertLess(cases["epoxy"]["full"], cases["epoxy"]["half"])
