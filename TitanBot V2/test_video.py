"""AO camera gate, installation, independent DC load and radio comparisons."""
from collections import Counter
from ctypes import c_int
import hashlib
import json
import unittest

import numpy as np

from ag_profile import LOGIC, SERVO
from aj_transient import HOT
from compact_bus import network
from compact_power import peak
from control import API
from deck import ROOT, OUT, read
from video_study import (REFERENCE, CURRENTS, SEEDS, LINKS, frames, compare,
                         fresh, spread, schedule)


class CameraLink(unittest.TestCase):
    def test_binary_viewer(self):
        info=json.loads((OUT/"firmware-camera.json").read_bytes())
        self.assertEqual(info["environment"],"camera_b14")
        self.assertFalse(info["upload"])
        html=(ROOT/"web/b14.html").read_bytes().replace(b"\r\n",b"\n")
        self.assertEqual(hashlib.sha256(html).hexdigest(),info["viewer_sha256"])
        self.assertTrue(100000<info["bytes"]<3145728)
        self.assertIn(b"fetch('/frame.jpg'",html)
        self.assertNotIn(b"WebSocket",html)

    def test_capture_gate(self):
        # Exercise the same C++ function as the board, including microsecond
        # times past the unsigned 32-bit boundary. -1 flags a state error.
        body=b"\xff\xd8"+bytes(4604)+b"\xff\xd9"
        t=2**32+55
        def gate(buf=body,previous=t-1,age=0,width=320,height=240,stamp=t):
            return API.video_frame(buf,len(buf),width,height,previous,stamp,stamp+age)
        self.assertEqual(gate(age=150000),1)
        for bad in (gate(age=-1),gate(age=150001),gate(previous=t),gate(previous=t+1),
                    gate(buf=b""),gate(buf=body[:-1]),gate(buf=body[1:]),
                    gate(buf=body[:2]+b"X"+body[2:]),gate(width=160),gate(height=120)):
            self.assertEqual(bad,0)

    def test_compression(self):
        def quality(samples):
            return API.video_quality((c_int*len(samples))(*samples),len(samples))
        self.assertEqual(quality([4608]*8),24)
        self.assertEqual(quality([4609]),26)
        self.assertEqual(quality([6000]*100),50)
        self.assertEqual(quality([6000]+[2800]*15),26)
        self.assertEqual(quality([6000]+[2800]*16),24)
        self.assertEqual(quality([6000]+[2800]*15+[3200,2800]),26)
        self.assertEqual(quality([2800]*200),24)

    def test_load_axis(self):
        a=network(**HOT,camera_axis=True)[0]
        np.testing.assert_allclose(network(**HOT)[0],a[:,:16],atol=1e-10)
        base=peak(**HOT)
        same=peak(camera_A=REFERENCE,**HOT)
        for k in base:np.testing.assert_allclose(base[k],same[k],atol=1e-9)
        delta=peak(camera_A=.65,**HOT)
        self.assertLess(delta["logic"][1],base["logic"][1])
        self.assertGreater(delta["pack_A"],base["pack_A"])
        self.assertAlmostEqual(delta["rail_W"]-base["rail_W"],(.65-REFERENCE)*5/.85)
        # Include source and return coupling as well as the dedicated sink.
        change=np.array(delta["logic"])-base["logic"]
        self.assertGreater(abs(change[1]),abs(change[0]))
        for value in (-.1,float("nan")):
            self.assertRaises(ValueError,peak,camera_A=value)
        rows=read(OUT/"ao-power.csv")
        self.assertEqual(len(rows),4*9*len(CURRENTS))
        for r in rows:
            amp=float(r["camera_A"])
            self.assertAlmostEqual(float(r["total_logic_A"]),1.54-REFERENCE+amp)
            if amp<=.65 and float(r["ocv_V"])>=11.2:
                self.assertFalse(r["failures"])
                self.assertGreater(float(r["min_camera_V"]),4.75)
                self.assertLess(float(r["max_camera_V"]),5.25)
        self.assertTrue(any("logic" in r["failures"] for r in rows))
        self.assertTrue(any("trip" in r["failures"] for r in rows))
        r=next(r for r in rows if float(r["ocv_V"])==11.2 and
               float(r["camera_A"])==.50 and float(r["servo_V"])==min(SERVO)
               and float(r["logic_V"])==min(LOGIC))
        p=[peak(11.2,min(SERVO),min(LOGIC),i,camera_A=.5,**HOT) for i in range(4)]
        self.assertAlmostEqual(min(q["logic"][1] for q in p),float(r["min_camera_V"]))

    def test_frame_load(self):
        sizes=frames("q32")
        self.assertEqual(len(sizes),39)
        self.assertLessEqual(max(sizes),4608)
        self.assertGreater(min(frames()),max(sizes))
        self.assertLess(max(frames("small")),max(sizes))
        link=next(q for q in LINKS if q[0]=="weak")
        raw,n,d=schedule(42,link,frames(),"raw")
        paced,m,e=schedule(42,link,sizes,"capped")
        self.assertEqual(len(raw),len(paced))
        self.assertLessEqual(m,n)
        self.assertLess(e,d/2)
        self.assertAlmostEqual(e,paced.count(link[2])/12000,places=5)
        chunks=spread(20,10500,1,1100,14)
        self.assertEqual(len(chunks),10)
        self.assertTrue(all(a[1]<=b[0] for a,b in zip(chunks,chunks[1:])))

    def test_radio(self):
        rows=read(OUT/"ao-radio.csv")
        self.assertEqual(len(rows),len(SEEDS)*2*(1+4*(len(LINKS)-1)))
        report=json.loads((OUT/"ao-radio.json").read_bytes())
        for group in report:
            case=[r for r in rows if int(r["distance_m"])==group["meters"] and
                  r["link"]==group["link"] and r["mode"]==group["mode"]]
            self.assertEqual({int(r["seed"]) for r in case},set(SEEDS))
            self.assertEqual(Counter(r["result"] for r in case),group["outcomes"])
            self.assertAlmostEqual(sum(float(r["duty"]) for r in case)/len(case),group["duty"])
        subset=[r for r in report if r["meters"]==5 and r["link"]=="weak"]
        held={r["mode"]:r["outcomes"].get("held",0) for r in subset}
        self.assertGreater(held["capped"],.9*len(SEEDS))
        self.assertGreater(held["capped"],held["backoff"])
        def compare_csv(path,expected):
            actual=read(OUT/path)
            for row in expected:
                self.assertIn(list(map(str,row)),[list(a.values()) for a in actual[:len(expected)]])
        compare_csv("ao-radio.csv",compare((SEEDS.start,5,frames(),frames("q32"))))
        check=read(OUT/"ao-holdout.csv")
        self.assertEqual(len(check),400*2*(1+2*(len(LINKS)-1)))
        self.assertEqual({int(r["seed"]) for r in check},set(range(7280000,7280400)))
        compare_csv("ao-holdout.csv",fresh((7280000,5,frames("q32"))))
        self.assertTrue(any(r["result"]!="held" for r in check))


if __name__=="__main__":
    unittest.main()
