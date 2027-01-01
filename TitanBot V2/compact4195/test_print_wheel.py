"""P60 regression gates. Include deliberate interference and loss of signal."""
from unittest import TestCase
from math import ceil, pi
import csv
import json

from .print_wheel import OUT, CAD, TOP, TIP, THRUST, BUSH_END, END, HANDS, stock
from .print_inspect import load
from .hub import Reader, amplitudes, study

def report(name):
    with (OUT/(name+".csv")).open(newline="") as f:
        return list(csv.DictReader(f))

class PrintWheel(TestCase):
    def test_stock_and_clearance_stack(self):
        parts=stock()
        half=load("rod").BoundingBox().zlen/2
        self.assertAlmostEqual(half,15.,5)
        self.assertAlmostEqual(load("bush").BoundingBox().zlen,3.,5)
        self.assertAlmostEqual(BUSH_END-END,.20)
        self.assertAlmostEqual(THRUST-BUSH_END,.15)
        self.assertGreater(2*half-TIP-THRUST,1.6)
        self.assertGreaterEqual(TOP-parts["screw"].BoundingBox().zmax,.99999)
        self.assertAlmostEqual(load("silicone").BoundingBox().zlen,24.,4)
        self.assertAlmostEqual(load("core").BoundingBox().zlen,25.7,4)

    def test_release_meshes(self):
        meshes=json.loads((OUT/"mesh.json").read_text())
        self.assertEqual(len(meshes),7)
        self.assertEqual(set(meshes),{p.name for p in CAD.glob("*.stl")})
        for name,m in meshes.items():
            self.assertLess(m["error"],.002)
            self.assertEqual(m["open_edges"]+m["duplicate_edges"]+m["degenerate"],0)
            self.assertEqual((CAD/name).stat().st_size,84+50*m["triangles"])
            if name.startswith(("rim-","face-")):
                self.assertLess(m["radius_mm"],28.76)

    def test_both_hands_and_captured_pins(self):
        for hand in HANDS.values():
            for mode,count,faults in (("face",46,2),("feed",50,5),("tread",22,0)):
                rows=report(hand+"-"+mode)
                self.assertEqual(len(rows),count)
                self.assertEqual(sum(int(r["fault"]) for r in rows),faults)
                for r in rows:
                    self.assertEqual(r["passed"],"1",r)
                    self.assertEqual(float(r["overlap_mm3"])>1.e-5,r["fault"]=="1",r)
                    if mode=="tread":
                        self.assertGreaterEqual(float(r["gap_mm"]),1.0)
                if mode=="tread":
                    self.assertEqual(len([r for r in rows if "tread rim " in r["operation"]]),9)
                    self.assertGreaterEqual(min(float(r["gap_mm"]) for r in rows
                        if "float" not in r["operation"])-(THRUST-BUSH_END),1.)

    def test_printed_hubcap(self):
        from .print_cap import point, FIELD_R, FIELD_Z, CROWN, VANES
        from .print_wheel import ring, tube
        x,y=point(7.25,20)
        for h,hand in HANDS.items():
            face=load("face-"+hand)
            self.assertTrue(face.isValid())
            centre=face.Center()
            self.assertLess((centre.x**2+centre.y**2)**.5,.001)
            self.assertEqual(len(face.Solids()),1)
            self.assertAlmostEqual(face.BoundingBox().zmax,CROWN,3)
            # A single circular floor extending to the lip, with no raised detail.
            field=[f for f in face.Faces() if f.geomType()=="PLANE"
                   and abs(f.Center().z-FIELD_Z)<1.e-5]
            self.assertEqual(len(field),1)
            self.assertAlmostEqual(field[0].Area(),pi*FIELD_R**2,places=5)
            self.assertFalse(face.isInside((0.,0.,FIELD_Z+.25)))
            holes=ring(tube(.50,12.,21.).val().translate((x,y,0)),VANES)
            for p in holes:
                if h<0:p=p.mirror("YZ")
                self.assertGreater(face.distance(p),.08)
            # Keep existing outside envelope and limit added resin to one gram.
            size=json.loads((OUT/(f"P60-{hand}-volume.json")).read_text())
            self.assertTrue(0<(size["face-"+hand]-3894.66)*.00112<1)

    def test_chassis(self):
        data=json.loads((OUT/"spin.json").read_text())
        self.assertEqual(set(data),{"FL","FR","RL","RR"})
        for row in data.values():
            self.assertGreater(row["hardware"][1],.60)
            self.assertGreater(row["wire"][1],3.)

    def test_work_and_bending(self):
        data=report("working-load")
        self.assertEqual(len(data),161*3*3)
        for r in data:
            self.assertEqual(float(r["hard_stop_N"]),0.)
            self.assertGreater(float(r["rigid_floor_gap_mm"]),.7)
            self.assertAlmostEqual(float(r["bush_N"]),6*float(r["pressure_MPa"]))
            self.assertLess(float(r["axle_MPa"]),13*float(r["weight_multiple"]))
        work=report("tread-work")
        self.assertEqual(len(work),161*3)
        # Preserve the outstanding impact limitation. A static case cannot qualify it.
        for r in work:
            self.assertLess(float(r["tread_work_J"]),float(r["per_wheel_200mm_J"]))
            self.assertGreater(float(r["tread_work_J"]),0.)

    def test_post_response(self):
        for side in ("inner","inner-review","outer"):
            rows=report("p60-"+side)
            self.assertEqual(len(rows),16)
            self.assertEqual(len(set(r["h"] for r in rows)),4)
            for r in rows:
                self.assertLess(float(r["residual_N"]),1.e-6)
                self.assertGreater(float(r["peak_MPa"]),float(r["p99_MPa"]))
                self.assertLess(float(r["max_mm"]),.07)
            for coarse,fine in zip(rows[-8:-4],rows[-4:]):
                self.assertEqual(coarse["load"],fine["load"])
                self.assertLess(abs(float(fine["p99_MPa"])/float(coarse["p99_MPa"])-1),.05)

    def test_pickup_and_overgap(self):
        data=report("pickup")
        self.assertEqual(len(data),24)
        self.assertEqual(data,[{k:str(v) if v is not None else "" for k,v in r.items()} for r in study()])
        for r in data:
            weak=float(r["radius_mm"])==13
            self.assertEqual(r["accepted"],"0" if weak else "1")
            if not weak:
                self.assertEqual([int(r[a]) for a in ("left","right")],[64,-64])
                self.assertLess(float(r["max_error_deg"]),360/128)
        for a,b in zip(amplitudes(),amplitudes(n=768)):
            self.assertLess(abs(a-b),.001)
        for side in (-1,1):
            reader=Reader(side)
            for i in range(401):
                self.assertLessEqual(abs(reader.measure(i*pi/20)-i*64/40),.6)
            self.assertEqual(reader.count,640)
            with self.assertRaises(ValueError):reader.sample(0,0)
            with self.assertRaises(ValueError):reader.measure(pi/2)
            for i in range(400,-1,-1):reader.measure(i*pi/20)
            self.assertEqual(reader.count,0)

    def test_cart(self):
        rows=report("shopping")
        budget=json.loads((OUT/"budget.json").read_text())
        self.assertEqual([int(r["per_wheel"]) for r in rows[:4]],[18,9,3,3])
        self.assertEqual(rows[-1]["per_wheel"],"1")
        self.assertIn("9042",rows[-1]["supplier_reference"])
        for r in rows:
            self.assertEqual(ceil(4*float(r["per_wheel"])/int(r["pack_size"])),int(r["four_wheel_packs"]))
        self.assertAlmostEqual(sum(float(r["cost_per_wheel_CAD"]) for r in rows),budget["cost_CAD"])
        self.assertLess(budget["bush_cost_for_four_CAD"],budget["MR52_cost_for_four_CAD"])
        self.assertLess(budget["mass_g"],65)
