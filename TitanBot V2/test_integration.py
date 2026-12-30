"""Installed N checks exercise shipped artifacts as well as the live plant."""

import hashlib
import json
import math
import unittest
import numpy as np

from design import OUT, ROOT
from lab import ASSETS, Bench, CATALOG
from registered_bom import DEST, groups, rows
from wire_grid import meshes


def report(file):
    return json.loads((OUT / (file + ".json")).read_bytes())


class IntegratedTests(unittest.TestCase):
    def test_axle_movie(self):
        from wheel_axle_video import measure

        samples = rows("../results/wheel-axle-video.csv")
        self.assertEqual([int(x["station"]) for x in samples], list(range(1, 10)))
        for x in samples:
            self.assertLess(abs(float(x["measured_turns"]) + 5), 0.01)
            self.assertLessEqual(int(x["longest_gap_frames"]), 3)
        valid = np.linspace(0, -10 * np.pi, 61)
        self.assertAlmostEqual(measure(valid)[3], -5)
        for invalid in (
            valid * 0,
            -valid,
            valid * 0.8,
            np.where(abs(valid + 10) < 1, np.nan, valid),
        ):
            with self.assertRaises(ValueError):
                measure(invalid)

    def test_keyed_placements(self):
        # Use actual triangle coordinates and independently recover the signed
        # journal endpoints. A symmetric-pin test misses a 180-degree reversal.
        count = 0
        for name, p, part in meshes(DEST / "integration.bin"):
            if not name.startswith("Wheel pin "):
                continue
            count += 1
            label = part["layer"]
            angle = math.tau * (int(name.split()[-1]) - 1) / 9
            side = 1 if label[1] == "L" else -1
            front = 1 if label[0] == "F" else -1
            unit = np.array(
                [-front * math.cos(angle), side, front * math.sin(angle)]
            ) / math.sqrt(2)
            offset = p - [
                front * 60.4 - 24.8 * math.sin(angle),
                side * 62,
                15.15 - 24.8 * math.cos(angle),
            ]
            z = offset @ unit
            self.assertAlmostEqual(z.max(), 17.56, places=4, msg=name)
            self.assertAlmostEqual(z.min(), -16.55, places=4, msg=name)
            radius = np.linalg.norm(offset - z[:, None] * unit, axis=1)
            self.assertGreater(radius[z > 16.8].max(), 1.59)
            self.assertLess(radius[z < 0].max(), 0.901)
        self.assertEqual(count, 36)
        installed = rows("../results/keyed-installed.csv")
        self.assertEqual(len(installed), count)
        self.assertLess(max(float(r["max_vertex_error_mm"]) for r in installed), 1e-5)

    def test_collision_report_and_meshes(self):
        fit = report("keyed-wire-fit")
        static = report("keyed-clearance")
        self.assertFalse(fit["exceptions"])
        self.assertGreaterEqual(fit["lower_mm"], 0.4)
        self.assertEqual(fit["wires"], 124)
        for path, expected in fit["sha256"].items():
            self.assertEqual(
                hashlib.sha256((ROOT / path).read_bytes()).hexdigest(), expected
            )
        self.assertEqual(static["parts"], fit["parts"])
        self.assertEqual(static["checked_solids"], static["parts"])
        self.assertFalse(static["clashes"])
        self.assertEqual(static["wheel_screws"], 20)
        for shot in ("registered", "monitor", "driveN", "wheelN", "boardN", "powerN"):
            meta = json.loads((ROOT / f"renders/{shot}.json").read_bytes())
            self.assertEqual(meta["parts"], fit["parts"])
            for field, path in (
                ("assembly", "exports/assembly.bin"),
                ("supplement", "fabrication/preload/spring.bin"),
                ("registered", "fabrication/registered/integration.bin"),
            ):
                self.assertEqual(meta[field + "_sha256"], fit["sha256"][path])
            self.assertTrue(ASSETS["/" + shot + ".png"].is_file())

        cuts = report("keyed-sections")
        for name, sha in cuts["inputs"].items():
            self.assertEqual(
                hashlib.sha256(
                    (ROOT / "fabrication/hub" / name).read_bytes()
                ).hexdigest(),
                sha,
            )
        for name, sha in cuts["sections"].items():
            meta = json.loads((ROOT / f"renders/{name}.json").read_bytes())
            self.assertEqual(meta["section_sha256"], sha)
            self.assertTrue(ASSETS["/" + name + ".png"].is_file())

    def test_catalog(self):
        counts = groups()
        coverage = rows("registered/coverage.csv")
        self.assertEqual(counts, {p["item"]: int(p["instances"]) for p in coverage})
        self.assertEqual(sum(counts.values()), report("keyed-clearance")["parts"])
        c = CATALOG["keyed"]
        purchased = {r["id"] for r in c["buy"]}
        custom = {r["id"] for r in c["make"]}
        self.assertFalse(purchased & {"B02", "B03", "B19", "B42", "B43", "B44", "B45"})
        self.assertTrue({"B72", "B73", "J01", "J02"} <= purchased)
        self.assertTrue({"N03-axle", "TB-N01", "N01-support"} <= custom)
        available = purchased | custom | {q["solid"] for q in c["make"]}
        for item in coverage:
            self.assertFalse(set(item["references"].split()) - available, item)
        for part in c["make"]:
            for file in (part["solid"] + " " + part["additional"]).split():
                self.assertTrue(ASSETS["/parts/" + file].is_file(), file)
        for part in c["buy"]:
            self.assertTrue(
                part["part_no"] and part["url"].startswith("https://"), part
            )
        self.assertTrue(ASSETS["/registered/Titan-V2-N.step"].is_file())

    def test_supply_switch(self):
        lab = Bench()
        client = object()
        self.assertEqual(lab.rail, "rolling")
        for mode in ("seated", "installed", "keyed"):
            lab.command(client, dict(op="supply", mode=mode))
            rig = lab.r
            rig.step()
            self.assertEqual(rig.drive.keyed, mode == "keyed")
            self.assertEqual(rig.state()["power"] is None, mode != "keyed")
        self.assertTrue(rig.arm())
        rig.axes = [1, 0, 0, 0.9, 0.98]
        rig.step()
        sample = rig.state()["power"]
        self.assertFalse(sample["contact_solver"])
        self.assertAlmostEqual(sample["servo_A"], 1.45)
        self.assertGreater(sample["servo_margin_V"], 0)
        self.assertLess(sample["servo_V"], 5.0)
        rig.stop()
        rig.step()
        self.assertEqual(rig.state()["power"]["servo_A"], 0.0)
        lab.command(client, dict(op="reset"))
        lab.command(client, dict(op="payload"))
        lab.r.step()
        self.assertTrue(lab.r.state()["power"]["contact_solver"])

    def test_sheet_convergence(self):
        from monitor_copper import artwork

        copper, holes, pads = artwork()
        self.assertEqual(len(holes), 11)
        self.assertEqual(len(pads), 24)
        self.assertIn(("SW", "F"), copper)
        s = report("monitor-sheet")
        self.assertLess(s["relative_change"], 0.025)
        self.assertAlmostEqual(s["remaining_mOhm"] + s["pair_mOhm"], 2)
        self.assertGreater(s["remaining_mOhm"], 0)
        self.assertEqual(s["physical_checks"], 0)
