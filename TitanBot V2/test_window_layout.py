"""Independently compare U artwork, CAM, mounted geometry and supply model."""

import csv
import hashlib
import json
import re
import unittest
from collections import Counter

import cadquery as cq
import numpy as np
from sexpdata import loads

from design import ROOT, OUT
from window_board import check
from window_copper import PCB, artwork, network, fields
from window_fit import endpoint_map, exits, box
from window_install import assembly, inspect, BLOCK, TAPE, DEST
from window_layout import Layout
from wire_grid import meshes


def result(name):
    return json.loads((OUT / name).read_bytes())


class ServoBoard(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.copper = artwork()

    def test_board_and_schematic(self):
        pins, holes, layers = self.copper
        xml = check()
        expected = Layout()
        self.assertEqual(len(pins), 125)
        self.assertEqual(len(holes), 58)
        self.assertEqual(
            {f"{r}.{p}": n for (r, p), n in xml.items()},
            {name: row[0] for name, row in pins.items()},
        )
        for name, pad in expected.pads.items():
            np.testing.assert_allclose(pins[name][1:3], pad.pos, atol=1e-5)
            if pad.drill:
                self.assertAlmostEqual(2 * holes[pad.pos], pad.drill)
        self.assertGreater(layers["GND", "In1.Cu"].area, 1400)
        self.assertGreater(layers["V33", "In2.Cu"].area, 1380)
        self.assertGreater(
            layers["VS", "F.Cu"].distance(layers["VOUT", "F.Cu"]), 0.1499
        )
        self.assertEqual(pins["U7.11"][0], "VS")
        self.assertGreater(pins["U1.1"][2], pins["U1.2"][2])
        self.assertLess(pins["U7.1"][2], pins["U7.10"][2])
        self.assertGreater(pins["Y1.1"][2], pins["Y1.4"][2])
        report = (OUT / "window-drc.txt").read_text()
        for finding in ("DRC violations", "unconnected pads", "Footprint errors"):
            self.assertIn("Found 0 " + finding, report)
        self.assertIn("Errors 0  Warnings 0", (OUT / "window-erc.txt").read_text())

    def test_cam_matches_drill_centres(self):
        _, holes, _ = self.copper
        base = ROOT / "exports/cam/window"
        job = json.loads((base / "Window-job.gbrjob").read_text())
        gerbers = {row["Path"] for row in job["FilesAttributes"]}
        self.assertEqual(len(gerbers), 9)
        for path in gerbers:
            self.assertTrue((base / path).read_text().strip().endswith("M02*"))
        tools = {}
        drills = []
        for row in (base / "Window.drl").read_text().splitlines():
            if m := re.fullmatch(r"(T\d+)C([\d.]+)", row):
                tools[m[1]] = float(m[2])
            elif row in tools:
                diameter = tools[row]
            elif m := re.fullmatch(r"X([\d.]+)Y-([\d.]+)", row):
                drills.append(
                    (round(float(m[1]) - 120, 5), round(float(m[2]) - 90, 5), diameter)
                )
        self.assertCountEqual(drills, [(x, y, r * 2) for (x, y), r in holes.items()])
        self.assertEqual(Counter(d for _, _, d in drills), {0.3: 47, 1.02: 9, 1.1: 2})

    def test_power_matrix_replay(self):
        z = result("u-impedance.json")
        self.assertEqual(
            hashlib.sha256(PCB.read_bytes().replace(b"\r\n", b"\n")).hexdigest(),
            z["board_hash"],
        )
        plus, minus, cells, _ = network(self.copper, 0.06)
        self.assertGreater(cells, 90000)
        for label, coarse in (("positive", plus), ("negative", minus)):
            ports = z[label]
            original = np.array(z[label + "_ohm"])
            np.testing.assert_allclose(original, coarse, atol=0.00005)
            # Re-stamp every equivalent branch and inject one amp at each port.
            L = np.zeros((len(ports), len(ports)))
            for a, b, r, _ in z["edges"]:
                if a in ports:
                    i, j = ports.index(a), ports.index(b)
                    L[i, i] += 1 / r
                    L[j, j] += 1 / r
                    L[i, j] -= 1 / r
                    L[j, i] -= 1 / r
            np.testing.assert_allclose(np.linalg.inv(L[1:, 1:]), original, atol=1e-10)
        limits = result("u-window.json")["limits"]
        self.assertEqual(limits["routed_low"], 0)
        self.assertGreater(limits["routed"], 4.75)
        self.assertGreater(limits["fails_extra12"], 0)
        self.assertLess(limits["extra_mohm"], 12)
        self.assertEqual(limits["servo_floor"], 4.8)
        self.assertGreater(limits["legacy_misses"], 0)
        self.assertGreater(limits["catalog_low"], 0)
        self.assertEqual(limits["screened_low"], 0)
        self.assertGreater(limits["screened_margin"], 0)
        self.assertEqual(limits["screened_n12"], 0)
        self.assertGreater(limits["screened_n15"], 0)
        self.assertGreater(limits["screened_extra"], 12)
        self.assertLess(limits["screened_extra"], 15)
        with (OUT / "u-screen.csv").open() as f:
            rows = list(csv.DictReader(f))
        self.assertEqual(len(rows), 108)
        self.assertEqual({float(r["selected_V"]) for r in rows}, {5.04, 5.06, 5.08})
        self.assertEqual({float(r["catalog_V"]) for r in rows}, {4.8, 5.0, 5.2})
        self.assertGreaterEqual(min(float(r["extra12_V"]) for r in rows), 4.8)

    def test_step_and_mesh(self):
        obj, art = assembly()
        self.assertEqual(inspect(obj), [])
        self.assertEqual(json.loads(json.dumps(art)), result("u-art.json"))
        self.assertEqual(
            len(art["tracks"]), len(fields(loads(PCB.read_text()), "segment"))
        )
        self.assertEqual(len(art["packages"]), 26)
        step = cq.importers.importStep(str(DEST / "Window.step")).val()
        self.assertTrue(step.isValid())
        self.assertEqual(len(step.Solids()), 264)
        self.assertAlmostEqual(
            step.Volume(), sum(s.Volume() for _, s, *_ in obj.items), places=3
        )
        self.assertAlmostEqual(BLOCK + 2 * TAPE, 12)
        # An unchanged 12 mm D022 would occupy the upper bond and the laminate.
        tall = cq.Solid.makeBox(9, 4, 12, (55.5, 26.65, 46 + TAPE))
        core = next(s for name, s, *_ in obj.items if "laminate" in name)
        self.assertGreater(tall.intersect(core).Volume(), 4)

    def test_installation_and_failed_exit(self):
        fit = result("u-fit.json")
        for filename, digest in (
            fit["assets"] | result("u-cad.json")["hashes"]
        ).items():
            self.assertEqual(
                hashlib.sha256((ROOT / filename).read_bytes()).hexdigest(),
                digest,
                filename,
            )
        self.assertEqual((fit["contacts"], fit["wires"]), (17, 144))
        self.assertGreater(fit["lower_mm"], 0.4)
        with (OUT / "u-jackets.csv").open() as f:
            rows = list(csv.DictReader(f))
        self.assertEqual(len(set(p["wire"] for p in rows)), 144)
        self.assertAlmostEqual(
            min(float(p["gap_mm"]) for p in rows) - 0.01251, fit["lower_mm"]
        )
        data = result("harness.json")
        rigid = {"fixture " + o["name"]: box(o["at"], o["size"]) for o in data["parts"]}
        bounds = {
            n: np.array([p.min(0), p.max(0)]) for n, p, _ in meshes(DEST / "window.bin")
        }
        ports = endpoint_map()
        self.assertEqual(exits(data["wires"], bounds, ports, rigid)[0], fit["exit_gap"])
        # Deliberately reverse the terminal exit, toward the clamp.
        wire = next(w for w in data["wires"] if w["name"] == "W038")
        wire["points"][-2 if wire["end"] == "PCA.VS" else 1][0] = 50.52
        with self.assertRaises(AssertionError):
            exits(data["wires"], bounds, ports, rigid)
