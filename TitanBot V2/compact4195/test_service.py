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
            self.assertEqual(abs(s["move"][port+".A"][1]-s["move"][port+".B"][1]),4.2)
            self.assertTrue(any("covers" in step["move"] for step in actual[:actual.index(s)]))
            parts=read("af-model")["parts"]
            for w in self.wires:
                if w["group"]!=port:continue
                which=1 if w["name"].endswith(".feed") else 0
                y=jacket(w)[-which,1]
                shell=groups[anchors(w)[which]]
                part=next(p for p in parts if p[0] in shell and p[0].split("/")[-1] in ("1","-1"))
                self.assertLess(abs(y-(part[5][1]+5.775)),6.1)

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

    def test_installed_banks_and_wheel_envelope(self):
        rep=self.plan["report"]
        names={w["name"] for w in self.wires if w["group"] in DOCKS}
        bounds=rep["wheelBounds"]
        self.assertEqual(len(names),78)
        self.assertEqual(set(bounds["movingJackets"]),names)
        self.assertGreater(min(bounds["movingJackets"].values()),0)
        expected={p[0] for p in read("af-model")["parts"] if p[0].startswith(("Dock/","Bank/"))}
        self.assertEqual(set(bounds["hardware"]),expected)
        self.assertGreaterEqual(min(bounds["hardware"].values()),20)
        self.assertFalse(any(n.endswith(("seat","keeper")) for n in expected))
        for step,t,kind,a,b,gap,status in rep["findings"]:
            if step==0 and (a in names or b in names or b in expected):
                self.assertNotEqual(status,"overlap",(a,b,gap))
        holes={(x,y,d) for x,y,d,k in read("compact-pcb")["holes"] if k=="mount"}
        from .boards import BANK_HOLES
        for x,y in BANK_HOLES:self.assertIn((x,y,3.4),holes)

    def test_through_posts_and_retention_stack(self):
        from .boards import BANK_HOLES
        parts={p[0]:p for p in read("af-model")["parts"]}
        def bounds(name):
            p=parts[name]
            return np.array([p[5],np.add(p[5],np.multiply(65535,p[6]))])
        for x,y in BANK_HOLES:
            bank="Bank/"+("L" if y>0 else "R")+"/"
            suffix="F" if x>0 else "R"
            post,bottom,top=(bounds(bank+tag+suffix) for tag in ("Post18","Base8","Cap35"))
            for item in post,bottom,top:
                np.testing.assert_allclose(item.mean(axis=0)[:2],[x,y],atol=.01)
            np.testing.assert_allclose(post[:,2],[bounds("AF01")[1,2],bounds(bank+"platform")[0,2]],atol=.01)
            self.assertAlmostEqual(bottom[1,2]-post[0,2],6.4,places=2)
            self.assertAlmostEqual(post[1,2]-top[0,2],7.,places=2)
            self.assertAlmostEqual(top[0,2]-bottom[1,2],4.6,places=2)
            self.assertLess(np.abs(bounds(bank+"platform")[:,1]).max(),43)
        for _,_,_,a,b,_,status in self.plan["report"]["findings"]:
            if a.startswith("Bank/") or b.startswith("Bank/"):
                self.assertNotIn(status,("overlap","crossing"),(a,b))

    def test_captive_docks_and_negative_control(self):
        d=read("gravity")
        self.assertEqual(set(d["tests"]),set(DOCKS))
        wheel_hits=[]
        for k,cases in d["tests"].items():
            for key in ("secured","heavy"):
                record=cases[key]
                self.assertTrue(0<record["peak"]<.55)
                self.assertLess(record["penetration"],.05)
                self.assertIn("cover / housing",record["contacts"])
                self.assertIn("housing / platform",record["contacts"])
                self.assertFalse(any("wheel" in s or "floor" in s for s in record["contacts"]))
            released=cases["free"]
            # A wheel may arrest the fall early. Require a real impact.
            self.assertTrue(any("floor" in s or "wheel" in s for s in released["contacts"]))
            self.assertGreater(released["drop"],cases["secured"]["drop"])
            if any("wheel" in s for s in released["contacts"]):wheel_hits.append(k)
            self.assertEqual(len(cases["secured"]["frames"]),len(released["frames"]))
        self.assertIn("EDGE",wheel_hits)
