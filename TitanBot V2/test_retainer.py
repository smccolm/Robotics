"""Independent checks for the fitted four-wheel retention study."""

import csv
import json
import tempfile
from pathlib import Path
import unittest
from unittest.mock import patch
import numpy as np
from scipy.stats import beta
from design import ROOT, OUT
from mecanum import LABELS
import retention_study as study


def report(key):
    return json.loads((OUT / (key + ".json")).read_text())


class AxleTests(unittest.TestCase):
    def test_stops_and_thread_phase(self):
        import axle_section
        from retainer import prove

        with tempfile.TemporaryDirectory() as d, patch.object(axle_section, "OUT", Path(d)):
            parts = prove()
            self.assertEqual(len(parts), 10)
            meta = axle_section.check(parts)
            for key, v in meta.items():
                self.assertEqual(v, report("axle-stops")[key])
            self.assertEqual(
                (Path(d) / "axle-stops.csv").read_text(), (OUT / "axle-stops.csv").read_text()
            )
        self.assertEqual(meta["contacts"], 28)
        self.assertEqual(meta["tip_projection_mm"], 1.1)
        self.assertGreater(meta["nominal_metal_turns"], 3)
        self.assertEqual(report("clearance")["axle_drawbars"], 4)

    def test_rotor_convergence(self):
        from rotor_fea import solve, sweep

        d = report("rotor")
        runs = d["runs"]
        simple = solve(3, 2.0)
        bump, _ = sweep(simple, 10.0, 2.0, 2.0)
        self.assertAlmostEqual(bump["peak_MPa"], runs[0]["bump"]["peak_MPa"], 5)
        self.assertLess(max(row["residual"] for row in runs), 1e-8)
        self.assertLess(
            abs(runs[2]["bump"]["interior_p99_MPa"] / bump["interior_p99_MPa"] - 1), 0.03
        )
        self.assertGreater(runs[2]["bump"]["peak_MPa"] / bump["peak_MPa"], 1.08)
        self.assertGreater(runs[2]["bump"]["peak_MPa"], runs[3]["bump"]["peak_MPa"])
        self.assertEqual(len(d["chart"]), 73)
        np.testing.assert_allclose(d["chart"][0][1:], d["chart"][-1][1:], atol=1.0e-5)

    def test_paired_end_play(self):
        from wheel_drive import mass, sample

        d = report("retention")
        self.assertAlmostEqual(mass()["assembly_g"] - mass(False)["assembly_g"], 4.158)
        self.assertFalse(sample(520000).retained)
        self.assertTrue(study.drive(520000).retained)
        rows = study.read("retained-dimensions")
        self.assertEqual(len(rows), 4 * d["n"])
        by_method = []
        for method in ("fixed_mm", "set_mm"):
            passed = []
            for i, row in enumerate(rows):
                self.assertEqual(row["station"], LABELS[i % 4])
                measured = study.stack(520000 + i // 4)[i % 4]
                for k, v in measured.items():
                    self.assertAlmostEqual(v, float(row[k]), 6)
                passed.append(min(study.margins(measured, method).values()) >= 0)
            by_method.append(int(np.all(np.array(passed).reshape(-1, 4), axis=1).sum()))
        self.assertEqual(by_method, [d["fixed"], d["set"]])
        self.assertEqual(by_method, [14, 320])
        bad = study.stack(520001)[1]
        for key, value in [
            ("rod_mm", 71.0),
            ("offset_mm", 0.21),
            ("bottom_mm", 0.1),
            ("set_mm", 0.40),
        ]:
            self.assertLess(min(study.margins(dict(bad, **{key: value}), "set_mm").values()), 0)

    def test_joint_cohort(self):
        d = report("retention")
        total = 0
        rows = study.read("retained-system")
        prev = study.read("sorted-joint")
        self.assertTrue(set(r["seed"] for r in prev).isdisjoint(r["seed"] for r in rows))
        for i, (r, j, x, y) in enumerate(
            zip(
                rows,
                study.read("retained-joint"),
                study.read("retained-broad"),
                study.read("retained-narrow"),
                strict=True,
            )
        ):
            self.assertEqual({q["seed"] for q in (r, j, x, y)}, {str(520000 + i)})
            peaks = [
                float(q[w + "_" + key])
                for q in (x, y)
                if q["status"] != "insert"
                for w in LABELS
                for key in ["push_N", "pull_N"]
            ]
            loads_ok = len(peaks) == 16 and min(peaks) >= 0 and max(peaks) <= 20.0
            self.assertEqual(int(r["load_pass"]), loads_ok)
            self.assertEqual(max(peaks, default=0.0), max(float(r["push_N"]), float(r["pull_N"])))
            ok = loads_ok and r["all_adjusted"] == "1" and j["joint"] == "1"
            self.assertEqual(int(r["combined"]), ok)
            total += ok
        self.assertEqual((total, len(rows)), (306, 320))
        self.assertEqual(total, d["passed"])
        self.assertAlmostEqual(beta.ppf(0.05, total, len(rows) - total + 1), d["lower"])
        self.assertEqual(d["negative_control"], 0)

    def test_mission_replay_and_impacts(self):
        d = report("retention")
        rows = study.read("retainer-step")
        self.assertEqual(len(rows), 30)
        self.assertIn("520275", {r["seed"] for r in rows})
        rerun = study.refine((520000, 0.5))
        np.testing.assert_allclose(
            rerun[2:5], [float(rows[1][k]) for k in ["strafe_m", "push_N", "pull_N"]], atol=1e-5
        )
        mission = {r["seed"]: r for r in study.read("retained-broad")}
        for r in rows:
            if float(r["step_ms"]) != 1:
                continue
            trial = mission[r["seed"]]
            for field in ["push_N", "pull_N"]:
                self.assertAlmostEqual(
                    max(float(trial[w + "_" + field]) for w in LABELS), float(r[field]), 5
                )
        self.assertGreater(d["step"][0][3], d["step"][-1][3])
        a = d["mechanics"]
        for k, force, dist in a["impact"]:
            self.assertAlmostEqual(k * dist**2 / 2, a["energy_mJ"], 4)
            self.assertAlmostEqual(k * dist, force, 2)
        self.assertGreater(a["impact"][-1][1], a["proposed_proof_N"])
        self.assertLess(a["impact"][0][1], d["threshold_N"])

    def test_local_screen(self):
        from retainer_inspect import inspect, FIELDS

        with self.assertRaises(ValueError):
            inspect(ROOT / "bench/retainer-template.csv")
        with tempfile.TemporaryDirectory() as td:

            def trial(**overrides):
                path = Path(td) / "synthetic.csv"
                with path.open("w", newline="") as out:
                    w = csv.DictWriter(out, fieldnames=FIELDS)
                    w.writeheader()
                    for station in LABELS:
                        r = dict(
                            zip(
                                FIELDS,
                                [
                                    "test",
                                    station,
                                    "fixture",
                                    *(["yes"] * 5),
                                    2.0,
                                    0.83,
                                    1.1,
                                    2.8,
                                    0.2,
                                    0.21,
                                    0.005,
                                    11,
                                    0.5,
                                    31,
                                    31,
                                    14,
                                    15,
                                    0.5,
                                    10000,
                                ],
                                strict=True,
                            )
                        )
                        if station == "RR":
                            r.update(overrides)
                        w.writerow(r)
                return inspect(path)

            self.assertTrue(trial()["within_screen"])
            self.assertFalse(trial()["release"])
            for change in [
                dict(record=""),
                dict(record="pending"),
                dict(station="FL"),
                dict(wall_mm="nan"),
                dict(length_error_mm=0),
                dict(cycles=1.5),
                dict(build="two"),
                dict(lock_intact="maybe"),
            ]:
                with self.assertRaises(ValueError):
                    trial(**change)
            for change in [
                dict(peak_pull_N=19.9),
                dict(proof_push_N=30),
                dict(free_rotation="no"),
                dict(wall_mm=0.74),
                dict(torque_mNm=20),
                dict(final_mm=0.26),
                dict(cycles=9999),
                dict(runout_clear_mm=0.69),
            ]:
                self.assertFalse(trial(**change)["within_screen"])
