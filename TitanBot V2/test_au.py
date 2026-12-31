"""AU logic cooler checks against the installed artifacts and the AT control."""
import json
import unittest
import numpy as np
from ag_plant import Pair,steady,system,Cooler,EXPOSED,FITTED
from ag_study import heat,cutoff,trace
from au_study import LOST,WEAK
from deck import OUT,FAB,read


def result(name):
    return json.loads((OUT/(name+".json")).read_bytes())


class CoolerChecks(unittest.TestCase):
    def test_tray(self):
        import cadquery as cq
        from ag_cooler import TRAY,old,skirt
        from compact_controls import inspect_stl
        tray=cq.importers.importStep(str(FAB/"AU01.step")).val().translate(TRAY)
        self.assertTrue(tray.isValid())
        self.assertEqual(len(tray.Solids()),1)
        inspect_stl(FAB/"AU01.stl",tray.Volume())
        original=old()
        self.assertLess(original.cut(tray).Volume(),1.e-4)
        self.assertLess(skirt().cut(tray).Volume(),1.e-4)
        self.assertAlmostEqual(tray.Volume()-original.Volume(),result("au-fit")["added_mm3"],places=4)
        built={x["id"]:x for x in read(FAB/"make.csv")}
        self.assertNotIn("D027",built)
        self.assertEqual(built["AU01"]["solid"],"AU01.step")
        parts={x["id"]:x for x in read(FAB/"buy.csv")}
        self.assertEqual(parts["AU03"]["part_no"],"8805-0.5-5")
        self.assertEqual(parts["AU02"]["quantity"],"1")

    def test_installation(self):
        parts={r[0]:r for r in result("af-model")["parts"]}
        self.assertFalse(any(k.startswith(("Base/ACM_plate_","Base/BLE_rail_")) for k in parts))
        self.assertEqual(parts["AU01"][1],"roof")
        def box(n):
            v=parts[n]
            return np.array([v[5],np.array(v[5])+65535*np.array(v[6])])
        metal=box("AU02")
        np.testing.assert_allclose(metal[1]-metal[0],[10.,10.,6.5],atol=1.e-5)
        patch=box("AU03")
        np.testing.assert_allclose(patch[1]-patch[0],[4.,4.5,.125],atol=1.e-5)
        self.assertAlmostEqual(patch[1,2],metal[0,2],places=4)
        u=box("AG_L_U1")
        self.assertAlmostEqual(u[1,2],patch[0,2],places=4)
        self.assertAlmostEqual(box("AG_L_Index")[1,2],patch[0,2],places=4)
        np.testing.assert_allclose(metal.mean(axis=0)[:2],u.mean(axis=0)[:2],atol=1e-5)
        section=result("au-section")
        self.assertEqual(set(section),{"AF01","AF07","wall"})
        wall=np.array(section["wall"]["v"]).reshape(-1,3)
        self.assertAlmostEqual(wall[:,2].min(),box("AU01")[0,2],places=5)
        self.assertAlmostEqual(wall[:,2].max()-metal[1,2],3.6452,places=4)
        fit=result("au-fit")
        self.assertGreater(fit["logic_rf_gap"],17)
        self.assertGreater(fit["servo_rf_clash"],8)
        for screw in fit["tool"]:self.assertGreater(screw["gauge"],.65)

    def test_access(self):
        rows=read(OUT/"au-lift.csv")
        self.assertEqual([float(r["lift"]) for r in rows],[0,.25,.5,1,2,3,4,5,6,8,10,12])
        self.assertGreater(min(float(x) for r in rows for k,x in r.items() if k!="lift"),1.1)
        pins=read(OUT/"au-place.csv")
        self.assertEqual(len(pins),60)
        for r in pins:
            if float(r["offset_each"])<=.85:
                self.assertGreater(float(r["gap"]),.10)
                self.assertEqual(float(r["interference_mm3"]),0)
            else:self.assertGreater(float(r["interference_mm3"]),0)
        plugs=read(OUT/"au-plugs.csv")
        self.assertEqual(len(plugs),6)
        for r in plugs:
            self.assertAlmostEqual(float(r["tray_gap"]),7.7)
            self.assertEqual(float(r["common_mm3"]),0.)
        self.assertEqual(len(read(OUT/"au-bond.csv")),10)

    def test_top_path(self):
        # An uncoupled sink with no obstruction must exactly recover AT.
        disconnected=Cooler(contact=0.,card=1.)
        for h in (10.,40.,80.):
            q=heat("logic",.85)
            base=steady(q,h)
            self.assertTrue(np.allclose(steady(q,h,cooler=disconnected)[:9],base))
            self.assertGreater(steady(q,h,cooler=LOST)[0],base[0])
            t=steady(q,h,cooler=FITTED)
            self.assertLess(t[0],base[0])
            self.assertLess(t[0],steady(q,h,cooler=WEAK)[0])
            self.assertAlmostEqual((t[0]-t[9])*FITTED.conductance(),
                                   t[9]*EXPOSED*FITTED.exchange*h,places=8)
            self.assertGreater(min(system("revised",h,12.,1.,FITTED)[0]),0.)
            p=Pair(45,cooler=FITTED)
            p.advance(q,h,.35)
            np.testing.assert_allclose(p.advance(q,h,.65),Pair(45,cooler=FITTED).advance(q,h,1.),atol=1.e-8)
            np.testing.assert_allclose(p.advance(q,h,6000.),45+t,atol=1.e-6)

    def test_hot_corners(self):
        cases=read(OUT/"au-limit.csv")
        self.assertEqual(len(cases),3888)
        self.assertEqual(len(read(OUT/"au-path.csv")),864)
        for r in cases:
            self.assertLess(float(r["at_115_A"]),float(r["at_125_A"]))
            self.assertEqual(int(r["below_125"]),int(float(r["logic_C"])<125))
        nominal=steady(heat("logic",.85),10,cooler=FITTED)[0]+45
        self.assertAlmostEqual(nominal,111.399,places=2)
        degraded=steady(heat("logic",.85),10,package=24.,spread=.5,cooler=FITTED)[0]+45
        self.assertGreater(degraded,130.)
        self.assertTrue(any(r["design"]=="weak" and float(r["residual_W_each"])>0
                            and int(r["below_125"])==0 for r in cases))

    def test_controls(self):
        cases=read(OUT/"au-trips.csv")
        self.assertEqual(len(cases),72)
        self.assertEqual({(r["code"],r["ms"]) for r in cases},{("14","4270")})
        rows=result("au-traces")
        self.assertEqual(len(rows),12)
        for record in rows:
            self.assertEqual(len(record["profiles"]),24)
            for r in record["profiles"]:
                t=np.array(r["curve"])
                self.assertTrue(np.all(np.diff(t[:,0])>0))
                self.assertEqual(t.shape[1],8 if r["design"]=="bare_slow" else 9)
                self.assertEqual(t[-1,0],r["limit"] or 600.)
                if r["load"] in ("latched","release"):
                    ix,=np.nonzero(t[:,0]==4.27)[0]
                    self.assertAlmostEqual(t[ix,2],r["guard"]["servo"],places=3)
        stop=cutoff(45,10,cooler=FITTED)
        t,_=trace("revised",45,10,"latched",stop,cooler=FITTED)
        self.assertAlmostEqual(t[-1,0],110.621,places=2)
        self.assertGreater(t[-1,3],62.)
        self.assertAlmostEqual(t[-1,-1],99.571,places=2)
