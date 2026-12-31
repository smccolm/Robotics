"""Regression for Compact Studio and the installed end-to-end inspection."""
import copy
import json
import struct
import unittest

from compact_audit import FAB, OUT, read, verify, route_hash
from compact_ends import allowance, spans
from lab import ASSETS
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
            self.assertGreater(a.distance(b),.05,pair)

    def test_gallery(self):
        pictures={k:v for k,v in ASSETS.items() if k.startswith("/studio/")}
        self.assertEqual(len(pictures),13)
        for path in pictures.values():
            with path.open("rb") as f:
                self.assertEqual(struct.unpack(">II",f.read(24)[16:]),(2400,1600))
        for key in ("/studio.js","/az-check.json","/compact/terminations.csv"):
            self.assertTrue(ASSETS[key].is_file())
