"""Recovery interlocks, command lifecycle and evidence for the same-token study."""

import json
import unittest

from capture import validate
from design import OUT
from lab import Bench
from pilot import Pilot
from protocol import (
    CHECK,
    NORMAL,
    HELD,
    WAIT,
    READY,
    OPENING,
    INSPECTED,
    OPEN_JAWS,
    frame,
)
from recovery_report import read
from recovery_study import run_one
from validation import setup


class RecoveryChecks(unittest.TestCase):
    def setUp(self):
        self.owner = object()

    def bench(self):
        b = Bench()
        b.command(self.owner, dict(op="supply", mode="recovery"))
        r = b.r
        c = r.ctrl
        self.assertEqual(c.jaw_phase, CHECK)
        self.assertFalse(r.arm())
        self.assertFalse(c.send(0, INSPECTED, (0, 0, 0, 0, 0.5)))
        session = c.session
        b.command(self.owner, dict(op="inspect", session=session - 1))
        self.assertEqual(c.jaw_phase, CHECK)
        b.command(self.owner, dict(op="inspect", session=session))
        self.assertEqual(c.jaw_phase, NORMAL)
        self.assertFalse(c.rx(0, frame(session, 100, 1)))
        return b

    def lifted(self):
        b = self.bench()
        r = b.r
        c = r.ctrl
        b.command(self.owner, dict(op="arm"))
        self.assertTrue(r.armed)
        r.axes = [0, 0, 0, 0.2, 0.96]
        for _ in range(55):
            r.step()
        self.assertGreater(c.jaw_width(True), 110)
        r.signal = False
        for _ in range(50):
            r.step()
        self.assertEqual((c.state, c.jaw_phase, c.brake), (2, HELD, False))
        r.signal = True
        b.command(self.owner, dict(op="stop"))
        self.assertEqual(c.jaw_phase, HELD)
        b.command(self.owner, dict(op="test"))
        self.assertFalse(r.armed)
        self.assertFalse(c.send(r.now, INSPECTED))
        self.assertFalse(c.send(r.now, OPEN_JAWS))
        b.command(self.owner, dict(op="arm"))
        self.assertTrue(r.armed)
        self.assertEqual(c.jaw_phase, WAIT)
        self.assertFalse(c.send(r.now, OPEN_JAWS))
        for _ in range(30):
            r.step()
            self.assertFalse(any(r.out))
            self.assertEqual(c.jaw_phase, WAIT)
        for _ in range(3):
            r.step()
        self.assertEqual(c.jaw_phase, READY)
        return b

    def test_interruption_after_partial_open(self):
        b = self.lifted()
        r = b.r
        c = r.ctrl
        previous = c.session
        b.command(object(), dict(op="release", session=c.session))
        b.command(self.owner, dict(op="release", session=c.session - 1))
        self.assertEqual(c.jaw_phase, READY)
        self.assertFalse(c.send(r.now, 2, (0.5, 0, 0, 0, 0)))
        self.assertFalse(c.send(r.now, OPEN_JAWS, (0, 0, 0, 0.1, 0)))
        b.command(self.owner, dict(op="release", session=previous))
        self.assertEqual(c.jaw_phase, OPENING)
        self.assertFalse(c.send(r.now, OPEN_JAWS))
        r.signal = False
        width = 123
        # The first tick runs at the packet timestamp. Tick 17 is +160 ms.
        for _ in range(17):
            r.step()
            if r.armed:
                self.assertLessEqual(abs(c.jaw_width(True) - width), 4)
                width = c.jaw_width(True)
            self.assertFalse(any(r.out[:5]))
        self.assertEqual((c.state, c.jaw_phase, c.brake), (2, HELD, False))
        r.signal = True
        for _ in range(5):
            r.step()
        self.assertFalse(r.armed)
        self.assertTrue(r.arm())
        for _ in range(36):
            r.step()
        self.assertEqual(c.jaw_phase, READY)
        self.assertFalse(c.rx(r.now, frame(previous, 400, OPEN_JAWS)))
        self.assertTrue(c.send(r.now, OPEN_JAWS))
        self.assertEqual(c.jaw_width(True), width)
        for _ in range(100):
            r.step()
            self.assertTrue(r.armed)
            self.assertFalse(any(r.out[:5]))
        r.step()
        self.assertEqual((c.state, c.jaw_phase), (0, CHECK))
        self.assertFalse(r.arm())

    def test_interlock_and_latched_heat_watch(self):
        for fault in ("run", "bus", "bridge", "open_ntc"):
            b = self.lifted()
            r = b.r
            self.assertTrue(r.ctrl.send(r.now, OPEN_JAWS))
            b.command(self.owner, dict(op="fault", name=fault))
            for _ in range(12):
                r.step()
            self.assertFalse(r.armed)
            self.assertEqual(r.ctrl.jaw_phase, HELD)
            self.assertFalse(r.ctrl.brake)
            self.assertFalse(any(r.out))
            if fault in ("bus", "open_ntc"):
                b.command(self.owner, dict(op="fault", name="clear"))
                for _ in range(20):
                    r.step()
                self.assertFalse(r.arm())
                self.assertNotEqual(r.ctrl.response()["cause"], 0)

    def test_bench_client_and_capture(self):
        from test_lab import CaptureTests

        packet = CaptureTests().report(
            1500,
            local_C=[35.0] * 10,
            cool_req=1,
            rpm=4500,
            cool_ok=1,
            temp_ok=1,
            rise_C=35.0,
            guard=[0, 25, 21, 10, 0.0, 5, 1, 1],
            jaw_phase=CHECK,
            trip=0,
            brake=0,
        )
        self.assertTrue(validate(packet))
        for phase in (True, 0, 7, WAIT, READY, OPENING):
            self.assertFalse(validate({**packet, "jaw_phase": phase}))
        p = Pilot()
        self.assertTrue(p.report(0, packet))
        p.arm(0.01)
        self.assertIsNone(p.requested)
        p.jaw_action(0.02)
        self.assertEqual(p.output(0.03)[-2], INSPECTED)
        self.assertEqual(p.output(0.04)[-2], 3)
        ack = dict(packet, ms=1560, session=41, jaw_phase=HELD)
        p.report(0.06, ack)
        p.arm(0.07)
        self.assertEqual(p.output(0.08)[-2], 1)
        t = dict(ack, ms=1620, jaw_phase=WAIT, trip=1, seq=p.seq)
        self.assertTrue(validate(t))
        p.report(0.12, t)
        p.jaw_action(0.13)
        self.assertEqual(p.output(0.14)[-2], 2)
        t.update(ms=1980, jaw_phase=READY)
        p.report(0.16, dict(t))
        p.jaw_action(0.17)
        self.assertEqual(p.output(0.18)[-2], OPEN_JAWS)
        self.assertEqual(p.output(0.19)[-2], 2)
        p.jaw_action(0.20)
        p.stop()
        self.assertEqual(p.output(0.21)[-2], 0)
        self.assertIsNone(p.special)

    def test_replay_one_realized_grip_from_each_version(self):
        units, sensors = setup("o-trial", "broad")
        for key in ("previous", "broad"):
            row, trace = run_one((key, "broad", 1.0, units[0], sensors[0]))
            self.assertEqual(len(trace), 820)
            self.assertEqual(row[-2], int(key == "broad"))
            self.assertEqual(row[-4], int(key == "broad"))
            self.assertEqual(row[-3], int(key == "broad"))
            self.assertEqual(row[8:10], [160, 250])

    def test_early_off_keeps_the_hard_deadline(self):
        b = self.bench()
        r = b.r
        self.assertTrue(r.arm())
        r.axes = [0, 0, 0, 0, 0.96]
        for _ in range(61):
            r.step()
        c = r.ctrl
        last = r.now - 10
        self.assertFalse(c.quiet_request(last + 99))
        self.assertTrue(c.quiet_request(last + 100))
        r.signal = False
        for _ in range(15):
            r.step()
            self.assertTrue(r.armed)
        r.step()
        self.assertEqual((c.state, c.jaw_phase), (2, HELD))
        self.assertFalse(c.quiet_request(r.now))
        self.assertFalse(any(r.out))

    def test_truncated_pulse_counterexample(self):
        from signal_loss import phases

        summary = json.loads((OUT / "s-shutdown.json").read_bytes())
        self.assertEqual(len(read("s-phase")), 144)
        for row in read("s-phase"):
            calculated = phases(
                float(row["clock_MHz"]),
                int(row["dispatch_ms"]),
                int(row["write_delay_ms"]),
                row["model"],
            )
            self.assertEqual(
                calculated,
                (
                    int(row["cut_count"]),
                    int(row["opening_band_count"]),
                    float(row["full_frame_slack_ms"]),
                ),
            )
        self.assertEqual(summary["phases"]["frame"]["nonlate_clipped"], 0)
        self.assertGreater(summary["counts"]["oe"][1], 0)
        self.assertGreater(summary["counts"]["async"][1], 0)
        cases = summary["cases"]
        self.assertEqual(cases["cut100"]["early"], 25)
        self.assertEqual(cases["cut100"]["retained"], 0)
        self.assertEqual(cases["late"]["passed"], 32)
        self.assertEqual(cases["early"]["passed"], 32)
        self.assertGreater(cases["async"]["early"], 0)
        self.assertEqual(cases["hold"]["retained"], 32)
        self.assertGreater(cases["hold"]["torque_Nmm"], 0)
        self.assertEqual(cases["hold"]["passed"], 0)
        self.assertTrue(any(not r[8] and r[7] > 20 for r in summary["chart"]))
        for filename in ("s-quiet", "s-decoder"):
            for group in {r["group"] for r in read(filename)}:
                batch = [r for r in read(filename) if r["group"] == group]
                self.assertEqual(len(batch), 32)
                self.assertEqual(
                    cases[group]["early"],
                    sum(0 < float(r["first_drop_ms"]) <= 7100 for r in batch),
                )
                self.assertEqual(
                    cases[group]["passed"], sum(int(r["pass"]) for r in batch)
                )

    def test_offline_scope_finds_short_last_pulse(self):
        from jaw_capture import check, HEADER
        from pathlib import Path
        import tempfile

        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "signals.csv"
            for cut in (False, True):
                rows = [",".join(HEADER), "-90000,1,0,0,0"]
                for n in range(-4, 8):
                    t = n * 20000 + 1000
                    width = 1412 if n == 7 and cut else 1623
                    rows.extend(
                        [
                            f"{t},1,0,1,0",
                            f"{t + width},1,0,0,0",
                            f"{t + 6600},1,0,0,1",
                            f"{t + 7977},1,0,0,0",
                        ]
                    )
                rows.extend(["160000,1,1,0,0", "410000,0,1,0,0", "500000,0,1,0,0"])
                path.write_text("\n".join(rows))
                result = check(path, 10)
                self.assertEqual(
                    result["findings"], ["left pulse width"] if cut else []
                )
                self.assertEqual(result["channels"]["left"]["last_width_us"], width)
                self.assertEqual(result["channels"]["right"]["reference_us"], 1377)
            for extra in ("500000,0,1,0,0", "500001,0,0,0,2", "nan,0,0,0,0"):
                path.write_text("\n".join(rows + [extra]))
                with self.assertRaises(ValueError):
                    check(path, 10)

    def test_same_build_accounting(self):
        d = json.loads((OUT / "s-recovery.json").read_bytes())
        self.assertEqual(len(read("s-missions")), 752)
        self.assertEqual(d["combined"], 320)
        self.assertEqual(d["cases"]["previous"]["early"], 64)
        self.assertEqual(d["cases"]["phase"]["passed"], 32)
        self.assertEqual(d["cases"]["fine"]["passed"], 16)
        for name in ("broad", "narrow"):
            self.assertEqual(d["cases"][name]["early"], 0)
            self.assertEqual(d["cases"][name]["open_count"], 320)
        self.assertTrue(all(not r[5] for r in d["chart"] if r[0] <= 7100))
        self.assertGreaterEqual(d["limits"]["min_servo_V"], 4.75)
        self.assertFalse(
            json.loads((OUT / "firmware-recovery.json").read_bytes())["upload"]
        )
