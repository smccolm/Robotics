"""Independent gates for the AT boards, assembly, dynamic model and controller."""
import json
import unittest
import numpy as np
from ag_heat import path,digest,PREVIOUS,grid,steady as sheet
from ag_plant import Pair,system,steady
from ag_study import cutoff,heat
from deck import FAB,OUT,ROOT,read


class Converter(unittest.TestCase):
    def test_jobs_and_returns(self):
        rows=read(OUT/"at-copper.csv")
        model=json.loads((OUT/"at-model.json").read_bytes())
        self.assertEqual(digest(PREVIOUS),"1a069c77737b82b67564dda61ddf79bf70bcaa5b75091ece442342b92420f3fa")
        self.assertEqual(rows[0]["sha256"],model["previous"])
        for v,label in (("L","logic"),("S","servo")):
            self.assertEqual(digest(path(v)),model[label])
            cam=ROOT/"exports/cam"/("AG"+v)
            job=json.loads((cam/f"AG{v}-job.gbrjob").read_bytes())
            self.assertEqual([x["Thickness"] for x in job["MaterialStackup"] if x["Type"]=="Copper"],
                             [.035,.07,.07,.035])
            self.assertAlmostEqual(sum(x.get("Thickness",0) for x in job["MaterialStackup"]),1.5748)
            for item in job["FilesAttributes"]:self.assertTrue((cam/item["Path"]).is_file())
            r,=[q for q in rows if q["board"]=="AG"+v]
            self.assertEqual((r["direct_6"],r["direct_11"],r["via_in_pad"]),("1","1","8"))
            self.assertGreater(float(r["top_GND_mm2"]),245)
            self.assertEqual(r["sha256"],digest(path(v)))
        self.assertLess(float(rows[0]["top_GND_mm2"]),33)

    def test_registration(self):
        item,=[r for r in read(FAB/"buy.csv") if r["id"]=="AT01"]
        self.assertEqual(item["part_no"],"8020 000100")
        pins=read(OUT/"at-links.csv")
        self.assertEqual({p["pin"] for p in pins},{f"{k}.{j}" for k in "LS" for j in range(2,6)})
        fixed={r["group"]+"."+r["pin"]:r for r in read(ROOT/"electronics/deck/contacts.csv")}
        for p in pins:
            self.assertAlmostEqual(float(p["length"]),float(p["deck_tail"])+float(p["card_tail"])+7+1.60+1.5748)
            self.assertAlmostEqual(float(p["support_gap"]),.72)
            self.assertAlmostEqual(float(p["card_gap"]),.12)
            self.assertAlmostEqual(float(p["bore"]),float(fixed[p["pin"]]["hole_mm"]))
        rows=read(OUT/"at-align.csv")
        self.assertEqual(len(rows),108)
        center=[r for r in rows if float(r["link_d"])==.81 and r["method"]=="centered"]
        self.assertTrue(any(int(r["clear"])<int(r["cases"]) for r in center))
        mid=[int(r["clear"]) for r in rows if all(float(r[k])==v for k,v in
             (("link_d",.81),("placement_xy",.12),("drill_xy",.05),("finished_d",1.05)))]
        self.assertEqual(mid,[740,2367,2400])

    def test_convergence(self):
        data=read(OUT/"at-grid.csv")
        fine={r["layout"]:float(r["pads_K_W"]) for r in data if float(r["pitch_mm"])==.10}
        self.assertLess(fine["revised"],fine["rerouted"])
        self.assertLess(fine["rerouted"],fine["previous"])
        self.assertLess(fine["previous"],fine["thin"])
        for r in data:
            if float(r["pitch_mm"])==.14:
                self.assertAlmostEqual(float(r["pads_K_W"]),fine[r["layout"]],delta=.15)
        # Direct sparse solve on a small independent grid. Account for every
        # watt leaving through the links, underside or top.
        m=grid(path("L"),.30)
        t=sheet(m,40)
        cells=m.xy[0].size
        underside=t[-cells:].sum()*3*20.32*17.78*1.e-6/cells
        self.assertAlmostEqual(t@m.link+40*t@m.skin+underside,1.,places=6)
        self.assertAlmostEqual(m.link.sum(),4*.400*np.pi*.405**2/7,places=7)
        for row in read(OUT/"at-reduction.csv"):
            self.assertLess(max(abs(float(row[k])) for k in ("pads","link","L1","L2","S1","S2")),.10)

    def test_passive(self):
        for design in ("previous","rerouted","revised"):
            for h in (10.,40.,80.):
                rates,_,_=system(design,h,12.,1.)
                self.assertGreater(min(rates),0.)
                q=(.7,1.4,.1)
                p=Pair(32,design)
                a=p.advance(q,h,.1)
                b=p.advance(q,h,.3)
                self.assertTrue(np.all(b[:2]>a[:2]))
                np.testing.assert_allclose(b,Pair(32,design).advance(q,h,.4),atol=1.e-8)
                np.testing.assert_allclose(p.advance(q,h,5000),32+steady(q,h,design),atol=1.e-6)
        self.assertGreater(steady(heat("logic",.85),10,spread=.5)[0]+45,125.)
        self.assertLess(steady(heat("logic",.85),10)[0]+45,125.)

    def test_trip_and_lag(self):
        row=cutoff(45,40)
        self.assertEqual(row["code"],14)
        self.assertEqual(row["ms"],4270)
        self.assertGreater(row["servo"]-row["measured"],30)
        study=json.loads((OUT/"at-traces.json").read_bytes())
        self.assertEqual(len(study),48)
        for r in study:
            self.assertEqual(len(r["profiles"]),3)
            for s in r["profiles"]:
                t=np.array(s["curve"])
                self.assertTrue(np.all(np.diff(t[:,0])>0))
                self.assertAlmostEqual(t[0,1],r["ambient"])
                if r["load"] in ("latched","release"):
                    cut=np.where(t[:,0]==4.27)[0]
                    self.assertEqual(len(cut),1)
                    if s["design"]=="revised":
                        self.assertAlmostEqual(t[cut[0],2],r["guard"]["servo"],places=3)
                if r["load"]=="peak":self.assertIsNotNone(s["limit"])
                if s["limit"] is not None:
                    self.assertEqual(s["limit"],t[-1,0])
                    self.assertGreaterEqual(max(t[-1,1:3]),125.)
                else:self.assertEqual(t[-1,0],600.)

    def test_live(self):
        from lab import Bench
        bench=Bench(compact=True)
        for _ in range(80):bench.r.step()
        r=bench.r
        report=r.state()["power"]["regulators"]
        self.assertEqual(report["h"],40)
        self.assertGreater(report["junction"][0],report["junction"][1])
        self.assertNotEqual(report["bonds"][0],report["bonds"][1])
        np.testing.assert_allclose(report["bonds"][::2],r.local.temp[2:4])
        np.testing.assert_allclose(report["bonds"][1::2],r.local.backup_ag)
        r.inlet_obstructed=True
        for _ in range(10):r.step()
        self.assertLess(r.state()["power"]["regulators"]["h"],40)
