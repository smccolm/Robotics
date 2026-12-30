"""Y22 bench screens, source limits, installation and controller regression."""

import hashlib
import json
import unittest

import cadquery as cq

from control import Controller
from design import ROOT, OUT
from drain_study import records, sweep
from harness_check import pulse_test
from lab import Bench
from meter import TRIPLE
from protocol import TRIPS
from series_pack import sustained, measure, MASS_KG
from series_fit import DEST, bounds, shapes, assembly, exact, spacing


class Series(unittest.TestCase):
    def test_unchanged_demand(self):
        rows=list(sweep(three_series=True))
        old=records("x-loads.csv")
        saved=records("y-loads.csv")
        self.assertEqual(len(rows),3456)
        for a,b,r in zip(old,saved,rows,strict=True):
            self.assertAlmostEqual(float(a["ocv"])*1.5,r[1])
            for k in list(a)[2:12]:
                self.assertEqual(a[k],b[k])
            self.assertEqual(r[-1],b["state"])
            for key,col in (("pack_A",13),("bus_V",12),("terminal_V",14),("margin_V",16)):
                self.assertAlmostEqual(float(b[key]),r[col])
            self.assertGreater(r[15],4.75)
            self.assertGreater(r[16],0)
        peak=[r for r in rows if r[0]=="stress"]
        self.assertEqual(len(peak),432)
        self.assertEqual({r[-1] for r in peak},{"armed"})
        self.assertLess(max(r[13] for r in peak),3.45)
        self.assertGreater(min(r[17] for r in peak),4.80)
        self.assertEqual(sum(r["state"]!="armed" for r in old if r["mode"]=="stress"),336)

    def test_charge_and_contact_errors(self):
        self.assertEqual(measure(10.8)[-1],12)
        self.assertLess(measure(10.8,(.15,.01))[-1],12)
        self.assertEqual(measure(10.5)[-1],0)
        self.assertEqual(measure(11.1,(.15,.02))[-1],12)
        self.assertEqual(TRIPLE,(.105,.01))
        for v,i,trip in [(8.4,1,"supply"),(10.09,3,"supply"),(10.11,3,"armed"),
                         (12.6,1,"armed"),(12.79,1,"supply"),(11.1,4.44,"armed"),
                         (11.1,4.46,"overcurrent"),(11.1,-4.46,"overcurrent")]:
            t,state=pulse_test(dict(shunt_V=v,pack_A=i),three_series=True)
            self.assertEqual((t,TRIPS[state]),(None if trip=="armed" else 0,trip))
        # The default 2S controller must reject a 3S source.
        self.assertEqual(pulse_test(dict(shunt_V=11.1,pack_A=1),metered=True),(0,3))

    def test_sustained_and_short(self):
        a=sustained()
        d=json.loads((OUT/"y-study.json").read_bytes())
        self.assertEqual(next(r[0] for r in a if r[7]!=1),d["cut_ms"])
        self.assertEqual(a[-1][7],14)
        self.assertTrue(all(r[8]==0 for r in a if r[0]>=d["cut_ms"]))
        self.assertTrue(all(r[7]==1 for r in sustained(duration=300)))
        self.assertEqual(sustained(bias=-.049)[-1][7],14)

    def test_turn_stall_remains(self):
        def drive(y):
            c=Controller()
            if y:
                c.use_three_series()
            else:
                c.use_metered()
            c.strafe(.16)
            # Test the actual paired probes with a frozen encoder.
            from local_plant import LocalPlant
            c.transitions(10)
            p=LocalPlant(c,31,True)
            self.assertTrue(c.send(0,1))
            peak=0
            for ms in range(0,501,10):
                p.step(ms,int(ms*.15),31,31)
                if ms%50==0:
                    self.assertTrue(c.send(ms,2,(0,0,.86,0,0)))
                out=c.tick(ms,v=11.1 if y else 7.4,a=1)
                peak=max(peak,max(abs(x) for x in out[:4]))
                if c.state!=1:
                    self.assertEqual(c.state,8)
                    self.assertFalse(any(out))
                    return ms,peak
            self.fail("Frozen encoder ignored")
        old,new=drive(False),drive(True)
        self.assertEqual(old[0],new[0])
        self.assertAlmostEqual(new[1]-old[1],.04*.86*.86,places=5)
        records_=records("y-turn.csv")
        self.assertEqual(len(records_),12)
        self.assertEqual(sum(r["pass"]=="0" for r in records_ if r["design"]=="initial"),2)
        self.assertTrue(all(float(r["turn_rad"])>.5 and r["pass"]=="1"
                            for r in records_ if r["design"]=="series"))

    def test_sled_and_gauges(self):
        f=json.loads((OUT/"y-fit.json").read_bytes())
        for path,digest in f["sha256"].items():
            self.assertEqual(hashlib.sha256((ROOT/path).read_bytes()).hexdigest(),digest)
        self.assertEqual(f["wires"],144)
        self.assertGreater(f["installed"][2],.4)
        self.assertGreater(f["withdrawal"][3],.4)
        self.assertGreater(f["wall_mm"],.4)
        model=cq.importers.importStep(str(DEST/"Series.step")).val()
        self.assertTrue(model.isValid())
        self.assertEqual(len(model.Solids()),15)
        rigid,run=bounds()
        # Raising either pad by 0.40 mm consumes the 0.30 mm roof gap.
        for p in [v for n,v in run.items() if n.startswith("Y16 ")]:
            self.assertAlmostEqual(min(spacing(p,b) for b in rigid.values()),.3,4)
            self.assertEqual(min(spacing(p+[0,0,.4],b) for b in rigid.values()),0)
        y=shapes(assembly())
        self.assertEqual(exact(y),f["common_tests"])
        self.assertAlmostEqual(model.Volume(),sum(s.Volume() for s in y.values()),2)

    def test_coupling_and_wire_loss(self):
        import numpy as np
        from series_leads import revision,distances,LEADS
        from harness_check import components
        data,leads=revision()
        stored=json.loads((OUT/"y-leads.json").read_bytes())
        self.assertEqual(stored["wires"],[w for w in data["wires"] if w["name"] in LEADS])
        f=json.loads((OUT/"y-fit.json").read_bytes())["coupling"]
        copper={w["name"]:w for w in data["wires"]}
        root=components(data,copper)
        self.assertEqual(root["BAT.PACK"],root["S.2"])
        self.assertNotEqual(root["BAT.PACK"],root["BAT.GND"])
        self.assertAlmostEqual(distances(data,.025)[0][0],f["pair"][0])
        self.assertGreater(f["pair"][0],.4)
        self.assertGreater(f["motion"][2],.4)
        self.assertGreater(min(r[7] for r in leads),6)
        for w in stored["wires"]:
            for k,j in (("start",0),("end",-1)):
                np.testing.assert_allclose(w["points"][j],stored["terminals"][w[k]]["point"])
        for side in ("XF","XM"):
            a,b=(np.array(stored["terminals"][side+"."+k]["point"]) for k in ("PACK","GND"))
            np.testing.assert_allclose(b-a,[5,0,0])
        extra=sum(r[9] for r in leads)+.4
        self.assertAlmostEqual(extra,f["series_increment_mohm"])
        self.assertLess(100+extra,TRIPLE[0]*1000)
        leads=cq.importers.importStep(str(DEST/"Leads.step")).val()
        self.assertTrue(leads.isValid())
        self.assertEqual(len(leads.Solids()),15)

    def test_rail_switch(self):
        b=Bench()
        owner=object()
        b.command(owner,dict(op="supply",mode="drain"))
        before=b.r.m.body_mass.sum()
        b.command(owner,dict(op="supply",mode="series"))
        r=b.r
        self.assertAlmostEqual(r.m.body_mass.sum()-before,MASS_KG,places=6)
        self.assertGreater(r.volts,10)
        b.command(owner,dict(op="inspect",session=r.ctrl.session))
        b.command(owner,dict(op="arm"))
        for i in range(20):
            r.step()
        self.assertTrue(r.armed and r.gate.power and r.gate.q)
        self.assertGreater(r.volts,10.05)
        b.command(owner,dict(op="fault",name="contact"))
        self.assertTrue(r.gate.drain_trip)
        self.assertFalse(r.gate.q or r.gate.power)
        b.command(owner,dict(op="stop"))
        b.command(owner,dict(op="reset"))
        b.command(owner,dict(op="supply",mode="drain"))
        self.assertLess(b.r.volts,8.55)

    def test_motion_evidence(self):
        m=json.loads((OUT/"y-study.json").read_bytes())["missions"]
        self.assertEqual((m["passed"],m["initial"],m["off"],m["units"]),(704,702,96,320))
        sim=records("y-missions.csv")
        self.assertEqual(len(sim),800)
        self.assertTrue(all(r["power_end"]==r["torque_enabled_end"]=="0" for r in sim))
        self.assertTrue(all(float(r["min_bus_V"])>10.05 for r in sim))
        fw=json.loads((OUT/"firmware-three-series.json").read_bytes())
        self.assertFalse(fw["upload"])
        self.assertEqual(fw["environment"],"three_series_3v3")
