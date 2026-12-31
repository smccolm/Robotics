"""Check AQ against installed CAD and the exported internal and exposed paths."""
import json
import unittest
import numpy as np
import coax
from deck import OUT,read
from compact_wires import smooth


class Antenna(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data=json.loads((OUT/"aq-feed.json").read_bytes())
        cls.wire=next(w for w in json.loads((OUT/"af-wires.json").read_bytes()) if w["name"]=="RF")
        cls.parts={r[0]:r for r in json.loads((OUT/"af-model.json").read_bytes())["parts"]}

    def test_module_registration(self):
        self.assertEqual(self.data["socket"],[-25.75,6.,61.30])
        self.assertNotIn("Base/WROOM_shield_1",self.parts)
        groups={n:r[1] for n,r in self.parts.items() if n.startswith("AQ_")}
        self.assertEqual({n for n,g in groups.items() if g=="roof"},{"AQ_plug","AQ_crimp","AQ_ferrule"})
        self.assertEqual(len(groups),11)
        for name,expected in (("AQ_socket",coax.SOCKET),("Base/UFL_mast_1",coax.MAST)):
            row=self.parts[name]
            center=np.array(row[5])+np.array(row[6])*65535/2
            np.testing.assert_allclose(center[:2],expected[:2],atol=.005)
        for key in ("AQ_headers","AQ_toes","AQ_lands","AQ_PCB"):
            self.assertAlmostEqual(self.parts[key][5][2],58.65,places=4)
        for joint in [["AQ_socket","AQ_plug"],["AQ_plug","lead"],["AQ_ferrule","lead"],["AQ_lands","AQ_toes"]]:
            self.assertIn(joint,self.data["contacts"])

    def test_controller_population(self):
        import devkit
        model=json.loads((OUT/"af-model.json").read_bytes())
        self.assertEqual(sum(map(len,devkit.footprints().values())),141)
        self.assertEqual(list(devkit.screen()),model["screen"])
        self.assertEqual(list(map(list,devkit.legends())),model["legends"])
        self.assertFalse({"Base/USB_1","Base/USB_2"} & self.parts.keys())
        names={n for n in self.parts if n.startswith("Base/B10_")}
        parts={n:s for n,s,c in devkit.parts()}
        self.assertEqual(names,set(parts))
        self.assertTrue(all(body.isValid() for body in parts.values()))
        for ref in ("C13","C14","C15","R14"):
            self.assertEqual({n for n in names if n.startswith(f"Base/B10_{ref}_")},{f"Base/B10_{ref}_pad"})
        for ref,count in (("J2_contact",5),("J4_contact",5),("U3_lead",29),
                          ("SW1_rivet",4),("SW2_rivet",4),("D6_die",3)):
            self.assertEqual(len(parts["Base/B10_"+ref].Solids()),count)
        for ref,y in (("J2",-6.7),("J4",6.7)):
            shell=parts["Base/B10_"+ref+"_shell"]
            box=shell.BoundingBox()
            self.assertAlmostEqual((box.ymin+box.ymax)/2,y,places=4)
            self.assertAlmostEqual(box.xmax,35.50,places=4)
            # The mating cavity must be open from the front to the tongue.
            import cadquery as cq
            probe=cq.Solid.makeBox(4.5,4.0,.7,(31.20,y-2,59.40))
            for key,shape in parts.items():
                if key.startswith("Base/B10_"+ref+"_"):
                    self.assertLess(abs(shape.intersect(probe).Volume()),1.e-6,key)

    def test_controller_contacts(self):
        from devkit import components
        items=list(components())
        bounds=[s.BoundingBox() for _,_,s,_ in items]
        connected=set()
        adjacency=[set() for _ in items]
        for i,(ref,role,s,_) in enumerate(items):
            if role=="pad":
                self.assertAlmostEqual(bounds[i].zmin,0,places=5)
                connected.add(i)
            for j in range(i):
                a,b=bounds[i],bounds[j]
                if any(getattr(a,k+"max")+1.e-5<getattr(b,k+"min") or
                       getattr(b,k+"max")+1.e-5<getattr(a,k+"min") for k in "xyz"):continue
                other,kind,t,_=items[j]
                if s.distance(t)>1.e-5:continue
                self.assertEqual(ref,other,(ref,role,other,kind))
                self.assertLess(abs(s.intersect(t).Volume()),1.e-6,(ref,role,other,kind))
                adjacency[i].add(j)
                adjacency[j].add(i)
        frontier=list(connected)
        while frontier:
            i=frontier.pop()
            for j in adjacency[i]-connected:
                connected.add(j)
                frontier.append(j)
        self.assertFalse([part[:2] for i,part in enumerate(items) if i not in connected])

    def test_nominal_jacket(self):
        w=self.wire
        self.assertEqual(w["points"][0],self.data["socket"])
        self.assertEqual(w["points"][-1],list(coax.MAST))
        np.testing.assert_allclose(w["jacket"][0],[-31.25,6.,61.3])
        np.testing.assert_allclose(w["jacket"][-1],[-119.,-6.,60.80])
        np.testing.assert_allclose(w["jacket"],self.data["paths"][20]["points"],atol=.0001)
        self.assertAlmostEqual(self.data["jacket_mm"],150.-2.69/2-5.5-6.2,places=5)
        self.assertEqual(w["end_trims"],[5.5,6.2])

    def test_length_sweep(self):
        rows=read(OUT/"aq-length.csv")
        self.assertEqual(len(rows),41)
        self.assertEqual([r["mm"] for r in self.data["paths"]],[145+i*.25 for i in range(41)])
        for row,pose in zip(rows,self.data["paths"]):
            mm=pose["mm"]
            self.assertEqual(mm,float(row["cable_mm"]))
            path,cuts,spans,axis=coax.route(mm)
            self.assertAlmostEqual(axis,mm-1.345)
            self.assertGreater(min(spans),0.)
            self.assertGreater(spans[0],coax.CRIMP)
            self.assertGreater(spans[-1],coax.SLEEVE)
            points,minimum=smooth(path,cuts)
            self.assertGreaterEqual(minimum,11.19)
            np.testing.assert_allclose(coax.jacket(path,points),pose["points"],atol=.00001)
            length=np.linalg.norm(np.diff(pose["points"],axis=0),axis=1).sum()
            self.assertAlmostEqual(length+11.7,axis,delta=.003)
            self.assertAlmostEqual(float(row["gap_mm"]),pose["gap"],places=4)
            self.assertAlmostEqual(float(row["reserve_mm"]),float(row["gap_mm"])-.78)
            self.assertGreater(float(row["reserve_mm"]),.3)
        with self.assertRaises(ValueError):coax.route(110.)

    def test_service(self):
        self.assertEqual({r["against"] for r in self.data["initial"] if r["gap_mm"]<0},
                         {"AG_S_U1","AG_S_Board","AF07"})
        lifts=read(OUT/"aq-lift.csv")
        self.assertEqual(len(lifts),147)
        self.assertEqual([(l["mm"],l["z"]) for l in self.data["lifts"]],
                         [(m,i*.25) for m in (145,150,155) for i in range(49)])
        for r,l in zip(lifts,self.data["lifts"]):
            self.assertEqual(float(r["lift_mm"]),l["z"])
            self.assertEqual(float(r["cable_mm"]),l["mm"])
            self.assertEqual(r["against"],l["limit"])
            self.assertAlmostEqual(float(r["gap_mm"]),l["gap"],places=4)
            self.assertGreater(l["gap"],1.)
            self.assertLess(l["gap"],2.+l["z"])
        for a,b in zip(self.data["lifts"],self.data["lifts"][1:]):
            if b["z"]>.25:
                self.assertLessEqual(abs(b["gap"]-a["gap"]),.2501)
        self.assertGreater(self.data["plug_box_gap"],1.)
        access=self.data["access"]
        self.assertEqual([r["diameter"] for r in access],[4,4.5,5,5.5,6])
        self.assertEqual([r["gap_mm"] for r in access],[.54,.29,.04,0,0])
        self.assertEqual([r["clash_mm3"]>0 for r in access],[False]*3+[True]*2)
