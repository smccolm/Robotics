"""AL timing tests against the same C++ receiver as compact_3v3."""
from collections import Counter
from pathlib import Path
from tempfile import TemporaryDirectory
import json
import unittest

from capture import Recorder,inspect,validate
from control import Controller
from deck import OUT,read
from feedback import Receiver
from pilot import Pilot
from protocol import BEACON,frame,timed_frame
from rf_return import channel,run


class FeedbackTest(unittest.TestCase):
    def setUp(self):
        self.c=Controller()
        self.rx=Receiver(self.c)

    def arm(self,at=0):
        self.rx.issue(at)
        self.assertTrue(self.rx.receive(at,timed_frame(1,1,1,at)))

    def test_drop_queue(self):
        self.arm()
        self.rx.issue(10)
        for stamp in (30,50,70,90):
            self.rx.issue(stamp)
        self.assertFalse(self.rx.receive(110,timed_frame(1,2,2,10)))
        self.assertEqual(self.rx.last,0)
        self.assertTrue(self.rx.receive(129,timed_frame(1,2,2,30,[1,0,0,0,0])))
        self.assertEqual(self.rx.last,30)
        self.assertGreater(self.c.tick(130)[0],0)
        self.assertFalse(self.rx.receive(131,timed_frame(1,3,2,10)))
        self.assertFalse(self.rx.receive(132,timed_frame(1,2,2,90)))
        self.assertFalse(self.rx.receive(140,timed_frame(1,4,2,95)))
        self.assertEqual(self.rx.sequence,2)
        self.assertEqual(self.rx.rejected,3)
        self.c.tick(189)
        self.assertEqual(self.c.state,1)
        self.c.tick(190)
        self.assertEqual(self.c.state,2)
        self.assertTrue(self.c.brake)
        self.assertFalse(self.rx.receive(191,timed_frame(1,5,2,90)))

    def test_action_age_and_early_drive(self):
        self.rx.issue(20)
        arm=timed_frame(1,1,1,20)
        self.assertFalse(self.rx.receive(100,arm))
        self.rx.issue(120)
        self.assertTrue(self.rx.receive(199,timed_frame(1,1,1,120)))
        self.assertFalse(self.rx.receive(200,timed_frame(1,2,2,120)))
        self.rx.issue(210)
        self.rx.issue(220)
        self.assertTrue(self.rx.receive(221,timed_frame(1,2,2,220)))
        self.assertFalse(self.rx.receive(222,timed_frame(1,3,2,210)))
        self.assertEqual(self.rx.last,220)

    def test_stop_cancels_arm(self):
        self.rx.issue(20)
        arm=timed_frame(1,1,1,20)
        self.assertEqual(len(arm),24)
        self.assertFalse(self.rx.receive(30,arm,peer=False))
        self.assertFalse(self.rx.receive(30,arm,enabled=False))
        self.assertFalse(self.rx.receive(31,frame(1,1,1)))
        for n in range(24):
            self.assertFalse(self.rx.receive(31,arm[:n]))
        self.assertFalse(self.rx.receive(31,arm+b'x'))
        self.assertTrue(self.rx.receive(31,frame(0,0,0),False,False))
        self.assertEqual(self.c.session,2)
        self.assertFalse(self.rx.receive(32,arm))
        self.rx.issue(32)
        self.assertTrue(self.rx.receive(33,timed_frame(2,1,1,32)))
        self.assertTrue(self.rx.receive(34,frame(0,0,0),False,False))
        self.assertEqual(self.c.state,0)
        self.assertEqual(self.c.session,3)

    def test_wrap(self):
        self.arm(0xffffffd0)
        self.rx.issue(0xfffffff0)
        self.assertTrue(self.rx.receive(2,timed_frame(1,2,2,0xfffffff0)))
        self.rx.issue(9)
        self.assertTrue(self.rx.receive(13,timed_frame(1,3,2,9)))
        self.c.tick(168)
        self.assertEqual(self.c.state,1)
        self.c.tick(169)
        self.assertEqual(self.c.state,2)

    def test_pilot(self):
        p=Pilot()
        data=dict(wire=3,late=0,session=1,ms=2,seq=0,trip=0)
        self.assertTrue(p.report(.002,data))
        p.arm(.003)
        self.assertIsNone(p.requested)
        beacon=self.rx.issue(10)
        self.assertEqual(BEACON.unpack(beacon),(b"AL03",1,10))
        self.assertFalse(p.beacon(.020,b'wrong'))
        self.assertFalse(p.beacon(.020,BEACON.pack(b"AL03",2,10)))
        self.assertTrue(p.beacon(.020,beacon))
        p.arm(.021)
        self.assertTrue(self.rx.receive(30,p.output(.021)))
        self.assertTrue(p.report(.041,dict(data,ms=40,seq=1,trip=1)))
        self.assertTrue(p.driving)
        self.assertTrue(p.beacon(.051,self.rx.issue(50)))
        self.assertFalse(p.beacon(.053,beacon))
        p.axes[0]=.65
        self.assertTrue(self.rx.receive(61,p.output(.056)))
        self.assertEqual(self.rx.last,50)
        self.assertGreater(self.c.tick(61)[0],0)
        self.assertFalse(p.report(.072,dict(data,ms=70,wire=2)))
        self.assertTrue(self.rx.receive(136,p.output(.135)))
        self.assertFalse(p.driving)
        self.assertEqual(self.c.state,0)

    def test_narrow_and_busy(self):
        for mode in (20,50,0):
            for busy in (0,.05):
                slots=channel(2460007,5,2,busy)
                expected=run(slots,mode)
                profile="busy" if busy else "external"
                found=next(r for r in read(OUT/"al-radio.csv") if r["seed"]=="2460007" and
                           r["profile"]==profile and r["distance_m"]=="5" and int(r["beacon_ms"])==mode)
                self.assertEqual(tuple(found.values())[4:],tuple(map(str,expected)))

    def test_paired_transport(self):
        data=json.loads((OUT/"al-radio.json").read_bytes())
        raw=read(OUT/"al-radio.csv")
        self.assertEqual(len(raw),len(data)*320*3)
        for case in data:
            for period in (0,20,50):
                rows=[r for r in raw if r["profile"]==case["profile"] and int(r["distance_m"])==case["distance"]
                      and int(r["beacon_ms"])==period]
                self.assertEqual(len({r["seed"] for r in rows}),320)
                events=Counter(r["result"] for r in rows)
                for key in ("held","pilot","timeout"):
                    self.assertEqual(events[key],case[str(period)][key])
        ranked=read(OUT/"al-limits.csv")
        self.assertEqual(len(ranked),1920)
        for q in data:
            if q["profile"] in ("busy","busy10"):
                load=.05 if q["profile"]=="busy" else .10
                count=lambda age:sum(r["result"]=="held" and float(r["busy"])==load and int(r["admission_ms"])==age for r in ranked)
                self.assertEqual(count(100),q["20"]["held"])
                self.assertGreater(count(100),count(80))
                self.assertGreater(q["20"]["lower"],.9)
            if q["distance"]==5 and q["profile"]=="external":
                self.assertEqual(q["20"]["held"],320)
            if q["distance"]==15:
                self.assertLess(q["20"]["held"],160)

    def test_capture(self):
        from test_lab import CaptureTests
        sample=CaptureTests().report
        with TemporaryDirectory() as tmp:
            with Recorder("feedback",Path(tmp)) as rec:
                for ms,trip,volts,age,late in [(0,0,12.5,0,5),(50,1,11.6,18,6),
                                               (100,1,9.8,26,6),(150,2,11.5,160,9)]:
                    r=sample(ms,wire=3,late=late,V=volts,trip=trip,age=age)
                    self.assertTrue(validate(r))
                    self.assertFalse(validate(dict(r,late=-1)))
                    rec.add(ms/1000,r,True)
            summary=inspect(rec.path)
            self.assertEqual(summary["wire"],3)
            self.assertEqual(summary["late_delta"],4)
            self.assertEqual(summary["armed_excursions_ms"],[100])
            self.assertEqual(summary["max_armed_age_ms"],26)

    def test_rate_limit(self):
        p=Pilot()
        p.report(.001,dict(wire=3,late=0,session=1,ms=0,seq=0,trip=0))
        self.assertTrue(p.beacon(.010,self.rx.issue(5)))
        self.assertIsNotNone(p.transmit(.011))
        self.assertTrue(p.beacon(.014,self.rx.issue(14)))
        self.assertIsNone(p.transmit(.020))
        self.assertIsNotNone(p.transmit(.024))
        self.assertIsNone(p.transmit(.041))
        p.stop()
        self.assertEqual(p.transmit(.042),frame(0,0,0))

    def test_holdout(self):
        from rf_holdout import attempt
        rows=read(OUT/"al-holdout.csv")
        report=json.loads((OUT/"al-holdout.json").read_bytes())
        self.assertEqual(len(rows),5000)
        self.assertEqual(len(report),5)
        for case in report:
            m,b=case["distance"],case["busy"]
            for paced in (0,1):
                group=[r for r in rows if (int(r["distance_m"]),float(r["busy"]),int(r["paced"]))==(m,b,paced)]
                self.assertEqual(len(group),500)
                self.assertEqual({int(r["seed"]) for r in group},set(range(3854000,3854500)))
                outcomes=Counter(r["result"] for r in group)
                if paced:
                    self.assertEqual(case["outcomes"],dict(outcomes))
                    if m==5:self.assertGreater(case["lower"],.90)
                    if m==15:self.assertLess(outcomes["held"],150)
                else:self.assertEqual(case["timer"],outcomes["held"])
                row=attempt((3854000,m,b,paced))
                self.assertEqual(list(group[0].values()),["" if v is None else str(v) for v in row])

    def test_stopping(self):
        rows=read(OUT/"al-stop.csv")
        trace=json.loads((OUT/"al-replay.json").read_bytes())["cases"]
        self.assertEqual(len(trace),60)
        self.assertEqual(len(rows),60)
        for r,t in zip(rows,trace):
            self.assertEqual((r["move"],int(r["delay_ms"]),int(r["feedback"])),(t["move"],t["delay"],t["fresh"]))
            cutoff=int(r["cutoff_ms"])
            self.assertEqual(cutoff,next(p[0] for p in t["points"] if not p[4]))
            self.assertEqual(cutoff+250,next(p[0] for p in t["points"] if p[0]>cutoff and not p[5]))
            self.assertGreater(float(r["servo_off_ms"]),cutoff)
            self.assertLess(int(r["below_500mV_ms"])-cutoff,180)
            self.assertEqual(r["contact"],"0")
            if t["fresh"]:self.assertLessEqual(cutoff,160)
            if t["delay"]==120:
                self.assertEqual(cutoff,20 if t["fresh"] else 280)
                self.assertEqual(int(r["buffered_accepted"]),0 if t["fresh"] else 6)
