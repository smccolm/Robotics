"""Check the manufactured guard, installed example and replayed AE trials."""
import hashlib
import json
import unittest
import zipfile

import cadquery as cq
import numpy as np

from current_bom import read
from design import ROOT, OUT
from guard import MASS, SLIDE
from lab import ASSETS, CATALOG, Bench
from mounted_report import rows
from rear_study import release


def report(key):
    return json.loads((OUT / f"ae-{key}.json").read_bytes())


def digest(path):
    with path.open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


class Guard(unittest.TestCase):
    def test_single_solid(self):
        folder = ROOT / "fabrication/guard"
        doc = report("solid")
        for name, checksum in doc["sha256"].items():
            self.assertEqual(digest(folder / name), checksum)
        item = cq.importers.importStep(str(folder / "AE01.step")).val()
        self.assertTrue(item.isValid())
        self.assertEqual(len(item.Solids()), 1)
        self.assertAlmostEqual(item.Volume() * .0027, doc["guard_g"], places=3)
        for s in (-1, 1):
            for z in (3.1, 42.9):
                self.assertTrue(item.isInside((-123, s*36, z)))
                self.assertFalse(item.isInside((-126, s*36, z)))
            for dy, dz in ((10.53, 0), (0, 18.40)):
                self.assertFalse(item.isInside((-204, s*20+dy, 55+dz)))
                self.assertTrue(item.isInside((-204, s*20+dy*1.003, 55+dz*1.003)))
        for shot in ("guardAE", "sideAE", "robotAE"):
            manifest = json.loads((ROOT / f"renders/{shot}.json").read_bytes())
            self.assertEqual(manifest["panel_sha256"], doc["sha256"]["guard.bin"])

    def test_seating(self):
        joined = {"AE01 guard 1"}
        pairs = rows("ae-joints")
        for _ in range(len(pairs)):
            for r in pairs:
                self.assertLess(float(r["interference_mm3"]), 1e-6)
                edge = {r["first"], r["second"]}
                if joined & edge:
                    joined.update(edge)
        bolts = rows("ae-seat")
        self.assertEqual(len(joined), 27)
        self.assertEqual(len(bolts), 4)
        self.assertEqual(len(joined)+len(bolts), report("solid")["items"])
        self.assertEqual({(int(r["deck_z"]), round(float(r["y_mm"]))) for r in bolts},
                         {(z, y) for y in (-36, 36) for z in (0, 43)})
        for r in bolts:
            self.assertAlmostEqual(float(r["x_mm"]), -126, places=3)
            self.assertTrue(0 < float(r["nominal_thread_gap_mm"]) < .15)
            self.assertEqual(float(r["thread_engagement_mm"]), 5)

    def test_guard_gaps(self):
        checks = rows("ae-clearance")
        for build in ("O", "AE"):
            leads = [r for r in checks if r["build"] == build]
            self.assertEqual(len({r["lead"] for r in leads}), 144)
            self.assertGreater(min(float(r["lower_mm"]) for r in leads), 6.)
        fit = rows("ae-fit")
        self.assertTrue(any(r["adjacent"].endswith(" slide") for r in fit))
        self.assertGreater(min(float(r["gap_mm"]) for r in fit), 1.99)

    def test_mount_and_gravity(self):
        bench = Bench()
        bench.command(object(), dict(op="supply", mode="levelled"))
        self.assertTrue(bench.levelled)
        self.assertAlmostEqual(bench.r.m.body("AE_mount").mass[0], MASS)
        doc = report("gravity")
        self.assertEqual((doc["slide"], doc["kg"]), (SLIDE, MASS))
        self.assertTrue(doc["reverse"][0].startswith("AE_guard"))
        for kw in ({"fixed": True}, {"gravity": 0}):
            p, t, _ = release(guarded=True, **kw)
            self.assertIsNone(t)
            self.assertLess(np.ptp(p[:, 3]), 1e-6)
        p, hit, penetration = release(guarded=True)
        self.assertLess(abs(hit-doc["fine"]), .2)
        self.assertLess(penetration, .15)
        self.assertTrue(59 < hit < 62)
        np.testing.assert_allclose(p, doc["free"], atol=.01)

    def test_deflection(self):
        data = rows("ae-fea")
        self.assertEqual(len(data), 36)
        for case in ("seat", "press", "side", "snag", "front", "own5g"):
            def travel(v):
                subset = [r for r in data if r["version"] == v and r["case"] == case]
                self.assertEqual(len(subset), 3)
                return [float(r["max_mm"]) for r in sorted(subset, key=lambda r: -float(r["pitch_mm"]))]
            ac, ae = travel("AC"), travel("AE")
            self.assertLess(ae[-1], .08)
            self.assertLess(ae[-1], ac[-1]*.5)
            self.assertLess(abs(ae[-1]-ae[-2]), .08*ae[-1])
            if case == "snag":
                self.assertLess(ae[-1], ac[-1]*.04)

    def test_motion_and_interlocks(self):
        plan = rows("ae-plan")
        missions = [r for r in plan if r["group"] in ("broad", "narrow", "slow", "fast")]
        faults = [r for r in plan if r not in missions]
        new = rows("ae-new")
        self.assertEqual((len(missions), len(faults), len(new)), (704, 96, 640))
        self.assertTrue(all(r["latched"] == "1" and r["power_end"] == "0" for r in faults))
        for r in missions + new:
            self.assertEqual((r["pass"], float(r["stand_contact"]), r["mixed_pair"]), ("1", 0., "0"))
            self.assertGreater(float(r["stand_gap_mm"]), .5)
        cuts = rows("ae-cuts")
        self.assertEqual(len(cuts), 960)
        self.assertTrue(all(float(r["first_25mm_ms"]) < 0 for r in cuts))
        self.assertEqual(sum(int(r["pass"]) for r in rows("ae-reaction")), 320)

    def test_installed_step(self):
        doc = report("installed")
        fab = ROOT / "fabrication"
        archive = fab / "current/TitanBot-AE.zip"
        self.assertEqual(digest(archive), doc["zip_sha256"])
        with zipfile.ZipFile(archive) as z:
            self.assertEqual(z.namelist(), ["TitanBot-AE.step"])
            with z.open("TitanBot-AE.step") as item:
                self.assertEqual(hashlib.file_digest(item, "sha256").hexdigest(), doc["sha256"])
        for name, sha in doc["inputs"].items():
            self.assertEqual(digest(fab / (name + ".step")), sha, name)
        paths = {r["path"] for r in read("current/instances.csv")}
        self.assertEqual(len(paths), doc["items"])
        self.assertEqual(len(paths), 1992)
        self.assertGreaterEqual(doc["solids"], len(paths))
        contacts = doc["contacts"]
        self.assertEqual(set(contacts["seats"]), {"Base/Bridge_1", "Bay/Y01_Keel_1"})
        for seat in contacts["seats"].values():
            self.assertLess(max(seat["gap_mm"], seat["overlap_mm3"]), 1e-6)
        self.assertEqual(set(contacts["switch_tails"]), {r["wire"] for r in rows("ac-tails")})
        for joint in contacts["switch_tails"].values():
            self.assertIn(joint["tail"], paths)
            self.assertLess(joint["gap_mm"], 1e-6)
        self.assertEqual({p.split("/")[0] for p in paths}, set(doc["groups"]))
        self.assertIn("Rear/AE01_guard_1", paths)
        removed = {r["O_name"] for r in read("current/superseded.csv")}
        self.assertTrue({"Pillar40_2", "Pillar40_4", "M3x8_3"} <= removed)
        self.assertFalse(any("Base/" + r in paths for r in removed))

    def test_inventory(self):
        parts = CATALOG["current"]
        make = {r["id"]: r for r in parts["make"]}
        self.assertTrue({"AE01", "Y01", "AB01", "Z02", "AA01", "AD01-G6", "Q01"} <= make.keys())
        self.assertEqual(make["D003"]["quantity"], "6")
        for r in make.values():
            for name in (r["solid"], *r["additional"].split()):
                self.assertTrue(ASSETS["/parts/" + name].is_file(), name)
        for r in parts["buy"]:
            self.assertTrue(r["part_no"] and r["supplier"] and r["url"].startswith("https://"))
        leads = read("current/wires.csv")
        self.assertEqual(len({r["wire"] for r in leads}), 144)
        self.assertTrue(all(r["start"] and r["end"] and float(r["routed_mm"]) > 0 for r in leads))
        self.assertEqual({r["wire"] for r in leads if "HOLD" in r["instruction"]}, {"W087", "W119"})
