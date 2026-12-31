"""BC checks against individual circuits, copper and the unchanged AG model."""
import json
import math
import unittest
from collections import Counter
from compact_paths import interfaces,sweep,readings,current,read,OUT,RETURNS
from compact_bus import lead,network
from compact_power import peak
from ag_profile import SERVO,LOGIC


class Ends(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.proof,cls.paths=interfaces()
        cls.saved=json.loads((OUT/"bc-paths.json").read_bytes())

    def test_pin_pairs(self):
        self.assertEqual(len(self.proof["wires"]),72)
        for k in ("source","step"):self.assertEqual(self.proof[k],self.saved[k])
        self.assertEqual(set(self.proof["wires"]),set(self.saved["leads"]))
        self.assertEqual(len(self.paths),73)
        self.assertEqual(len({r["probe_A"] for r in self.paths.values()}),73)
        self.assertEqual(len({r["probe_B"] for r in self.paths.values()}),73)
        worksheet=read("results/bc-worksheet.csv")
        self.assertEqual([r["path"] for r in worksheet],list(self.paths))
        for r in worksheet:
            p=self.paths[r["path"]]
            self.assertEqual([r[k] for k in ("end_A","end_B","signal")],
                             [p[k] for k in ("probe_A","probe_B","signal")])
            self.assertIn(dict(a=r["end_A"],b=r["end_B"],signal=r["signal"]),
                          self.saved["leads"][p["lead"]]["paths"])
            self.assertTrue(all(not r[k] for k in ("specimen","method","before","after_flex","notes")))
        for wire,pin in [("AA1.1","AA01 J1.1"),("AA2.2","AA01 J3.2"),("AA2.1","AA01 J3.1")]:
            self.assertEqual(self.paths[wire]["probe_B"],pin)
        self.assertEqual(self.paths["W043"]["signal"],"VOUT")
        self.assertEqual(self.paths["AA2.1"]["signal"],"VS")

    def test_hidden(self):
        cases,masked=sweep(self.paths)
        n=math.comb(73,2)
        self.assertEqual(cases,dict(open=73,swap=n,bridge=n))
        self.assertEqual(self.saved["cases"],cases)
        self.assertEqual(self.saved["masked"],Counter(r[0] for r in masked))
        self.assertEqual(masked,[list(r.values()) for r in read("results/bc-hidden.csv")])
        self.assertEqual({a for mode,a,_ in masked if mode=="open"},{"AA1.1","AA2.2"})
        self.assertIn(["bridge","W043","W049"],masked)
        self.assertIn(["swap","ENCF2","ENCR2"],masked)
        self.assertNotIn(["swap","FL1","FL2"],masked)
        self.assertNotIn(["bridge","AA2.1","W043"],masked)
        self.assertNotIn(["bridge","RF.centre","RF.shield"],masked)
        for name,record in self.saved["leads"].items():
            self.assertEqual(record["open_masked"],name in ("AA1.1","AA2.2"))
            self.assertEqual(record["hidden_peers"],sorted(b if name==a else a
                for mode,a,b in masked if mode=="swap" and name in (a,b)))

    def test_contact_and_load(self):
        for fault in ((None,None),(-.1,0.),(.1,),(.1,float("inf"))):
            with self.assertRaises(ValueError):network(return_test=fault)
        rows=current()
        self.assertEqual(len(rows),60)
        self.assertEqual(rows,self.saved["currents"])
        for r,raw in zip(rows,read("results/bc-current.csv"),strict=True):
            self.assertEqual(r,list(raw.values())[:2]+list(map(float,list(raw.values())[2:])))
            self.assertAlmostEqual(r[4]+r[5],r[3],places=6)
            if r[0]=="AA1.1 open":self.assertEqual(r[4],0.)
            if r[0]=="AA2.2 open":
                self.assertEqual(r[5],0.)
                self.assertGreater(r[4],3.)
                self.assertGreater(r[6],4.8)
        for i in range(4):
            for v in SERVO:
                baseline=peak(11.4,v,LOGIC[1],i)
                clean=peak(11.4,v,LOGIC[1],i,return_test=(0.,0.))
                for k in baseline:self.assertEqual(clean[k],baseline[k])

    def test_four_wire(self):
        values=readings()
        self.assertEqual(len(values),180)
        self.assertEqual(self.saved["kelvin"],[r for r in values if r[1:5]==[0,0,1.,1.]])
        # Independent loop reduction. Each lead sees the other lead
        # plus both board impedances in parallel with itself.
        for row,raw in zip(values,read("results/bc-kelvin.csv"),strict=True):
            self.assertEqual(row,[raw["fault"]]+list(map(float,list(raw.values())[1:])))
            k,ta,tb,fa,fb,loop,x,y,cross=row
            u,v=RETURNS[k]
            ra=math.inf if u is None else (lead(22,20.59)+u)*1000+ta
            rb=math.inf if v is None else (lead(20,23.73)+v)*1000+tb
            self.assertAlmostEqual(x,1/(1/ra+1/(loop+rb)),places=5)
            self.assertAlmostEqual(y,1/(1/rb+1/(loop+ra)),places=5)
            self.assertGreater(x*y,cross**2)
            # Classifier sensitivity only, including assumed ±0.5 mOhm error.
            if k=="nominal":self.assertTrue(x+.5<8 and y+.5<6)
            elif k=="AA1.1 open":self.assertGreater(x-.5,8)
            else:self.assertGreater(y-.5,6)
