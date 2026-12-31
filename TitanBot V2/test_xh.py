"""Checks on installed geometry, the release drill file and the DC comparison."""
import json
import math
import re
import unittest
from itertools import product
import numpy as np
import cadquery as cq
from deck import FAB,OUT,ROOT,PADS,layout,read
from xh import XH,TOP,ports,shells,termination,pin,station
from xh_fit import overlap


class Headers(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        layout()
        cls.data=json.loads((OUT/"as-fit.json").read_bytes())
        cls.bounds={n:np.array([lo,np.add(lo,np.multiply(step,65535))])
            for n,g,c,nv,nt,lo,step,*_ in json.loads((OUT/"af-model.json").read_bytes())["parts"]}

    def test_registration(self):
        wires={w["start"]:w for w in json.loads((OUT/"af-wires.json").read_bytes())}
        model=json.loads((OUT/"af-model.json").read_bytes())
        sleeves={n:(nv,off) for n,g,c,nv,nt,lo,step,off,idx in model["parts"] if n.startswith("Sleeve_")}
        mesh=(FAB/"compact.bin").read_bytes()
        self.assertEqual(sum(n.startswith("Terminal_") for n in self.bounds),29)
        for ref in XH:
            n=len(ports(ref))
            row=self.data["ports"][ref]
            self.assertEqual(row["side"],1 if ref in TOP else -1)
            size=np.ptp(self.bounds["Header_"+ref],axis=0)
            np.testing.assert_allclose(sorted(size),sorted([7.,5.75,4.9+(n-1)*2.5]),atol=.0001)
            for i,xy in enumerate(ports(ref),1):
                key=ref+"."+str(i)
                pad=PADS[key]
                w=wires[key]
                self.assertEqual(row["pins"][i-1]["net"],w["net"])
                self.assertEqual(pad[0],w["net"])
                post=self.bounds["Pin_"+key]
                np.testing.assert_allclose(post.mean(axis=0)[:2],xy,atol=.0001)
                np.testing.assert_allclose(post[1]-post[0],[.64,.64,9.95],atol=.0001)
                self.assertGreater(pad[4]/2,math.hypot(.32,.32))
                jacket=self.bounds["Sleeve_"+key]
                # A polygonal cylinder can miss one extremum. Test the actual
                # circumferences on both ends against the wire axis.
                nv,off=sleeves["Sleeve_"+key]
                v=np.frombuffer(mesh,"<u2",3*nv,off).reshape(-1,3)
                pos=jacket[0]+v*(jacket[1]-jacket[0])/65535
                radii=np.linalg.norm(pos[:,:2]-w["points"][0][:2],axis=1)
                np.testing.assert_allclose(radii,w["r"],atol=.0001)
                self.assertAlmostEqual(jacket[int(ref in TOP),2],w["points"][0][2],places=4)

    def test_springs(self):
        for motor in (True,False):
            contact,core,sleeve=termination(motor)
            for body in (pin(),core,sleeve):
                self.assertAlmostEqual(overlap(contact,body),0,places=7)
                self.assertAlmostEqual(contact.distance(body),0,places=7)
        for ways in (2,3,4):
            header,plug=shells(ways)
            self.assertGreater(header.distance(plug),.16)
            self.assertGreater(overlap(header,plug.rotate((0,0,0),(0,0,1),180)),1.)
        data=read(OUT/"as-contact.csv")
        self.assertEqual(len(data),36)
        for r in data:
            if float(r["lift_mm"])==5.5:
                self.assertAlmostEqual(float(r["mouth_gap"]),.55)
                self.assertGreater(float(r["post_contact_gap"]),1.)

    def test_carrier(self):
        tray=cq.importers.importStep(str(FAB/"AF07.step")).val().translate((-102,0,46))
        self.assertTrue(tray.isValid())
        for r in read(OUT/"as-relief.csv"):
            key=r["port"]
            x,y=PADS[key][1:3]
            self.assertGreater(float(r["old_pin_overlap_mm3"]),.72)
            self.assertGreater(float(r["thread_gap"]),.58)
            self.assertAlmostEqual(tray.distance(cq.Solid.makeCylinder(1.05,2,(x,y,46))),.3,places=4)
            post=cq.Solid.makeBox(.64,.64,3.4,(x-.32,y-.32,44.4))
            self.assertAlmostEqual(tray.distance(post),.5,places=4)
        grid=read(OUT/"as-tolerance.csv")
        self.assertEqual(len(grid),108)
        self.assertEqual({r["clear"] for r in grid},{"0","1"})

    def test_access_and_swaps(self):
        rows=read(OUT/"as-access.csv")
        self.assertCountEqual(((r["port"],float(r["extra_per_side"])) for r in rows),product(XH,(0.,1.,2.)))
        self.assertEqual({r["port"] for r in rows if float(r["available"])<=0},{"ENCR","ENCF","FAN","CAM"})
        self.assertGreaterEqual(min(float(r["available"]) for r in rows if float(r["extra_per_side"])==0),1.1)
        swaps=read(OUT/"as-plugs.csv")
        self.assertEqual(len(swaps),42)
        for ref,port in self.data["ports"].items():
            self.assertCountEqual(port["other_plugs"],[r["housing"] for r in swaps
                if r["header"]==ref and r["intended"]=="0" and r["possible_by_length"]=="1"])
        self.assertTrue(all(r["possible_by_length"]=="1" for r in swaps if r["intended"]=="1"))
        self.assertEqual({(r["housing"],r["header"]) for r in swaps if r["intended"]=="0" and r["possible_by_length"]=="1"},
                         {("CAM","FR"),("CAM","FL"),("FR","FL"),("RR","RL"),("BLE","ENCR")})

    def test_manufacturing(self):
        folder=ROOT/"exports/cam/Deck"
        board=(ROOT/"electronics/deck/Deck.kicad_pcb").read_text()
        job=json.loads((folder/"Deck-job.gbrjob").read_bytes())
        self.assertEqual([p["Thickness"] for p in job["MaterialStackup"] if p["Type"]=="Copper"],[.07,.035,.035,.07])
        self.assertEqual(len(job["FilesAttributes"]),9)
        for p in job["FilesAttributes"]:self.assertTrue((folder/p["Path"]).is_file())
        # Read board markers back in the local mounting frame. A triangle
        # covered by a seated housing is no help when attaching the harness.
        legends=[l for l in board.splitlines() if l.startswith("(gr_poly")]
        self.assertEqual(len(legends),len(XH))
        for ref,marker in zip(XH,legends):
            (x,y,_),a=station(ref)
            u,v=round(math.cos(math.radians(a))),round(math.sin(math.radians(a)))
            side=1 if ref in TOP else -1
            self.assertIn('F.SilkS' if side==1 else 'B.SilkS',marker)
            ends=re.findall(r"\(xy ([\d.]+) ([\d.]+)\)",marker)
            self.assertEqual(len(ends),3)
            for px,py in ends:
                dx,dy=float(px)-180-x,115-float(py)-y
                self.assertGreater(dx*u+dy*v,1.25*(len(ports(ref))-1))
                self.assertGreater((dx*v-dy*u)*side-.06,2.35)
            line,=[l for l in board.splitlines() if l.startswith('(gr_text "'+ref+'"')]
            self.assertIn('F.SilkS' if ref in TOP else 'B.SilkS',line)
            self.assertEqual('justify mirror' in line,ref not in TOP)
        drills=read(OUT/"as-drills.csv")
        self.assertEqual(len(drills),29)
        for r in drills:self.assertEqual(float(r["drill_mm"]),PADS[r["pin"]][4])
        self.assertEqual(sum(float(r["minus_50um_radial_mm"])<0 for r in drills),19)
        data=read(OUT/"as-copper.csv")
        def minimum(t):
            return min(float(r["servo_min_V"]) for r in data if float(r["ocv_V"])==11.4 and int(r["outer_um"])==t)
        self.assertGreater(minimum(70),minimum(35))
        self.assertGreater(minimum(70),4.8)
