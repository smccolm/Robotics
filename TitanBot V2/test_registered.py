"""N regression tests, including known rejected assemblies and monitor faults."""

from collections import Counter
import csv
import json
import unittest
import hashlib
from xml.etree import ElementTree as ET

from control import API, Controller
from design import ROOT, OUT
from meter import sample, ocv
from wheel_motion import screw, spindle, ORDER
from wheel_process import FOLDER


def read(name):
    with (OUT / (name + ".csv")).open() as f:
        return list(csv.DictReader(f))


class RegisteredTests(unittest.TestCase):
    def test_turns(self):
        for i in range(5):
            start = 7 + ORDER.index(i) * 5.8
            entered = screw(start + 1.05, i)
            seated = screw(start + 5.30, i)
            self.assertAlmostEqual(seated.degrees - entered.degrees, 13 * 360)
            self.assertAlmostEqual(seated.z - entered.z, 5.2)
            self.assertAlmostEqual(seated.clearance, 0, places=12)
            self.assertGreater(screw(start + 5.75, i).clearance, 16)
        for i in range(9):
            finish = 45.1 if not i else 46 + (i - 1) * 4 + 0.38 + 0.65 + 2.62
            begin = finish - (1.67 if i else 3.10)
            self.assertAlmostEqual(spindle(begin, i).degrees, 1800)
            self.assertAlmostEqual(spindle(begin, i).z, 2.25)
            self.assertAlmostEqual(spindle(finish, i).degrees, 0)
        rows = read("wheel-drivers")
        self.assertEqual(Counter(r["tool"] for r in rows), {"cross": 5, "hex": 9})
        self.assertTrue(all(0 < float(r["max_deg_per_frame"]) < 45 for r in rows))

    def test_assembly_paths(self):
        r = read("wheel-paths")
        self.assertEqual(Counter(t["hand"] for t in r), {"FL-RR": 334, "FR-RL": 334})
        self.assertTrue(all(t["pass"] == "1" for t in r))
        collisions = [t for t in r if float(t["intersection_mm3"]) > 1e-5]
        self.assertEqual(len(collisions), 10)
        self.assertTrue(all(t["negative_control"] == "1" for t in collisions))
        for hand in ("FL-RR", "FR-RL"):
            alt = read("roller-nuts-" + hand)
            self.assertEqual(
                {r["end"] for r in alt if float(r["overlap_mm3"]) > 0.01}, {"-1", "1"}
            )
        probes = read("keyed-joint-probes")
        self.assertEqual(len(probes), 40)
        self.assertTrue(
            all(
                float(q["missing_mm3"]) == 0.05 * int(q["negative_control"])
                for q in probes
            )
        )
        with (FOLDER / "registered-parts.csv").open() as f:
            parts = list(csv.DictReader(f))
        self.assertEqual(len(parts), 7)
        for r in parts:
            self.assertEqual(
                hashlib.sha256((FOLDER / r["file"]).read_bytes()).hexdigest(),
                r["sha256"],
            )

    def test_monitor(self):
        self.assertEqual(API.monitor_ok(1, 0x5449, 0x2272, 0x6127, 8), 0x44)
        self.assertEqual(API.monitor_ok(0, 0x5449, 0x2260, 0x4127, 8), 0x41)
        for args in [
            (0x5449, 0x2260, 0x6127, 8),
            (0, 0x2270, 0x6127, 8),
            (0x5449, 0x2270, 0x6120, 8),
            (0x5449, 0x2270, 0x6127, 0),
            (0x5449, 0x2270, 0x6127, 12),
        ]:
            self.assertFalse(API.monitor_ok(1, *args))
        self.assertEqual(API.monitor_amps(1, -800), -1)
        self.assertAlmostEqual(API.monitor_amps(0, 4000), 1, 6)
        self.assertFalse(
            json.loads((OUT / "firmware-metered.json").read_text())["upload"]
        )
        for v, a, status in [
            (6.89, 4.46, 3),
            (6.91, 4.46, 1),
            (6.74, 2, 3),
            (8.51, 0, 3),
            (7.4, 5.61, 4),
            (7.4, -4.46, 4),
            (7.4, 4.44, 1),
        ]:
            c = Controller()
            c.use_metered()
            self.assertTrue(c.send(0, 1))
            c.tick(0, v=v, a=a)
            self.assertEqual(c.state, status)

    def test_local_voltage(self):
        self.assertEqual(ocv(0.5), 7.44)
        y = sample(7.6, 1.5, 2.3, (1.5, 0.75, 0.75), 0.85, 5.02)
        self.assertAlmostEqual(y[0], 7.05197, 5)
        self.assertAlmostEqual(y[1], 5.06348, 5)
        r = read("meter-corners")
        self.assertEqual(len(r), 432)
        self.assertEqual(sum(t["state"] == "3" and t["ocv"] == "7.4" for t in r), 96)
        cases = [t for t in r if t["ocv"] == "7.6"]
        self.assertEqual(len(cases), 144)
        self.assertTrue(
            all(t["disable_ms"] == "200" and t["state"] == "4" for t in cases)
        )
        self.assertGreater(min(float(t["margin_V"]) for t in cases), 0.71)
        self.assertGreater(min(float(t["low_servo_V"]) for t in cases), 4.80)

    def test_pinout(self):
        xml = ET.parse(OUT / "Monitor.xml")
        nets = {
            net.attrib["name"].lstrip("/"): {
                (node.get("ref"), int(node.get("pin"))) for node in net.findall("node")
            }
            for net in xml.findall(".//nets/net")
            if net.get("name").startswith("/")
        }
        self.assertEqual(
            nets["RAW"], {("U1", i) for i in (12, 14, 15, 16)} | {("J1", 2)}
        )
        self.assertEqual(nets["SW"], {("U1", i) for i in (1, 2, 3)} | {("J1", 1)})
        self.assertEqual(nets["V33"], {("U1", 4), ("U1", 10), ("J2", 1), ("C1", 2)})
        self.assertEqual(
            nets["GND"], {("U1", 5), ("U1", 6), ("U1", 11), ("J2", 2), ("C1", 1)}
        )
        with (ROOT / "electronics/monitor/placement.csv").open() as f:
            layout = list(csv.DictReader(f))
        self.assertEqual(
            nets,
            {
                k: {(r["reference"], int(r["pin"])) for r in layout if r["net"] == k}
                for k in nets
            },
        )
        self.assertIn("Found 0 DRC violations", (OUT / "monitor-drc.txt").read_text())
        self.assertIn("ERC messages: 0", (OUT / "monitor-erc.txt").read_text())
        with (ROOT / "fabrication/monitor/tails.csv").open() as f:
            self.assertEqual(len(list(csv.DictReader(f))), 6)

    def test_frame_selection(self):
        self.assertEqual(
            [r["seed"] for r in read("independent-system") if r["combined"] == "0"],
            ["1030119", "1030202"],
        )
        for name in ("registered", "reserve", "keyed"):
            for r in read(name + "-registration"):
                expected = all(
                    float(r[k]) >= t + 0.02
                    for k, t in zip(
                        (
                            "read_screw_radial_mm",
                            "read_head_bearing_mm",
                            "read_wheel_FL_mm",
                            "read_wheel_FR_mm",
                            "read_wheel_RL_mm",
                            "read_wheel_RR_mm",
                        ),
                        (0.025, 0.35, 2, 2, 2, 2),
                    )
                )
                self.assertEqual(int(r["accepted"]), int(expected))
            report = read(name + "-system")
            self.assertEqual(len(report), 320)
            self.assertEqual(sum(int(r["combined"]) for r in report), 320)
        self.assertGreater(float(read("rerun-broad")[35]["strafe_m"]), 0.077)
        cases = read("keyed-damping")
        self.assertEqual({r["seed"] for r in cases if not int(r["pass"])}, {"1250219"})
        self.assertTrue(all(int(r["pass"]) for r in cases if 44<=float(r["pad_N_mm"])<=46))
        self.assertEqual({r["zeta"] for r in cases if not int(r["pass"])}, {"0.05"})
