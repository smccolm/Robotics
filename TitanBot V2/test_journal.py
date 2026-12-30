"""Wheel O prototype evidence and N load recovery regression checks."""

import csv
import json
import hashlib
from unittest import TestCase
import numpy as np
from control import Controller
from design import OUT, ROOT
from journal_loads import reactions, A, B, SPAN, reference
from journal_study import rows, compliance
from journal_fea import theory
from journal_drag import run
from roller_fit import TEMPLATE, assess
from lab import ASSETS

PARTS = ROOT / "fabrication/rolling"


def info(name):
    return json.loads((OUT / (name + ".json")).read_text())


def sheet(file):
    with file.open(encoding="utf-8-sig") as src:
        return list(csv.DictReader(src))


class Journal(TestCase):
    def test_equilibrium(self):
        force = np.array([[1.0, 2.0, -3.0], [0.0, -2.0, 4.0]])
        moment = np.array([[10.0, 20.0, 5.0], [0.0, 15.0, -4.0]])
        axis = np.array([[0.0, 0.0, 1.0], [1.0, 0.0, 0.0]])
        radial, axial, a, b = reactions(force, moment, axis)
        np.testing.assert_allclose(force, a + b + axis * axial[:, None], atol=1e-12)
        np.testing.assert_allclose(radial, a + b, atol=1e-12)
        np.testing.assert_allclose(
            np.cross(axis, B * b - A * a),
            moment - axis * (moment * axis).sum(1)[:, None],
            atol=1e-12,
        )
        np.testing.assert_allclose(compliance([0, SPAN]), 0, atol=1e-12)
        self.assertAlmostEqual(
            compliance(A, 1.8) @ np.array([B, A]) / SPAN, theory(), places=11
        )

    def test_reaction_replays(self):
        report = info("journal-report")
        self.assertEqual(len(rows("journal-loads")), 664)
        self.assertEqual(len(report["chart"]), 320)
        self.assertLess(report["load"]["joint_error_Nmm"], 0.001)
        self.assertTrue(0 < report["remaining_mm"] < 0.02)
        self.assertFalse(report["physical_qualification"])
        self.assertEqual(
            [p["condition"] for p in rows("journal-material") if p["meets"] == "1"],
            ["H900"],
        )
        fea = rows("journal-fea")
        self.assertEqual([int(p["cells"]) for p in fea], [1024, 3456, 8192, 16000])
        self.assertLess(abs(float(fea[-1]["relative_delta"])), 0.001)
        self.assertLess(max(float(p["max_residual_N"]) for p in fea), 1e-7)

    def test_cad_and_tooling(self):
        for k, folder, tool in (
            ("journal", ROOT / "fabrication/hub", "N04"),
            ("rolling", PARTS, "O06"),
        ):
            self.assertEqual(
                hashlib.sha256(
                    (folder / (tool + "-mandrel.step")).read_bytes()
                ).hexdigest(),
                info(k + "-gauge")["sha256"],
            )
            records = rows(k + "-gauge")
            self.assertEqual(
                (len(records), sum(int(p["fault"]) for p in records)), (58, 4)
            )
            for p in records:
                self.assertEqual(float(p["overlap_mm3"]) > 1e-6, bool(int(p["fault"])))
        for p in sheet(PARTS / "parts.csv"):
            self.assertEqual(
                hashlib.sha256((PARTS / p["file"]).read_bytes()).hexdigest(),
                p["sha256"],
            )
        for p in sheet(PARTS / "make.csv"):
            self.assertTrue((PARTS / p["solid"]).is_file())
        self.assertEqual(sheet(PARTS / "buy.csv")[0]["quantity"], "72")
        checks = rows("rolling-paths")
        self.assertEqual(len(checks), 430)
        self.assertEqual(sum(int(p["fault"]) for p in checks), 16)
        for p in checks:
            self.assertEqual(p["pass"], "1")
            self.assertEqual(float(p["overlap_mm3"]) > 1e-5, bool(int(p["fault"])))
        for key in ("datum", "paired", "shift", "clock"):
            self.assertEqual(
                info("journal-motion")["alignment"][key]["O06_slots"],
                36 if key in ("datum", "paired") else 0,
            )

    def test_tools_on_film(self):
        self.assertEqual(
            info("rolling-sections")["sections"]["bearingO"],
            json.loads((ROOT / "renders/bearingO.json").read_text())["section_sha256"],
        )
        for name, n, turns in (("rolling-video", 5, 13), ("rolling-axle-video", 9, -5)):
            traces = rows(name)
            self.assertEqual(
                sorted(int(p["station"]) for p in traces), list(range(1, n + 1))
            )
            self.assertLess(
                max(abs(float(r["measured_turns"]) - turns) for r in traces), 0.004
            )
        self.assertGreater(ASSETS["/rolling-assembly.mp4"].stat().st_size, 1_000_000)

    def test_controller(self):
        for mode, metered, reserve, limit in [
            (9, True, 0.16, 0.78),
            (10, True, 0.16, 0.84),
            (10, False, 0.16, 0.75),
            (10, True, 0, 0.59),
        ]:
            c = Controller()
            if metered:
                c.use_metered()
            else:
                c.use_buffered()
            c.strafe(reserve)
            c.transitions(mode)
            from cooling_loop import Sensors
            sensors = Sensors(c)
            sensors.settle(31.,31.)
            self.assertTrue(c.send(0, 1))
            for i in range(0, 300, 10):
                self.assertTrue(c.send(i, 2, (0, 1, 0, 0, 0)))
                sensors.step(i, i * 150 // 1000, 31., 31.)
                out = c.tick(i, ticks=(i,) * 4)
            self.assertAlmostEqual(abs(out[0]), limit, places=6)
            self.assertEqual(c.tick(1000)[:4], [0] * 4)
        self.assertFalse(info("firmware-rolling")["upload"])

    def test_motion(self):
        s = info("journal-motion")
        self.assertFalse(s["field_evidence"])
        self.assertEqual(len(s["chart"]), len(reference("broad")))
        self.assertEqual(s["series"]["journal-sliding-broad"]["passed"], 225)
        self.assertEqual(s["series"]["journal-bearing-broad"]["passed"], 318)
        self.assertEqual(s["series"]["journal-thick-broad"]["passed"], 313)
        for name in ("rolling-drive", "rolling-stress"):
            self.assertEqual(len(rows(name)), 640)
            for b in ("broad", "narrow"):
                self.assertEqual(s["series"][name + "-" + b]["passed"], 320)
        self.assertEqual(len(rows("rolling-refine")), 80)
        self.assertEqual(s["fine_failures"], [])
        self.assertGreater(s["screen"]["entry_MPa"], 30)
        self.assertLess(s["screen"]["end_N"], 50)
        self.assertAlmostEqual(
            info("rolling-inertia")["assembly_g"] - info("keyed-inertia")["assembly_g"],
            4.909,
        )
        # Re-execute the same weak specimen with both firmware settings.
        for mode, expected in ((9, "motion"), (10, "ok")):
            self.assertEqual(run((1250309, "thick", "broad", 1.0, mode))[-1], expected)

    def test_inspection(self):
        data = sheet(TEMPLATE)
        self.assertEqual(len(assess(data)), 36)
        for p in data:
            p.update(
                shaft_min="1.990",
                shaft_max="1.992",
                end_float=".16",
                O06="yes",
                thread="yes",
                free="yes",
            )
            for side in ("left", "right"):
                for k, v in (
                    ("id_min", "1.997"),
                    ("id_max", "2.000"),
                    ("od", "4.998"),
                    ("pocket", "4.996"),
                ):
                    p[side + "_" + k] = v
        self.assertFalse(assess(data))
        for field, value in [
            ("right_id_min", "1.992"),
            ("left_od", "5.000"),
            ("end_float", "nan"),
            ("O06", ""),
            ("station", "2"),
        ]:
            self.assertTrue(assess([{**data[0], field: value}, *data[1:]]))
