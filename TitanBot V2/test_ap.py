"""Hardware-independent checks for the compact S3 return path."""
from collections import Counter
from ctypes import create_string_buffer
from pathlib import Path
from tempfile import TemporaryDirectory
import json
import struct
import unittest

from capture import Recorder, validate
from control import API,Controller
from deck import OUT,read
from feedback import Receiver
from pilot import Pilot
from protocol import STATUS,decode_status,timed_frame
from radio_cadence import compare,frames


class StatusTest(unittest.TestCase):
    def setUp(self):
        self.c=Controller()
        self.c.use_three_series()
        self.c.transitions(10)
        self.c.use_recovery()
        self.rx=Receiver(self.c)
        self.p=Pilot()

    def sample(self,ms):
        data=create_string_buffer(STATUS.size)
        self.assertEqual(API.status_fixture(self.rx.handle,self.c.obj,ms,data,STATUS.size),156)
        return data.raw

    def test_jaws_arm_drive_and_capture(self):
        c,p,rx=self.c,self.p,self.rx
        for t in range(0,501,10):
            API.status_sensors(c.obj,t,t*3//20)
        with TemporaryDirectory() as folder, Recorder("sample",Path(folder)) as rec:
            wire=self.sample(500)
            self.assertTrue(p.receive(.51,wire,rec))
            r=p.telemetry
            self.assertEqual(r["ticks"],[1,2,65536,0xffffffff])
            self.assertEqual((r["mag_ok"],r["gyro_ok"],r["gz_raw"],r["mag_xy"]),(0,1,-32768,[32767,-789]))
            self.assertEqual([r[k] for k in ("V","A","C","cm","fan","rpm","sensor_ms","return_lock")],
                             [11.625,-.375,31.5,72.25,901,4500,470,0])
            self.assertEqual(r["local_C"],c.local_readings())
            self.assertEqual(r["guard"],[0,0,0,0,0,0,2,0])
            self.assertEqual(rec.rows[0]["telemetry"],r)
            self.assertEqual((p.echo,r["jaw_phase"],r["cool_ok"],r["temp_ok"]),(500,1,1,1))
            p.arm(.512)
            self.assertIsNone(p.requested)
            p.jaw_action(.513)
            self.assertTrue(rx.receive(518,p.output(.513)))
            self.assertTrue(p.receive(.525,self.sample(520)))
            self.assertEqual((p.session,p.telemetry["jaw_phase"]),(2,2))
            API.status_sensors(c.obj,520,78)
            p.arm(.526)
            self.assertTrue(rx.receive(529,p.output(.526)))
            self.assertTrue(p.receive(.545,self.sample(540)))
            self.assertTrue(p.driving)
            p.axes[0]=.3
            self.assertTrue(rx.receive(550,p.output(.546)))
            self.assertEqual(rx.last,540)
            # Loss does not extend the command or clear the stop latch.
            stop=p.output(.626)
            self.assertEqual(stop[18],0)
            self.assertTrue(rx.receive(635,stop))
            self.assertEqual(c.state,0)

    def test_corrupt_and_reordered(self):
        p=self.p
        data=self.sample(0xfffffffa)
        self.assertTrue(p.receive(.001,data))
        next_packet=self.sample(14)
        for size in range(STATUS.size):
            with self.assertRaises(ValueError):
                p.receive(.002,next_packet[:size])
        for index in (66,70,71):
            bad=bytearray(next_packet)
            bad[index]=2
            with self.assertRaises(ValueError):
                p.receive(.003,bad)
        for index in (56,57,67,68,69):
            bad=bytearray(next_packet)
            bad[index]=255
            self.assertFalse(p.receive(.003,bad))
        for pos in range(72,156,4):
            bad=bytearray(next_packet)
            struct.pack_into("<f",bad,pos,float("nan"))
            self.assertFalse(p.receive(.004,bad))
        self.assertEqual((p.last,p.beacon_time),(.001,.001))
        self.assertTrue(p.receive(.023,self.rx.issue(24)))
        self.assertTrue(p.receive(.024,next_packet))
        self.assertFalse(p.receive(.025,next_packet))
        self.assertEqual((p.last,p.beacon_time,p.echo),(.024,.023,24))
        # AL JSON still works but a JSON timestamp is never an issued echo.
        old=Pilot()
        self.assertTrue(old.receive(0,json.dumps(decode_status(data)).encode()))
        self.assertIsNone(old.echo)
        self.assertTrue(validate(old.telemetry))

    def test_full_rate_lease(self):
        c=Controller()
        rx=Receiver(c)
        rx.issue(0)
        self.assertTrue(rx.receive(1,timed_frame(1,1,1,0)))
        for ms in range(10,110,10):rx.issue(ms)
        self.assertTrue(rx.receive(109,timed_frame(1,2,2,10)))
        self.assertFalse(rx.receive(110,timed_frame(1,3,2,10)))
        self.assertFalse(rx.receive(111,timed_frame(1,3,2,99)))
        c.tick(170)
        self.assertEqual(c.state,2)
        self.assertTrue(c.brake)


class PairedRF(unittest.TestCase):
    def test_replay_and_denominators(self):
        previous={r["seed"]:r for r in read(OUT/"ao-holdout.csv")
                  if (r["distance_m"],r["period_ms"],r["link"])==("8","125","weak")}
        for study,n,seed in (("compare",6,7280000),("holdout",38,8462000)):
            report=json.loads((OUT/f"ap-{study}.json").read_bytes())
            rows=read(OUT/f"ap-{study}.csv")
            self.assertEqual((len(report),len(rows)),(n,400*n))
            for item in report:
                key=(item["m"],item["link"],item["busy"],item["jitter_ms"])
                group=[r for r in rows if (int(r["m"]),r["link"],float(r["busy"]),int(r["jitter_ms"]))==key]
                points=[r for r in group if r["timing"]==item["timing"]]
                self.assertEqual(len(points),400)
                self.assertEqual({int(r["seed"]) for r in points},set(range(seed,seed+400)))
                self.assertEqual(dict(Counter(r["reason"] for r in points)),item["outcomes"])
                held={r["seed"] for r in points if r["result"]=="held"}
                baseline={r["seed"] for r in group if r["timing"]=="AL" and r["result"]=="held"}
                self.assertEqual((len(held-baseline),len(baseline-held)),(item["recovered"],item["lost"]))
                first=next(compare((seed,*key,[item["timing"]],frames("q32"))))
                self.assertEqual(list(points[0].values()),list(map(str,first)))
                if study=="compare" and item["timing"]=="AL":
                    for r in points:
                        for field in ("result","worst_age_ms","rejected"):
                            self.assertEqual(previous[r["seed"]][field],r[field])
                if study=="holdout" and item["timing"]=="10/20":
                    self.assertEqual(item["lower"]>.9,item["m"]<=10)
                    self.assertTrue(len(held)>=len(baseline))
