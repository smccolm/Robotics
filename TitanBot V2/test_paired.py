"""Q thermal variant. Challenge single faults and retain common-mode counterexamples."""

from hashlib import sha256
import tempfile
import unittest
from pathlib import Path
import numpy as np
import cadquery as cq
import capture
from lab import Bench
from design import ROOT, OUT
from test_thermal import result, read_rows
from thermal_local import controller, COMMANDS, adc
from probe_fit import analyze
from thermal_board import component_list, geometry


class PairedTests(unittest.TestCase):
    def test_carrier_and_tiles(self):
        meta = result("q-fit")
        self.assertEqual(meta["solids"], 185)
        self.assertGreater(float(meta["closest"]["gap_mm"]) - 0.0251, 0.4)
        self.assertGreater(meta["min_board_wire_mm"], 0.5)
        for file, digest in meta["sha256"].items():
            self.assertEqual(
                sha256((ROOT / file).read_bytes()).hexdigest(), digest, file
            )
        self.assertFalse(result("firmware-paired")["upload"])
        tile = cq.importers.importStep(str(ROOT / "fabrication/paired/Q02.step")).val()
        profile = cq.importers.importDXF(str(ROOT / "fabrication/paired/Q02.dxf")).val()
        self.assertAlmostEqual(tile.Volume(), 74.48)
        self.assertAlmostEqual(profile.Area(), 98)
        kit = result("q-kit")
        holes = result("q-art")["holes"]
        self.assertEqual(sum(not p[4] for p in holes), 28)
        self.assertEqual(sum(p[4] for p in holes), 24)
        self.assertEqual(len({tuple(p[:2]) for p in holes}), len(holes))
        leads = {p["name"]: p for p in kit["parts"] if p["kind"] == "lead"}
        self.assertEqual(len(leads), 32)
        for ref in ("U1", "U2"):
            width, height, _ = geometry(ref)
            package = next(p for p in kit["parts"] if p["name"] == ref)
            cx = package["at"][0]
            for pin, (_, x, y) in enumerate(component_list(True)[ref][1], 1):
                lead = leads[f"{ref}-lead-{pin}"]
                lx, ly, lz = lead["at"]
                self.assertAlmostEqual(ly, 8 - y)
                self.assertLess(lead["size"][1], height)
                foot = [lx + u for u, v in lead["profile"] if abs(lz + v - 49) < 1e-6]
                self.assertEqual(len(foot), 2)
                self.assertAlmostEqual(max(foot) - min(foot), 0.55)
                self.assertLess(max(abs(p - (84 + x)) for p in foot), width / 2)
                self.assertAlmostEqual(max(abs(p - cx) for p in foot), 3.2)
                self.assertAlmostEqual(
                    min(abs(lx + u - cx) for u, _ in lead["profile"]),
                    package["size"][0] / 2,
                )
        for side, y in [(1, -14), (2, 14)]:
            shapes = [v for v in kit["parts"] if v["name"].startswith(f"Q02-{side}-")]
            self.assertEqual(len(shapes), 3)
            z = 46
            for v in shapes:
                self.assertEqual(v["at"][:2], [65, y])
                self.assertEqual(v["size"][:2], [14, 7])
                self.assertAlmostEqual(v["at"][2] - v["size"][2] / 2, z)
                z += v["size"][2]
            self.assertAlmostEqual(z, 47)
        self.assertEqual(result("p-kit")["wires"], kit["wires"][:10])
        tips = [v for v in kit["parts"] if v["kind"] == "bead"]
        for i in range(5):
            a, b = tips[i], tips[i + 5]
            space = abs(a["at"][1] - b["at"][1]) - (a["size"][1] + b["size"][1]) / 2
            self.assertGreaterEqual(space, 0.89)

    def test_idle_and_faults(self):
        b = Bench()
        client = object()
        for name, expected in [
            ("pair_alias", 12),
            ("pair_split", 12),
            ("open_ntc", 12),
            ("hot_ntc", 9),
            ("probe", 12),
            ("fan", 11),
            ("tach", 11),
            ("clear", 1),
        ]:
            b.command(client, dict(op="reset"))
            b.command(client, dict(op="supply", mode="paired"))
            b.command(client, dict(op="arm"))
            self.assertTrue(b.r.armed)
            b.command(client, dict(op="fault", name=name))
            for _ in range(100):
                b.r.step()
            self.assertEqual(b.r.ctrl.state, expected, name)
            self.assertEqual(len(b.r.state()["local_C"]), 10)
            if name != "clear":
                self.assertFalse(any(b.r.out))
                self.assertFalse(b.r.armed)
        b.command(client, dict(op="reset"))
        b.command(client, dict(op="supply", mode="thermal"))
        b.command(client, dict(op="fault", name="pair_split"))
        self.assertEqual(b.fault, "clear")
        self.assertEqual(len(b.r.state()["local_C"]), 5)

    def test_recovery_requires_full_scan_and_explicit_arm(self):
        c = controller()
        c.use_paired()

        def sample(ms, error=False):
            i = COMMANDS.index(c.local_command())
            if i < 5:
                a, b = int(adc(42)), int(adc(31 if error else 46))
            else:
                a, b = [(0, 4095), (4095, 4095), (0, 0)][i - 5]
            c.paired_poll(ms, ms * 150 // 1000, a, b)

        for ms in range(0, 500, 10):
            sample(ms)
        self.assertTrue(c.send(500, 1))
        before = c.session
        sample(500, True)
        self.assertFalse(any(c.tick(500)))
        self.assertEqual(c.state, 12)
        self.assertNotEqual(c.session, before)
        for ms in range(510, 580, 10):
            sample(ms)
            self.assertFalse(c.send(ms, 1))
        sample(580)
        self.assertFalse(any(c.tick(580)))
        self.assertNotEqual(c.state, 1)
        self.assertTrue(c.send(580, 1))

    def test_capture_both_banks(self):
        from test_lab import CaptureTests

        frame = CaptureTests().report(
            10,
            local_C=[30.0] * 5 + [31.0] * 5,
            cool_req=1,
            rpm=4500,
            cool_ok=1,
            temp_ok=1,
            rise_C=31,
        )
        self.assertTrue(capture.validate(frame))
        frame["local_C"][2] = 19
        self.assertFalse(capture.validate(frame))
        frame["temp_ok"] = 0
        self.assertTrue(capture.validate(frame))
        frame["local_C"].pop()
        self.assertFalse(capture.validate(frame))

    def test_paired_capture_transfer(self):
        header = (ROOT / "bench/pairs-template.csv").read_text().strip()
        time = np.arange(0, 46, 0.1)
        blocks = []
        for i in range(5):
            ref = 25 + np.clip((time - 7) * 2, 0, 30)
            y = np.full((len(time), 10), 25.0)
            y[:, i] = y[:, i + 5] = ref
            blocks.append(
                np.column_stack(
                    [time * 0 + i, np.round(1000 * time), time * 0 + 25, ref, y]
                )
            )
        with tempfile.TemporaryDirectory() as tmp:
            f = Path(tmp) / "trial.csv"

            def check():
                np.savetxt(
                    f, np.vstack(blocks), delimiter=",", header=header, comments=""
                )
                return [v["passes_screen"] for v in analyze(f)]

            self.assertEqual(check(), [True] * 10)
            blocks[2][:, 11] = 25
            self.assertFalse(check()[7])
            self.assertFalse(check()[2])

    def test_simulation_evidence(self):
        summary = result("q-paired")
        self.assertEqual(summary["faults"], dict(n=384, max_ms=70))
        self.assertEqual(len(read_rows(OUT / "q-faults.csv")), 384)
        i = summary["inlet"]
        self.assertEqual(i["samples"], 180)
        self.assertEqual(i["over"], 0)
        self.assertLess(i["max_C"], 67)
        self.assertGreater(i["right"]["both_off"]["hot_C"], 85)
        self.assertGreaterEqual(i["chart"][-1][-1], 8)
        self.assertEqual(i["chart"][-1][0], i["right"]["a_lifts"]["stop_s"])
        s = summary["cases"]
        self.assertEqual(len(read_rows(OUT / "q-schedules.csv")), len(s) * 640)
        for name in ("a_right", "b_right", "a_mid", "a_half", "tile_a", "tile_b"):
            self.assertEqual(s[name]["fault"], 640)
            self.assertEqual(s[name]["exceeded"], 0)
        self.assertEqual(s["tile_stress"]["exceeded"], 0)
        self.assertGreater(s["tile_stress"]["continuous"], s["stress"]["continuous"])
        self.assertGreater(s["tile_local"]["continuous"], 630)
        self.assertEqual(s["both_right"]["exceeded"], 331)
        self.assertEqual(s["tile_both"]["exceeded"], 0)
        self.assertGreater(s["tile_poor_both"]["exceeded"], 100)
