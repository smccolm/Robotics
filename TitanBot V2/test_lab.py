"""Regression tests. Network traffic is restricted to an ephemeral loopback server."""

import asyncio
import csv
import json
import math
import struct
import tempfile
import unittest
from pathlib import Path

import numpy as np
from aiohttp import ClientSession, WSServerHandshakeError
from aiohttp.test_utils import TestServer, unused_port

from capture import Recorder, inspect, validate
from control import Controller
from design import ASSEMBLY_SCREWS, DUTY, OUT, ROOT
from fea import deck, finger
from lab import ASSETS, Bench, CATALOG, _bench_app
from permit_sim import logic, wiring
from pilot import Pilot
from protocol import frame
from qualify import parity, physical
from rig import Rig, base, course, winding


def study(name):
    return json.loads((OUT / (name + ".json")).read_text())


class ControllerTests(unittest.TestCase):
    def test_reject_stale_and_invalid(self):
        c = Controller()
        for bad in (
            b"",
            frame(1, 1, 1)[:-1],
            frame(1, 1, 1)[:-1] + bytes([1]),
            frame(1, 1, 1, (0.01, 0, 0, 0, 0)),
            frame(1, 1, 2),
        ):
            self.assertFalse(c.rx(0, bad))
        self.assertTrue(c.send(1, 1))
        self.assertFalse(c.rx(5, frame(1, 1, 2)))
        self.assertFalse(c.send(5, 2, (1.01, 0, 0, 0, 0)))
        self.assertFalse(c.send(5, 2, (0, 0, 0, 0, -1)))
        self.assertFalse(c.send(161, 2))
        self.assertTrue(c.brake)
        c.tick(162, flags=6)
        self.assertEqual(c.state, 5)
        self.assertFalse(c.brake)
        self.assertFalse(c.rx(999, frame(1, 8, 1)))
        self.assertTrue(c.send(1111, 1))

    def test_millis_wrap(self):
        c = Controller()
        self.assertTrue(c.send(2**32 - 100, 1))
        c.tick(59)
        self.assertEqual(c.state, 1)
        c.tick(60)
        self.assertEqual(c.state, 2)

    def test_control_mix_and_saturation(self):
        for axes in [(1, 0, 0), (0, 0.9, 0), (0, 0, -0.8), (0.8, 0.75, -0.45), (-1, -1, 1)]:
            c = Controller()
            c.send(0, 1)
            for t in range(10, 250, 10):
                c.send(t, 2, (*axes, 0.9, 0.9))
                out = c.tick(t)
            np.testing.assert_allclose(out[:4], DUTY * base.mix(*axes), atol=2e-6)

    def test_direction_change_then_loss(self):
        c = Controller()
        c.send(0, 1)
        for t in range(0, 200, 10):
            c.send(t, 2, (1, 0, 0, 0, 0))
            c.tick(t)
        c.send(200, 2, (0, 1, 0, 0, 0))
        self.assertEqual(c.tick(200)[:4], [0.0] * 4)
        self.assertTrue(c.brake)
        c.tick(340)
        self.assertFalse(c.brake)
        c.tick(360)
        self.assertTrue(c.brake)
        c.tick(610)
        self.assertFalse(c.brake)
        self.assertFalse(c.send(650, 2))

    def test_faults_and_no_restart(self):
        for opts in [
            dict(a=6),
            dict(temp=math.nan),
            dict(flags=3),
            dict(v=6.2),
            dict(flags=5),
            dict(flags=6),
            dict(temp=73),
        ]:
            c = Controller()
            c.send(0, 1)
            c.send(5, 2, (1, 0.5, 0, 1, 1))
            self.assertEqual(c.tick(10, **opts), [0] * 6)
            self.assertFalse(c.send(20, 2))
            self.assertEqual(c.tick(20), [0] * 6)

    def test_pilot_neutral_handshake_and_return_timeout(self):
        p = Pilot()
        c = Controller()
        self.assertEqual(p.output(0)[-2], 3)
        p.report(0.01, dict(ms=10, session=1, seq=0, trip=0))
        p.arm(0.02)
        self.assertTrue(c.rx(20, p.output(0.02)))
        p.report(0.03, dict(ms=30, session=1, seq=1, trip=1))
        p.axes[0] = 0.7
        self.assertTrue(c.rx(40, p.output(0.04)))
        self.assertGreater(c.tick(40)[0], 0)
        self.assertTrue(c.rx(192, p.output(0.192)))
        self.assertEqual(c.tick(192), [0] * 6)
        self.assertFalse(p.driving)
        self.assertEqual(p.output(1)[-2], 0)
        p.output(1.02)
        self.assertEqual(p.output(1.04)[-2], 3)

    def test_replayed_reports_and_ui_pause(self):
        p = Pilot()
        self.assertFalse(p.report(0, dict(session=1, seq=0, trip=0)))
        self.assertTrue(p.report(0, dict(ms=0xFFFFFFF0, session=1, seq=0, trip=0)))
        p.arm(0.005)
        self.assertTrue(p.report(0.05, dict(ms=34, session=1, seq=1, trip=1)))
        self.assertTrue(p.driving)
        self.assertFalse(p.report(0.1, dict(ms=34, session=1, seq=1, trip=1)))
        self.assertFalse(p.report(0.16, dict(ms=9, session=1, seq=1, trip=1)))
        self.assertEqual(p.last, 0.05)
        self.assertTrue(p.report(0.22, dict(ms=204, session=1, seq=2, trip=1)))
        self.assertFalse(p.driving)
        self.assertEqual(p.output(0.22)[-2], 0)

    def test_session_switch(self):
        p = Pilot()
        p.report(0, dict(ms=0, session=8, seq=0, trip=0))
        p.arm(0.01)
        self.assertEqual(p.output(0.02)[-2], 1)
        p.report(0.03, dict(ms=30, session=9, seq=0, trip=0))
        self.assertEqual(p.output(0.04)[-2], 0)


class CaptureTests(unittest.TestCase):
    def report(self, ms, **overrides):
        d = dict(
            ms=ms,
            session=1,
            seq=0,
            trip=0,
            age=0,
            brake=0,
            run_ok=1,
            fault_n=1,
            bus_ok=1,
            V=7.1,
            A=0.4,
            C=29,
            cm=41,
            ticks=[0] * 4,
            fan=0,
            gyro_ok=1,
            gz_raw=0,
            mag_ok=1,
            mag_xy=[0, 1],
        )
        return d | overrides

    def test_bench_capture_and_replay(self):
        with tempfile.TemporaryDirectory() as tmp:
            with Recorder("sample", Path(tmp)) as log:
                log.add(0.0, self.report(0xFFFFFFF0, ticks=[0xFFFFFFFF] * 4, secret="omit"), True)
                log.add(0.05, self.report(34, trip=1, V=6.1), True)
                log.add(0.06, self.report(34, trip=1), False)
                log.add(0.25, self.report(234, session=2, trip=2, brake=1, age=166), True)
            self.assertNotIn("omit", log.path.read_text())
            summary = inspect(log.path)
            self.assertEqual(summary["encoder_edges"], [1] * 4)
            self.assertEqual(summary["armed_excursions_ms"], [34])
            self.assertIn("rejected reports", summary["flags"])
            self.assertIn("return gap", summary["flags"])
            self.assertIn("no final inhibited sample", summary["flags"])
            with self.assertRaises(FileExistsError), Recorder("sample", Path(tmp)):
                pass

    def test_tach_wrap_gap_and_stop(self):
        from capture import tachometer

        start = 2**32 - 200
        samples = [
            dict(ms=(start + 50 * i) % 2**32, fan=(2**32 - 10 + min(75, i * 15 // 2)) % 2**32)
            for i in range(21)
        ]
        result = tachometer(samples)
        self.assertEqual([r["rpm"] for r in result["windows"]], [4500, 0])
        self.assertEqual(result["no_edges"], 1)
        missing = tachometer(samples[:3] + samples[7:])
        self.assertEqual(missing["gaps"], 1)
        self.assertEqual(len(missing["windows"]), 1)

    def test_incomplete_acquisition(self):
        self.assertFalse(validate(self.report(0, A=math.inf)))
        self.assertFalse(validate(self.report(0, ticks=[3, 4, 5])))
        with tempfile.TemporaryDirectory() as tmp:
            with self.assertRaises(ValueError):
                Recorder("../escape", Path(tmp))
            with Recorder("incomplete", Path(tmp), limit=2) as log:
                log.add(0, {}, False)
                for k in range(3):
                    log.add(k * 0.05, self.report(50 * k), True)
            summary = inspect(log.path)
            self.assertIn("incomplete acquisition", summary["flags"])
            self.assertEqual(summary["acquisition"]["dropped"], 1)
            self.assertEqual(summary["acquisition"]["invalid"], 1)
            log.path.write_text(log.path.read_text().splitlines()[0])
            with self.assertRaises(ValueError):
                inspect(log.path)


class EncoderTests(unittest.TestCase):
    def test_bench_scope_reference_and_dropout(self):
        from axle_scope import inspect as scope

        def trial(file, mode):
            with file.open("w", newline="") as f:
                w = csv.writer(f)
                w.writerow(["us", "index_V", "collector_V", "gpio_V"])
                for i in range(4150):
                    if i == 250 and mode == "gap":
                        continue
                    value = 3.28 if i % 100 < 50 else 0.31
                    idx = 3.3 if 20 <= i % 2000 < 30 else 0
                    w.writerow(
                        [
                            i * 10,
                            idx,
                            1.6 if mode == "weak" and 300 <= i < 350 else value,
                            0.31 if mode == "lost" and 300 <= i < 350 else value,
                        ]
                    )
            return scope(file)

        with tempfile.TemporaryDirectory() as folder:
            file = Path(folder) / "trace.csv"
            result = trial(file, "valid")
            self.assertEqual(result["flags"], [])
            self.assertFalse(result["qualified"])
            self.assertEqual([r["rises"] for r in result["turns"]], [20, 20])
            self.assertIn("sample gap", trial(file, "gap")["flags"])
            self.assertIn("collector swing", trial(file, "weak")["flags"])
            self.assertIn("pulse count", trial(file, "lost")["flags"])
            file.write_text("us,index_V,collector_V,gpio_V\\n1,0,0,0\\n1,3,3,3\\n")
            with self.assertRaises(ValueError):
                scope(file)

    def test_slot_crossings_and_wrap(self):
        import optics
        from axle import SLOTS

        encoder = optics.Encoder()
        for angle, want in [(math.tau, 20), (0, 40), (-math.tau, 60), (math.tau, 100)]:
            encoder.advance(angle)
            self.assertEqual(encoder.count, want)
        old = optics.Encoder(10.3, 9.6)
        old.advance(math.tau)
        self.assertEqual(old.count, 0)
        encoder.count = 0xFFFFFFFF
        encoder.advance(math.tau + math.tau / SLOTS)
        self.assertEqual(encoder.count, 0)
        encoder.advance(math.tau * 10, False)
        self.assertEqual(encoder.count, 0)

    def test_reverse_hysteresis(self):
        import optics

        e = optics.Encoder()
        lo, hi = e.limits
        for a in (hi + 0.001, (lo + hi) / 2, hi + 0.001):
            e.advance(a)
        self.assertEqual(e.count, 1)
        e.advance(lo - 0.001)
        e.advance(hi + 0.001)
        self.assertEqual(e.count, 2)
        # Independently sample a random path at high resolution, including reversals.
        slow = optics.Encoder()
        e = optics.Encoder()
        previous = 0.0
        for target in np.random.default_rng(89).uniform(-4, 4, 120):
            for x in np.linspace(previous, target, 1201)[1:]:
                delta = abs(math.remainder(x, optics.PITCH))
                if slow.high and delta < lo:
                    slow.high = False
                elif not slow.high and delta > hi:
                    slow.high = True
                    slow.count += 1
            e.advance(target)
            self.assertEqual((e.high, e.count), (slow.high, slow.count))
            previous = target

    def test_masked_shutter_and_circuit(self):
        import optical_study as opt

        report = study("encoder")
        self.assertEqual(report["board"], opt.electrical())
        self.assertEqual(report["motion"], opt.motion())
        self.assertEqual(report["board"]["pads"], 28)
        self.assertLess(report["low_V"], 0.7)
        self.assertGreater(report["high_V"], 2.4)
        self.assertLess(report["error_us"], 250)
        with (OUT / "encoder-scope.csv").open() as f:
            samples = np.loadtxt(f, delimiter=",", skiprows=1)
        np.testing.assert_allclose(report["rows"], samples)
        self.assertEqual(np.count_nonzero(np.diff((samples[:, 3] > 1.65).astype(int)) > 0), 3)
        # No ideal direction from a single optical fork.
        self.assertTrue(all(report["motion"]["revised"]["ticks"]))
        self.assertEqual(report["motion"]["lead_open"]["ticks"][0], 0)
        self.assertEqual(report["motion"]["original"]["state"], "stall")

    def test_holdout_records(self):
        from scipy.stats import beta

        report = study("encoder")
        with (OUT / "axle-fit.csv").open() as f:
            rows = list(csv.DictReader(f))
        for mode, case in report["holdout"].items():
            group = [r for r in rows if r["route"] == mode]
            self.assertEqual({int(r["seed"]) for r in group}, set(range(204000, 204320)))
            self.assertEqual(len(group), 320)
            k = sum(int(r["prior"]) * int(r["four_forks"]) for r in group)
            self.assertEqual(k, case["combined"])
            if k:
                self.assertAlmostEqual(case["lower"], beta.ppf(0.05, k, 321 - k))
        self.assertEqual(report["holdout"]["sunlight"]["combined"], 0)
        self.assertGreater(report["holdout"]["masked"]["lower"], 0.9)
        self.assertGreater(report["holdout"]["narrow"]["combined"] / 320, 0.90)
        self.assertLess(report["holdout"]["narrow"]["lower"], 0.90)
        self.assertEqual(len(report["trials"]), 320)
        self.assertEqual(
            sum(r[3] for r in report["trials"]), report["holdout"]["masked"]["combined"]
        )

    def test_light_stress_and_margin(self):
        report = study("encoder")
        with (OUT / "encoder-light.csv").open() as f:
            samples = np.loadtxt(f, delimiter=",", skiprows=1)
        np.testing.assert_allclose(report["light"], samples)
        for col, key, high, edges, margin in [
            (1, "E_30", 1.8853, 0, False),
            (3, "F_30", 2.698, 3, True),
            (5, "F_50", 2.298, 3, False),
            (7, "F_80", 1.698, 0, False),
        ]:
            case = report["ambient"][key]
            self.assertEqual(case["margin"], margin)
            self.assertAlmostEqual(samples[:, col].max(), high, places=4)
            rises = np.diff((samples[:, col + 1] > 1.65).astype(int)) > 0
            self.assertEqual(int(rises.sum()), edges)
            self.assertEqual(case["edges"], edges)

    def test_axle_first_article(self):
        from axle_inspect import FIELDS, WHEELS, inspect

        template = ROOT / "bench/axle-template.csv"
        with template.open() as f:
            self.assertEqual(next(csv.reader(f)), FIELDS)
        with self.assertRaises(ValueError):
            inspect(template)
        with tempfile.TemporaryDirectory() as folder:
            file = Path(folder) / "sample.csv"

            def fixture(**change):
                with file.open("w", newline="") as f:
                    writer = csv.DictWriter(f, FIELDS)
                    writer.writeheader()
                    for wheel in WHEELS:
                        row = dict(
                            zip(
                                FIELDS,
                                [
                                    "synthetic",
                                    wheel,
                                    "fixture",
                                    2.45,
                                    0.32,
                                    5.15,
                                    4.8,
                                    9.25,
                                    9.25,
                                    6.67,
                                    0.95,
                                    0.83,
                                    2.85,
                                    1.8,
                                    2.85,
                                    1.8,
                                    0.004,
                                ],
                                strict=True,
                            )
                        )
                        if wheel == "RL":
                            row.update(change)
                        writer.writerow(row)
                return inspect(file)

            result = fixture()
            self.assertFalse(result["qualified"])
            self.assertTrue(result["geometry_pass"])
            self.assertEqual(result["wheels"]["FL"]["conservative_mm"]["floor"], 0.688)
            r = fixture(depth_mm=4.21)
            self.assertFalse(r["geometry_pass"])
            self.assertEqual(r["wheels"]["RL"]["flags"], ["floor"])
            for change, flag in [
                ({"tip_axis_mm": 5.55}, "rim_shadow"),
                ({"tip_axis_mm": 4.7}, "root_shadow"),
                ({"width_2_mm": 1.84}, "foil 2 width"),
                ({"tool_recess_mm": 0.313}, "tool recess"),
                ({"side_min_mm": 0.102}, "side"),
                ({"boss_min_mm": 0.04}, "boss"),
            ]:
                self.assertIn(flag, fixture(**change)["wheels"]["RL"]["flags"])
            for error in [
                {"wheel": "FR"},
                {"unit": "other"},
                {"depth_mm": "NaN"},
                {"error_bound_mm": 0},
                {"rim_min_mm": 9.28},
                {"record": ""},
            ]:
                with self.assertRaises(ValueError):
                    fixture(**error)

    def test_axle_gauge_and_foil(self):
        from xml.etree import ElementTree
        import cadquery as cq
        import axle as g
        import gauge

        ElementTree.parse(ROOT / "fabrication/gauge.svg")
        self.assertEqual(gauge.check(), study("gauge"))
        self.assertAlmostEqual(g.GAUGE, 2.45)
        self.assertAlmostEqual(g.READ_RADIUS, 8.0)
        stock = cq.importers.importStep(str(ROOT / "fabrication/parts/D052_Aperture_foil.step"))
        box = stock.val().BoundingBox()
        self.assertAlmostEqual(box.xlen, 5.92)
        hole = stock.faces(">Y").val().innerWires()[0].BoundingBox()
        self.assertAlmostEqual(hole.xlen, 1.8)
        self.assertAlmostEqual(box.xmax - hole.center.x, 3.17)
        self.assertAlmostEqual(hole.zlen, 1.4)
        import ezdxf

        profile = ezdxf.readfile(ROOT / "fabrication/parts/D052_Aperture_foil.dxf").modelspace()
        arcs = sorted(item.dxf.radius for item in profile if item.dxftype() == "ARC")
        np.testing.assert_allclose(arcs, [0.08] * 4 + [0.12] * 4)
        # The projected tangential detector strip lies between the corner arcs.
        self.assertGreater(1.40 - 0.03 - 2 * max(arcs), 0.50)
        for name, part, _, (x, _, _) in gauge.axle_cad.pcba():
            if name == "Aperture foil":
                edge = g.FACE + x + part.val().BoundingBox().xmax
                self.assertAlmostEqual(edge - g.TIP, 0.32)
                self.assertAlmostEqual(g.MOTOR_X - edge + 3.17, 8.0)

    def test_combined_light_gates(self):
        from scipy.stats import beta
        import pickup
        from collections import defaultdict

        report = study("pickup")
        rows = defaultdict(dict)
        with (OUT / "pickup-screen.csv").open() as f:
            for r in csv.DictReader(f):
                ok = float(r["min_clearance_mm"]) > 0.1 and float(r["min_margin_V"]) > 0
                self.assertEqual(ok, bool(int(r["optical_gate"])))
                rows[int(r["seed"])][r["case"]] = ok
        self.assertEqual(len(rows), 320)
        prior = {}
        for stem in ("pickup-broad", "pickup-narrow"):
            with (OUT / (stem + ".csv")).open() as f:
                motion = list(csv.DictReader(f))
            for m, a in zip(motion, pickup.bases(stem + "-acm"), strict=True):
                seed = int(m["seed"])
                self.assertEqual(int(a["seed"]), seed)
                self.assertEqual(a["mission"], m["status"])
                prior[seed] = prior.get(seed, True) and bool(int(a["passed"]))
        flags = []
        for seed, both, old, pull, extra, ok in report["charts"]:
            self.assertEqual(prior[seed], both)
            cases = rows[seed]
            self.assertEqual(len(cases), 8)
            self.assertEqual(ok, both and all(cases["F_" + case] for case in pickup.CASES[:-1]))
            self.assertFalse(extra or old)
            self.assertEqual(pull, both and cases["pull_only_bright"])
            flags.append(ok)
        k = sum(flags)
        self.assertEqual(k, report["passed"])
        self.assertAlmostEqual(report["lower"], beta.ppf(0.05, k, len(flags) - k + 1))
        with (OUT / "pickup-gaps.csv").open() as f:
            samples = np.loadtxt(f, delimiter=",", skiprows=1)
        for i, key in enumerate(["floor", "side", "boss"]):
            values = samples[:, 2 + i].reshape((320, 4))
            self.assertAlmostEqual(report["gaps"][key]["minimum_mm"], values.min())
            self.assertEqual(
                report["gaps"][key]["builds_below_limit"], int((values.min(axis=1) <= 0.1).sum())
            )
        self.assertGreater(report["lower"], 0.9)
        self.assertLess(k, 320)
        self.assertGreater(k, report["cases"]["pull_only_bright"]["passed"])

    def test_limits_in_loaded_controller(self):
        for light, expected in [(30, "armed"), (80, "stall")]:
            r = Rig()
            r.set_stray(light)
            r.arm()
            r.axes[0] = 1
            for i in range(100):
                r.step()
                if not r.armed:
                    break
            self.assertEqual(r.state()["trip"], expected)
            self.assertEqual(bool(r.ticks.min()), light == 30)
            before = r.ticks.copy()
            r.set_stray(0)
            np.testing.assert_array_equal(before, r.ticks)
            if light == 80:
                self.assertEqual(r.now, 390)

    def test_axle_fastener_registration(self):
        from xml.etree import ElementTree
        from axle import KEEL, FLOOR, DISK, READ_RADIUS, ROOT_RADIUS, WINDOW

        self.assertGreater(FLOOR - DISK, 0.6)
        self.assertAlmostEqual(DISK - READ_RADIUS - WINDOW / 2, 0.35)
        self.assertAlmostEqual(READ_RADIUS - WINDOW / 2 - ROOT_RADIUS - 0.27, 0.43)
        ElementTree.parse(ROOT / "fabrication/axle.svg")
        with (ROOT / "exports/axle-fasteners.csv").open() as f:
            rows = list(csv.DictReader(f))
        self.assertEqual(len(rows), 8)
        with (ROOT / "fabrication/deck-holes.csv").open() as f:
            actual = {
                (float(r["x_mm"]), float(r["y_mm"]))
                for r in csv.DictReader(f)
                if float(r["diameter_mm"]) == 2.6
            }
        self.assertEqual(actual, set(KEEL))
        data = ASSETS["/assembly.bin"].read_bytes()
        (n,) = struct.unpack_from("<I", data)
        parts = json.loads(data[4 : 4 + n])
        tips = [p["pos"] for p in parts if p["name"].startswith("M2x8 ")]
        self.assertEqual(len(tips), len(rows))
        for row in rows:
            seat, tip = (
                [float(row[key + "_" + axis]) for axis in "xyz"] for key in ["seat", "tip"]
            )
            self.assertAlmostEqual(math.dist(seat, tip), 8)
            self.assertLess(min(math.dist(t, tip) for t in tips), 1e-6)
            self.assertAlmostEqual(float(row["grip"]) + float(row["engagement"]), 8)
            self.assertGreater(float(row["thread_depth"]) - float(row["engagement"]), 0.75)
        self.assertEqual(sum(p["name"].startswith("Aperture foil ") for p in parts), 8)


class WheelTests(unittest.TestCase):
    def test_envelope_and_inertia(self):
        import mecanum as g
        from design import MASS
        from wheel_study import envelope

        info = study("wheel")
        e = envelope()
        self.assertEqual(e["stations"], info["contact"]["stations"])
        self.assertLess(e["profile_error_um"], 0.01)
        self.assertGreater(e["old_profile_error_um"], 100)
        self.assertLess(e["stations"]["11"]["max_dip_um"], 16)
        self.assertLess(e["stations"]["21"]["max_dip_um"], 4)
        m = Rig().m
        self.assertAlmostEqual(m.body_mass.sum(), MASS)
        for label in g.LABELS:
            # Total rotating assembly, including the shaft and nine rollers.
            self.assertAlmostEqual(
                m.body(label).subtreemass[0] * 1000, info["mass"]["assembly_g"], 3
            )
            self.assertEqual(len(m.joint(label + "_lash").range), 2)
            np.testing.assert_allclose(m.joint(label + "_lash").range, [-g.PLAY, g.PLAY])

    def test_adapter_first_contact(self):
        import mecanum as g
        import mecanum_cad as cad
        from wheel_study import mounting

        self.assertEqual(mounting(), study("wheel")["mount"])
        self.assertAlmostEqual(cad.adapter().val().BoundingBox().zlen, g.LENGTH, 4)
        screw, boss = cad.screw().val(), cad.receiver().val()
        self.assertTrue(screw.isValid() and boss.isValid())
        self.assertLess(screw.intersect(boss).Volume(), 1e-6)
        self.assertGreater(screw.translate((0, 0, 0.2)).intersect(boss).Volume(), 1e-3)
        check = study("clearance")
        self.assertEqual(check["parts"], check["checked_solids"])
        self.assertEqual(check["wheel_screws"], 4 * g.SCREWS)
        self.assertEqual(check["parts"], study("coverage")["model_instances"])

    def test_rotary_sweep(self):
        import mecanum as g

        sweep = study("wheel")["sweep"]
        self.assertGreaterEqual(sweep["radius_mm"], g.R + 0.16)
        self.assertEqual(sweep["width_mm"], 30.62)
        self.assertEqual(set(sweep["stations"]), set(g.LABELS))
        for station in sweep["stations"].values():
            gap, name = station["nearest"][0]
            self.assertTrue(name.startswith("TT tie"))
            self.assertAlmostEqual(gap, 3.19, places=3)
            self.assertGreater(station["candidates"], 0)

    def test_fork_selection_before_assembly(self):
        from fork_fit import bench, select

        self.assertIsNone(select([4.50, 4.6, 4.9, 5, 5.1]))
        self.assertIsNone(select([4.45, 4.6, 4.9, 5, 4.49]))
        self.assertEqual(select([4.5, 4.49, 4.41, 4.48, 4.6]), 2)
        template = ROOT / "bench/fork-template.csv"
        with self.assertRaises(ValueError):
            bench(template)
        with tempfile.TemporaryDirectory() as folder:
            with template.open() as src:
                rows = list(csv.reader(src))
            path = Path(folder) / "inventory.csv"

            def write():
                with path.open("w", newline="") as f:
                    csv.writer(f).writerows(rows)

            for i, row in enumerate(rows[1:]):
                row[:] = ["X", row[1], "fork" + str(i), 4.25 if i == 1 else 4.80, 0.02, "raw.csv"]
            write()
            fixture = bench(path)
            self.assertEqual(fixture["unused"], "fork1")
            self.assertEqual(fixture["install"]["FR"], "fork4")
            self.assertFalse(fixture["below_target"])
            for col, bad in [(0, "Y"), (1, "FR"), (2, "fork1"), (3, "nan"), (4, "0.021"), (5, "")]:
                old = rows[1][col]
                rows[1][col] = bad
                write()
                with self.assertRaises(ValueError):
                    bench(path)
                rows[1][col] = old

    def test_depth_selected_population(self):
        import fork_fit, pickup
        from scipy.stats import beta

        d = study("sorted")
        self.assertEqual((d["start"], d["stream"], d["n"]), (420000, 830077, 320))
        self.assertGreater(d["start"], study("drive")["start"] + pickup.N)
        rows, metrics = fork_fit.paired(d["stream"], d["start"])
        self.assertEqual(metrics, study("fork-selection")["cohorts"][-1])
        self.assertEqual(
            metrics["selected"] - metrics["original"], metrics["gained"] - metrics["lost"]
        )
        self.assertGreater(metrics["selected"], metrics["original"])
        sets = []
        for name in ("sorted-broad-acm", "sorted-narrow-acm"):
            records = pickup.bases(name)
            sets.append({int(r["seed"]) for r in records if r["passed"] == "1"})
        passed = sets[0] & sets[1] & {row[0] for row in rows if row[-1]}
        with (OUT / "sorted-joint.csv").open() as f:
            joint = list(csv.DictReader(f))
        self.assertEqual(passed, {int(r["seed"]) for r in joint if r["joint"] == "1"})
        self.assertEqual(len(passed), d["passed"])
        self.assertAlmostEqual(d["lower"], beta.ppf(0.05, len(passed), 321 - len(passed)))
        self.assertEqual(d["cases"]["F_excess"]["passed"], 0)
        with (ROOT / "sourcing/buy.csv").open() as f:
            buy = {r["id"]: r for r in csv.DictReader(f)}
        self.assertEqual(buy["B04"]["quantity"], "5")
        self.assertEqual(buy["B04"]["part_no"], "ITR9608-F")

    def test_wrong_handed_rollers(self):
        from regulated import Supply
        from wheel_drive import Drive, Wheel

        def traverse(reverse):
            r = Rig(drive=Drive(tuple(Wheel(reverse=i < reverse) for i in range(4))))
            r.drive_supply = Supply(5, "installed")
            r.arm()
            r.axes = [0, 1, 0, 0, 0]
            for _ in range(90):
                r.step()
            s = r.state()
            np.testing.assert_allclose(
                np.subtract(s["hubs"], s["shafts"]), np.radians(s["play_deg"])
            )
            return r.pose()[1], s

        distance, s = traverse(0)
        self.assertGreater(distance, 0.15)
        self.assertTrue(all(3.8 < abs(x) < 4.1 for x in s["play_deg"]))
        self.assertGreater(min(s["ticks"]), 14)
        self.assertLess(traverse(4)[0], -0.15)
        self.assertLess(traverse(1)[0], 0.075)

    def test_lateral_cap(self):
        for reserve, y, x, yaw, limit in [
            (0, 1, 0, 0, 0.59),
            (0.16, -1, 0, 0, 0.75),
            (0.8, 1, 0, 0, 0.75),
            (0.16, 0, 1, 0, 0.59),
            (0.16, 0, 0, -1, 0.59),
            (0.16, 0.9, 0.1, 0.3, 0.67),
        ]:
            c = Controller()
            c.strafe(reserve)
            self.assertTrue(c.send(0, 1))
            for t in range(10, 250, 10):
                self.assertTrue(c.send(t, 2, (x, y, yaw, 0, 0)))
                out = c.tick(t)
            np.testing.assert_allclose(out[:4], limit * base.mix(x, y, yaw), atol=2e-6)

    def test_drive_population(self):
        from scipy.stats import beta
        import pickup

        d = study("drive")
        self.assertEqual((d["start"], d["stream"], d["n"]), (340000, 610031, 320))
        self.assertGreater(d["start"], pickup.START + pickup.N)
        with (OUT / "drive-joint.csv").open() as f:
            rows = list(csv.DictReader(f))
        with (OUT / "drive-screen.csv").open() as f:
            tests = {(r["seed"], r["case"]): r["combined"] == "1" for r in csv.DictReader(f)}
        self.assertEqual(len(rows), d["n"])
        for i, row in enumerate(rows):
            self.assertEqual(int(row["seed"]), d["start"] + i)
            self.assertEqual(
                row["joint"] == "1",
                all(tests[row["seed"], "F_" + case] for case in pickup.CASES[:-1]),
            )
            self.assertEqual(row["joint"] == "0", bool(row["failures"]))
        k = sum(int(r["joint"]) for r in rows)
        self.assertEqual(d["passed"], k)
        self.assertAlmostEqual(d["lower"], beta.ppf(0.05, k, len(rows) - k + 1))
        self.assertEqual(d["cases"]["F_excess"]["passed"], 0)
        t = study("traction")["profiles"]
        self.assertGreater(t["high"]["outcomes"]["ok"], t["lash"]["outcomes"]["ok"])
        # Counts alone concealed opposite flips. Track the actual changed
        # seeds and require individual convergence on the two finer grids.
        self.assertEqual(study("traction")["disagreements"],[260035,260042])
        records={}
        with (OUT / "wheel-resolution.csv").open() as f:
            for row in csv.DictReader(f):
                records.setdefault(row['stations'],{})[row['seed']]=row['status']
        self.assertEqual(len(records['31']),64)
        self.assertEqual(records['31'],records['41'])
        self.assertEqual(sum(x=='ok' for x in records['41'].values()),62)
        convergence=study('wheel-resolution')
        self.assertEqual(convergence['passes'],[63,63,62,62])
        self.assertEqual(convergence['all_pass'],61)


class EngineeringTests(unittest.TestCase):
    def test_forward_guard_and_recovery(self):
        r = Rig()
        self.assertAlmostEqual(r.sonar(), 0.633, places=4)
        r.arm()
        r.axes[0] = 1
        for _ in range(250):
            r.step()
        self.assertFalse(r.collision)
        self.assertEqual(r.ctrl.state, 10)
        self.assertGreater(r.range, 0.055)
        self.assertTrue(r.arm())
        r.axes[0] = -1
        x = r.pose()[0]
        for _ in range(50):
            r.step()
        self.assertLess(r.pose()[0], x - 0.04)

    def test_collision_positive_control(self):
        self.assertIn("contact", course(107, coast=True)[-1])
        self.assertEqual(course(107)[-1], "ok")

    def test_stalled_motion(self):
        r = Rig()
        r.jammed = True
        r.arm()
        r.axes[0] = 1
        for _ in range(55):
            r.step()
        self.assertEqual(r.ctrl.state, 8)

    def test_accessory_load_inhibits_on_timeout(self):
        r = Rig()
        r.arm()
        r.axes = [0, 0, 0, 0.7, 0.8]
        r.step()
        self.assertGreater(r.amps, 1.0)
        r.signal = False
        for _ in range(20):
            r.step()
        self.assertEqual(r.ctrl.state, 2)
        self.assertAlmostEqual(r.amps, 0.48)

    def test_opening_guard_and_paired_data(self):
        c = Controller()
        self.assertTrue(c.send(0, 1))

        def move(ms, grip=0):
            self.assertTrue(c.send(ms, 2, (0, 0, 0, 0, grip)))
            c.tick(ms)
            return c.jaw_width(True)

        self.assertEqual(move(10), -32)
        for ms in range(20, 520, 10):
            move(ms, 0.96)
        trace = [move(ms) for ms in range(520, 1250, 10)]
        self.assertEqual(min(trace), -88)
        self.assertEqual(trace[-1], -32)
        for ms in range(1250, 1750, 10):
            move(ms, 0.96)
        self.assertLess(min(move(ms) for ms in range(1750, 2160, 10)), -32)
        c.tick(2160, flags=6)
        self.assertEqual(c.jaw_width(True), -32)
        pair = study("opening")
        self.assertLess(pair["max_open_deg"], abs(study("service")["jaw_range_deg"][0]))
        self.assertEqual(pair["lost"], [])
        with (OUT / "opening.csv").open() as stream:
            rows = list(csv.DictReader(stream))
        self.assertEqual(len(rows), pair["n"])
        self.assertEqual(sum(int(row["wide_release"]) for row in rows), pair["wide"])
        self.assertEqual(
            [int(r["seed"]) for r in rows if r["base_release"] == "0" and r["wide_release"] == "1"],
            pair["recovered"],
        )

    def test_carrier_loading(self):
        plate = study("fea")["carrier"]
        self.assertAlmostEqual(plate["applied_N"], plate["reaction_sum_N"], places=6)
        self.assertLess(plate["deflection_mm"], 0.05)
        self.assertAlmostEqual(plate["mass_kg"] * 1000, 11.54, delta=0.03)
        self.assertLess(abs(plate["cases"][-2]["deflection_mm"] / plate["deflection_mm"] - 1), 0.03)

    def test_rear_power_assembly(self):
        from cassette import wires, copper
        from regulated import Supply

        self.assertEqual(len(wires()), 12)
        self.assertLess(study("cassette")["finished_80_with_branches_ohm"], 0.042)
        self.assertFalse(study("wire-fit")["clearance_below_0_02_mm"])
        self.assertGreater(study("cassette")["minimum_bend_mm"], study("cassette")["required_mm"])
        for report in study("converter-witness"):
            self.assertEqual(report["verified_bores"], 9)
            self.assertGreaterEqual(report["gap_to_base_mm"], 2.8)
            self.assertEqual(max(report["interference_mm3"]), 0)
        self.assertAlmostEqual(
            Supply(5, "installed").resistance - Supply(5, "hot").resistance, copper(80) + 0.02
        )
        with (ROOT / "exports/converter-fasteners.csv").open() as stream:
            axes = list(csv.DictReader(stream))
        self.assertEqual(len(axes), 6)
        for row in axes:
            self.assertAlmostEqual(float(row["global_x"]) + 120, float(row["D048_x_from_left"]))
            self.assertGreater(float(row["tip_clearance"]), 1)
        with (ROOT / "electronics/power-pins.csv").open() as stream:
            pads = list(csv.DictReader(stream))
        for wire in wires():
            [pin] = [
                r for r in pads if r["station"] == wire["station"] and int(r["pad"]) == wire["pad"]
            ]
            self.assertAlmostEqual(wire["points"][0][0], float(pin["x"]))
            self.assertAlmostEqual(wire["points"][0][1], float(pin["y"]) + 0.701)
        self.assertEqual(study("clearance")["converter_screws"], 6)

    def test_slow_decay_and_regeneration(self):
        from regulated import Supply, slow, hot_bridge

        for model in (slow, hot_bridge):
            a, b, c = model(0.55, 5, 3.3)
            np.testing.assert_allclose(model(-0.55, -5, 3.3), [-a, b, c])
            self.assertGreater(c, a)
            self.assertGreater(b, 0)
            self.assertEqual(model(0, 99, 5), (0, 0, 0))
        self.assertAlmostEqual(slow(0.55, 5, 3.3)[0], (0.55 * 3.3 - 5 * 0.205) / 4.36)
        self.assertLess(hot_bridge(0.55, 5, 3.3)[0], slow(0.55, 5, 3.3)[0])
        source = Supply(493, "low")
        before = source.vm
        self.assertAlmostEqual(source.draw(7.5, -0.25, 0.001), 0.0, delta=1e-12)
        self.assertAlmostEqual((source.vm - before) * source.cap, 0.00025)
        self.assertGreater(source.draw(7.5, 0.85, 0.001), 0.0)

    def test_motor_supply_campaign(self):
        from scipy.stats import beta
        from collections import Counter

        def read(name):
            with (OUT / (name + ".csv")).open() as f:
                return list(csv.DictReader(f))

        cases = read("regulated")
        control = read("acceptance")
        self.assertEqual(len(cases), 720)
        for mode, result in study("regulated").items():
            rows = [r for r in cases if r["mode"] == mode]
            self.assertEqual(len(rows), result["n"])
            self.assertEqual(
                [(r["seed"], r["pair"]) for r in rows],
                [(r["seed"], r["pair_number"]) for r in control],
            )
            self.assertEqual(Counter(r["status"] for r in rows), result["status"])
            self.assertEqual(result["status"]["ok"], result["passed"])
        for tag, mode in (
            ("motor-holdout", "low"),
            ("motor-hot", "hot"),
            ("motor-installed", "installed"),
            ("motor-wide", "wide"),
        ):
            rows, result = read(tag), study(tag)
            self.assertEqual(len(rows), 320)
            self.assertEqual(
                [int(r["seed"]) for r in rows],
                list(range(result["first_seed"], result["first_seed"] + 320)),
            )
            self.assertTrue(all(r["mode"] == mode for r in rows))
            self.assertEqual(Counter(r["status"] for r in rows), result["status"])
            self.assertEqual(sum(r["pair"] != "1" for r in rows), result["replacement_attempts"])
            for key in ("first_pair", "one_spare"):
                k = sum(
                    r["status"] == "ok" and (key == "one_spare" or r["pair"] == "1") for r in rows
                )
                self.assertEqual(k, result[key]["passed"])
                self.assertAlmostEqual(beta.ppf(0.05, k, len(rows) - k + 1), result[key]["lower"])
            self.assertGreater(result["one_spare"]["lower"], 0.9)
            for r in rows:
                if r["status"] == "ok":
                    self.assertEqual(r["chassis_fit"], "1")
                    self.assertGreaterEqual(float(r["min_vm_V"]), 3)
                    self.assertLess(float(r["peak_out_A"]), 2.5)
                    self.assertGreaterEqual(float(r["forward_m"]), 0.10)
                    self.assertGreaterEqual(float(r["strafe_m"]), 0.075)
                    self.assertLess(abs(float(r["loss_dz_mm"])), 5)

    def test_motor_terminal_transients(self):
        from regulated import slow

        s = study("vm-scope")
        m = s["metrics"]
        self.assertGreater(m["pack"]["drive_max_V"], 6)
        self.assertLess(m["fast"]["recirculation_min_V"], -6)
        self.assertGreater(m["slow"]["recirculation_min_V"], -1)
        self.assertLess(m["slow"]["cutoff_min_V"], -6)
        self.assertGreater(m["low"]["cutoff_min_V"], -6)
        self.assertAlmostEqual(m["low"]["peak_coil_A"], slow(DUTY, 0, 3.432)[2], delta=0.02)
        values = np.array(s["rows"])
        self.assertTrue(np.all(np.diff(values[:, 0]) > 0))
        self.assertTrue((values[values[:, 0] > 1326, -1] == 0).all())
        self.assertLess(np.abs(values[:, 11]).max(), 6)
        self.assertNotEqual(study("firmware")["sha256"], study("firmware-3v3")["sha256"])

    def test_bridge_symmetry(self):
        a, b, c = winding(DUTY, 4, 7.4)
        np.testing.assert_allclose(winding(-DUTY, -4, 7.4), [-a, b, c])
        self.assertGreater(c, a)
        self.assertEqual(winding(0, 3, 7.4), (0, 0, 0))

    def test_plate_and_finger(self):
        d = deck(3, 3)
        t = deck(3, 1.5)
        self.assertGreater(t["deflection_mm"], d["deflection_mm"] * 4)
        j = finger(3)
        self.assertLess(abs(j["tip_mm"] / j["beam_mm"] - 1), 0.08)
        last = study("fea")["cases"][-2:]
        for name in ("deflection_mm", "peak_MPa"):
            self.assertLess(abs(last[0][name] / last[1][name] - 1), 0.10)

    def test_machine_limits(self):
        self.assertEqual(parity()["connected_pads"], 82)
        screen = study("clearance")
        self.assertFalse(screen["clashes"])
        self.assertEqual(screen["screws"], ASSEMBLY_SCREWS)
        self.assertEqual(screen["screws"], 76)
        self.assertGreaterEqual(screen["min_engagement_mm"], 4)
        self.assertGreater(screen["min_bottom_margin_mm"], 1)
        service = study("service")
        self.assertFalse(service["intersections"])
        self.assertEqual(len(service["thread_common_mm3"]), 6)
        self.assertTrue(all(v[-1] < 1e-4 for v in service["thread_common_mm3"]))
        with (ROOT / "electronics/cut-list.csv").open() as f:
            rows = list(csv.DictReader(f))
        self.assertGreaterEqual(float(next(r["radius_mm"] for r in rows if r["id"] == "BLE")), 15)

    def test_permit_geometry(self):
        self.assertEqual(parity(True)["connected_pads"], 32)
        milling = study("permit-isolation")
        self.assertEqual(milling["holes"], 34)
        self.assertGreaterEqual(milling["min_edge_mm"], 0.55)
        self.assertGreaterEqual(milling["residual_mm"], 0.25)
        with (OUT / "permit-routing.csv").open() as stream:
            old, current = list(csv.DictReader(stream))
        self.assertEqual(float(current["nominal_mm"]), milling["min_copper_gap_mm"])
        self.assertLess(int(old["passed"]), int(current["passed"]))
        self.assertGreater(float(current["p01_mm"]), 0.08)
        names = {line["name"] for line in study("loom")}
        self.assertTrue({"SLEEP-A", "SLEEP-B", "OE", "PERMIT"}.issubset(names))

    def test_permit_truth_and_miswire(self):
        pins, _ = wiring()
        rows = logic(pins)
        self.assertEqual(rows, study("permit")["truth"])
        self.assertEqual(len({tuple(r[:3]) for r in rows}), 8)
        self.assertEqual([r[:3] for r in rows if r[-1] == 0], [[1, 1, 0]])
        pins["U1", 2] = "ENABLE"  # bypass the contact as a negative control
        with self.assertRaises(AssertionError):
            logic(pins)

    def test_permit_faults(self):
        result = study("permit")
        states = {r[0]: r[2:4] for r in result["samples"]}
        for key in ("reset", "open contact", "contact restored", "open enable"):
            self.assertEqual(states[key], [0, 0])
        # Two deliberately exposed limits of the combinational circuit.
        self.assertEqual(states["enable restored"], [1, 1])
        self.assertEqual(states["open sleep"], [0, 1])
        self.assertLess(result["opencircuit_max_V"], 0.5)
        self.assertLess(result["drive_max_mA"], 8.0)

    def test_permit_waveforms(self):
        result = study("permit")
        for i, edge in enumerate(result["edges"]):
            a = np.asarray(edge)
            self.assertTrue(np.all(np.diff(a[:, 0]) > 0))
            self.assertGreater(a[0, 5], 2.5)
            self.assertLess(a[-1, 5], 0.5)
            self.assertLess(a[0, 6], 0.9)
            if i == 2:
                self.assertLess(a[-1, 6], 0.9)
                self.assertGreater(a[-1, 4], 2.5)
            else:
                self.assertGreater(a[-1, 6], 2.6)
                self.assertLess(a[-1, 4], 0.5)

    def test_spice_and_power(self):
        data = study("spice")
        b = data["buffered"]
        self.assertGreater(b["min_bus"], 6.4)
        self.assertLess(data["unbuffered"]["min_bus"], 6.4)
        self.assertLess(b["rise_ns"], 1000)
        self.assertLess(b["max_echo"], 3.3)
        self.assertLess(b["stop_tail_ma"], 10)
        power = study("power")
        self.assertEqual(power["blocked"]["reason"], "overheat")
        self.assertEqual(power["overload"]["reason"], "input current")
        self.assertGreater(power["overload"]["high_A"], 4.5)
        self.assertLess(power["overload"]["min_servo_V"], 4.75)
        self.assertLess(power["imbalance"]["seconds"], power["nominal"]["seconds"])

    def test_missions(self):
        seen = set()
        for name in ("holdout", "burst"):
            with (OUT / (name + ".csv")).open() as f:
                rows = list(csv.DictReader(f))
            self.assertGreater(study(name)["lower"], 0.90)
            self.assertEqual(sum(r["status"] == "ok" for r in rows), study(name)["passed"])
            for r in rows:
                self.assertNotIn(r["seed"], seen)
                seen.add(r["seed"])

    def test_loaded_mission(self):
        from mission import trial

        meta = study("mission")
        self.assertGreater(meta["lower"], 0.9)
        with (OUT / "mission.csv").open() as stream:
            rows = list(csv.DictReader(stream))
        self.assertEqual(meta["n"], len(rows))
        self.assertEqual(meta["passed"], sum(r["status"] == "ok" for r in rows))
        self.assertEqual(trial(3500, True)[-1], "ok")
        self.assertIn("fit", trial(3500, False)[-1])

    def test_isolation_and_process(self):
        self.assertGreater(study("isolation")["residual_mm"], 0.20)
        seq = study("build_mc")["drilling"]
        old, new = [r for r in seq if r[0] == 0.08]
        self.assertGreater(new[2], old[2])
        self.assertGreater(new[2] / new[3], 0.90)

    def test_no_echo_blocks_forward_only(self):
        for request, expected in [(1, 10), (-1, 1), (0, 1)]:
            c = Controller()
            c.send(0, 1)
            c.send(10, 2, (request, 0, 0, 0, 0))
            c.tick(10, cm=0)
            self.assertEqual(c.state, expected)

    def test_no_synthetic_evidence(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "units.csv"
            header = "unit,fit,power,control,mission,stop,evidence\n"
            path.write_text(header)
            self.assertIsNone(physical(path)["lower"])
            rows = [f"fixture{k},pass,pass,pass,pass,pass,test{k}\n" for k in range(29)]
            path.write_text(header + "".join(rows[:-1]))
            self.assertFalse(physical(path)["above_target"])
            path.write_text(header + "".join(rows))
            self.assertTrue(physical(path)["above_target"])
            path.write_text(header + "".join(rows).replace("pass", "fail", 1))
            self.assertFalse(physical(path)["above_target"])
            path.write_text(header + rows[1] * 2)
            with self.assertRaises(ValueError):
                physical(path)

    def test_fitted_build_cohort(self):
        from scipy.stats import beta

        with (OUT / "acceptance.csv").open() as f:
            rows = list(csv.DictReader(f))
        data = study("acceptance")
        self.assertEqual(len(rows), data["n"])
        self.assertEqual(len({r["seed"] for r in rows}), data["n"])
        for flag, name in (("passed_one_pair", "first_pair"), ("passed_with_spare", "one_spare")):
            count = sum(int(r[flag]) for r in rows)
            self.assertEqual(count, data[name]["passed"])
            self.assertAlmostEqual(
                beta.ppf(0.05, count, len(rows) - count + 1), data[name]["lower"]
            )
        for r in rows:
            self.assertTrue(85000 <= int(r["seed"]) < 85000 + data["n"])
            self.assertEqual(int(r["passed_with_spare"]), int(r["status"] == "ok"))
            if r["status"] == "ok":
                self.assertLess(abs(float(r["loss_dz_mm"])), 5)
                self.assertLess(float(r["release_dz_mm"]), -25)
                for key in ("left_mNm", "right_mNm"):
                    self.assertTrue(20 <= float(r[key]) <= 30)

    def test_contact_controls(self):
        from grasp import trial, release

        for kind in ("washer", "trim"):
            result = trial(42004, profile=kind)
            if kind == "washer":
                self.assertEqual(result[-1], "ok")
                self.assertLess(abs(result[16]), 5.0)
            else:
                self.assertLess(result[16], -25)
        self.assertTrue(release(63002)[-1])
        # Preserve the two observed jams as regressions in the data, even
        # if future geometry changes make this release easier.
        with (OUT / "payload-joint.csv").open() as f:
            entries = list(csv.reader(f))[1:]
        summary = study("insert-fit")
        self.assertEqual(sum(int(r[-1]) for r in entries), summary["joint_passed"])
        self.assertEqual(len(entries), summary["joint_n"])
        self.assertGreater(study("grasp")["holdout"]["dropped_after_loss"], 150)
        self.assertEqual(study("grasp")["final"]["dropped_after_loss"], 0)

    def test_thread_cores_and_nut_bores(self):
        import cadquery as cq

        def read(name):
            shapes = (
                cq.importers.importStep(str(ROOT / "exports" / (name + ".step"))).solids().vals()
            )
            self.assertEqual(len(shapes), 1, name)
            self.assertTrue(shapes[0].isValid(), name)
            return shapes[0]

        for part, length, d, pitch in [
            ("M1.6x5", 5, 1.6, 0.35),
            ("M2x4", 4, 2, 0.4),
            ("M2x5", 5, 2, 0.4),
            ("M2x12", 12, 2, 0.4),
            ("M3x6", 6, 3, 0.5),
            ("M3x8", 8, 3, 0.5),
            ("M3x10", 10, 3, 0.5),
            ("M4x25_PH2", 25, 4, 0.7),
        ]:
            shaft = read(part)
            root = d / 2 - 0.025 - 0.61343 * pitch
            self.assertGreater(shaft.Volume(), math.pi * root**2 * length, part)
            for f in (0.03, 0.5, 0.97):
                self.assertTrue(shaft.isInside((root * 0.97, 0, f * length)), part)
        for d, h in [(2, 1.6), (3, 2.4), (4, 3.2)]:
            nut = read(f"M{d}_nut")
            for f in (0.05, 0.5, 0.95):
                self.assertFalse(nut.isInside((0, 0, h * f)))
                self.assertTrue(nut.isInside((d / 2 + 0.5, 0, h * f)))

    def test_acm_features_and_stacks(self):
        from zipfile import ZipFile

        with ZipFile(ASSETS["/ACM-01.FCStd"]) as z:
            tree = z.read("Document.xml")
            for feature in [b"AirThroat", b"AirExit", b"OuterExit", b"HollowDuct"]:
                self.assertIn(feature, tree)
        fc = study("acm-freecad")
        self.assertEqual(fc["width_edit_mm"], [23, 24])
        self.assertEqual(set(fc["solids"]), {"D027", "D029", "D030", "D031", "D032", "D050"})
        with (ROOT / "fabrication/make.csv").open() as f:
            parts = {r["id"]: r for r in csv.DictReader(f)}
        for code, row in fc["solids"].items():
            self.assertLess(abs(row["delta_mm3"]), 0.001)
            self.assertAlmostEqual(float(parts[code]["volume_mm3"]), row["volume_mm3"], places=3)
        with ASSETS["/acm-fasteners.csv"].open() as f:
            rows = list(csv.DictReader(f))
        self.assertEqual(len(rows), 6)
        self.assertEqual(study("service")["slide_egress_mm"], 34)
        for code in ["D030", "D031"]:
            self.assertEqual(int(parts[code]["quantity"]), 0)
        for r in rows:
            self.assertAlmostEqual(
                float(r["length"]), sum(float(r[k]) for k in ("grip", "nut_height", "projection"))
            )
            self.assertGreaterEqual(float(r["projection"]), 1)
        self.assertEqual(study("wire-fit")["blower_leads"], 3)
        with ASSETS["/cut-list.csv"].open() as f:
            tails = [r for r in csv.DictReader(f) if r["id"].startswith("FAN")]
        self.assertEqual(len(tails), 3)
        self.assertTrue(
            all(int(r["rough_cut_mm"]) <= 285 and r["AWG_nominal"] == "26" for r in tails)
        )

    def test_registered_slide_and_temperature_campaign(self):
        from acm_fit import common_bore, peak_temp
        from airflow import point, CP, RHO, CFM
        from power import endurance
        from scipy.stats import beta

        # Equal circular clearance disks. Pairwise overlap is insufficient
        # for a three-plate fastener if the circumradius exceeds clearance.
        triangle = np.array([[0, 0], [1.9, 0], [0.95, 0.95 * math.sqrt(3)]])
        self.assertFalse(common_bore(triangle, [1] * 3))
        self.assertTrue(common_bore(triangle, [1.1] * 3))
        f = point()["delivered"]
        curve, _ = endurance(fitted=True, conductance=1 / 36 + 0.065 * f * RHO * CP * CFM)
        self.assertAlmostEqual(float(peak_temp(f, 0.065, 31.0, 0.9)), float(curve[:1200, 7].max()))
        study_fit = study("acm-fit")
        with (OUT / "motor-wide.csv").open() as file:
            motors = {r["seed"]: r for r in csv.DictReader(file)}
        with (OUT / "acm-fit.csv").open() as file:
            cases = list(csv.DictReader(file))
        self.assertEqual(len(cases), 3 * len(motors))
        for col, route in enumerate(["printed", "bored", "finished"], 2):
            rows = [r for r in cases if r["process"] == route]
            self.assertEqual({r["seed"] for r in rows}, set(motors))
            self.assertEqual([int(r["passed"]) for r in rows], [r[col] for r in study_fit["rows"]])
            for r in rows:
                self.assertEqual(r["mission"], motors[r["seed"]]["status"])
                self.assertEqual("heat" in r["failed_gates"], float(r["hot_C"]) > 67)
                self.assertEqual(r["passed"] == "1", not r["failed_gates"])
            count = sum(int(r["passed"]) for r in rows)
            result = study_fit["routes"][route]
            self.assertEqual(result["passed"], count)
            self.assertAlmostEqual(result["lower"], beta.ppf(0.05, count, len(rows) - count + 1))
        self.assertGreater(study_fit["routes"]["finished"]["lower"], 0.90)
        self.assertLess(study_fit["routes"]["bored"]["lower"], 0.90)

    def test_rf_routing(self):
        from antenna import feed, BEND, RADIUS

        length, line = feed()
        self.assertAlmostEqual(length + 2.69 / 2, 150)
        self.assertGreaterEqual(BEND, 10)
        np.testing.assert_allclose(line[-1], [-119, -6, 67])
        self.assertAlmostEqual(
            np.linalg.norm(np.diff(line, axis=0), axis=1).sum(), length, delta=0.02
        )
        self.assertGreater(study("wire-fit")["rf"]["minimum_mm"], 0.02)
        radio = next(w for w in study("loom") if w["name"] == "RF")
        self.assertEqual(radio["points"], line)
        self.assertEqual(radio["width"], RADIUS)

    def test_acm_air_and_tach(self):
        from airflow import CURVE, point, intersections, tolerances

        report = study("cooling")
        self.assertEqual(tolerances(), report["fit"])
        self.assertGreater(
            report["fit"]["ear"]["5.2"]["passed"], report["fit"]["ear"]["4.5"]["passed"]
        )
        self.assertAlmostEqual(intersections(0)[0][0], 2.85)
        for name, free in [("normal", 1), ("restricted", 0.12)]:
            q = point(free=free)
            self.assertAlmostEqual(q["pa"], np.interp(q["cfm"], *zip(*CURVE)))
            self.assertAlmostEqual(q["cfm"], q["delivered"] + q["leak"])
            self.assertAlmostEqual(q["cfm"], report["cases"][name]["cfm"])
            self.assertEqual(q["fg_Hz"], 150)
        self.assertLess(point(gap=2)["delivered"], point()["delivered"])
        self.assertAlmostEqual(point(gap=0)["leak"], 0)
        cases = report["cases"]
        self.assertEqual(cases["off"]["reason"], "overheat")
        self.assertGreater(cases["restricted"]["hot_C"], cases["normal"]["hot_C"])
        waves = np.array(report["tach"]["rows"])
        self.assertEqual(len(np.flatnonzero(np.diff(waves[:, 1]) < -1)), 5)
        np.testing.assert_allclose(waves[-1, 3:], [3.3, 0.5])
        self.assertLess(report["tach"]["max_mA"], 5)

    def test_live_blower_spin_and_restriction(self):
        r = Rig()
        for _ in range(100):
            r.step()
        self.assertEqual(r.state()["fan_edges"], 150)
        running = r.state()
        r.inlet_obstructed = True
        r.step()
        self.assertLess(r.state()["cfm"], running["cfm"] * 0.5)
        self.assertEqual(r.state()["blower_rpm"], running["blower_rpm"])
        r.fan = False
        for _ in range(200):
            r.step()
        self.assertEqual(r.state()["blower_rpm"], 0)
        self.assertLess(r.amps, running["A"])
        r.fan = True
        r.inlet_obstructed = False
        for _ in range(200):
            r.step()
        self.assertEqual(r.state()["blower_rpm"], 4500)

    def test_model_alignment(self):
        from design import ROLLERS, WHEEL_WIDTH, MOTOR_Y
        import hashlib

        self.assertEqual((ROLLERS, WHEEL_WIDTH, MOTOR_Y), (9, 30.62, 62))
        self.assertEqual(Rig().roll.shape, (4, 9))
        data = ASSETS["/assembly.bin"].read_bytes()
        n = struct.unpack_from("<I", data)[0]
        components = json.loads(data[4 : 4 + n])
        for key, target in (
            ("TT housing", 4),
            ("MG90D spline", 3),
            ("Roller", 36),
            ("Retaining clip", 2),
        ):
            self.assertEqual(sum(p["name"].startswith(key + " ") for p in components), target)
        for key, expected in (
            ("Pack 2S", [38.5, 68, 21.2]),
            ("Blower5015", [51.6, 51.2, 15]),
            ("Sonar board", [1.6, 45.5, 20]),
            ("Keel", [264, 86, 3]),
            ("Local reservoir", [8, 8, 13]),
            ("Bypass 47u", [5, 5, 7]),
            ("22 way", [55.88, 2.54, 8.51]),
            ("ESP32 S3 1U", [62.865, 25.4, 1.6]),
            ("Cable pins", [53.975, 0.635, 11.43]),
        ):
            row = next(p for p in components if p["name"] == key + " 1")
            offset, count = row["span"]
            values = np.frombuffer(
                data, offset=4 + n + offset, count=3 * count, dtype="<f4"
            ).reshape((-1, 3))
            np.testing.assert_allclose(np.ptp(values, axis=0), expected, atol=0.01)
        for name in ("hero", "board", "drive", "power", "cooling", "encoder", "gauge", "interface", "retainer"):
            header = (ROOT / "renders" / (name + ".png")).read_bytes()[:24]
            self.assertEqual(struct.unpack(">II", header[16:24]), (2880, 1920))
            meta = json.loads((ROOT / "renders" / (name + ".json")).read_text())
            self.assertEqual(meta["assembly_sha256"], hashlib.sha256(data).hexdigest())
            if name == "retainer":
                self.assertEqual(meta["section_sha256"], study("axle-stops")["section_sha256"])
            if name == "gauge":
                mesh = json.dumps(study("gauge")["mesh"], sort_keys=True).encode()
                self.assertEqual(meta["tool_sha256"], hashlib.sha256(mesh).hexdigest())

    def test_devkit_drawing_and_stack(self):
        from interfaces import witness

        check = witness()
        self.assertEqual(check, study("devkit-fit"))
        self.assertEqual((check["holes_compared"], check["max_centre_error_mm"]), (44, 0))
        data = ASSETS["/assembly.bin"].read_bytes()
        (n,) = struct.unpack_from("<I", data)
        parts = {p["name"]: p["pos"] for p in json.loads(data[4 : 4 + n])}
        np.testing.assert_allclose(parts["ESP32 S3 1U 1"], [3.1975, 0, 72.65])
        for i in (1, 2):
            self.assertAlmostEqual(parts[f"DevKit strip {i}"][2], 70.11)
            self.assertAlmostEqual(parts[f"DevKit pins {i}"][2], 64.27)
            self.assertAlmostEqual(parts[f"USB {i}"][2], check["board_top_z_mm"])
        for i in (1, 2, 3, 4):
            self.assertAlmostEqual(parts[f"Socket tails {i}"][2], 58.4)

    def test_horn_fastener_schedule(self):
        with ASSETS["/horn-fasteners.csv"].open() as f:
            rows = {r["joint"]: r for r in csv.DictReader(f)}
        self.assertEqual(set(rows), {"camera", "left", "right"})
        for key, row in rows.items():
            n = 4 if key == "camera" else 5
            self.assertAlmostEqual(float(row["seat_z"]) - float(row["tip_z"]), n)
            self.assertAlmostEqual(float(row["grip_mm"]) + float(row["penetration_mm"]), n)
            self.assertAlmostEqual(
                float(row["tip_above_spline_base_mm"]) + float(row["penetration_mm"]), 3.5
            )
            self.assertEqual(float(row["pitch_mm"]), 0.4)
            self.assertTrue(row["status"].startswith("HOLD"))

    def test_sourcing_and_prints(self):
        from fabricate import check_stl, PARTS

        def rows(path):
            with (ROOT / path).open(encoding="utf-8") as f:
                return list(csv.DictReader(f))

        buys = rows("sourcing/buy.csv")
        refs = {r["id"] for r in buys}
        self.assertEqual(len(buys), len(refs))
        for r in buys:
            self.assertTrue(r["part_no"] and r["supplier"] and r["url"].startswith("https://"))
        coverage = rows("sourcing/coverage.csv")
        self.assertEqual(
            {r["model_item"]: int(r["instances"]) for r in coverage},
            {r["item"]: int(r["quantity"]) for r in rows("exports/counts.csv")},
        )
        refs.update(r["id"] for r in rows("fabrication/make.csv"))
        refs.update(["Titan.kicad_pcb", "Permit.kicad_pcb", "Encoder.kicad_pcb"])
        for item in coverage:
            self.assertTrue(set(item["references"].split()) <= refs and item["references"])
        for r in rows("fabrication/make.csv"):
            self.assertTrue((PARTS / r["solid"]).exists())
            for extra in r["additional"].split():
                self.assertTrue((PARTS / extra).is_file())
                if extra.endswith(".stl"):
                    _, v = check_stl(PARTS / extra)
                    self.assertAlmostEqual(v / float(r["volume_mm3"]), 1, delta=0.01)

    def test_scene_module_startup(self):
        # Resolve the browser import map to the same local modules in Node.
        # Syntax-only checks miss top-level references to undeclared variables.
        import subprocess
        import base64
        from lab import THREE

        source = (ROOT / "web/scene.js").read_text(encoding="utf-8")
        for key, path in [
            ("three", "build/three.module.min.js"),
            ("/OrbitControls.js", "examples/jsm/controls/OrbitControls.js"),
            ("/RoomEnvironment.js", "examples/jsm/environments/RoomEnvironment.js"),
        ]:
            source = source.replace("'" + key + "'", "'" + (THREE / path).as_uri() + "'")
        for name in ("/servo.js", "/saddle.js"):
            child = ASSETS[name].read_text(encoding="utf-8")
            child = child.replace("'three'", repr((THREE / "build/three.module.min.js").as_uri()))
            module = "data:text/javascript;base64," + base64.b64encode(child.encode()).decode()
            source = source.replace(repr(name), repr(module))
        encoded = base64.b64encode(source.encode()).decode()
        result = subprocess.run(
            ["node", "--input-type=module"],
            input="import {setup} from 'data:text/javascript;base64,"
            + encoded
            + "'; if(typeof setup !== 'function')process.exit(1)",
            text=True,
            capture_output=True,
            cwd=ROOT,
        )
        self.assertEqual(result.returncode, 0, result.stderr[-400:])

    def test_assets(self):
        for file in ASSETS.values():
            self.assertTrue(file.is_file(), file)
        with ASSETS["/assembly.bin"].open("rb") as f:
            n = struct.unpack("<I", f.read(4))[0]
            parts = json.loads(f.read(n))
            length = len(f.read())
        self.assertEqual(len(parts), study("clearance")["parts"])
        for p in parts:
            offset, count = p["span"]
            self.assertLessEqual(offset + count * 12, length)


class LocalLabTests(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        self.port = unused_port()
        # This suite exercises the original rig and its selectable rail fixtures.
        fixture = _bench_app(self.port, Bench(), ASSETS, "/sim")
        self.server = TestServer(fixture, host="127.0.0.1", port=self.port)
        await self.server.start_server()
        self.client = ClientSession()
        self.origin = f"http://127.0.0.1:{self.port}"

    async def asyncTearDown(self):
        await self.client.close()
        await self.server.close()

    async def connect(self, origin=None):
        return await self.client.ws_connect(self.origin + "/sim", origin=origin or self.origin)

    async def until(self, s, condition):
        async with asyncio.timeout(3):
            while True:
                data = await s.receive_json()
                if condition(data):
                    return data

    async def test_lighting_fault_sequence(self):
        s = await self.connect()
        try:
            for name, ua in [("bright", 30), ("blind", 80), ("clear", 0)]:
                await s.send_json(dict(op="fault", name=name))
                m = await self.until(s, lambda m: m["fault"] == name)
                self.assertEqual(m["stray_uA"], ua)
        finally:
            await s.close()

    async def test_open_encoder_on_live_rig(self):
        s = await self.connect()
        try:
            await s.send_json(dict(op="fault", name="encoder"))
            await self.until(s, lambda m: m["fault"] == "encoder")
            await s.send_json(dict(op="arm"))
            await self.until(s, lambda m: m["owner"])
            async with asyncio.timeout(4):
                while True:
                    await s.send_json(dict(op="axes", axes=[1, 0, 0, 0, 0]))
                    m = await s.receive_json()
                    if m["trip"] == "stall":
                        break
            self.assertEqual(m["ticks"][0], 0)
            self.assertTrue(all(m["ticks"][1:]))
            self.assertFalse(m["owner"])
            await s.send_json(dict(op="reset"))
            state = await self.until(s, lambda m: m["fault"] == "clear")
            self.assertEqual(state["ticks"], [0] * 4)
        finally:
            await s.close()

    async def test_jam_and_release_on_live_rig(self):
        s = await self.connect()
        try:
            await s.send_json(dict(op="supply", mode="installed"))
            await self.until(s, lambda d: d["rail"] == "installed")
            for profile in ("narrow", "wide"):
                await s.send_json(dict(op=profile))
                await self.until(s, lambda d: d["owner"])
                async with asyncio.timeout(5):
                    while True:
                        await s.send_json(dict(op="axes", axes=[0] * 5))
                        d = await s.receive_json()
                        if "payload" in d and not d["busy"]:
                            break
                self.assertEqual(d["payload"]["opening"], profile)
                self.assertEqual(d["payload"]["z"] < -25, profile == "wide")
                self.assertGreaterEqual(d["t"], 1.55)
                await s.send_json(dict(op="reset"))
                await self.until(s, lambda d: "payload" not in d)
        finally:
            await s.close()

    async def test_supply_selection_and_lock(self):
        s = await self.connect()
        try:
            await s.send_json(dict(op="supply", mode="low"))
            state = await self.until(s, lambda m: m["rail"] == "low")
            self.assertTrue(3.16 < state["VM"] < 3.44 < state["V"])
            await s.send_json(dict(op="payload"))
            await self.until(s, lambda m: m["owner"])
            await s.send_json(dict(op="supply", mode="pack"))
            state = await self.until(s, lambda m: m["t"] > 0.13)
            self.assertEqual(state["rail"], "low")
            self.assertTrue(state["busy"])
            await s.send_json(dict(op="stop"))
            await s.send_json(dict(op="reset"))
            await self.until(s, lambda m: "payload" not in m)
            for mode in ("fast", "slow", "pack"):
                await s.send_json(dict(op="supply", mode=mode))
                state = await self.until(s, lambda m: m["rail"] == mode)
                self.assertTrue((mode == "pack") == (state["V"] == state["VM"]))
        finally:
            await s.close()

    def test_archived_catalog(self):
        # The legacy catalogue is no longer served by the Compact lab.
        bom = CATALOG
        self.assertTrue({"B56", "B57"}.issubset(r["id"] for r in bom["buy"]))
        for catalog in (bom,bom["seated"]):
            self.assertIn('K01-cap',[r['id'] for r in catalog['make']])
            halves=[r['id'] for r in catalog['make'] if r['id'].startswith(('K03-','L04-'))]
            self.assertEqual(len(halves),4)
            self.assertEqual(sum(s.startswith('L04-') for s in halves),2 if catalog is bom["seated"] else 0)

    async def test_payload_stream_and_reset(self):
        one = await self.connect()
        try:
            await one.send_json(dict(op="payload"))
            state = await self.until(one, lambda m: m.get("payload") and m["owner"])
            self.assertTrue(state["demo"])
            self.assertTrue(state["payload"]["support"])
            self.assertEqual(len(state["payload"]["joints"]), 2)
            self.assertEqual(len(state["payload"]["rotation"]), 4)
            await one.send_json(dict(op="stop"))
            await self.until(one, lambda m: not m["busy"] and not m["demo"])
            await one.send_json(dict(op="reset"))
            state = await self.until(one, lambda m: "payload" not in m)
            self.assertFalse(state["busy"])
            self.assertEqual(state["trip"], "idle")
        finally:
            await one.close()

    async def test_payload_after_idle_pause(self):
        one = await self.connect()
        try:
            await self.until(one, lambda m: m["t"] >= 1.50)
            await asyncio.sleep(0.045)
            await one.send_json(dict(op="payload"))
            first = await self.until(one, lambda m: m.get("payload") and m["owner"])
            self.assertGreater(first["t"], 0)
            self.assertTrue(first["payload"]["support"])
            async with asyncio.timeout(13):
                while True:
                    await one.send_json(dict(op="axes", axes=[0] * 5))
                    packet = await one.receive_json()
                    if packet["t"] >= 6.25:
                        break
            self.assertFalse(packet["busy"])
            self.assertFalse(packet["payload"]["support"])
            self.assertLess(abs(packet["payload"]["z"]), 5)
            self.assertFalse(packet["signal"])
            self.assertTrue(all(v == 0 for v in packet["out"]))
        finally:
            await one.close()

    async def test_origin_and_allowlist(self):
        with self.assertRaises(WSServerHandshakeError):
            await self.connect("http://unrelated.invalid")
        for file in (
            "pickup.json",
            "pickup-joint.csv",
            "gauge.svg",
            "axle-template.csv",
            "pickup-gaps.csv",
            "axle-fasteners.csv",
            "M2x8.step",
            "encoder-light.csv",
        ):
            async with self.client.get(self.origin + "/" + file) as res:
                self.assertEqual(res.status, 200)
                self.assertTrue(await res.read())
        async with self.client.get(self.origin + "/bench/units.csv") as res:
            self.assertEqual(res.status, 404)
        async with self.client.get(self.origin + "/") as res:
            self.assertEqual(res.status, 200)

    async def test_ownership_watchdog_and_disconnect(self):
        one = await self.connect()
        two = await self.connect()
        try:
            await one.send_json(dict(op="arm"))
            await self.until(one, lambda m: m["owner"])
            await two.send_json(dict(op="reset"))
            await two.send_json(dict(op="axes", axes=[1] * 5))
            await one.send_json(dict(op="axes", axes=[2] * 5))
            observed = await self.until(two, lambda m: m["busy"])
            self.assertFalse(observed["owner"])
            self.assertEqual(observed["out"], [0] * 6)
            await self.until(two, lambda m: not m["busy"])
            await one.send_json(dict(op="arm"))
            await self.until(one, lambda m: m["owner"])
            await one.send_json(dict(op="axes", axes=[0.8, 0, 0, 0, 0]))
            await self.until(two, lambda m: m["out"][0] > 0.05)
            await one.close()
            stopped = await self.until(two, lambda m: not m["busy"])
            self.assertEqual(stopped["out"], [0] * 6)
        finally:
            await one.close()
            await two.close()


if __name__ == "__main__":
    unittest.main()
