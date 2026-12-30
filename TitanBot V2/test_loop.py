"""Z. Check both boards, the installed loop and actual native fault handling."""
from hashlib import sha256
import json
import unittest

import cadquery as cq
import numpy as np

from design import ROOT, OUT
from drain_study import records
from loop_study import drive, truth, corners
from window_board import check
from window_copper import artwork


def data(key):
    return json.loads((OUT/f"z-{key}.json").read_bytes())


class DriveReturn(unittest.TestCase):
    def test_netlists_and_physical_pins(self):
        for board in ("loop", "return"):
            self.assertIn("Errors 0  Warnings 0",(OUT/f"{board}-erc.txt").read_text())
            for item in ("DRC violations","unconnected pads","Footprint errors"):
                self.assertIn("Found 0 "+item,(OUT/f"{board}-drc.txt").read_text())
            for suffix in ("F_Cu.gtl","B_Cu.gbl","F_Mask.gts","B_Mask.gbs","Edge_Cuts.gm1"):
                gerber=ROOT/"exports/cam"/board/(board.title()+"-"+suffix)
                self.assertIn("M02*",gerber.read_text())
        # Check both mask exports cover every plated pad and both NPTHs.
        cam=ROOT/"exports/cam/return"
        def flashes(suffix):
            return {s for s in (cam/("Return-"+suffix)).read_text().splitlines() if s.endswith("D03*")}
        pads=flashes("F_Cu.gtl")
        self.assertEqual(len(pads),33)
        self.assertEqual(pads,flashes("B_Cu.gbl"))
        openings=flashes("F_Mask.gts")
        self.assertEqual(openings,flashes("B_Mask.gbs"))
        self.assertEqual(len(openings),35)
        self.assertTrue(pads < openings)
        pcb=ROOT/"electronics/loop/Loop.kicad_pcb"
        self.assertEqual(sha256(pcb.read_bytes().replace(b"\r\n",b"\n")).hexdigest(),data("impedance")["board_hash"])
        pins,_,_=artwork(pcb)
        expected={f"{k}.{i}":v for (k,i),v in check(OUT/"Loop.xml","loop").items()}
        self.assertEqual(expected,{k:v[0] for k,v in pins.items()})
        self.assertEqual(len(records(pcb.parent/"parts.csv")),53)
        self.assertEqual(len(truth()),512)

    def test_rewired_continuity(self):
        from loop_fit import continuity, revision
        actual=continuity(revision())
        self.assertEqual(len(actual),10)
        self.assertEqual([r[1] for r in actual if r[2]],["none","W118"])
        self.assertEqual([r[1] for r in actual if r[3]],["none"])

    def test_receiver_levels_and_open(self):
        a=np.array(list(corners()))
        self.assertEqual(len(a),48)
        self.assertGreater(a[:,7].min(),.38)
        self.assertGreater(a[:,8].min(),.25)
        self.assertLess(a[:,-1].max(),11)
        t=np.loadtxt(OUT/"z-scope.csv",delimiter=",",skiprows=1)
        self.assertGreater(t[t[:,0]>71,11].min(),3)
        self.assertGreater(t[(t[:,0]>10)&(t[:,0]<69),8].max(),4)
        self.assertLess(t[t[:,0]>71,5:9].max(),.5)
        self.assertLess(t[-1,9:11].max(),.5)
        self.assertGreater(t[-1,3],3)

    def test_endpoints_and_clearances(self):
        fit,route,cad=data("fit"),data("route"),data("cad")
        for hashes in (fit["assets"],route["sha256"],cad["hashes"]):
            for name,digest in hashes.items():
                self.assertEqual(sha256((ROOT/name).read_bytes()).hexdigest(),digest,name)
        self.assertEqual(fit["wires"],144)
        self.assertGreater(fit["lower_mm"],.49)
        self.assertGreater(fit["rigid"][-1],.13)
        self.assertGreater(route["pair"][-1],.58)
        self.assertGreater(route["mesh_lower_mm"],.76)
        self.assertGreater(route["slide_mm"],25)
        wires={w["name"]:(w["start"],w["end"]) for w in data("leads")["wires"]}
        self.assertEqual(wires,{"W087":("CUT.V33","PCA.LOOP"),"W118":("J4.9","PER.J1.7")})
        self.assertFalse(cad["overlaps"])
        for name,count in (("Loop",482),("Return",42),("ReturnLeads",None)):
            shape=cq.importers.importStep(str(ROOT/f"fabrication/loop/{name}.step")).val()
            self.assertTrue(shape.isValid(),name)
            if count:
                self.assertEqual(len(shape.Solids()),count)

    def test_existing_fault_holds_still(self):
        trace,r=drive(at=0,steps=22)
        self.assertFalse(trace[:,5].any())
        self.assertTrue(r.ctrl.loop_lock)
        self.assertFalse(r.arm())

    def test_fault_after_motion(self):
        for mode in ("contact","wire","run"):
            trace,r=drive(fault=mode,steps=50)
            self.assertGreater(trace[22,5],.15)
            self.assertFalse(trace[23:,5].any())
            self.assertTrue(trace[23:,4].all())
            self.assertFalse(trace[23:,3].any())
            r.stop()
            self.assertFalse(r.arm())
            self.assertTrue(r.ctrl.loop_lock)
        baseline,_=drive("series",steps=50)
        self.assertGreater(baseline[-1,5],.15)

    def test_ignore_early_traction(self):
        # Send one packet, then let the guard expire without renewing it.
        # A held stick would otherwise send a fresh request every 20 ms.
        trace,r=drive(at=0,fault="clear",steps=1)
        self.assertEqual(trace[0,5],0)
        self.assertTrue(r.ctrl.send(r.now,2,r.axes))
        r.signal=False
        while r.now<100:
            r.step()
            self.assertTrue(r.armed)
            self.assertFalse(any(r.out[:4]))
        r.signal=True
        r.step()
        self.assertTrue(any(r.out[:4]))

    def test_stress_motion_and_lockout(self):
        z=data("loop")
        for name,n in dict(passed=704,safe_end=96,peak_armed=432,cutoff=27,locked=27,
                           rearmed=0,late_ms=10,mixed=32).items():
            self.assertEqual(z[name],n,name)
        self.assertGreater(z["servo_V"],4.83)
        self.assertLess(z["peak_A"],3.45)
        self.assertGreater(z["max_displacement_mm"],1)
        self.assertLess(z["max_displacement_mm"],35)
        self.assertGreater(z["max_yaw_deg"],10)
        self.assertLess(z["max_yaw_deg"],15)
        self.assertLess(z["startup_travel_mm"],.4)
