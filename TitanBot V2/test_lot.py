"""Check incoming parts, aggregate screens, firmware transitions and wheel interfaces."""

import csv
import json
from collections import defaultdict
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
import numpy as np

from buffered import M, drive
from control import Controller
from design import OUT, ROOT
from fork_lot import accepted, bench, select
from mecanum import LABELS, POST
from retention_study import read


class LotTests(unittest.TestCase):
    def test_guard_bands(self):
        self.assertTrue(accepted(4.54, 0.61))
        self.assertFalse(accepted(4.5399, 1.0))
        self.assertFalse(accepted(5.0, 0.6099))
        for args in [
            (float("nan"), 1.0),
            (5.0, float("inf")),
            (5.0, 1.0, 0, 0.01),
            (5.0, 1.0, 0.02, 0.011),
        ]:
            with self.assertRaises(ValueError):
                accepted(*args)
        with TemporaryDirectory() as tmp:
            path = Path(tmp) / "readings.csv"
            fields = (ROOT / "bench/lot-template.csv").read_text()
            rows = [
                f"rig,S{i},R{i},4.7,{a},.02,.01" for i, a in enumerate([0.7, 0.55, 0.95, 0.75, 0.8])
            ]
            path.write_text(fields + "\n".join(rows[:4]))
            self.assertEqual(bench(path)["status"], "hold")
            path.write_text(fields + "\n".join(rows))
            chosen = bench(path)
            self.assertFalse(chosen["powered_release"])
            self.assertEqual(chosen["stations"], dict(zip(LABELS, ["S0", "S2", "S3", "S4"])))
            for bad in (rows[0], rows[0].replace("S0", "S6").replace("rig", "other")):
                path.write_text(fields + "\n".join([*rows, bad]))
                with self.assertRaises(ValueError):
                    bench(path)

    def test_joint_and_opening(self):
        probes = read("wheel-joint")
        self.assertEqual(len(probes), 40)
        self.assertEqual(
            {(r["hand"], int(r["station"]), r["probe"]) for r in probes},
            {
                (h, i, k)
                for h in ("FL-RR", "FR-RL")
                for i in range(1, 6)
                for k in ("side", "end", "split", "open control")
            },
        )
        for r in probes:
            self.assertAlmostEqual(
                float(r["missing_mm3"]), 0.05 if r["probe"] == "open control" else 0.0
            )
        rows = read("wheel-opening")
        self.assertEqual(len(rows), 216)
        for r in rows:
            load = float(r["separating_N"])
            if float(r["pad_1_relative_stiffness"]) == 1:
                want = load * (1 + 2 * float(r["eccentricity_mm"]) / POST) / 5
                self.assertAlmostEqual(float(r["demand_N"]), want, places=5)
            self.assertEqual(int(r["closed"]), int(float(r["residual_N"]) > 0))
        self.assertTrue(any(r["closed"] == "0" for r in rows))

    def test_lots(self):
        for key, (start, stream) in M.items():
            data = select(stream)
            self.assertTrue(np.all(4.8 + data["tip"] - data["bottom"] >= 4.52))
            self.assertTrue(np.all(data["at20"] >= 0.0006))
            self.assertFalse(data["shortage"].any())
            grouped = defaultdict(list)
            for r in read(key + "-lot"):
                self.assertEqual(
                    int(r["accepted"]), int(accepted(float(r["depth_mm"]), float(r["current_mA"])))
                )
                grouped[int(r["seed"])].append(r)
            self.assertEqual(set(grouped), set(range(start, start + 320)))
            for rows in grouped.values():
                self.assertLessEqual(len(rows), 12)
                self.assertEqual([r["station"] for r in rows if r["accepted"] == "1"], list(LABELS))
                self.assertEqual(rows[-1]["accepted"], "1")
                self.assertEqual([int(r["serial"]) for r in rows], list(range(1, len(rows) + 1)))

    def test_mission_gates(self):
        for tag, (start, _) in M.items():
            rows = read(tag + "-system")
            self.assertEqual([int(r["seed"]) for r in rows], list(range(start, start + 320)))
            self.assertEqual(drive(start, tag).transitions, 5)
            impacts = read(tag + "-impacts")
            self.assertEqual(len(impacts), 20480)
            self.assertTrue(
                all(
                    r["pass"] == "1" and float(r["seat_N"]) <= 20 and float(r["stop_gap_mm"]) > 0
                    for r in impacts
                )
            )
            self.assertTrue(all(r["combined"] == r["prior"] for r in rows))
            self.assertEqual(
                [int(r["seed"]) for r in rows if r["combined"] == "0"],
                [920035] if tag == "prospective" else [],
            )
            for beam in ("broad", "narrow"):
                raw = read(tag + "-" + beam)
                self.assertEqual(len(raw), 320)
                for r, z in zip(raw, rows, strict=True):
                    self.assertEqual(r["seed"], z["seed"])
                    self.assertEqual(r["status"] == "ok", z["combined"] == "1")
                    if r["status"] != "ok":
                        self.assertLess(float(r["strafe_m"]), 0.075)
            checks = read(tag + "-screen")
            self.assertTrue(
                all(
                    r["optical_gate"] == "1"
                    for r in checks
                    if r["case"].startswith("F_") and r["case"] != "F_excess"
                )
            )
            self.assertTrue(
                any(r["optical_gate"] == "0" and r["case"] == "F_excess" for r in checks)
            )
        old = read("lot-comparison")
        self.assertEqual(sum(bool(r["L_reason"]) for r in old), 4)
        self.assertEqual(sum(bool(r["K_reason"]) for r in old), 11)
        self.assertTrue(all(r["M_pass"] == "1" for r in old))
        refined = read("lot-refined")
        self.assertTrue(refined)
        self.assertEqual(
            {
                (float(r["step_ms"]), r["beam"])
                for r in refined
                if r["seed"] == "810111" and r["motion"] == "ok"
            },
            {(t, b) for t in (1.0, 0.5, 0.25) for b in ("broad", "narrow")},
        )

    def test_brake_and_stall(self):
        for profile, duration in ((2, 140), (4, 120), (5, 100), (6, 160)):
            c = Controller()
            c.use_buffered()
            c.strafe(0.16)
            c.transitions(profile)
            self.assertTrue(c.send(0, 1))
            for t in range(0, 900, 10):
                axes = (0, 0.94, 0, 0, 0) if t < 200 else (0, 0, 0.86, 0, 0)
                self.assertTrue(c.send(t, 2, axes))
                out = c.tick(t, ticks=(t, t if t < 500 else 500, t, t))
                if t >= 200:
                    self.assertEqual(c.brake, t < 200 + duration)
                if c.state != 1:
                    self.assertEqual(c.state, 8)
                    self.assertEqual(t, 810)
                    self.assertFalse(any(out))
                    break
            else:
                self.fail("Stall gate did not trip")
        with (ROOT / "fabrication/preload/buy.csv").open(encoding="utf-8-sig") as f:
            self.assertEqual(
                next(r for r in csv.DictReader(f) if r["id"] == "B04")["quantity"], "12 max"
            )
        report = json.loads((OUT / "firmware-sorted.json").read_text())
        self.assertEqual(report["environment"], "sorted_3v3")
        self.assertFalse(report["upload"])
