"""Independent checks of the L replay, thermal guard, supply and build paths."""

import csv
import hashlib
import json
import unittest

from design import ROOT, OUT
from control import Controller
from retention_study import read


def result(name):
    return json.loads((OUT / (name + ".json")).read_text())


class BufferedTests(unittest.TestCase):
    def test_supply_and_cooling(self):
        c = Controller()
        c.use_buffered()
        self.assertTrue(c.send(0, 1))
        self.assertFalse(any(c.tick(0, temp=58.6)))
        self.assertEqual(c.state, 9)
        self.assertTrue(c.send(10, 1))
        c.tick(10, temp=58.5)
        for t in range(20, 60020, 10):
            if t % 50 == 0:
                self.assertTrue(c.send(t, 2))
            c.tick(t, temp=62.0)
            self.assertEqual(c.state, 9 if t == 60010 else 1)
        for v, a, temp, state in [
            (7.4, 1, 65, 9),
            (6.84, 5.0, 35, 3),
            (6.69, 2.0, 40, 3),
            (6.86, 5.0, 35, 1),
        ]:
            q = Controller()
            q.use_buffered()
            self.assertTrue(q.send(0, 1))
            q.tick(0, v=v, a=a, temp=35)
            q.tick(10, v=v, a=a, temp=temp)
            self.assertEqual(q.state, state)
        self.assertFalse(result("firmware-buffered")["upload"])

    def test_corner_sweep(self):
        rows = read("servo-corners")
        self.assertEqual(len(rows), 216)
        matched = [
            r
            for r in rows
            if r["ocv"] == "7.4" and r["pack_ohms"] == "0.05" and r["switch_ohms"] == "0.004"
        ]
        self.assertEqual(len(matched), 3)
        self.assertGreater(min(float(r["servo_margin"]) for r in matched), 0.49)
        self.assertEqual([r["disable_ms"] for r in matched], ["0", "0", "200"])
        self.assertEqual([r["controller_state"] for r in matched], ["3", "3", "4"])
        self.assertEqual([float(r["shunt_V"]) for r in matched],[6.81581,6.84206,6.86534])
        self.assertTrue(all(float(r["servo_margin"]) > 0.4 for r in rows if float(r["pulse"])))
        self.assertTrue(all(not float(r["pulse"]) for r in rows if r["ocv"] == "6.8"))
        self.assertEqual(result("harness-check")["revision"], "L")
        outputs = read("servo-output")
        self.assertEqual(len(outputs), 60)
        fitted = [r for r in outputs if 4.98 <= float(r["setpoint_V"]) <= 5.02]
        self.assertEqual(len(fitted), 36)
        self.assertEqual(sum(float(r["pulse"]) for r in fitted),12)
        self.assertTrue(
            all(
                float(r["servo_margin"]) > 0.47
                and float(r["servo_min"]) >= 4.8
                and float(r["pulse"]) == int(float(r["shunt_V"]) >= 6.85)
                for r in fitted
            )
        )
        self.assertTrue(all(not float(r["pulse"]) for r in outputs if r["setpoint_V"] == "4.8"))

    def test_recovery(self):
        baseline = read("pulse-system")
        current = read("buffered-system")
        valid = read("validation-system")
        self.assertEqual([r["seed"] for r in baseline], [r["seed"] for r in current])
        self.assertFalse({r["seed"] for r in current} & {r["seed"] for r in valid})
        failures = [r["seed"] for r in baseline if r["combined"] == "0"]
        self.assertEqual(len(failures), 11)
        self.assertEqual(failures, [r["seed"] for r in read("recovery")])
        self.assertEqual(sum(int(r["combined"]) for r in current), 320)
        self.assertEqual([r["seed"] for r in current if r["pair"] == "3"], ["720002", "720177"])
        for name, group in [("buffered", current), ("validation", valid)]:
            self.assertEqual(len(group), 320)
            self.assertEqual(
                sum(int(r["combined"]) for r in group), result(name + "-check")["passed"]
            )
            impacts = read(name + "-impacts")
            self.assertEqual(len(impacts), 20480)
            self.assertTrue(
                all(
                    r["pass"] == "1" and float(r["seat_N"]) <= 20 and float(r["stop_gap_mm"]) > 0.1
                    for r in impacts
                )
            )
            self.assertTrue(
                all(
                    (r["part"] == "D063") == (float(r["installed_mm"]) < 4.78)
                    for r in read(name + "-cups")
                )
            )
            checks = read(name + "-thermal")
            self.assertEqual(len(checks), 960)
            self.assertTrue(
                all(
                    r["pass"] == "1" and int(r["work_s"]) == 1200 and float(r["scheduled_C"]) <= 67
                    for r in checks
                )
            )
        refined = read("buffered-refined")
        self.assertTrue(all(r["axle_pass"] == "1" for r in refined))
        for seed in failures:
            self.assertEqual(sum(r["seed"] == seed and r["motion"] == "ok" for r in refined), 18)

    def test_assembly(self):
        for hand in ["FL-RR", "FR-RL"]:
            rows = read("process-" + hand)
            self.assertEqual(len(rows), 269)
            hits = [r for r in rows if float(r["intersection_mm3"]) > 1e-5]
            self.assertEqual([x["motion"] for x in hits], ["K axial closure", "K external feed"])
            self.assertAlmostEqual(
                min(float(r["gap_mm"]) for r in rows if r["motion"] == "pin"), 0.02
            )
        tool = read("wheel-access")
        self.assertEqual(len(tool), 120)
        self.assertEqual(sum(int(r["negative_control"]) for r in tool), 3)
        self.assertTrue(
            all(
                (float(r["intersection_mm3"]) > 1e-5) == bool(int(r["negative_control"]))
                for r in tool
            )
        )
        folder = ROOT / "fabrication/hub"
        with (folder / "assembly-parts.csv").open() as f:
            rows = list(csv.DictReader(f))
        self.assertEqual(len(rows), 12)
        for r in rows:
            self.assertEqual(
                hashlib.sha256((folder / r["file"]).read_bytes()).hexdigest(), r["sha256"]
            )
        from wheel_film import CUES, END

        cues = json.loads((ROOT / "web/wheel-chapters.json").read_text(encoding="utf-8"))
        self.assertEqual(cues, [list(x) for x in CUES])
        self.assertTrue(all(a[0] < b[0] for a, b in zip(cues, cues[1:])))
        self.assertLess(cues[-1][0], END)
        with (ROOT / "renders/wheel-assembly.mp4").open("rb") as f:
            self.assertEqual(f.read(8)[4:], b"ftyp")
