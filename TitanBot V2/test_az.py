"""Regression for Compact Studio and the installed end-to-end inspection."""
import copy
import json
import struct
import unittest

from compact_audit import FAB, OUT, read, verify, route_hash
from compact_ends import allowance, spans
from lab import COMPACT_ASSETS
import numpy as np


class CompactInspection(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.proof=json.loads((OUT/"az-check.json").read_bytes())
        cls.runs=json.loads((OUT/"af-wires.json").read_bytes())

    def test_review_links(self):
        self.assertEqual(self.proof["step"],json.loads((OUT/"af-installed.json").read_bytes())["step"])
        self.assertEqual(self.proof["source"],route_hash())
        index=self.proof["wires"]
        links=read(FAB/"terminations.csv")
        self.assertEqual(len(links),144)
        self.assertEqual(len(links),self.proof["endpoints"])
        self.assertEqual({(r["id"],r["side"]) for r in links},{(n,s) for n in index for s in "AB"})
        self.assertGreater(self.proof["checks"],144)
        names={n for n,*_ in json.loads((OUT/"af-model.json").read_bytes())["parts"]}
        for row in links:
            info=index[row["id"]]
            a=row["side"]=="A"
            self.assertEqual(row["terminal"],info["start" if a else "end"])
            self.assertEqual(row["signal"],info["net"])
            self.assertLessEqual(float(row["max_gap_mm"]),.0001)
            for part in row["interfaces"].split(" > "):
                self.assertIn(part,names|{"Leads/BAT1","Leads/BAT2"})
        self.assertEqual(sum(n.startswith("AZ_") for n in names),88)

    def test_pinout(self):
        actual=self.proof["wires"]
        for tag,values in verify(self.runs).items():
            self.assertEqual(values,{k:actual[tag][k] for k in values})
        self.assertEqual({k for k,w in actual.items() if w["net"]=="VOUT"},{"W043","W046","W049"})
        self.assertEqual({k for k,w in actual.items() if w["net"]=="VS"},{"AA2.1"})
        self.assertEqual([actual[n]["end"] for n in ("W001","W002")],["XF.PACK","XF.GND"])

    def test_miswires_rejected(self):
        for n,key,value in (("W046","net","VS"),("BLE3","end","BLE.RX"),("AA1.3","end","PCA.SDA"),
                            ("FR2","end","FR.A"),("P0A","end","NT0.2")):
            with self.subTest(n=n):
                altered=[dict(w) for w in self.runs]
                next(w for w in altered if w["name"]==n)[key]=value
                with self.assertRaises(AssertionError):verify(altered)
        altered=copy.deepcopy(self.runs)
        altered[0]["points"][-1][1]+=.1
        with self.assertRaises(AssertionError):verify(altered)
        with self.assertRaises(AssertionError):verify(self.runs[:-1])

    def test_cut_planes(self):
        for w in self.runs:
            a,path,b=spans(w)
            self.assertTrue(np.allclose([sum(s.Length() for s in es) for es in (a,b)],allowance(w),atol=1.e-6))
            jacket=w.get("insulation",w.get("jacket"))
            for point,edge in [(jacket[0],path[0].startPoint()),(jacket[-1],path[-1].endPoint())]:
                self.assertLess(np.linalg.norm(np.subtract(point,edge.toTuple())),.00002,w["name"])

    def test_endpoint_separation(self):
        from compact_ends import jacket
        for pair in (p+str(i) for p in "PQ" for i in range(5)):
            a,b=[jacket(next(w for w in self.runs if w["name"]==pair+k)) for k in "AB"]
            self.assertGreaterEqual(a.distance(b),.11999,pair)

    def test_servo_fanout(self):
        from servo_exits import profile, check_faces
        import cadquery as cq
        model=json.loads((OUT/"af-model.json").read_bytes())
        inventory={p[0]:p[2] for p in model["parts"]}
        exits=set()
        for w in self.runs:
            if w["group"] not in ("PAN","JAW_L","JAW_R"):continue
            proof=self.proof["wires"][w["name"]]
            key=proof["to_parts"][-1]
            self.assertLess(proof["exit_error_mm"],.00001)
            self.assertEqual(inventory[key],w["color"])
            exits.add(key)
            curve=profile(w)
            sign={"GND":1,"VOUT":0}.get(w["net"],-1)
            x,y,z={"PAN":(110,0,77.1),"JAW_L":(120,22,47.1),"JAW_R":(120,-22,47.1)}[w["group"]]
            np.testing.assert_allclose(curve.startPoint().toTuple(),(x,y+1.1*sign,z),atol=1e-6)
            np.testing.assert_allclose(curve.tangentAt(0).toTuple(),(1,0,0),atol=1e-6)
            np.testing.assert_allclose(curve.endPoint().toTuple(),w["points"][-1],atol=1e-6)
            if sign==-1:
                self.assertEqual(inventory[proof["to_parts"][-2]],w["color"])
                direction=spans(w)[2][-1].tangentAt(1)
                self.assertAlmostEqual(curve.tangentAt(1).dot(direction),-1.)
        self.assertEqual(len(exits),9)
        gaps={(row["lead"],row["other"]):float(row["gap_mm"]) for row in read(OUT/"ba-solids.csv")}
        for lead,station in [("W042","PAN"),("W045","JAW_L"),("W048","JAW_R")]:
            self.assertGreater(gaps[lead,"AK_"+station+"_PCB"],.45)
        # Original regression: axes offset by 0.9 mm. Distance alone is zero.
        left=cq.Solid.makeCylinder(.55,2,(-2,0,0),(1,0,0))
        right=cq.Solid.makeCylinder(.55,2,(0,.9,0),(1,0,0))
        self.assertEqual(left.distance(right),0.)
        with self.assertRaises(AssertionError):check_faces(left,right,np.zeros(3),.55)

    def test_gallery(self):
        pictures={k:v for k,v in COMPACT_ASSETS.items() if k.startswith("/studio/")}
        self.assertIn("/studio/wheelDome.png",pictures)
        self.assertIn("/studio/controllerB10.png",pictures)
        catalog=json.loads((OUT/"compact-studio.json").read_bytes())
        cards=json.loads((OUT/"compact-cards.json").read_bytes())["boards"]
        # The cradle detail is a standalone manufacturing render.
        self.assertEqual(set(pictures),{"/studio/"+k+".png" for k in catalog if k!="cradleAH"})
        self.assertIn("/studio/pcbAF.png",pictures)
        self.assertIn("/studio/cardN01.png",pictures)
        self.assertEqual({k for k in pictures if k.startswith("/studio/card")},
                         {"/studio/card"+k+".png" for k in cards})
        self.assertEqual(len(pictures),19+len(cards))
        for path in pictures.values():
            with path.open("rb") as f:
                self.assertEqual(struct.unpack(">II",f.read(24)[16:]),(2400,1600))
        for key in ("/studio.js","/az-check.json","/compact/terminations.csv"):
            self.assertTrue(COMPACT_ASSETS[key].is_file())
