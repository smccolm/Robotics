"""TB-W01 comparison against the U01 artwork, controller and motion cases."""

import csv
import hashlib
import json
import math
import unittest
import tempfile
from pathlib import Path
from collections import Counter

import cadquery as cq
import numpy as np

from design import ROOT, OUT
from bleed_heat import model, PART_W
from bleed_capture import screen, HEADER
from bleed_study import profile, decay, corners, stress
from lab import Bench
from validation import setup
from verified_pwm import Gate, Timing
from verified_trials import evaluate, PLAN, COLUMNS
from window_board import check
from window_copper import artwork, network
from window_install import assembly, inspect
from window_layout import Layout

DIR = ROOT / "electronics/bleed"
PCB = DIR / "Bleed.kicad_pcb"


def result(key):
    return json.loads((OUT / ("w-" + key + ".json")).read_bytes())


def records(path):
    with path.open() as f:
        return list(csv.DictReader(f))


class WBoard(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.geometry = artwork(PCB)

    def test_connected_parts(self):
        pins, holes, layers = self.geometry
        xml = check(OUT / "Bleed.xml", True)
        self.assertEqual(
            {f"{k}.{i}": n for (k, i), n in xml.items()},
            {k: v[0] for k, v in pins.items()},
        )
        self.assertEqual((len(pins), len(holes)), (133, 62))
        self.assertGreater(
            layers["VS", "F.Cu"].distance(layers["VOUT", "F.Cu"]), 0.1499
        )
        self.assertEqual(
            (DIR / "ports.csv").read_text(),
            (DIR.parent / "window/ports.csv").read_text(),
        )
        parts = {r["ref"]: r["part"] for r in records(DIR / "parts.csv")}
        self.assertEqual(len(parts), 30)
        self.assertEqual(parts["C4"], "C0805C333J5RACTU")
        for i in range(3, 7):
            key = f"R{i}"
            self.assertEqual(parts[key], "RC1206FR-07240RL")
            self.assertEqual(
                (pins[key + ".1"][0], pins[key + ".2"][0]), ("VOUT", "GND")
            )
        for name, p in Layout(True).pads.items():
            np.testing.assert_allclose(pins[name][1:3], p.pos, atol=1e-5)
        for word in ("DRC violations", "unconnected pads", "Footprint errors"):
            self.assertIn("Found 0 " + word, (OUT / "bleed-drc.txt").read_text())
        self.assertIn("Errors 0  Warnings 0", (OUT / "bleed-erc.txt").read_text())
        folder = ROOT / "exports/cam/bleed"
        job = json.loads((folder / "Bleed-job.gbrjob").read_text())
        self.assertEqual(len(job["FilesAttributes"]), 9)
        for row in job["FilesAttributes"]:
            self.assertTrue((folder / row["Path"]).read_text().strip().endswith("M02*"))
        drill = (folder / "Bleed.drl").read_text().splitlines()
        self.assertCountEqual(
            [
                (
                    round(float(line[1:].split("Y")[0]) - 120, 5),
                    round(-float(line.split("Y")[1]) - 90, 5),
                )
                for line in drill
                if line.startswith("X")
            ],
            list(holes),
        )
        self.assertEqual(
            Counter(round(2 * r, 2) for r in holes.values()), {0.3: 51, 1.02: 9, 1.1: 2}
        )

    def test_wiring_and_cad(self):
        cad = result("cad")
        fit = result("fit")
        for path, digest in (fit["assets"] | cad["hashes"]).items():
            self.assertEqual(
                hashlib.sha256((ROOT / path).read_bytes()).hexdigest(), digest
            )
        self.assertEqual((fit["wires"], fit["contacts"]), (144, 17))
        self.assertGreater(fit["lower_mm"], 0.4)
        self.assertGreater(fit["exit_gap"][3], 0.4)
        self.assertGreater(fit["rigid"][2], 0)
        a, art = assembly(True)
        self.assertFalse(inspect(a))
        self.assertEqual(result("art")["packages"], art["packages"])
        solid = cq.importers.importStep(
            str(ROOT / "fabrication/bleed/Bleed.step")
        ).val()
        self.assertTrue(solid.isValid())
        self.assertEqual(len(solid.Solids()), 284)
        self.assertAlmostEqual(
            solid.Volume(), sum(s.Volume() for _, s, *_ in a.items), places=3
        )

    def test_formed_pullup(self):
        from bleed_bias import form, stripped, STEP

        harness = json.loads((OUT / "harness.json").read_bytes())
        feed = next(w for w in harness["wires"] if w["name"] == "W069")
        art = result("bias")
        shapes, fresh = form(harness)
        for key, value in fresh.items():
            self.assertEqual(art[key], value)
        self.assertEqual(hashlib.sha256(STEP.read_bytes()).hexdigest(), art["step_sha256"])
        loaded = cq.importers.importStep(str(STEP)).val()
        self.assertTrue(loaded.isValid())
        self.assertEqual(len(loaded.Solids()), 3)
        self.assertAlmostEqual(loaded.Volume(), sum(s.Volume() for s in shapes), places=5)
        body, v5, oe = shapes
        board, _ = assembly(True)
        items = {key: s for key, s, *_ in board.items}
        land = items["W01 land J2.1 1"]
        core, _ = stripped(feed)
        self.assertGreater(core.distance(body), 0.4)
        self.assertGreater(core.distance(oe), 0.4)
        for one, two in ((oe, land), (v5, core), (body, v5), (body, oe)):
            self.assertLess(one.distance(two), 1e-6)
            self.assertLess(one.intersect(two).Volume(), 1e-7)
        self.assertAlmostEqual(oe.distance(items["W01 laminate 1"]), 0.035, places=5)
        self.assertGreater(v5.distance(oe), 1)
        self.assertGreaterEqual(art["lap_mm"], 1.25)
        self.assertGreaterEqual(art["land_mm"], 0.90)
        self.assertGreaterEqual(min(art["bend_radii_mm"]), 1.0)
        self.assertGreaterEqual(art["wire_gap"][0], 0.40)
        self.assertGreaterEqual(art["splice_stop_mm"], 0.40)
        self.assertGreater(art["other_rigid_gap"][0], 0.40)
        # Moving the foot 0.05 mm off J2 must produce a measurable gap.
        self.assertAlmostEqual(oe.translate((0, 0, 0.05)).distance(land), 0.05, places=5)

    def test_electrical_ports(self):
        data = result("impedance")
        self.assertEqual(
            hashlib.sha256(PCB.read_bytes().replace(b"\r\n", b"\n")).hexdigest(),
            data["board_hash"],
        )
        pos, ret, _, _ = network(self.geometry, 0.04)
        for name, actual in (("positive", pos), ("negative", ret)):
            ports = data[name]
            self.assertEqual(
                ports[-4:],
                [f"R{i}." + ("1" if name == "positive" else "2") for i in range(3, 7)],
            )
            mat = np.zeros((len(ports), len(ports)))
            for a, b, r, _ in data["edges"]:
                if a in ports:
                    i, j = ports.index(a), ports.index(b)
                    mat[i, i] += 1 / r
                    mat[j, j] += 1 / r
                    mat[i, j] -= 1 / r
                    mat[j, i] -= 1 / r
            np.testing.assert_allclose(actual, np.linalg.inv(mat[1:, 1:]), atol=1e-10)

    def test_discharge_and_inrush(self):
        analog = result("spice")
        deck = (DIR / "bleed.cir").read_bytes().replace(b"\r\n", b"\n")
        self.assertEqual(analog["data_sha256"], hashlib.sha256(deck).hexdigest())
        for key, case in [
            ("u", (1, 0, 470, 0, 253)),
            ("first", (276, 3, 564, 1, math.inf)),
            ("open1", (245, 3, 564, 1, math.inf)),
            ("open2", (245, 2, 564, 1, math.inf)),
        ]:
            t = analog[key]["half_ms"]
            self.assertAlmostEqual(t, decay(*case)[2], delta=0.01)
            self.assertEqual(key == "open1", t < 180)
        self.assertLess(analog["peak_A"][1], 1.62)
        self.assertGreater(analog["peak_A"][0], 3)
        for row in corners():
            if row[0] == "feed":
                self.assertIsNone(row[7])
        for t in (profile(), profile("slow"), profile("fast"), Timing(capacitance=470)):
            g = Gate(t)
            for now in range(0, 500, 10):
                g.command(now, True, 1500, 96, False)
            self.assertGreater(g.accepted, 15)
            for now in range(500, 680, 10):
                g.command(now, False, 1500, 0, False)
            self.assertEqual(g.voltage < 0.5, bool(t.bleeders))
            self.assertFalse(g.power)
            self.assertFalse(sum(g.bleed_A))
            if t.bleeders:
                self.assertAlmostEqual(
                    g.state()["bleed_mA"],
                    sum(g.voltage * 1000 / r for r in t.bleeders),
                    delta=0.006,
                )

    def test_heat_spreading(self):
        field = result("field")
        self.assertEqual((field["ny"], field["nx"]), (249, 102))
        self.assertAlmostEqual(np.max(field["rise_K"]), field["pad_K"], delta=0.01)
        self.assertGreater(field["original_K"] - field["pad_K"], 5.9)
        temperatures = []
        for art in (artwork(PCB, narrow=True), self.geometry):
            transfer, pads, shape = model(art, 0.35, 12, 0.4, True)
            heat = transfer @ ([PART_W] * 4 + [0.09, 0.07, 0.062])
            temperatures.append(max(heat[i].max() for i in pads[:4]))
        self.assertLess(temperatures[1], temperatures[0])
        self.assertAlmostEqual(temperatures[1], field["pad_K"], delta=0.4)
        slow = next(
            r
            for r in records(OUT / "w-heat.csv")
            if r["case"] == "bank" and float(r["h_W_m2K"]) == 6
        )
        self.assertGreater(float(slow["board_max_K"]) + 31, 70)

    def test_analog_capture(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "synthetic.csv"

            def trace(tau=40000, ramp=2300, amp=1.4, rebound=False):
                with path.open("w", newline="") as f:
                    w = csv.writer(f)
                    w.writerow(HEADER)
                    for t in [*range(-1500, 5500, 5), *range(5500, 351000, 250)]:
                        v = (
                            5.06
                            * min(1, max(0, t - 150) / ramp)
                            * math.exp(-max(0, t - 128000) / tau)
                        )
                        if rebound and t == 335000:
                            v = 1.0
                        w.writerow(
                            [
                                t,
                                int(0 <= t < 100000),
                                int(0 <= t < 128000),
                                5.06,
                                v,
                                amp if 150 <= t < 150 + ramp else 0,
                            ]
                        )
                return screen(path, 1, 5, 5)["findings"]

            self.assertEqual(trace(), [])
            self.assertIn("switch current", trace(amp=2))
            self.assertIn("rise or extrapolated delay", trace(ramp=780))
            self.assertIn("residual voltage", trace(tau=120000))
            self.assertIn("residual voltage", trace(rebound=True))
            with self.assertRaises(ValueError):
                screen(ROOT / "bench/bleed-template.csv", 1, 5, 5)

    def test_toggle_during_ramp(self):
        g = Gate(profile("slow"))
        g.allow(True)
        g.advance(2000)
        half = g.rail(g.time)
        self.assertAlmostEqual(half, 2.53)
        g.allow(False)
        self.assertFalse(g.power)
        self.assertFalse(g.q)
        self.assertAlmostEqual(g.rail(g.time), half)
        self.assertLess(g.rail(180000), 0.5)
        # Disallow an early restart even if the switch is already off.
        g = Gate(profile())
        g.command(0, True, 1500, 96, False)
        g.command(10, False, 1500, 96, False)
        self.assertFalse(g.command(20, True, 1500, 96, False))
        self.assertEqual(g.failure, "dwell")
        self.assertFalse(g.power)

    def test_sustained_load_and_trip(self):
        samples, limits = stress()
        self.assertEqual((len(samples), len(limits)), (324, 1296))
        self.assertTrue(all(r[13] > 4.80 and r[15] > 0.39 for r in samples))
        self.assertTrue(all(r[11] < 4.25 for r in samples if r[0] != "stress"))
        self.assertGreater(max(r[11] for r in samples), 5.30)
        for mode in ("startup", "steady", "stress"):
            states = Counter(r[-1] for r in limits if r[0] == mode)
            self.assertEqual(states, result("electric")[mode]["monitor_states"])
            self.assertEqual(states["armed"] == 432, mode != "stress")
        self.assertTrue(all(r[-2] <= 200 for r in limits if r[-1] != "armed"))

    def test_dashboard(self):
        b = Bench()
        owner = object()
        b.command(owner, dict(op="supply", mode="bleed"))
        r = b.r
        self.assertEqual(r.gate.p, profile())
        b.command(owner, dict(op="inspect", session=r.ctrl.session))
        b.command(owner, dict(op="arm"))
        for _ in range(15):
            r.step()
        self.assertTrue(r.gate.q)
        self.assertAlmostEqual(r.gate.state()["bleed_mA"], 84.33, places=2)
        b.command(owner, dict(op="fault", name="pwm_stop"))
        for _ in range(19):
            r.step()
        self.assertTrue(r.gate.latched)
        self.assertLess(r.gate.voltage, 0.5)
        self.assertFalse(r.arm())

    def test_missions(self):
        m = records(OUT / "w-missions.csv")
        baseline = records(OUT / "v-missions.csv")
        self.assertEqual(len(m), sum(PLAN.values()))
        self.assertEqual(
            [(r["seed"], r["group"]) for r in baseline],
            [(r["seed"], r["group"]) for r in m],
        )
        for r in m:
            fault = r["group"] in ("fault", "release_bus", "read_error")
            self.assertEqual(int(r["pass"]), int(not fault))
            if fault:
                self.assertEqual(
                    (
                        r["final_trip"],
                        r["latched"],
                        r["power_end"],
                        r["torque_enabled_end"],
                    ),
                    ("7", "1", "0", "0"),
                )
        stats = result("study")["missions"]
        self.assertEqual(
            (stats["unique"], stats["passes"], stats["tripped"]), (320, 704, 96)
        )
        for name in ("broad", "slow", "fast", "release_bus"):
            units, probes = setup("o-trial", "broad")
            row, _ = evaluate((name, 0, units[0], probes[0]), True)
            self.assertEqual(
                dict(zip(COLUMNS, map(str, row))),
                next(r for r in m if r["group"] == name),
            )
