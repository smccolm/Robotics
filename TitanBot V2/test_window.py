"""Cross-check the U schematic, firmware bytes, timing, power and continuous trials."""

from ctypes import c_int, c_uint8, POINTER
import csv
import json
import unittest

from control import API
from design import OUT
from recovery_report import read
from recovery_study import HEADER
from validation import setup
from window_board import check, DIR
from window_study import delay_limits, electrical, TICK, CLK, START
from window_trials import PLAN, evaluate


class WindowChecks(unittest.TestCase):
    def test_firmware_frame(self):
        f = API.frame_window
        f.argtypes = [POINTER(c_uint8), c_int, c_int, c_int]
        f.restype = c_int
        buf = (c_uint8 * 16)()
        for pan in (1100, 1500, 1900):
            for jaw in range(-88, 131):
                for opening in (0, 1):
                    self.assertEqual(f(buf, pan, jaw, opening), 119)
                    regs = [
                        int.from_bytes(bytes(buf[i : i + 2]), "little")
                        for i in range(0, 16, 2)
                    ]
                    self.assertEqual(regs[6:], [CLK, 48])
                    self.assertEqual(regs[:6:2], START)
                    for i, width in enumerate([pan, 1500 + jaw, 1500 - jaw]):
                        if i == 0 and opening:
                            self.assertEqual(regs[1], 4096)
                        else:
                            self.assertAlmostEqual(
                                (regs[2 * i + 1] - regs[2 * i]) * TICK,
                                width,
                                delta=TICK / 2,
                            )
        for p, w in [(1099, 0), (1901, 0), (1500, 131), (1500, -89)]:
            self.assertEqual(f(buf, p, w, 0), -1)
        self.assertEqual(TICK * 4096, 20000)
        fw = json.loads((OUT / "firmware-window.json").read_text())
        self.assertFalse(fw["upload"])
        self.assertEqual(fw["environment"], "window_3v3")

    def test_kicad_routes_and_ports(self):
        self.assertIn("Errors 0  Warnings 0", (OUT / "window-erc.txt").read_text())
        pins = check()

        def nets(ref, *numbers):
            return [pins[ref, i] for i in numbers]

        self.assertEqual(
            nets("U1", 6, 7, 8, 9, 23, 25), ["P0", "P1", "P2", "SAMPLE", "GND", "XO"]
        )
        self.assertEqual(
            nets("U4", 1, 2, 5, 6, 7), ["SAMPLE", "ALLOW", "RUN", "DELAY", "V33"]
        )
        self.assertEqual(
            nets("U7", 3, 4, 5, 6, 7, 8, 9, 10, 11),
            ["VS", "VS", "POWER", "GND", "GND", "VOUT", "VOUT", "VOUT", "VS"],
        )
        for i, order in enumerate([(1, 2, 3), (4, 5, 6), (10, 9, 8)]):
            self.assertEqual(nets("U5", *order), [f"P{i}", "RUN", f"PWM{i}"])
            self.assertEqual(
                nets("J" + str(4 + i), 1, 2, 3), [f"PWM{i}", "VOUT", "GND"]
            )
        harness = json.loads((OUT / "harness.json").read_text())["terminals"]
        with (DIR / "ports.csv").open() as f:
            ports = list(csv.DictReader(f))
        self.assertEqual(len(set(r["endpoint"] for r in ports)), 17)
        for r in ports:
            t = harness[r["endpoint"]]
            self.assertEqual([float(r[k + "_mm"]) for k in "XYZ"], t["point"])
            self.assertEqual(t["net"], r["old_net"])
            self.assertEqual(pins[r["ref"], int(r["pin"])], r["new_net"])
            if r["old_net"] != r["new_net"]:
                self.assertIn(r["endpoint"], ["CH0.1", "CH1.1", "CH2.1"])

    def test_phase_power_and_spice(self):
        model = json.loads((OUT / "u-window.json").read_text())
        limits, _, decay = electrical(write=False)
        self.assertEqual(limits, model["limits"])
        self.assertEqual(limits["phases"], 36864)
        self.assertEqual((limits["clipped"], limits["no_next_clock_cut"]), (0, 0))
        self.assertGreater(limits["direct"], 0)
        self.assertGreater(limits["short"], 0)
        self.assertGreater(limits["t_min_ms"] * 1000, limits["last_us"])
        self.assertLess(limits["off_ms"], PLAN["broad"][0].memory_ms)
        self.assertGreater(decay[-1][4], 0.5)
        self.assertLess(decay[-1][3], 0.5)
        self.assertLess(limits["low75"], 4.75)
        self.assertGreater(limits["low90"], 4.75)
        self.assertEqual(limits["fails90"], 0)
        spice = json.loads((OUT / "u-spice.json").read_text())
        self.assertAlmostEqual(spice["sampled_us"], 332 * TICK, delta=1)
        self.assertAlmostEqual(spice["direct_us"], 1412, delta=1)
        self.assertLess(spice["half_volt_ms"], delay_limits()["off_ms"])
        self.assertLess(spice["clear_ms"], spice["power_ms"])

    def test_continuous_trials(self):
        model = json.loads((OUT / "u-window.json").read_text())
        self.assertEqual(model["both"], 320)
        records = read("u-missions")
        self.assertEqual(len(records), 768)
        units, pickups = setup("o-trial", "broad")
        for key, (profile, n) in PLAN.items():
            rows = [r for r in records if r["group"] == key]
            positive = key not in ("forced", "bypass")
            self.assertEqual(len(rows), n)
            self.assertEqual(sum(int(r["pass"]) for r in rows), n if positive else 0)
            if key == "narrow":
                continue
            row, trace = evaluate((key, "broad", 1.0, units[0], pickups[0]))
            self.assertEqual(dict(zip(HEADER, map(str, row))), rows[0])
            self.assertEqual(
                next(t[0] - 10 for t in trace if t[3]),
                profile.admit_ms + (10 if key == "upper" else 0),
            )
            if positive:
                self.assertTrue(all(t[8] == 0 for t in trace if 4000 <= t[0] <= 7100))
                self.assertEqual(trace[-1][8], 0)
        self.assertGreater(model["groups"]["forced"]["early"], 0)
        self.assertGreater(model["groups"]["bypass"]["torque"], 0)
