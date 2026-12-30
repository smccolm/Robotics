"""AA01. Test the real encoder, installed parts and both fault types."""
from hashlib import sha256
import json
import unittest

import cadquery as cq
import numpy as np

from design import ROOT, OUT
from drain_study import records, profile
from edge_pwm import EdgeGate, bank, counts
from edge_study import logic, prefixes, cuts
from lab import Bench
from loop_study import truth
from verified_pwm import Gate, TICK, Timing
from window_board import check
from window_copper import artwork
from window_install import assembly, inspect


def result(key):
    return json.loads((OUT/f"aa-{key}.json").read_bytes())


class JawBoard(unittest.TestCase):
    def test_netlist(self):
        d=ROOT/"electronics/edge"
        pcb=d/"Edge.kicad_pcb"
        self.assertIn("Errors 0  Warnings 0",(OUT/"edge-erc.txt").read_text())
        for kind in ("DRC violations","unconnected pads","Footprint errors"):
            self.assertIn("Found 0 "+kind,(OUT/"edge-drc.txt").read_text())
        self.assertEqual(sha256(pcb.read_bytes().replace(b"\r\n",b"\n")).hexdigest(),
                         result("impedance")["board_hash"])
        pins,holes,_=artwork(pcb)
        p=check(OUT/"Edge.xml","edge")
        self.assertEqual({f"{k}.{i}":v for (k,i),v in p.items()},{k:v[0] for k,v in pins.items()})
        self.assertEqual([p["U18",i] for i in range(1,7)],["P1","GND","P2","RIGHT","V33","GND"])
        self.assertEqual([p["C20",i] for i in (1,2)],["V33","GND"])
        self.assertEqual(len(truth("edge")),512)
        self.assertEqual(len(logic()),8)
        self.assertEqual(sum(r==.15 for r in holes.values()),127)
        for suffix in ("F_Cu.gtl","B_Cu.gbl","In1_Cu.g1","In2_Cu.g2","F_Mask.gts",
                       "B_Mask.gbs","F_Paste.gtp","Edge_Cuts.gm1"):
            self.assertIn("M02*",(ROOT/"exports/cam/edge"/("Edge-"+suffix)).read_text())
        parts={r["ref"]:r["part"] for r in records(d/"parts.csv")}
        self.assertEqual(len(parts),55)
        self.assertEqual(parts["U18"],"SN74LVC1G58DBVR")

    def test_lead_contacts(self):
        a,_=assembly("edge")
        self.assertFalse(inspect(a))
        parts={k:v for k,v,*_ in a.items}
        case=parts["AA01 U18 1"]
        for k in range(1,7):
            pin=parts[f"AA01 lead U18.{k} 1"]
            land=parts[f"AA01 land U18.{k} 1"]
            self.assertLess(pin.distance(case),1e-6)
            self.assertLess(pin.distance(land),1e-6)
            self.assertAlmostEqual(pin.Center().x,land.Center().x,places=5)
            self.assertAlmostEqual(pin.BoundingBox().zmin,land.BoundingBox().zmax,places=5)
            self.assertGreater(pin.distance(parts[f"AA01 land U18.{k%6+1} 1"]),.25)

    def test_exports_and_fit(self):
        cad,fit=result("cad"),result("fit")
        for name,digest in (cad["hashes"]|fit["assets"]).items():
            self.assertEqual(sha256((ROOT/name).read_bytes()).hexdigest(),digest,name)
        shape=cq.importers.importStep(str(ROOT/"fabrication/edge/Edge.step")).val()
        self.assertTrue(shape.isValid())
        self.assertEqual(len(shape.Solids()),500)
        self.assertFalse(cad["overlaps"])
        self.assertEqual(fit["wires"],144)
        self.assertGreater(fit["lower_mm"],.49)
        self.assertGreater(fit["rigid"][-1],.13)
        self.assertGreater(fit["exit_gap"][3],.8)


class JawPulse(unittest.TestCase):
    def test_all_register_stops(self):
        rows=prefixes()
        self.assertEqual(len(rows),26)
        self.assertEqual(sum(r[3] for r in rows if r[0]=="Z"),185536)
        for board,k,invalid,mixed,lo,hi,skew in rows:
            if board=="AA":
                self.assertEqual((invalid,mixed),(0,0),k)
                self.assertEqual((lo,hi),(280,334))
                self.assertLess(skew,2)

    def test_actual_bytes(self):
        for i in range(-88,131):
            request,b=bank(1500,i)
            self.assertEqual(b[8:],bytes.fromhex("b801060320003000"))
            left,right=counts(b)
            self.assertEqual(left,round((1500+i)/TICK))
            self.assertEqual(left+right,614)
            self.assertLess(abs(right*TICK-(1500-i)),4.5)
            self.assertEqual(request,i)
        self.assertEqual(bank(1500,130,False,-88)[0],-80)
        with self.assertRaises(ValueError):
            counts(bytes(16))

    def test_same_release_interruption(self):
        for cls,expected in ((Gate,1),(EdgeGate,0)):
            g=cls(profile(t=Timing(phase_us=2600)))
            g.loop=True
            for t in range(0,80,10):
                self.assertTrue(g.command(t,True,1500,96,False))
            g.inject=(7,None)
            self.assertFalse(g.command(80,True,1500,100,True))
            self.assertEqual(g.mixed,expected)
            self.assertTrue(g.latched)
            self.assertFalse(g.permit)
            if cls is EdgeGate:
                self.assertEqual(g.latest,(328,286))
                self.assertEqual(g.handoffs,g.accepted)
                self.assertGreater(g.accepted,0)

    def test_abrupt_cutoff_is_a_different_failure(self):
        rows,wave=cuts()
        count=lambda k:sum(r[2] for r in rows if r[0]==k)
        self.assertGreater(count("AA"),count("Z"))
        self.assertLess(wave[2602,6],-380)
        self.assertGreater(wave[2602,3],-4)
        self.assertEqual(len(rows),438)
        self.assertEqual(wave.shape,(3200,7))

    def test_spice_and_mission_files(self):
        s=result("study")
        self.assertEqual(s["mixed_old"],384)
        for key in ("mixed_new","mixed","truncated","release_mixed"):
            self.assertEqual(s[key],0)
        self.assertEqual((s["passed"],s["latched"],s["stress"],s["trips"]),(704,96,432,27))
        self.assertEqual(s["phases"],12288)
        self.assertGreater(s["servo_V"],4.83)
        self.assertLess(s["max_A"],3.45)
        self.assertGreater(s["spice"]["gap_ns"],0)
        self.assertLess(s["spice"]["gap_ns"],40)
        np.testing.assert_allclose(s["spice"]["us"],np.array([328,286,288])*TICK,atol=.06)
        for c in records("aa-missions.csv"):
            self.assertEqual(c["mixed_pair"],"0")
            self.assertEqual(c["handoffs"],c["delivered_pairs"])
            self.assertGreater(int(c["handoffs"]),0)
        self.assertEqual(len(records("aa-missions.csv")),800)
        self.assertEqual(len(records("aa-loads.csv")),3456)
        self.assertEqual(len(records("aa-trips.csv")),27)
        running=[r for r in records("aa-heat.csv") if r["case"]=="running"]
        self.assertLess(max(float(r["max_pad_C"]) for r in running),70)

    def test_cutoff_payload_evidence(self):
        from edge_payload import CASES
        data=records("aa-payload.csv")
        summary=result("payload")
        self.assertEqual(len(data),2*16*2*(1+2*len(CASES)))
        for board in ("Z","AA"):
            for case in ("immediate","loaded","residual"):
                group=[r for r in data if r["board"]==board and r["case"]==case]
                metrics=summary[board+"_"+case]
                losses=[]
                for step,key in ((.5,"loss"),(.25,"fine_loss")):
                    runs={(r["seed"],r["beam"],int(r["cutoff_us"])):r for r in group
                          if float(r["step_ms"])==step}
                    self.assertEqual(len(runs),metrics["n"])
                    self.assertEqual({k[2] for k in runs},{0} if case=="immediate" else set(CASES))
                    losses.append({k for k,r in runs.items() if float(r["first_25mm_ms"])>=0})
                    self.assertEqual(len(losses[-1]),metrics[key])
                    self.assertTrue(all(float(runs[k]["max_drop_mm"])>=25 for k in losses[-1]))
                    if case!="residual":
                        self.assertFalse(losses[-1])
                    else:
                        self.assertTrue(losses[-1],"Recheck documented residual power hazard")
                self.assertEqual(len(losses[0]^losses[1]),metrics["changed"])

    def test_permit_timestamp_does_not_select_jaw_mode(self):
        for cls,paired in ((Gate,False),(EdgeGate,True)):
            g=cls(profile(t=Timing(phase_us=2600)))
            g.loop=True
            for t in range(0,200,10):
                self.assertTrue(g.command(t,True,1500,96,False))
                self.assertIs(g.paired_jaws,paired)
            self.assertTrue(g.drive)

    def test_dashboard(self):
        b=Bench()
        owner=object()
        cmd=lambda **msg:b.command(owner,msg)
        cmd(op="supply",mode="edge")
        r=b.r
        self.assertIsInstance(r.gate,EdgeGate)
        cmd(op="inspect",session=r.ctrl.session)
        cmd(op="arm")
        for _ in range(20):
            r.step()
        self.assertTrue(r.armed and r.gate.q and r.gate.power)
        cmd(op="fault",name="pwm_stop")
        for _ in range(30):
            r.step()
        cmd(op="fault",name="clear")
        cmd(op="arm")
        self.assertTrue(r.gate.latched)
        self.assertFalse(r.armed or r.gate.power or r.gate.drive)
        self.assertEqual(r.gate.mixed,0)
