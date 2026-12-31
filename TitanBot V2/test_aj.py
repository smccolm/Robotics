"""Electrical and mechanical regression checks for the AJ deck and AH bench."""
from itertools import product
import json
import unittest
from zipfile import ZipFile
from xml.etree import ElementTree as ET

import numpy as np

from ag_profile import SERVO,LOCAL_LEAK
from aj_scope import difference,fit
from aj_transient import HOT,SPLITS,copper,envelope,limits,response,waves
from compact_bus import LEAK,solve,SOURCE_R,network
from compact_power import peak
from deck import OUT,FAB,read


def report(stem):
    return json.loads((OUT/(stem+".json")).read_bytes())


class Assembly(unittest.TestCase):
    def test_edge(self):
        rows=read(OUT/"ah-tools.csv")
        self.assertEqual({(r["station"],r["bolt"]) for r in rows},set(product(("FL","FR","RL","RR"),"01")))
        for r in rows:
            self.assertEqual(float(r["flat_handle_gap_mm"])<0,r["bolt"]=="1")
            self.assertGreater(float(r["edge_shank_gap_mm"]),1.59)
            self.assertGreater(float(r["edge_grip_gap_mm"]),45)
        with ZipFile(FAB/"Motor-kit.zip") as z:
            for name in z.namelist():
                self.assertEqual(z.read(name),(FAB/name).read_bytes())

    def test_misalignment(self):
        rows={(float(r["case_offset_mm"]),float(r["screw_tilt_deg"])):r for r in read(OUT/"ah-start.csv")}
        self.assertEqual(len(rows),30)
        self.assertAlmostEqual(float(rows[.2,0]["bore_margin_mm"]),.05)
        self.assertEqual(rows[.2,.2]["free_pass"],"0")
        self.assertEqual(rows[0,.3]["free_pass"],"1")
        self.assertEqual(rows[0,.4]["free_pass"],"0")
        self.assertEqual(rows[.3,0]["free_pass"],"0")

    def test_polarity(self):
        rows=read(FAB/"buy.csv")
        self.assertEqual([(r["id"],r["quantity"]) for r in rows if "6SEPC560MW" in r.values()],[("AJ01","2")])
        model=report("af-model")
        nodes={(n.get("ref"),n.get("pin")):net.get("name").removeprefix("/")
               for net in ET.parse(OUT/"Deck.xml").findall(".//net") for n in net.findall("node")}
        for ref in ("C4","C5"):
            for j,net in enumerate(["VS","GND"],1):
                self.assertEqual(nodes[ref,str(j)],net)
                name=ref+"."+str(j)
                self.assertEqual(model["pads"][name][0],net)
                self.assertIn(name,report("af-plane")["sheets"][net]["ports"])
            mark=next(r for r in model["parts"] if r[0]==ref+"_negative")
            self.assertGreater(mark[5][0],model["pads"][ref+".2"][1])
        self.assertGreater(fit()[-1],.7)
        self.assertEqual(report("af-installed")["items"],1839+72)
        tracks=report("af-plane")["tracks"]
        for net,layer in (("VS",0),("V5",1)):
            self.assertEqual({q[-1] for q in tracks if q[0]==net},{layer})


class Electrical(unittest.TestCase):
    def test_dc(self):
        r=copper()
        self.assertGreater(np.linalg.eigvalsh(r).min(),0)
        self.assertLess(r[0,0]+r[1,1]-2*r[1,0],.005)
        for i in range(4):
            x=peak(11.2,max(SERVO),index=i,**HOT)
            self.assertAlmostEqual(x["reservoir_A"],2*LEAK)
            self.assertLess(max(x["reservoir_V"]),x["source_servo_V"])
            off=peak(11.2,max(SERVO),index=i,reservoir_A=0.,**HOT)
            self.assertGreater(x["pack_A"],off["pack_A"])
            s=max(SERVO)
            base=solve(11.2,1.54,2.30,[0]*3,(s/9800+1e-6,)*3,3*(s-.9)/489,
                       drive=3.432,servo=s,logic_v=5.,eff=.85,eta_vm=.85,**HOT)
            est=np.r_[base["reservoir_V"],base["servos"]]-(r[:,2:]+SOURCE_R)@(3*SPLITS[i]+LOCAL_LEAK)
            # Recover the common ground shift from independent input watts.
            def input_amps(point,load):
                return np.array([5.*1.54,3.432*2.30,
                    s*(load+2*LEAK+3*((s-.9)/489+s/9800+1e-6))])/.85/point["inputs"]
            transfer=network(**HOT)[0][[19,20,4,5,6],1:4]
            est+=transfer@(input_amps(x,3+3*LOCAL_LEAK)-input_amps(base,0))
            np.testing.assert_allclose(est,np.r_[x["reservoir_V"],x["servos"]],rtol=0,atol=1.e-8)

    def test_time_domain(self):
        scope=report("aj-scope")
        self.assertEqual(scope["pcb"],report("af-plane")["pcb"])
        self.assertLess(difference(),1.e-5)
        for sample in scope["cases"]:
            for tr in sample["traces"]:
                b=tr["pair"]
                t,v=response(b,25,sample["load"],2,dt=.05)
                a,c=waves(t,v,b,3,0,8)
                for key,x in (("apply",a),("release",c)):
                    np.testing.assert_allclose(tr[key],x[:,-3],atol=6.e-7,rtol=0.)

    def test_limits(self):
        p=report("aj-power")
        self.assertEqual(len(read(OUT/"aj-step.csv")),1296)
        for k,v in limits().items():
            self.assertAlmostEqual(p[k],v)
        self.assertLess(p["cut_ms"],180)
        self.assertGreater(p["wrong_side_ms"],250)
        self.assertLess(p["start_A"],2.1)
        for g in p["groups"]:
            self.assertEqual(g["cases"],54)
            if g["load_uF"]==3:
                self.assertLess(g["passed"],54)
            elif g["pair_uF"]:
                self.assertEqual(g["passed"],54)
                self.assertGreater(g["low"],4.8)
                self.assertLess(g["high"],5.5)
            elif g["load_uF"]==30:
                self.assertLess(g["passed"],54)
        test=list(envelope(896,25,30,2))
        self.assertTrue(all(r[-1] for r in test))
