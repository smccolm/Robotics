"""Regression tests for the installed bearing revision, paired trials and lab."""

from hashlib import sha256
import math
import json
import unittest

import numpy as np

from design import ROOT, OUT
from registered_bom import groups, rows as catalog_rows
from lab import Bench, CATALOG, ASSETS
from journal_study import rows
from rolling_heat import blocks
from seat_response import select_o, CUP_ERROR


def report(name):
    return json.loads((OUT / (name + ".json")).read_bytes())


class InstalledBearingTests(unittest.TestCase):
    def test_film_measurements(self):
        for stem in ("rolling", "wheel"):
            for suffix, count in (("-video", 5), ("-axle-video", 9)):
                name = stem + suffix
                record = report(name)
                self.assertEqual(record["stations"], count)
                self.assertEqual(record["frames_per_second"], 30)
                expected = {
                    f"renders/{stem}-assembly.mp4",
                    f"web/{stem}-chapters.json",
                    f"results/{name}.csv",
                }
                self.assertEqual(set(record["sha256"]), expected)
                for path, digest in record["sha256"].items():
                    self.assertEqual(
                        sha256((ROOT / path).read_bytes()).hexdigest(), digest, path
                    )

    def test_installed_model(self):
        step = report("o-roundtrip")
        fit = report("o-wire-fit")
        check = report("o-clearance")
        self.assertTrue(step["valid"])
        self.assertEqual((step["solids"], step["items"]), (1465, 892))
        self.assertEqual(
            step["assembly_sha256"],
            sha256(ASSETS["/integrated/Titan-V2-O.step"].read_bytes()).hexdigest(),
        )
        self.assertEqual(
            step["overlay_sha256"],
            fit["sha256"]["fabrication/integrated/integration.bin"],
        )
        self.assertEqual(
            (
                fit["parts"],
                fit["wires"],
                check["checked_solids"],
                check["wheel_screws"],
            ),
            (892, 124, 892, 20),
        )
        self.assertFalse(check["clashes"] or fit["exceptions"])
        self.assertGreaterEqual(fit["lower_mm"], 0.4)
        for name, digest in fit["sha256"].items():
            self.assertEqual(sha256((ROOT / name).read_bytes()).hexdigest(), digest)
        for file, n in [("o-installed", 36), ("o-cartridges", 144)]:
            data = rows(file)
            self.assertEqual(len(data), n)
            self.assertLess(max(float(p["max_vertex_error_mm"]) for p in data), 1e-5)
        for shot in ("integrated", "wheelO", "driveO", "boardO", "powerO", "monitorO"):
            meta = json.loads((ROOT / f"renders/{shot}.json").read_bytes())
            self.assertEqual(meta["parts"], 892)
            for key, path in zip(
                ("assembly", "supplement", "registered", "harness"),
                (
                    "exports/assembly.bin",
                    "fabrication/preload/spring.bin",
                    "fabrication/integrated/integration.bin",
                    "results/harness.json",
                ),
                strict=True,
            ):
                self.assertEqual(meta[key + "_sha256"], fit["sha256"][path])
            self.assertTrue(ASSETS["/" + shot + ".png"].is_file())

    def test_cushion_seats(self):
        """Check contact on exported parts at first touch and under preload."""
        import cadquery as cq
        import retainer as axle
        import spring_cad as spring
        from design import MOTOR_Y

        from PIL import Image

        with Image.open(ASSETS["/D062-section.png"]) as section:
            self.assertGreaterEqual(section.width, 1500)
            section.verify()
        free = cq.importers.importStep(str(ASSETS["/parts/D062_Cushion.step"])).val()
        loaded = spring.cushion().val()
        shoulder = axle.STOP - spring.RECESS
        sleeve = cq.importers.importStep(str(ASSETS["/parts/D061_Sleeve.step"])).val()
        sleeve = sleeve.translate((0, 0, axle.g.FACE))
        self.assertAlmostEqual(free.Volume(), loaded.Volume(), places=6)
        self.assertAlmostEqual(free.BoundingBox().zlen, 2)
        self.assertAlmostEqual(loaded.BoundingBox().zlen, 1.8)

        def faces_at(part, z):
            return [
                f
                for f in part.Faces()
                if f.geomType() == "PLANE" and abs(f.Center().z - z) < 1e-6
            ]

        for hand in ("FL-RR", "FR-RL"):
            path = ROOT / "fabrication/rolling" / f"O01-{hand}.step"
            rim = cq.importers.importStep(str(path)).val()
            for shape, support in ((free, 1.0), (loaded, 0.9452)):
                pad = shape.translate((0, 0, shoulder))
                land = shoulder + shape.BoundingBox().zlen
                hub = rim.translate((0, 0, MOTOR_Y + land - axle.STOP))
                for part, z, fraction in (
                    (sleeve, shoulder, support),
                    (hub, land, 1.0),
                ):
                    self.assertAlmostEqual(part.intersect(pad).Volume(), 0, places=6)
                    (face,) = faces_at(pad, z)
                    area = sum(face.intersect(f).Area() for f in faces_at(part, z))
                    self.assertAlmostEqual(area / face.Area(), fraction, places=4)
                # Separating the wheel by 50 microns should open a measurable gap.
                self.assertAlmostEqual(hub.translate((0, 0, 0.05)).distance(pad), 0.05)

    def test_rim_joint(self):
        data = rows("o-register")
        self.assertEqual({r["hand"] for r in data}, {"FL-RR", "FR-RL"})
        for hand in ("FL-RR", "FR-RL"):
            cases = [r for r in data if r["hand"] == hand]
            self.assertEqual(len(cases), 71)
            self.assertTrue(all(p["pass"] == "1" for p in cases))
            self.assertEqual(
                {int(r["pose"]) for r in cases if r["operation"] == "wrong index"},
                {72, 144, 216, 288},
            )
            for r in cases:
                volume = float(r["common_mm3"])
                if r["fault"] == "1":
                    self.assertGreater(volume, 1e-5)
                elif r["operation"] == "boss face":
                    self.assertAlmostEqual(
                        volume, math.pi * (2.15**2 - 1.3**2) * 0.05, places=6
                    )
                else:
                    self.assertLess(volume, 1e-6)
            for i in range(1, 6):
                selected = [r for r in cases if int(r["station"]) == i]
                self.assertEqual(
                    sum(r["operation"] == "boss face" for r in selected), 2
                )
                self.assertEqual(
                    sum(r["operation"] == "rim drive" for r in selected), 6
                )
                self.assertEqual(
                    sum(r["operation"] == "no rotation" for r in selected), 1
                )

    def test_parts(self):
        counts = groups(True)
        coverage = catalog_rows("integrated/coverage.csv")
        self.assertEqual({p["item"]: int(p["instances"]) for p in coverage}, counts)
        self.assertEqual(sum(counts.values()), 892)
        self.assertEqual(counts["Axle cup"], 4)
        for family in ("Core", "Roller", "Blind bearing", "Outer bearing", "Wheel pin"):
            for station in ("FL", "FR", "RL", "RR"):
                self.assertEqual(counts[family + " " + station], 9)
        parts = CATALOG["rolling"]
        refs = {p["id"] for p in parts["make"] + parts["buy"]} | {
            p["solid"] for p in parts["make"]
        }
        self.assertTrue({"O03", "O04", "O05", "B74", "O08", "D059", "D063"} <= refs)
        for row in coverage:
            self.assertFalse(set(row["references"].split()) - refs, row)
        for p in parts["make"]:
            for f in (p["solid"] + " " + p["additional"]).split():
                self.assertTrue(ASSETS["/parts/" + f].is_file(), f)
        for p in parts["buy"]:
            self.assertTrue(p["part_no"] and p["url"].startswith("https://"), p)

    def test_cups(self):
        for length, part, depth in [
            (4.759, "O08", 4.29),
            (4.76, "D063", 4.39),
            (4.879, "D063", 4.39),
            (4.88, "D059", 4.51),
        ]:
            q = dict(
                installed_mm=length,
                rate_N_mm=12,
                travel_mm=length - 4.51,
                bottom_N=14,
                depth_mm=4.51,
            )
            name, c = select_o(q)
            self.assertEqual(name, part)
            self.assertAlmostEqual(c["depth_mm"], depth)
            self.assertAlmostEqual(c["travel_mm"], length - depth)
            self.assertAlmostEqual(c["bottom_N"], 14 + 12 * (4.51 - depth))
            self.assertLessEqual(
                select_o(q, CUP_ERROR)[1]["travel_mm"],
                select_o(q, -CUP_ERROR)[1]["travel_mm"],
            )
        pairs = rows("o-cup-comparison")
        self.assertEqual(len(pairs), 3840)
        self.assertLess(min(float(p["old_mm"]) for p in pairs), 0.02)
        self.assertGreaterEqual(min(float(p["worst_mm"]) for p in pairs), 0.10)
        for p in report("o-summary")["series"].values():
            self.assertLessEqual(p["max_bottom_N"], 21.829 - 3.03)
            self.assertEqual(p["new_below_0_1"], 0)

    def test_motion_and_thermal(self):
        baseline = {(r["seed"], r["beam"]): r for r in rows("rolling-drive")}
        self.assertEqual(len(baseline), 640)
        for beam in ("broad", "narrow"):
            for p in rows("o-match-" + beam):
                ref = baseline[p["seed"], beam]
                for k in ("forward_m", "strafe_m", "yaw_rad"):
                    self.assertAlmostEqual(float(p[k]), float(ref[k]), delta=1e-6)
        for prefix in ("o-match", "o-trial", "o-drag"):
            check = report(prefix + "-check")
            self.assertEqual((check["passed"], check["force_checks"]), (320, 92160))
            heat = rows(prefix + "-heat")
            self.assertEqual(len(heat), 1920)
            self.assertTrue(
                all(
                    p["pass"] == "1" and float(p["design_C"]) >= float(p["legacy_C"])
                    for p in heat
                )
            )
        fine = rows("o-refined")
        self.assertEqual({float(p["step_ms"]) for p in fine}, {0.25, 0.5, 1})
        self.assertEqual({float(p["zeta"]) for p in fine}, {0.05, 0.10, 0.15})
        self.assertTrue(
            all(
                float(p["stop_gap_mm"]) >= 0.1
                and p["axle_pass"] == "1"
                and p["motion"] == "ok"
                for p in fine
            )
        )
        summary = report("o-summary")
        self.assertEqual(summary["matched_fresh_passes"], 320)
        self.assertEqual([r[0] for r in summary["scope"]], list(range(10, 7801, 10)))
        peak, pause = blocks(
            np.array([[2.0]]), np.array([0.10]), np.array([33.0]), 0, count=1
        )
        self.assertAlmostEqual(peak[0], 33 + 20 * (1 - math.exp(-60 * 0.1 / 9)))
        self.assertEqual(pause[0], 0)

    def test_live_rollers(self):
        bench = Bench()
        client = object()
        for mode, case in (("rolling", "bearing"), ("thick", "thick")):
            bench.command(client, dict(op="supply", mode=mode))
            r = bench.r
            self.assertTrue(r.drive.rolling)
            self.assertEqual(r.drive.drag_case, case)
            self.assertTrue(r.arm())
            r.step()
            self.assertGreater(r.wrench_probe.max_torque, 0.0)
            bench.command(client, dict(op="supply", mode="keyed"))
            self.assertIs(r, bench.r)
            bench.command(client, dict(op="reset"))
