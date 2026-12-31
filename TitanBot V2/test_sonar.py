"""B15 host tests run the compact C++ receiver, including uint32 time arithmetic."""
from collections import Counter
from itertools import product
import json
import unittest

from control import Controller
from deck import OUT,read
from lab import Bench
from protocol import INSPECTED
from sonar import MODES,Capture,Ranging,waveform
from sonar_study import envelope


def pulse(rx,t,w=2800,delay=300,ctrl=None,ticks=(0,)*4):
    assert rx.start(t)
    rx.edge(t+delay,True)
    rx.edge(t+delay+w,False)
    return rx.read(t+delay+w+1,ctrl,ticks)


class Echo(unittest.TestCase):
    def test_pair_age_and_wrap(self):
        rx=Capture()
        t=2**32-65500
        self.assertEqual(pulse(rx,t,2300),0)
        self.assertFalse(rx.start(t+64999))
        t+=65000
        self.assertAlmostEqual(pulse(rx,t),(2300-30)*.016,places=4)
        self.assertTrue(rx.read(t+94999))
        self.assertEqual(rx.read(t+95000),0)
        self.assertEqual(rx.state()["error"],"expired")
        self.assertEqual(pulse(rx,t+100000),0)
        self.assertTrue(pulse(rx,t+165000))

    def test_boundaries(self):
        for wait,w in product((49,50,2000,2001),(99,100,24000,24001)):
            rx=Capture()
            pulse(rx,0)
            good=50<=wait<=2000 and 100<=w<=24000
            self.assertEqual(pulse(rx,65000,w,wait)>0,good,(wait,w))
        rx=Capture()
        pulse(rx,0)
        self.assertTrue(pulse(rx,65000))
        rx.edge(69100,True)
        self.assertFalse(rx.read(70000))
        self.assertEqual(rx.state()["error"],"edge order")
        self.assertFalse(pulse(rx,130000))
        self.assertTrue(pulse(rx,195000))
        self.assertFalse(rx.start(260000,True))
        self.assertFalse(rx.read(260001))
        self.assertEqual(rx.state()["error"],"held high")

    def test_line_faults_and_missing_target(self):
        for mode in set(MODES)-{"normal","frozen","jitter"} | {"out"}:
            r=Ranging()
            r.mode="normal" if mode=="out" else mode
            r.start_at=130000
            self.assertGreater(r.step(120,lambda:.6),40)
            self.assertEqual(r.step(160,lambda:None if mode=="out" else .6),0,mode)
            self.assertTrue(r.state()["error"])
            self.assertEqual(r.step(220,lambda:.6),0)
        for d in (.019,4.01,None):
            self.assertEqual(waveform(0,d),[])

    def test_distance_floor(self):
        for temp,d in product((-10,0,20,45),(.02,.10,.21,.25,1,2.5,4)):
            r=Ranging(temp=temp,bias=30)
            cm=r.step(94,lambda:d)
            self.assertLessEqual(cm,100*d)
            if .10<=d<=2.5:self.assertGreater(cm,0)

    def test_progress_wrap_block_and_recovery(self):
        c=Controller()
        self.assertTrue(c.send(0,1))
        rx=Capture()
        def returned(i,width,move=1):
            self.assertTrue(c.send(i*65,2,[move,0,0,0,0]))
            counts=[(2**32-8+2*i)%2**32]*3+[9]
            value=pulse(rx,i*65000,width,ctrl=c,ticks=counts)
            for extra in (5000,6000,10000):
                self.assertEqual(rx.read(i*65000+extra,c,counts),value)
            return value
        for i in range(7):self.assertEqual(returned(i,2800)>0,i>0)
        self.assertFalse(returned(7,2800))
        self.assertEqual(rx.state()["error"],"unchanged")
        self.assertFalse(returned(8,2800,0))
        self.assertFalse(returned(9,3600,0))
        self.assertTrue(returned(10,3600,0))
        self.assertFalse(rx.state()["error"])

    def test_stationary_and_single_spinning_wheel(self):
        c=Controller()
        self.assertTrue(c.send(0,1))
        rx=Capture()
        for i in range(48):
            self.assertTrue(c.send(65*i,2,[1,0,0,0,0]))
            self.assertEqual(pulse(rx,65000*i,ctrl=c,ticks=[i,5,5,5])>0,i>0)

    def test_lab_requires_inspection_and_reset(self):
        b=Bench(compact=True)
        b.r.radio.lossless=True
        for _ in range(60):b.r.step()
        msg={"op":"test","sonar":"frozen"}
        b.command(1,msg)
        self.assertFalse(b.r.armed)
        self.assertTrue(b.r.radio.operator(b.r.now,INSPECTED))
        for bad in ({"sonar":"absent"},{"queue":True},{"op":"arm"}):
            b.command(1,{**msg,**bad})
            self.assertFalse(b.r.armed)
        b.command(1,msg)
        self.assertTrue(b.r.armed)
        self.assertEqual(b.r.ranger.start_at,1750000)
        b.command(2,{"op":"stop"})
        b.command(1,{"op":"test"})
        self.assertFalse(b.r.armed)
        b.command(1,{"op":"reset"})
        self.assertIsNone(b.range_demo)
        self.assertEqual(b.r.ranger.mode,"normal")

    def test_drives(self):
        rows=read(OUT/"ar-stop.csv")
        self.assertCountEqual([(r["mode"],int(r["profile"]),int(r["legacy"])) for r in rows],
                              product(MODES,range(4),range(2)))
        self.assertEqual(sum(int(r["pass"]) for r in rows if int(r["legacy"])),20)
        for r in rows:
            if int(r["legacy"]):continue
            self.assertEqual((r["pass"],r["state"],r["contact"]),("1","range","0"))
            self.assertLess(float(r["end_mm_s"]),5)
            self.assertGreater(float(r["min_gap_mm"]),130)
            self.assertLessEqual(int(r["gate_low_ms"])-int(r["trip_ms"]),50)
        data=json.loads((OUT/"ar-drive.json").read_bytes())
        self.assertAlmostEqual(data["radius_mm"],envelope(),places=4)
        self.assertEqual(len(data["cases"]),2*len(MODES))
        self.assertCountEqual(data["pulses"],MODES)

    def test_independent_trials(self):
        rows=read(OUT/"ar-trials.csv")
        self.assertEqual(sum(int(r["count"]) for r in rows),3840)
        for r in rows:
            self.assertEqual(int(r["stops"]),40 if r["mode"] in ("frozen","drifting") else 0)
        data=read(OUT/"ar-holdout.csv")
        self.assertCountEqual([(int(r["seed"]),r["set"],r["mode"]) for r in data],
            product(range(980000,980320),("fresh","stress"),("approach","frozen","drifting")))
        errors=Counter((r["set"],r["mode"]) for r in data if r["pass"]=="0")
        self.assertEqual(errors,{("stress","approach"):11,("stress","frozen"):1,("stress","drifting"):23})
