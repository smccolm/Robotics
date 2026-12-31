"""Independent checks for AK servo cable taps, clearance and edge response."""
from hashlib import sha256
from xml.etree import ElementTree as ET
import unittest

import numpy as np

from ak_loops import SOURCE
from ak_scope import difference, STUB, LEAD
from ak_step import discharge, loops, transient, waves
from deck import OUT, ROOT, read
from test_aj import report


class Bypass(unittest.TestCase):
    def test_export(self):
        for suffix,phrase in (("erc","Errors 0  Warnings 0"),("drc","Found 0 DRC violations"),
                              ("drc","Found 0 unconnected pads"),("drc","Found 0 Footprint errors")):
            self.assertIn(phrase,(OUT/f"AK-{suffix}.txt").read_text())
        nodes=ET.parse(OUT/"AK.xml").findall("nets/net")
        nets={net.get("name"):{(p.get("ref"),p.get("pin")) for p in net} for net in nodes}
        self.assertEqual(nets,{"/VS":{("C1","1"),("J1","1")},"/GND":{("C1","2"),("J1","2")}})
        cam=ROOT/"exports/cam/AK"
        part,=read(cam/"placement.csv")
        self.assertEqual((part["Ref"],part["Val"],part["Side"],float(part["Rot"])),
                         ("C1","T598B226M010ATE070","top",90.))
        for name in ("-F_Cu.gtl","-B_Cu.gbl","-F_Paste.gtp","-Edge_Cuts.gm1",".drl"):
            self.assertGreater((cam/("AK"+name)).stat().st_size,100)

    def test_conductors(self):
        contact=set()
        for r in read(OUT/"ak-contact.csv"):
            a,b=r["a"],r["b"]
            self.assertEqual(float(r["interference_mm3"]),0)
            contact.add(frozenset([a,b]))
        conductive={}
        for rail,ids in (("VS",(0,2)),("GND",(1,3))):
            chain=[f"{part}_{rail}" for part in ("exit","window","fillet","J1")]
            more=[f"{part}_{rail}" for part in ("C1","joint","tab")]
            for via in ids:
                path=chain+[f"barrel{via}"]+more
                for a,b in zip(path,path[1:]):
                    self.assertIn(frozenset([a,b]),contact)
                conductive.update(dict.fromkeys(path,rail))
            self.assertIn(frozenset([chain[1],"tail_"+rail]),contact)
        for a,b in contact:
            if a in conductive and b in conductive:
                self.assertEqual(conductive[a],conductive[b])
        parts=report("ak-parts")
        self.assertEqual(report("af-installed")["groups"]["Bypass"],len(parts))
        for name in ("PAN","JAW_L","JAW_R"):
            p="AK_"+name+"_"
            self.assertEqual(sum(k.startswith(p) for k in parts),24)
            self.assertLess(parts[p+"positive"]["high"][1],parts[p+"C1_GND"]["low"][1])
            leads=[w for w in report("af-wires") if w["group"]==name and "outer" in w]
            self.assertEqual(sorted(w["net"] for w in leads),["GND","VOUT"])
            for w in leads:
                self.assertEqual(w["window_mm"],[2.4,5.])
                self.assertAlmostEqual(np.linalg.norm(np.subtract(w["points"][-1],w["outer"][-1])),6.6,places=4)

    def test_motion(self):
        samples=read(OUT/"ak-sweep.csv")
        self.assertEqual(len(samples),930)
        for n in {r["part"] for r in samples}:
            self.assertEqual(sorted(float(r["jaw_deg"]) for r in samples if r["part"]==n),
                             list(np.arange(-10,13.01,.25)))
        self.assertGreater(min(float(r["board_margin_mm"]) for r in samples),1.5)
        self.assertGreater(min(float(r["jacket_margin_mm"]) for r in samples),1.8)
        self.assertGreater(min(float(r["bound_mm"]) for r in read(OUT/"ak-station.csv")),.31)

    def test_timing(self):
        for x in report("ak-power")["cut"]:
            t,v=discharge(x["total_uF"])
            self.assertAlmostEqual(t,x["cross_ms"])
            self.assertEqual(v<.5,x["each_uF"]<=26.4)
            self.assertEqual(t<180,v<.5)
            if x["each_uF"]==26.4:
                self.assertAlmostEqual(t,172.64825,places=4)

    def test_waveform(self):
        r=report("ak-loops")
        self.assertEqual(r["path_hash"],sha256(SOURCE.read_bytes().replace(b"\r\n",b"\n")).hexdigest())
        self.assertGreater(np.linalg.eigvalsh(loops()).min(),.08)
        np.testing.assert_allclose(loops(),r["levels"][-2]["L_uH"],atol=.0001)
        self.assertLess(difference(),1e-5)
        for row in report("ak-scope")["cases"]:
            _,v=transient(internal=row["load"]/3,stub=STUB,lead=LEAD,dt=.05)
            a,b=waves(v)
            trial=row["traces"][1]
            for k,x in (("apply",a),("release",b)):
                np.testing.assert_allclose(x[:,-3],trial[k],atol=6e-7,rtol=0.)

    def test_screen(self):
        rows=read(OUT/"ak-edges.csv")
        self.assertEqual(len(rows),7776)
        failed=[q for q in rows if q["pass"]=="0"]
        self.assertEqual(len(failed),108)
        for q in failed:
            self.assertEqual(float(q["local_each_uF"]),0)
            self.assertEqual(float(q["internal_uF"]),3)
        fitted=[r for r in rows if float(r["local_each_uF"])]
        self.assertEqual(len(fitted),6912)
        self.assertGreater(min(float(r["min_terminal_V"]) for r in fitted),4.87)
        self.assertLess(max(float(r["max_node_V"]) for r in fitted),5.32)
