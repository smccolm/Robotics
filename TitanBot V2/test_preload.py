"""Mechanical, waveform, controller and trial checks for revision I."""

from collections import defaultdict
import csv
import hashlib
import json
from pathlib import Path
import tempfile
import unittest
import numpy as np
from scipy.stats import beta
from design import ROOT, OUT
from mecanum import LABELS
import spring_trials as st
from spring_impact import solve

P = ROOT / "fabrication/preload"


def report(name):
    return json.loads((OUT / (name + ".json")).read_text())


def read(name):
    with (P / (name + ".csv")).open(encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


class SpringTests(unittest.TestCase):
    def test_parts(self):
        make, buy, groups = read("make"), read("buy"), read("coverage")
        self.assertEqual((len(make), len(buy), len(groups)), (65, 71, 216))
        self.assertEqual(sum(int(r["instances"]) for r in groups), 747)
        self.assertEqual((buy[-1]["part_no"], buy[-1]["supplier"]), ("D-111", "Gutekunst Federn"))
        self.assertTrue(
            all(r["part_no"] and r["supplier"] and r["url"].startswith("https://") for r in buy)
        )
        self.assertNotIn("D056", {r["id"] for r in make})
        for row in make:
            name = row["solid"]
            self.assertTrue(
                name and ((P / name).is_file() or (P.parent / "parts" / name).is_file()), name
            )
        clear = report("spring-clearance")
        self.assertEqual((clear["checked_solids"], clear["clashes"]), (747, []))
        self.assertAlmostEqual(report("spring-inertia")["assembly_g"], 53.868)
        a = json.loads((ROOT / "renders/seated.json").read_text())
        self.assertEqual(a["parts"], 747)
        sha = hashlib.sha256((P / "spring.bin").read_bytes()).hexdigest()
        self.assertEqual(a["supplement_sha256"], sha)
        self.assertEqual(sha, report("spring-build")["mesh_sha256"])
        self.assertEqual(
            json.loads((ROOT / "renders/spring.json").read_text())["section_sha256"],
            report("spring-cad")["section_sha256"],
        )

    def test_shift_and_phase(self):
        d = report("spring-cad")
        self.assertEqual(d["pairs"], 66)
        self.assertAlmostEqual(d["installed_length_mm"] - d["depth_mm"], 0.29)
        self.assertAlmostEqual(d["tip_mm"] * 2, 170.4)
        stops = st.h.read("spring-stops")
        self.assertEqual(len(stops), 14)
        for r in stops:
            dx = float(r["shift_mm"])
            crash = (
                dx > 0.29001
                if r["pair"] == "cap to cup"
                else abs(dx - float(r["turn_deg"]) * 0.35 / 360) > 1e-6
            )
            self.assertEqual(float(r["interference_mm3"]) > 1.0e-6, crash)

    def test_projection(self):
        from rig import Rig, mj
        from wheel_drive import seated_drive

        r = Rig(drive=seated_drive())
        r.d.qpos[2] += 1
        for load in (1.0, -2.0, 0.0):
            r.d.xfrc_applied[r.rims, 1] = r.outboard * load
            mj.mj_forward(r.m, r.d)
            r.observe_seat()
            np.testing.assert_allclose(r.thrust, load, atol=1e-7)

    def test_equilibrium_and_limits(self):
        for force in [0.0, 3.0, -4.0]:
            peaks, w = solve(np.full(100, force), 500, 0.15, 0.29, 9.8, 14.0, keep=True)
            self.assertAlmostEqual(w[-1, 2], force / 514)
            self.assertAlmostEqual(w[-1, 7], -force)
            self.assertEqual(peaks[5], 0.0)
        self.assertGreater(solve(np.full(100, 25.0), 500, 0.15, 0.29, 9.8, 14.0)[0][5], 0.0)
        for args in [
            ([1.0], 500, 0.15, 0.0),
            ([float("nan")], 500, 0.15, 0.29),
            ([], 500, 0.15, 0.29),
            ([1.0], 1.0e7, 0.15, 0.29),
        ]:
            with self.assertRaises(ValueError):
                solve(*args)

    def test_replay(self):
        meta = report("preload")["case"]
        j = LABELS.index(meta["station"])
        seed = int(meta["seed"])
        k = float(meta["k_N_mm"])
        f = np.loadtxt(OUT / "spring-excitation.csv", skiprows=1, usecols=5, delimiter=",")
        self.assertEqual(len(f), 6250)
        q = st.springs(seed)[j]
        _, a = solve(f, k, 0.15, st.h.stack(seed)[j]["set_mm"], keep=True)
        _, b = solve(f, k, 0.15, q["travel_mm"], q["preload_N"], q["rate_N_mm"], keep=True)
        i = np.argmax(abs(a[:, 7]))
        section = slice(i - 500, i + 501)
        actual = np.c_[a[section, :3], a[section, 7], b[section, 2], b[section, 4:6], b[section, 7]]
        np.testing.assert_allclose(actual, report("preload")["trace"], atol=5.1e-8)
        self.assertGreater(abs(a[i, 7]), 100.0)
        self.assertLess(max(abs(b[:, 7])), 20.0)

    def test_transitions(self):
        from control import Controller

        c = Controller()
        c.strafe(0.16)
        c.transitions(2)
        self.assertTrue(c.send(0, 1))
        for t in range(10, 490, 10):
            axes = (1, 0, 0, 0, 0) if t < 160 else (0, 1, 0, 0, 0) if t < 330 else (0, 0, 1, 0, 0)
            self.assertTrue(c.send(t, 2, axes))
            u = c.tick(t)
            self.assertEqual(c.brake, 160 <= t < 240 or 330 <= t < 470)
            self.assertEqual(c.shorted, c.brake and t not in [340, 360, 380])
            if c.brake:
                self.assertFalse(any(u[:4]))
        for t in range(490, 1000, 10):
            c.tick(t)
            if c.state == 2:
                break
        self.assertEqual(c.state, 2)
        for delay in range(0, 260, 10):
            c.tick(t + delay)
            self.assertEqual(c.shorted, delay < 250)
        self.assertFalse(report("firmware-seated")["upload"])

    def test_holdout(self):
        groups = defaultdict(list)
        for x in st.h.read("pulse-impacts"):
            groups[x["seed"]].append(x)
        self.assertEqual(len(groups), 318)
        result = report("preload")
        self.assertEqual([row[2] for row in result["tuning"]], [18, 33, 33, 34])
        self.assertTrue(set(groups).isdisjoint(r["seed"] for r in st.h.read("spring-system")))
        total = fixed = 0
        for i, (s, j) in enumerate(
            zip(st.h.read("pulse-system"), st.h.read("pulse-joint"), strict=True)
        ):
            seed = s["seed"]
            self.assertEqual(seed, str(720000 + i))
            self.assertEqual(j["seed"], seed)
            springs = st.springs(int(seed))
            fixed += all(7.5 <= r["nominal_N"] <= 12.5 for r in springs)
            valid = all(
                7.5 <= r["preload_N"] <= 12.5
                and r["bottom_N"] <= 18.799
                and 0.10 <= r["travel_mm"] <= 0.58
                for r in springs
            )
            g = groups[seed]
            self.assertIn(len(g), (0, 32))
            if g:
                self.assertEqual(
                    len({(x["beam"], x["station"], x["stiffness_N_mm"]) for x in g}), 32
                )
            safe = bool(g) and all(
                max(float(x[k]) for k in ("seat_N", "cup_N", "bearing_N")) <= 20
                and float(x["stop_N"]) == 0
                and float(x["lift_mm"]) == 0
                and float(x["stroke_mm"]) <= 0.58
                for x in g
            )
            self.assertEqual(int(s["force"]), safe)
            ok = valid and safe and j["joint"] == "1"
            self.assertEqual(int(s["combined"]), ok)
            total += ok
        self.assertEqual((i + 1, fixed, total), (320, 200, 309))
        self.assertAlmostEqual(beta.ppf(0.05, total, 321 - total), result["final"]["lower"])

    def test_resolution(self):
        r = st.h.read("spring-refined")
        self.assertEqual(len(r), 19 * 3 * 4 * 3)
        self.assertEqual({x["status"] for x in r}, {"ok"})
        for z, expected in [(0.05, [5, 1, 5]), (0.15, [3, 0, 1]), (0.30, [2, 0, 1])]:
            self.assertEqual(
                [
                    len(
                        {
                            x["seed"]
                            for x in r
                            if x["pass"] == "0"
                            and float(x["step_ms"]) == t
                            and float(x["zeta"]) == z
                        }
                    )
                    for t in [1, 0.5, 0.25]
                ],
                expected,
            )
        self.assertEqual(len(st.h.read("spring-sensitivity")), 480)

    def test_inspection(self):
        from spring_inspect import FIELDS, inspect

        p = ROOT / "bench/spring-template.csv"
        with p.open() as f:
            for row in csv.reader(f):
                self.assertEqual(len(row), len(FIELDS))
        with self.assertRaises(ValueError):
            inspect(p)
        with tempfile.TemporaryDirectory() as d:

            def trial(**changes):
                file = Path(d) / "test.csv"
                with file.open("w", newline="") as out:
                    w = csv.DictWriter(out, fieldnames=FIELDS)
                    w.writeheader()
                    for station in LABELS:
                        row = dict(
                            zip(
                                FIELDS,
                                [
                                    "test",
                                    station,
                                    "B" + station,
                                    "fixture",
                                    *(["yes"] * 6),
                                    2.0,
                                    0.83,
                                    5.5,
                                    3.83,
                                    5.5972,
                                    13.993,
                                    4.80,
                                    4.51,
                                    1.1,
                                    2.8,
                                    9.79,
                                    9.8,
                                    15.0,
                                    7.0,
                                    0.12,
                                    4.74,
                                    31.0,
                                    10.0,
                                    0.002,
                                    0.05,
                                    0.5,
                                    10000,
                                ],
                                strict=True,
                            )
                        )
                        if station == "RR":
                            row.update(changes)
                        w.writerow(row)
                return inspect(file)

            self.assertTrue(trial()["within_screen"])
            self.assertFalse(trial()["release"])
            for bad in [
                dict(record="pending"),
                dict(serial="BFL"),
                dict(station="FR"),
                dict(force_450_N=1.0),
                dict(od_mm="nan"),
                dict(cycles=1.5),
                dict(no_lift=""),
                dict(proof_N=-1),
            ]:
                with self.assertRaises(ValueError):
                    trial(**bad)
            for bad in [
                dict(load_after_N=11.0),
                dict(lock_mNm=20),
                dict(no_lift="no"),
                dict(max_stroke_mm=0.29),
                dict(force_450_N=14.9),
                dict(wall_mm=0.74),
                dict(bore_mm=2.02),
                dict(proof_N=30.0),
                dict(seat_peak_N=19.99),
                dict(cycles=9999),
                dict(runout_mm=0.65),
            ]:
                self.assertFalse(trial(**bad)["within_screen"])
