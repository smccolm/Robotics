"""Test the deployed animation against the installed, cut-to-length harness."""
import unittest
import numpy as np
from .viewer_release import read, FAB
from .service_motion import sequence, classify, anchors, DOCKS, UNDER, SERVOS, CORNERS
from .flex import jacket, length
from .check_service import at, radius, trim

class Service(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.plan=read("service")
        cls.data=np.fromfile(FAB/"service.bin",dtype="<f4").astype(float)
        cls.wires=read("af-wires")

    def test_groups(self):
        groups=classify(read("af-model")["parts"])
        self.assertEqual(groups,self.plan["groups"])
        actual=[{k:v for k,v in s.items() if k!="curves"} for s in self.plan["steps"]]
        self.assertEqual(actual,sequence(groups))
        for w in self.wires:
            self.assertEqual(list(anchors(w)),self.plan["anchors"][w["name"]])
            self.assertTrue(set(anchors(w)).issubset(groups))
        self.assertIn("FL/PH blade0",groups["base"])
        self.assertIn("FL/PH crimp0",groups["FL.PH"])
        self.assertIn("AZ_W045_sleeve",groups["JAW_L"])
        self.assertIn("AZ_W045_B",groups["deck"])
        self.assertIn("Post/Z1/1/tail",groups["deck"])
        self.assertIn("Post/Z1/1/pin",groups["Z02"])
        self.assertIn("Base/DevKit_pins_2",groups["B10"])
        ports=[s["port"] for s in actual if s["port"]]
        expected=set(DOCKS+UNDER+SERVOS+("RF","FAN","CAM","BLE","BAT","Z1 + Z2","B10","IMU","L","M","S","DRVL","DRVR"))
        expected.update(k+suffix for k in CORNERS for suffix in ("-H","-M",".PH"))
        self.assertCountEqual(ports,expected)
        for port in DOCKS:
            s=next(x for x in actual if x["port"]==port)
            self.assertEqual(abs(s["move"][port+".A"][0]-s["move"][port+".B"][0]),8)
            self.assertIn(port+".keeper",actual[actual.index(s)-2]["move"])
            parts=read("af-model")["parts"]
            for w in self.wires:
                if w["group"]!=port:continue
                which=1 if w["name"].endswith(".feed") else 0
                x=jacket(w)[-which,0]
                shell=groups[anchors(w)[which]]
                part=next(p for p in parts if p[0] in shell and p[0].split("/")[-1] in ("1","-1"))
                self.assertLess(abs(x-(part[5][0]+5.775)),6.1)

    def test_every_flex_interval(self):
        # Linear interpolation in each interval preserves both endpoints at
        # all intermediate times. Check continuity, including reverse playback.
        for wire in self.wires:
            p=jacket(wire)
            a,b=anchors(wire)
            current=p
            for step in self.plan["steps"]:
                d=step["move"]
                rel=np.subtract(d.get(b,[0]*3),d.get(a,[0]*3))
                track=step["curves"].get(wire["name"])
                if not track:
                    self.assertFalse(rel.any())
                    continue
                self.assertEqual((track[0][0],track[-1][0]),(0.,1.))
                np.testing.assert_allclose(at(track,0,self.data,len(p)),current,atol=.00002)
                last=current
                for t,off in track[1:]:
                    q=self.data[off:off+p.size].reshape(p.shape)
                    self.assertAlmostEqual(length(q),length(p),delta=.0005)
                    self.assertAlmostEqual(length((q+last)/2),length(p),delta=.0021)
                    np.testing.assert_allclose(q[[0,-1]],current[[0,-1]]+np.array([rel*0,t*rel]),atol=.00003)
                    last=q
                current=last

    def test_checks(self):
        rep=self.plan["report"]
        self.assertEqual(len(rep["stages"]),len(self.plan["steps"])+1)
        self.assertEqual(rep["frames"],sum(s["frames"] for s in rep["stages"]))
        self.assertTrue(all(s["frames"]>=3 for s in rep["stages"][1:]))
        self.assertLess(rep["maxLengthError"],.0021)
        self.assertEqual(set(rep["bends"]),{w["name"] for w in self.wires})
        self.assertGreater(rep["triangles"],18_000_000)
        for pos,stage in enumerate(rep["stages"]):
            for idx in stage["issues"]:
                step,t,kind,a,b,value,status=rep["findings"][idx]
                self.assertEqual(step,pos)
                self.assertTrue(0<=t<=1)
                self.assertNotEqual(status,"crossing",(step,a,b))
                if "ACM_column" in b:
                    self.assertGreaterEqual(value,0,(step,a,b))
        self.assertAlmostEqual(radius(np.array([[1.,0,0],[0,1,0],[-1,0,0]])),1)
        self.assertAlmostEqual(length(trim(np.array([[0.,0,0],[10.,0,0]]))),7)

    def test_captive_docks_and_negative_control(self):
        d=read("gravity")
        self.assertEqual(set(d["tests"]),set(DOCKS))
        wheel_hits=[]
        for k,cases in d["tests"].items():
            for key in ("hook","heavy"):
                record=cases[key]
                self.assertTrue(0<record["drop"]<.5)
                self.assertIn("deck / shelf",record["contacts"])
                self.assertIn("housing / shelf",record["contacts"])
                self.assertFalse(any("wheel" in s or "floor" in s for s in record["contacts"]))
            released=cases["free"]
            # A wheel may arrest the fall early. Require a real impact.
            self.assertTrue(any("floor" in s or "wheel" in s for s in released["contacts"]))
            self.assertGreater(released["drop"],cases["hook"]["drop"])
            if any("wheel" in s for s in released["contacts"]):wheel_hits.append(k)
            self.assertEqual(len(cases["hook"]["frames"]),len(released["frames"]))
        self.assertIn("EDGE",wheel_hits)
