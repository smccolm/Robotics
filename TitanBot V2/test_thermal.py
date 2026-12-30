"""Pin, harness, sensor and controller checks for the P prototype."""

import csv
import hashlib
import json
import math
import unittest
from xml.etree import ElementTree as ET

import numpy as np
from sexpdata import Symbol, loads

import capture
from design import ROOT, OUT
from lab import Bench
from qualify import parity
from thermal_board import board_data, component_list
from thermal_local import COMMANDS, adc, controller, convert


def result(name):
    return json.loads((OUT / (name + ".json")).read_bytes())


def read_rows(path):
    with path.open(encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


def poll(c, t, deg=25):
    ch = COMMANDS.index(c.local_command())
    code = int(adc(deg)) if ch < 5 else 4095 if ch == 6 else 0
    c.local_poll(t, t * 150 // 1000, code)
    return ch


class ProbeTests(unittest.TestCase):
    def test_netlist_and_installed_pads(self):
        self.assertEqual(
            parity(thermal=True), dict(connected_pads=54, nets=9, erc=0, drc=0)
        )
        self.netlist(False)

    def test_paired_netlist(self):
        self.assertEqual(
            parity(paired=True), dict(connected_pads=104, nets=14, erc=0, drc=0)
        )
        self.netlist(True)

    def netlist(self, paired):
        title = "Paired" if paired else "Thermal"
        self.assertEqual(
            board_data(ROOT / "electronics" / title.lower(), title),
            result("q-art" if paired else "p-art"),
        )
        parts = component_list(paired)
        sch = ET.parse(OUT / (title + ".xml"))
        names = {
            (n.get("ref"), int(n.get("pin"))): net.get("name").lstrip("/")
            for net in sch.findall("nets/net")
            for n in net.findall("node")
        }
        self.assertEqual(
            [names["U1", i] for i in range(1, 17)],
            "T0 T1 T2 T3 T4 GND V33 GND GND V33 GND GND GND SCL SDA V33".split(),
        )

        if paired:
            self.assertEqual(
                [names["U2", i] for i in range(1, 17)],
                "T5 T6 T7 T8 T9 V33 V33 GND GND V33 GND GND V33 SCL SDA V33".split(),
            )

        def field(node, kind):
            return [e for e in node if isinstance(e, list) and e[0] == Symbol(kind)]

        pads = {}
        board = loads(
            (ROOT / f"electronics/{title.lower()}/{title}.kicad_pcb").read_text(
                encoding="utf-8"
            )
        )
        for fp in field(board, "footprint"):
            ref = fp[1].split(":")[-1]
            origin = np.array(field(fp, "at")[0][1:3]) - [120, 90]
            for pad in field(fp, "pad"):
                k = int(pad[1])
                net, x, y = parts[ref][1][k - 1]
                self.assertEqual(names[ref, k], net)
                x1, y1 = origin + field(pad, "at")[0][1:3]
                np.testing.assert_allclose([x1, y1], [x, y], atol=1e-5)
                pads[ref, k] = [84 + x1, 8 - y1, 49]
        harness = result("harness")
        for k, n in enumerate(("W091", "W079", "W104", "W098"), 1):
            w = next(w for w in harness["wires"] if w["name"] == n)
            self.assertEqual(w["start"], "TEMP." + names["J1", k])
            np.testing.assert_allclose(
                harness["terminals"][w["start"]]["point"], pads["J1", k]
            )
        kit = result("q-kit" if paired else "p-kit")
        wires = {w["name"]: w for w in kit["wires"]}
        self.assertEqual(len(wires), 20 if paired else 10)
        cuts = read_rows(ROOT / f"fabrication/{title.lower()}/leads.csv")
        self.assertEqual(len(cuts), len(wires))
        for i, d in enumerate(cuts):
            ref, k = f"J{i // 2 + 2}", 1 + i % 2
            w = wires[d["wire"]]
            self.assertEqual(w["end"], f"{ref}.{k}")
            self.assertEqual(w["net"], names[ref, k])
            self.assertEqual(w["net"], "GND" if i % 2 else f"T{i // 2}")
            np.testing.assert_allclose(w["points"][-1], pads[ref, k], atol=1e-4)
            self.assertGreater(float(d["min_bend_mm"]), 0.9)
            self.assertAlmostEqual(
                float(d["routed_mm"]),
                np.linalg.norm(np.diff(w["points"], axis=0), axis=1).sum(),
                delta=0.002,
            )

    def test_installed_carrier(self):
        from thermal_route import sources

        self.installed(sources, False)

    def test_paired_carrier(self):
        from thermal_route import sources

        self.installed(sources, True)

    def installed(self, sources, paired):
        xmax = 116 if paired else 100

        # Check even the empty space above the board and the underside
        # stand-offs. Only D002 may touch this expanded bounding box.
        def clearance(lo, hi):
            return np.linalg.norm(
                np.maximum(0, np.maximum([84, -8, 46] - hi, lo - [xmax, 8, 50.22]))
            )

        found = False
        for name, p, _ in sources():
            if name == "Bridge 1":
                self.assertAlmostEqual(float(p[:, 2].max()), 46, places=4)
                found = True
            else:
                self.assertGreater(clearance(p.min(0), p.max(0)), 0.45, name)
        self.assertTrue(found)
        for obj in result("harness")["parts"]:
            c, r = np.array(obj["at"]), np.array(obj["size"]) / 2
            self.assertGreater(clearance(c - r, c + r), 0.45, obj["name"])
        for obj in result("q-kit" if paired else "p-kit")["parts"]:
            if not obj["name"].startswith(("Bond-", "Bead-", "Q02-")):
                c, r = np.array(obj["at"]), np.array(obj["size"]) / 2
                self.assertTrue(
                    np.all(c - r >= [84, -8, 46])
                    and np.all(c + r <= [xmax, 8, 50.22001]),
                    obj["name"],
                )

    def test_input_charge_and_open_delay(self):
        data = result("p-analog")
        source = (ROOT / "electronics/thermal/input.cir").read_bytes()
        self.assertEqual(
            hashlib.sha256(source.replace(b"\\r\\n", b"\\n")).hexdigest(),
            data["circuit"],
        )
        curve = np.loadtxt(OUT / "p-analog.csv", skiprows=1, delimiter=",")
        measured = np.abs(curve[:, 1:3]).max()
        self.assertAlmostEqual(measured, data["kick_counts"], places=4)
        self.assertLess(measured, 2.0)
        code = data["first_high_code"]
        self.assertTrue(math.isnan(convert(code)))
        self.assertTrue(math.isfinite(convert(code - 1)))
        first = curve[curve[:, 3] >= code, 0][0]
        self.assertAlmostEqual(
            (first - 10) * 0.001 + 80, data["open_and_scan_ms"], places=4
        )
        self.assertLess(data["open_and_scan_ms"], 85.0)

    def test_kit_integrity(self):
        data = result("p-fit")
        self.assertEqual(data["solids"], 92)
        for path, digest in data["sha256"].items():
            self.assertEqual(
                hashlib.sha256((ROOT / path).read_bytes()).hexdigest(), digest, path
            )
        self.assertGreater(float(data["closest"]["gap_mm"]) - 0.0251, 0.45)
        self.assertGreater(data["min_board_wire_mm"], 0.55)
        self.assertFalse(result("firmware-thermal")["upload"])

    def test_mux_calibration_and_expiry(self):
        for deg, r in [
            (0, 62920),
            (20, 26820),
            (37, 14015),
            (50, 8892),
            (60, 6407),
            (65, 5470),
        ]:
            self.assertAlmostEqual(
                convert(int(4096 * r / (22000 + r))), deg, delta=0.12
            )
        for code in (0, 1, 4094, 4095, 4096):
            self.assertTrue(math.isnan(convert(code)))
        c = controller()
        self.assertFalse(c.send(0, 1))
        order = [poll(c, t) for t in range(0, 500, 10)]
        self.assertEqual(order[:8], [0, 5, 1, 6, 2, 7, 3, 4])
        self.assertTrue(c.send(500, 1))
        self.assertTrue(c.cooling_status(540)["probe_ok"])
        self.assertFalse(c.cooling_status(550)["probe_ok"])
        # Resume the fan polls and inject a bus error on the sensor path alone.
        for t in range(500, 550, 10):
            poll(c, t)
        c.local_poll(550, 82, -1)
        self.assertFalse(any(c.tick(550)))
        self.assertEqual(c.state, 12)
        for t in range(560, 880, 10):
            poll(c, t, 61)
        self.assertFalse(c.send(880, 1))
        for t in range(880, 980, 10):
            poll(c, t, 59)
        self.assertTrue(c.send(980, 1))

    def test_lab_fault_injection(self):
        client = object()
        b = Bench()
        for name, trip in [
            ("open_ntc", 12),
            ("hot_ntc", 9),
            ("probe", 12),
            ("fan", 11),
            ("tach", 11),
        ]:
            b.command(client, dict(op="reset"))
            b.command(client, dict(op="supply", mode="thermal"))
            b.command(client, dict(op="arm"))
            self.assertTrue(b.r.armed)
            self.assertEqual(len(b.r.state()["local_C"]), 5)
            b.command(client, dict(op="fault", name=name))
            for _ in range(66):
                b.r.step()
            self.assertEqual(b.r.ctrl.state, trip, name)
            self.assertFalse(any(b.r.out))
            self.assertFalse(b.r.armed)

    def test_capture(self):
        from test_lab import CaptureTests

        frame = CaptureTests().report(
            10,
            local_C=[26, 27, 28, 29, 30],
            cool_req=1,
            rpm=4500,
            cool_ok=1,
            temp_ok=1,
            rise_C=30,
        )
        self.assertTrue(capture.validate(frame))
        for d in (
            dict(local_C=[]),
            dict(rise_C=29),
            dict(local_C=[26, 27, 28, math.nan, 30]),
            dict(cool_req=0),
        ):
            self.assertFalse(capture.validate(frame | d))

    def test_fixture_input_and_swaps(self):
        from pathlib import Path
        import tempfile
        from probe_fit import analyze

        fixture = ROOT / "bench/probes-template.csv"
        with self.assertRaises(ValueError):
            analyze(fixture)
        # Independently generated analytical response to a 15 s linear ramp.
        t = np.arange(0, 50.1, 0.1)
        s = np.maximum(0, t - 8)
        ref = 25 + 2 * np.minimum(s, 15)

        def ramp(s, tau):
            return s + tau * np.expm1(-s / tau)

        def sweep(i, gain, tau, slot):
            y = np.full((len(t), 5), 25.0)
            y[:, slot] += 2 * gain * (ramp(s, tau) - ramp(np.maximum(s - 15, 0), tau))
            return np.column_stack(
                [np.full(len(t), i), np.round(t * 1000), np.full(len(t), 25), ref, y]
            )

        blocks = [sweep(i, 0.99, 0.75, i) for i in range(5)]
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "fixture.csv"

            def check(blocks):
                np.savetxt(
                    path,
                    np.vstack(blocks),
                    fmt="%.6f",
                    delimiter=",",
                    header=fixture.read_text().strip(),
                    comments="",
                )
                return analyze(path)

            self.assertTrue(all(q["passes_screen"] for q in check(blocks)))
            for g, tau, slot in ((0.25, 0.75, 0), (0.99, 5, 0), (0.99, 0.75, 1)):
                r = check([sweep(0, g, tau, slot), *blocks[1:]])
                self.assertFalse(r[0]["passes_screen"])
                self.assertAlmostEqual(
                    r[0]["gain"], g if not slot else 0.0, delta=0.001
                )
            with self.assertRaises(ValueError):
                check(blocks[1:])
            blocks[0][7, 1] = blocks[0][6, 1]
            with self.assertRaises(ValueError):
                check(blocks)

    def test_faults_and_corners(self):
        summary = result("p-local")
        self.assertEqual(len(read_rows(OUT / "p-faults.csv")), 480)
        self.assertEqual(summary["trials"], 480)
        self.assertLessEqual(max(summary["delays"].values()), 70)
        cases = summary["cases"]
        self.assertEqual(len(read_rows(OUT / "p-schedules.csv")), 640 * len(cases))
        self.assertEqual(cases["shared"]["continuous"], 640)
        self.assertGreater(cases["local"]["continuous"], 630)
        self.assertEqual(cases["stress"]["exceeded"], 0)
        self.assertGreater(cases["stress"]["stopped"], 400)
        self.assertGreater(cases["lifted"]["exceeded"], 300)
        self.assertGreater(cases["loose_right"]["exceeded"], 300)
        self.assertEqual(cases["loose_motor"]["exceeded"], 0)
        self.assertLess(summary["inlet"]["bond_low"]["hot_C"], 67)
        self.assertGreater(summary["inlet"]["lifted_low"]["hot_C"], 85)
