"""Run from Simulation with python -m unittest -v."""

import csv
import io
import json
import struct
import unittest
from math import degrees, hypot

import numpy as np

from assembly import OUTPUT, LAYOUT, transform
from dynamics import LX, LY, mix, inverse
from session import Session


class AssemblyTests(unittest.TestCase):
    def test_parts(self):
        self.assertEqual(set(range(15)), {p[0] for p in LAYOUT})
        self.assertEqual(len(LAYOUT), len({p[2] for p in LAYOUT}))
        for _, _, _, axes, _, *angles in LAYOUT:
            mat = transform(axes, *angles)
            np.testing.assert_allclose(mat.T @ mat, np.eye(3), atol=1e-8)

    @unittest.skipUnless(OUTPUT.is_file(), "Generate assembly.bin to check the installed mesh")
    def test_mesh(self):
        with OUTPUT.open("rb") as f:
            parts = json.loads(f.read(struct.unpack("<I", f.read(4))[0]))
            self.assertEqual([p["name"] for p in parts], [row[2] for row in LAYOUT])
            for p in parts:
                self.assertEqual(p["vertices"] % 3, 0)
                v = np.frombuffer(f.read(p["vertices"] * 6), dtype="<i2").reshape(-1, 3) / 100
                self.assertEqual(len(v), p["vertices"])
                self.assertGreaterEqual(v[:, 2].min(), -0.01)
                if p["name"] == "Base":
                    np.testing.assert_allclose(np.ptp(v, axis=0), [242.4, 140, 3], atol=0.1)
                if p["name"] == "Sonar":
                    self.assertAlmostEqual(v[:, 0].max(), 117.5, places=1)
                if p["name"] == "Compass cap":
                    self.assertLess(np.linalg.norm(v.mean(0)[:2]), 3)
            self.assertFalse(f.read())


class DriveTests(unittest.TestCase):
    def setUp(self):
        self.s = Session(False)

    def drive(self, v, frames=100):
        contacts = 0
        for _ in range(frames):
            self.s.command("drive", v)
            self.s.advance()
            contacts += self.s.contact
        return contacts

    def test_mix(self):
        for i, expected in enumerate([[1, 1, 1, 1], [-1, 1, 1, -1], [-1, 1, -1, 1]]):
            np.testing.assert_equal(mix(*np.eye(3)[i]), expected)
        np.testing.assert_equal(mix(0, 0, 0), np.zeros(4))
        mixed = mix(0.9, -0.6, 0.3)
        self.assertLessEqual(abs(mixed).max(), 1)
        np.testing.assert_allclose(inverse(mixed), np.array([0.9, -0.6, 0.3 / (LX + LY)]) / 1.8)
        for bad in [[1, 2], [0, 0, float("nan")], [float("inf"), 0, 0]]:
            with self.assertRaises(ValueError):
                self.s.command("drive", bad)

    def test_forward_reverse(self):
        s = self.s
        self.assertAlmostEqual(s.distance, 0.653, places=3)
        self.drive([0.5, 0, 0])
        self.assertAlmostEqual(s.x, 0.284, delta=0.02)
        self.assertLess(abs(s.y), 0.01)
        self.assertLess(s.distance, 0.4)
        self.assertTrue((s.ticks > 0).all())
        self.assertLess(s.plant.soc, 1.0)
        self.assertLess(abs(s.odom[0] - s.x), 0.01)
        self.drive([-0.5, 0, 0], 130)
        self.assertLess(s.x, 0)

    def test_strafe(self):
        self.drive([0, 0.5, 0])
        self.assertAlmostEqual(self.s.y, 0.269, delta=0.02)
        self.assertLess(abs(self.s.x), 0.01)
        self.assertLess(abs(self.s.yaw), 0.03)
        np.testing.assert_equal(np.sign(self.s.ticks), [-1, 1, 1, -1])

    def test_yaw(self):
        self.drive([0, 0, 0.3])
        self.assertAlmostEqual(degrees(self.s.yaw), 79, delta=6)
        self.assertLess(hypot(self.s.x, self.s.y), 0.01)
        self.assertGreater(self.s.imu[2], 1.0)
        self.assertGreater(self.s.imu[5], 8.0)

    def test_watchdog_and_pause(self):
        s = self.s
        s.command("drive", [1, 0, 0])
        for _ in range(21):
            s.advance()
        np.testing.assert_equal(s.plant.duty, np.zeros(4))
        s.command("pause")
        before = s.state()
        s.advance()
        self.assertEqual(s.state(), before)
        s.command("resume")
        for _ in range(70):
            s.advance()
        self.assertLess(s.speed, 0.01)
        s.command("reset")
        self.assertEqual(s.time, 0)
        self.assertFalse(s.log)

    def test_block_and_slip(self):
        self.assertGreater(self.drive([1, 0, 0], 250), 20)
        self.assertAlmostEqual(self.s.x, 0.652, delta=0.005)
        self.assertLess(self.s.distance, 0.02)
        self.assertGreater(self.s.odom[0], self.s.x + 0.1)

    def test_demo_and_export(self):
        s = self.s
        s.command("demo")
        while s.laps == 0 and s.time < 22:
            s.advance()
            self.assertFalse(s.contact)
        self.assertEqual(s.laps, 1)
        self.assertLess(hypot(s.x, s.y), 0.02)
        self.assertLess(abs(s.yaw), 0.04)
        rows = list(csv.DictReader(io.StringIO(s.csv().decode())))
        self.assertEqual(len(rows), s.frames // 5)
        self.assertIn("RR_ticks", rows[0])
        self.assertIn("ax_m_s2", rows[0])
        self.assertTrue(json.dumps(s.state(), allow_nan=False))
        s.command("stop")
        s.advance()
        self.assertFalse(s.demo)
        np.testing.assert_equal(s.plant.duty, np.zeros(4))


if __name__ == "__main__":
    unittest.main()
