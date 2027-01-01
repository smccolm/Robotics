"""Reconcile the approved report with the original 4195 design, even after main moves."""
import csv
import hashlib
import io
import json
import posixpath
import re
import subprocess
import unittest
from collections import Counter
from pathlib import Path
from urllib.parse import unquote

HERE = Path(__file__).resolve().parent
BASE = HERE / "baseline"
PREFIX = "TitanBot V2/compact4195/"
REV = "98160007e6ff849e176addff0df504e497218430"
DATA = json.loads((BASE / "data.js").read_text(encoding="utf8").split("=", 1)[1].strip().removesuffix(";"))
GROUPS = DATA["groups"]
DOC = (BASE / "README.md").read_text(encoding="utf8")


class Budget(unittest.TestCase):
    def test_allocations(self):
        self.assertEqual(DATA["revision"], REV)
        self.assertEqual(len(GROUPS), 12)
        used = Counter()
        grams = extra = charger = 0
        for group in GROUPS.values():
            cost = mass = premium = 0
            for _, amount, _, _, delta, item in group["cost"]:
                used[item] += amount
                cost += amount
                premium += delta
            mass = sum(r[1] for r in group["weight"])
            grams += mass
            extra += premium
            self.assertIn(f'[{group["name"]}]', DOC)
            self.assertIn(f"| {cost:.2f} | {mass:.2f} | {premium:.2f} |", DOC)

        for key, (basis, qty, currency, unit) in DATA["prices"].items():
            price = qty * unit * (DATA["cadPerUSD"] if currency == "USD" else 1)
            if basis == "Charger":
                charger += price
            else:
                self.assertAlmostEqual(used[key], price, msg=key)
        self.assertEqual(set(used) - DATA["prices"].keys(), set())
        self.assertAlmostEqual(sum(used.values()), 1395.7372)
        self.assertAlmostEqual(charger, 90.15)
        self.assertAlmostEqual(extra, 517.7848)
        self.assertAlmostEqual(sum(used.values()) + charger + extra, 2003.672)
        self.assertAlmostEqual(grams, 1337.8985)
        self.assertAlmostEqual(sum(DATA["simulation"].values()) - grams, 532.170554, places=5)


class Design(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        try:
            paths = subprocess.check_output(
                ["git", "ls-tree", "--full-tree", "-r", "--name-only", REV],
                cwd=HERE, stderr=subprocess.PIPE,
            )
        except (FileNotFoundError, subprocess.CalledProcessError) as exc:
            raise unittest.SkipTest("Requires local Git history including the design commit") from exc
        cls.files = set(paths.decode().splitlines())

    @staticmethod
    def original(name):
        return subprocess.check_output(["git", "show", f"{REV}:{PREFIX}{name}"], cwd=HERE)

    def rows(self, name):
        return list(csv.DictReader(io.StringIO(self.original(name).decode("utf-8-sig"))))

    def test_frozen_inputs(self):
        release = self.original("studio/release.json")
        self.assertEqual(hashlib.sha256(release).hexdigest(), DATA["releaseSHA256"])
        image = (BASE / "compactAF.png").read_bytes()
        self.assertEqual(hashlib.sha256(image).hexdigest(), json.loads(release)[PREFIX+"studio/renders/compactAF.png"])
        self.assertEqual(len(self.rows("studio/buy.csv")), 189)
        self.assertEqual(len(self.rows("connections.csv")), 175)
        wheel = json.loads(self.original("print-wheel/budget.json"))
        _, price, _, _, extra, _ = GROUPS["wheel"]["cost"][0]
        self.assertAlmostEqual(wheel["cost_CAD"] * 4, price)
        self.assertAlmostEqual(wheel["cart_CAD"], price + extra)
        self.assertAlmostEqual(wheel["mass_g"] * 4, DATA["simulation"]["Wheels, shafts and rollers"])
        scenarios = json.loads(self.original("studio/battery.json"))["scenarios"]
        for case, minutes in (("course", 250.5), ("mixed", 184.0)):
            self.assertEqual(round(scenarios[case]["endurance"]["hours"] * 60, 1), minutes)

    def test_boards_and_lots(self):
        lots = {r["order"]: r for r in self.rows("lots.csv")}
        parts = self.rows("studio/make.csv")
        self.assertEqual(len(parts), 76)
        self.assertEqual(len(DATA["boards"]), 8)
        self.assertEqual(sum(b["count"] for b in DATA["boards"]), 13)
        self.assertEqual({b["lot"] for b in DATA["boards"]}, set(lots))
        costs = {r[0]: r for g in GROUPS.values() for r in g["cost"] if r[2] == "PCB lot / 5"}
        for board in DATA["boards"]:
            name = board["name"]
            part = next(r for r in parts if r["id"] == board["id"])
            lot = lots[board["lot"]]
            self.assertEqual((name, board["count"]), (part["item"], int(part["quantity"])))
            self.assertEqual((board["size"], board["layers"]), (lot["mm"], int(lot["Cu_layers_35um"])))
            self.assertIn(f'{board["layers"]} layers 35 um', part["route"])
            item = costs[board["lot"]+" bare boards"]
            self.assertAlmostEqual(item[1] + item[4], float(lot["USD"]) * DATA["cadPerUSD"])
            for path in (f"boards/{name}/{name}.kicad_sch", f"boards/{name}/{name}.kicad_pcb",
                         f"cam/{name}/{name}-job.gbrjob", f"checks/{name}-drc.txt"):
                self.assertIn(PREFIX + path, self.files)

    def test_links(self):
        report = (BASE / "report.html").read_text(encoding="utf8")
        targets = re.findall(r'data-file="([^"]+)"', report)
        for group in GROUPS.values():
            self.assertTrue(group["sources"])
            targets.extend(group["sources"].values())
        paths = [posixpath.normpath(PREFIX + path) for path in targets]
        for kind, sha, path in re.findall(r'Robotics/(tree|blob)/(\w+)/([^\s"]+)', DOC + json.dumps(DATA)):
            self.assertEqual(sha, REV)
            paths.append(unquote(path).rstrip("/"))
        for path in set(paths):
            self.assertTrue(path in self.files or any(f.startswith(path+"/") for f in self.files), path)
        for path in re.findall(r'(?:href|src)="([^"#]+)"', report):
            if "://" not in path:
                self.assertTrue((BASE / path).is_file(), path)
