"""AC/AB. Verify the installed supports, mass and the motion data behind the lab."""
import hashlib
import json
import unittest
import numpy as np
import cadquery as cq

from design import ROOT,OUT
from mounted_report import rows
from lab import Bench
from rear_mount import MASS
from rear_study import release,reverse
from rig import Rig
from support_foot import AB


class Carrier(unittest.TestCase):
    def test_seats_and_connectivity(self):
        f=ROOT/"fabrication/rear"
        doc=json.loads((OUT/"ac-solid.json").read_bytes())
        for p,key in doc["sha256"].items():
            self.assertEqual(hashlib.sha256((f/p).read_bytes()).hexdigest(),key)
        part=cq.importers.importStep(str(f/"AC01.step")).val()
        self.assertTrue(part.isValid())
        self.assertEqual(len(part.Solids()),1)
        self.assertAlmostEqual(part.Volume()*.0027,doc["bracket_g"],places=4)
        for s in (-1,1):
            for u in (-1,1):
                self.assertFalse(part.isInside((-204,s*20+u*10.53,55)))
                self.assertTrue(part.isInside((-204,s*20+u*10.55,55)))
                self.assertFalse(part.isInside((-204,s*20,55+u*18.40)))
                self.assertTrue(part.isInside((-204,s*20,55+u*18.43)))
            self.assertFalse(part.isInside((-126,s*36,47)))
            self.assertTrue(part.isInside((-123,s*36,47)))
        joints=rows("ac-joints")
        joined={"AC01 bracket 1"}
        for _ in range(10):
            for r in joints:
                self.assertLess(float(r["overlap_mm3"]),1e-6)
                if r["a"] in joined or r["b"] in joined:
                    joined.update((r["a"],r["b"]))
        self.assertEqual(len(joined),doc["solids"])
        self.assertEqual(len(joined),29)
        for side in ("MASTER","CUT"):
            self.assertIn("AC03 "+side+" paddle 1",joined)
        for name in ("rearO","mountedO"):
            record=json.loads((ROOT/f"renders/{name}.json").read_bytes())
            self.assertEqual(record["panel_sha256"],doc["sha256"]["rear.bin"])

    def test_clearances(self):
        self.assertEqual(len(rows("ac-tails")),6)
        jackets=rows("ac-jackets")
        for mode in ("O","AC"):
            wires=[r for r in jackets if r["revision"]==mode]
            self.assertEqual(len(wires),144)
            self.assertGreater(min(float(r["lower_mm"]) for r in wires),4.5)
        self.assertGreaterEqual(min(float(r["lower_mm"]) for r in rows("ac-rigid")),.9999)

    def test_gravity(self):
        r=Rig(rear=True)
        self.assertAlmostEqual(r.m.body("AC_mount").mass[0],MASS)
        np.testing.assert_allclose(r.m.opt.gravity,[0,0,-9.81])
        self.assertTrue(reverse(True)[0].startswith("AC_guard"))
        for kw in ({"fixed":True},{"gravity":0}):
            p,t,_=release(step=.000125,**kw)
            self.assertIsNone(t)
            self.assertAlmostEqual(np.ptp(p[:,-1]),0.)
        p,t,pen=release()
        saved=json.loads((OUT/"ac-gravity.json").read_bytes())
        self.assertLess(abs(t-saved["fine"]),.2)
        self.assertTrue(88<t<91)
        self.assertLess(pen,.15)
        self.assertGreater(p[0,-1]-p[-1,-1],27.)
        np.testing.assert_allclose(p,np.array(saved["free"]),atol=.01)
        self.assertTrue(7.5<saved["drop"]<8.3)

    def test_digital_twin(self):
        b=Bench()
        owner=object()
        cmd=lambda **msg:b.command(owner,msg)
        cmd(op="supply",mode="mobile")
        self.assertTrue(b.mobile)
        self.assertEqual(b.rail,"edge")
        cmd(op="inspect",session=b.r.ctrl.session)
        cmd(op="payload")
        self.assertEqual(b.r.tool.foot,AB)
        self.assertAlmostEqual(b.r.m.body("AE_mount").mass[0],.190)
        self.assertTrue(b.r.gate.paired_jaws)
        cmd(op="supply",mode="rolling")
        self.assertTrue(b.mobile)
        cmd(op="reset")
        cmd(op="supply",mode="rolling")
        self.assertFalse(b.mobile)

class Fingers(unittest.TestCase):
    def test_machined_geometry(self):
        doc=json.loads((OUT/"ab-solid.json").read_bytes())
        for p,key in doc["sha256"].items():
            self.assertEqual(hashlib.sha256((ROOT/p).read_bytes()).hexdigest(),key)
        for part in ("AB01","AB02"):
            shape=cq.importers.importStep(str(ROOT/f"fabrication/jaw/{part}.step")).val()
            self.assertTrue(shape.isValid())
            self.assertEqual(len(shape.Solids()),1)
            self.assertAlmostEqual(shape.Volume(),doc["parts"][part]["mm3"],places=3)
        self.assertEqual(doc["parts"]["AB01"],doc["parts"]["AB02"])
        fit=rows("ab-fit")
        self.assertEqual(sum(r["check"]=="wrong clock" for r in fit),2)
        for r in fit:
            if r["check"]=="wrong clock":
                self.assertGreater(float(r["interference_mm3"]),.1)
            else:
                self.assertLess(float(r["interference_mm3"]),1e-6)

    def test_mesh_refinement(self):
        data=rows("ac-fea")
        self.assertEqual(len(data),18)
        self.assertLess(max(abs(float(r["imbalance_N"])) for r in data),1e-6)
        for part in ("AB01","AC01"):
            combined=[r for r in data if r["part"]==part and r["load"]=="combined"]
            self.assertEqual(len(combined),3)
            self.assertLess(float(combined[-1]["pitch_mm"]),float(combined[-2]["pitch_mm"]))
            self.assertLess(abs(float(combined[-1]["max_mm"])-float(combined[-2]["max_mm"])),.08)

    def test_cutoff_replay(self):
        def lost(a):
            return sum(float(r["first_25mm_ms"])>=0 for r in a)
        old,new=[rows("ab-"+case+"-cuts") for case in ("stock","all")]
        key=lambda a:{(r["seed"],r["cutoff_us"]) for r in a}
        self.assertEqual(key(old),key(new))
        self.assertEqual(len(key(old)),640)
        self.assertEqual([lost(old),lost(new)],[19,0])
        replay=rows("ab-replay-cuts")
        for step in (.5,.25):
            for foot,n in (("AA",6),("AB",0)):
                subset=[r for r in replay if r["foot"]==foot and r["case"]=="residual" and float(r["step_ms"])==step]
                self.assertEqual(len(subset),144)
                self.assertEqual(lost(subset),n)

    def test_mounted_motion(self):
        data=rows("ab-balanced")
        intended=[r for r in data if r["group"] in ("broad","narrow","slow","fast")]
        faults=[r for r in data if r not in intended]
        self.assertEqual((len(intended),len(faults)),(704,96))
        self.assertTrue(all(r["pass"]=="1" for r in intended))
        self.assertTrue(all(r["latched"]=="1" and r["power_end"]=="0" for r in faults))
        check=rows("ab-check")
        self.assertEqual(len(check),320)
        self.assertGreaterEqual(sum(int(r["pass"]) for r in check),317)
        self.assertTrue(all(r["failures"] in ("","motion") for r in check))
        for subset,margin in ((data,.58),(check,.55)):
            self.assertGreater(min(float(r["stand_gap_mm"]) for r in subset),margin)
            self.assertTrue(all(r["mixed_pair"]==r["stand_contact"]=="0" for r in subset))
        for mode in ("balanced","check"):
            cuts=rows("ab-"+mode+"-cuts")
            self.assertEqual(len(cuts),640)
            self.assertTrue(all(float(r["first_25mm_ms"])<0 for r in cuts))
