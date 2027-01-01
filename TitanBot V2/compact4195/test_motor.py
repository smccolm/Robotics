"""Geometric fit checks for the proposed motor station, in millimetres."""
from unittest import TestCase

import cadquery as cq
from . import motor
from .viewer_release import HERE


def part(name):
    return cq.importers.importStep(str(HERE/"cad"/(name+".step"))).val()


class Motor(TestCase):
    def test_vents_and_contacts(self):
        items={n:obj for n,_,obj in motor.cover()+motor.connector()}
        for tag,obj in items.items():
            self.assertTrue(obj.isValid(),tag)
            self.assertEqual(len(obj.Solids()),1,tag)
        outer=items["TT_4195"]
        can=items["TT_motor_can"]
        cap=items["TT_end_cap"]
        for side in (-1,1):
            for z in (-3.5,3.5):
                probe=motor.block(102.25,side*9,z,7.2,4,1)
                self.assertLess(outer.intersect(probe).Volume(),1e-6)
                self.assertGreater(can.intersect(probe).Volume(),5)
        for a,b in [(can,outer),(outer,cap),(cap,items["PH header"])]:
            self.assertLess(a.distance(b),1e-5)
            self.assertLess(a.intersect(b).Volume(),1e-5)
        for i in range(6):
            blade=items["PH blade"+str(i)]
            self.assertLess(blade.distance(items["PH header"]),1e-6)
            self.assertLess(blade.intersect(items["PH crimp"+str(i)]).Volume(),1e-6)

    def test_station_clearance(self):
        keel=part("Y01")
        gearbox=part("TT-gearbox")
        for k in ("FL","FR","RL","RR"):
            s,t=motor.signs(k)
            cover=cq.Compound.makeCompound([p for n,c,p in motor.solids(k) if n.startswith("TT_")])
            seat=motor.gearbox(gearbox,k)
            self.assertLess(cover.distance(seat),1e-5)
            self.assertLess(cover.intersect(seat).Volume(),1e-5)
            post=cq.Solid.makeCylinder(3,40,(126*s,36*t,3),(0,0,1))
            self.assertGreater(cover.distance(post),.58)
            self.assertGreater(cover.distance(part(k+"-Cradle")),.64)
            self.assertAlmostEqual(cover.distance(keel),motor.axis(k)-12.5-1.9,places=4)
