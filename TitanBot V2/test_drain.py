"""Verify X01 contact supervision, manufacturing data and load cases."""

import hashlib
import json
import unittest
from collections import Counter
from itertools import product
from math import inf

import cadquery as cq
import numpy as np

from design import ROOT, OUT
from drain_heat import PCB, NAMES, loads
from drain_study import profile, discharge, sweep, records, LED_MIN, LED_MAX
from lab import Bench
from meter import sample
from verified_pwm import Gate
from window_board import check
from window_layout import Layout
from window_copper import artwork, network
from window_install import assembly, inspect
from window_study import delay_limits

DIR = PCB.parent


def result(key):
    return json.loads((OUT/f"x-{key}.json").read_bytes())


class XBoard(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.geometry = artwork(PCB)
        cls.nets = {f"{k}.{i}": v for (k,i),v in check(OUT/"Drain.xml","drain").items()}

    def test_physical_netlist(self):
        pins, holes, copper = self.geometry
        self.assertEqual(self.nets, {k:v[0] for k,v in pins.items()})
        self.assertEqual(len(pins),203)
        self.assertEqual(Counter(round(2*r,2) for r in holes.values()),{.3:110,1.02:9,1.1:2})
        self.assertGreater(copper["VS","F.Cu"].distance(copper["VOUT","F.Cu"]),.1499)
        for name,p in Layout("drain").pads.items():
            np.testing.assert_allclose(p.pos,pins[name][1:3],atol=1e-5)
        self.assertEqual((DIR/"ports.csv").read_text(),(DIR.parent/"window/ports.csv").read_text())
        self.assertIn("Errors 0  Warnings 0",(OUT/"drain-erc.txt").read_text())
        for item in ("DRC violations","unconnected pads","Footprint errors"):
            self.assertIn("Found 0 "+item,(OUT/"drain-drc.txt").read_text())
        parts = {r["ref"]:r["part"] for r in records(DIR/"parts.csv")}
        self.assertEqual(len(parts),48)
        self.assertEqual(parts["C4"],"C0805C473J5RACTU")
        for k in range(3):
            self.assertEqual(parts[f"U{k+9}"],"AQY412S")
            self.assertEqual(parts[f"R{k+3}"],"CRCW120647R0FKEAHP")
            self.assertEqual(parts[f"R{k+6}"],"RC0603FR-07499RL")
            self.assertEqual(parts[f"R{k+9}"],"RC0603FR-0710KL")
            self.assertEqual([self.nets[f"U{k+9}.{i}"] for i in range(1,5)],
                             [f"A{k+1}",f"K{k+1}","GND",f"D{k+1}"])
        for suffix in ("F_Cu.gtl","B_Cu.gbl","In1_Cu.g1","In2_Cu.g2","F_Paste.gtp"):
            self.assertGreater((ROOT/"exports/cam/drain"/("Drain-"+suffix)).stat().st_size,500)

    def test_logic_from_exported_pins(self):
        # Evaluate the actual interconnect with the vendor pin functions.
        p = self.nets
        for allow,delay,latched,d1,d2,d3 in product((False,True),repeat=6):
            levels = dict(ALLOW=allow,DELAY=delay,D1=d1,D2=d2,D3=d3,V33=True,GND=False)
            def read(ref,pin):
                return levels[p[f"{ref}.{pin}"]]
            def drive(ref,pin,value):
                net = p[f"{ref}.{pin}"]
                self.assertNotIn(net,levels)
                levels[net]=value

            drive("U6",4,read("U6",1) or read("U6",2))
            for i,j in ((1,7),(3,5),(6,2)):
                drive("U12",j,read("U12",i))
            drive("U13",4,not all(read("U13",k) for k in (1,3,6)))
            drive("U14",7,read("U14",1) and read("U14",2))
            self.assertTrue(read("U15",2) and read("U15",7))
            fault = read("U15",6) and (latched or read("U15",1))
            drive("U15",3,not fault)
            drive("U14",3,read("U14",5) and read("U14",6))
            drive("U5",11,read("U5",12) and read("U5",13))
            expected = (allow or delay) and (latched or (delay and not (d1 and d2 and d3)))
            self.assertEqual(fault,expected)
            self.assertEqual(read("U7",5),(allow or delay) and not expected)
            self.assertEqual(read("U4",6),delay and not expected)
            for i,j in ((1,7),(3,5),(6,2)):
                self.assertEqual(read("U8",i),read("U7",5))
                self.assertTrue(p[f"U8.{j}"].startswith("K"))

    def test_copper_and_mount(self):
        cad,fit,z = result("cad"),result("fit"),result("impedance")
        for path,digest in (fit["assets"] | cad["hashes"]).items():
            self.assertEqual(hashlib.sha256((ROOT/path).read_bytes()).hexdigest(),digest)
        self.assertEqual(hashlib.sha256(PCB.read_bytes().replace(b"\r\n",b"\n")).hexdigest(),z["board_hash"])
        pos,ret,*_ = network(self.geometry,.04)
        np.testing.assert_allclose(pos,z["positive_ohm"],atol=1e-9)
        np.testing.assert_allclose(ret,z["negative_ohm"],atol=1e-9)
        self.assertLess(z["delta_mohm"],.1)
        self.assertEqual((fit["contacts"],fit["wires"]),(17,144))
        self.assertGreater(min(fit["lower_mm"],fit["exit_gap"][3]),.4)
        self.assertGreater(fit["rigid"][2],0)
        self.assertGreater(result("bias")["splice_stop_mm"],.4)
        a,art=assembly("drain")
        self.assertEqual(art["packages"],result("art")["packages"])
        self.assertFalse(inspect(a))
        shape=cq.importers.importStep(str(ROOT/"fabrication/drain/Drain.step")).val()
        self.assertTrue(shape.isValid())
        self.assertEqual(len(shape.Solids()),442)
        self.assertAlmostEqual(shape.Volume(),sum(s.Volume() for _,s,*_ in a.items),places=3)

    def test_voltage_and_timing(self):
        d=result("spice")
        circuit=(DIR/"drain.cir").read_bytes().replace(b"\r\n",b"\n")
        self.assertEqual(d["sha256"],hashlib.sha256(circuit).hexdigest())
        self.assertTrue(.005 <= LED_MIN < LED_MAX/3 < .010)
        self.assertLess(5.08*4/(46+4),.85)
        self.assertLess(d["closed_V"],.85)
        for n,ms in enumerate(d["crossings"],1):
            self.assertAlmostEqual(ms,discharge(n,564,7)[0],delta=.01)
            self.assertLess(ms,180)
        self.assertIsNone(discharge(1,564,10)[0])
        self.assertIsNone(discharge(0,564,1)[0])
        self.assertLess(d["turn_on_A"],1.43)
        self.assertLess(abs(d["fault_ms"]-delay_limits()["start_max_ms"]),.01)
        self.assertGreater(delay_limits()["start_min_ms"],4.875)
        for index in range(3):
            t=profile("slow",index)
            self.assertEqual(t.bleeders[index],52)
            self.assertEqual(t.bleeders.count(inf),2)
            g=Gate(t)
            for ms in range(0,200,10):
                g.command(ms,True,1500,0,False)
            self.assertTrue(g.delay and g.power)
            self.assertGreater(g.voltage,5)
            for ms in range(200,390,10):
                g.command(ms,False,1500,0,False)
            self.assertFalse(g.power)
            self.assertLess(g.rail(g.edge+180000),.5)

    def test_actual_protection_states(self):
        fresh=list(sweep())
        saved=records("x-loads.csv")
        self.assertEqual(len(fresh),3456)
        for a,b in zip(fresh,saved,strict=True):
            self.assertEqual((a[0],a[-1]),(b["mode"],b["state"]))
            self.assertAlmostEqual(a[13],float(b["pack_A"]),places=6)
        for key,n in (("stress",96),("steady",432),("startup",432),("initial33",416),
                      ("limited",432),("parked",432),("stuck",432)):
            self.assertEqual(sum(r[0]==key and r[-1]=="armed" for r in fresh),n)
        with self.assertRaises(ValueError):
            sample(7.4,1,2,(1,1,1),window=True,bleed=(0,0),opto=.02)

    def test_thermal_challenge(self):
        f=result("field")
        self.assertEqual((f["h"],4*f["nx"]*f["ny"]),(6,101592))
        self.assertEqual(len(loads()),len(NAMES))
        self.assertAlmostEqual(f["W"],sum(loads()))
        for t in records("x-heat.csv"):
            self.assertEqual(int(t["pass"]),int(t["case"]=="running"))
        maxima=[]
        for name in ("x-pulse-first.csv","x-pulse.csv"):
            r=records(name)
            maxima.append(max(float(t["max_pad_C"]) for t in r))
        self.assertGreater(maxima[0],70)
        self.assertLess(maxima[1],65)
        self.assertAlmostEqual(result("study")["peak_C"],maxima[1],delta=.1)

    def test_cut_and_reset(self):
        b=Bench()
        owner=object()
        b.command(owner,dict(op="supply",mode="drain"))
        r=b.r
        b.command(owner,dict(op="inspect",session=r.ctrl.session))
        b.command(owner,dict(op="arm"))
        for _ in range(18):
            r.step()
        g=r.gate
        self.assertTrue(g.power and g.q)
        self.assertFalse(g.state()["dark"])
        b.command(owner,dict(op="fault",name="contact"))
        self.assertTrue(g.drain_trip)
        self.assertFalse(g.power or g.q)
        b.command(owner,dict(op="fault",name="clear"))
        for _ in range(20):
            r.step()
        self.assertTrue(g.drain_trip)
        self.assertLess(g.voltage,.5)
        self.assertIsNone(g.drive)
        # The independent hardware has no feedback pin on the host.
        self.assertTrue(r.armed)
        b.command(owner,dict(op="stop"))
        for _ in range(12):
            r.step()
        self.assertFalse(g.drain_trip or g.power)

    def test_startup_fault(self):
        for kind in ("live","slow","fast"):
            g=Gate(profile(kind))
            g.contact_fault(True)
            for t in range(0,180,10):
                g.command(t,True,1500,0,False)
            self.assertTrue(g.drain_trip)
            self.assertEqual(g.accepted,0)
            self.assertFalse(g.power or g.q)
            self.assertLess(g.voltage,.5)

    def test_fixture_capture(self):
        import tempfile
        from pathlib import Path
        from contact_capture import HEADER, screen
        from bleed_capture import HEADER as analog, screen as ramp
        with tempfile.TemporaryDirectory() as temp:
            f=Path(temp)/"test.csv"
            t=np.arange(-1500,111002,2)
            req=(t>=0)&(t<100000)
            delay=(t>=20000)&req
            samples=np.column_stack((t,req,delay,np.ones_like(t),~delay,req&~delay,
                                     np.zeros((len(t),4),int)))
            def check_capture():
                np.savetxt(f,samples,fmt="%d",delimiter=",",header=",".join(HEADER),comments="")
                return screen(f,.5)["findings"]
            self.assertFalse(check_capture())
            samples[20000,-1]=1
            self.assertIn("unexpected RUN or PWM",check_capture())
            samples[20000,-1]=0
            samples[(t>=20000)&(t<20300),5]=1
            self.assertIn("late or premature trip",check_capture())
            samples[(t>=90000),4]=1
            self.assertIn("latch did not hold through REQ",check_capture())
            with self.assertRaises(ValueError):
                screen(ROOT/"bench/contact-template.csv",1)
            t=np.r_[np.arange(-1500,5500,5),np.arange(5500,351000,250)]
            v=5.06*np.clip((t-250)/3375,0,1)*np.exp(-np.maximum(t-128000,0)/26000)
            def capture(peak):
                values=np.column_stack((t,(t>=0)&(t<100000),(t>=0)&(t<128000),
                                        t*0+5.06,v,peak*((t>=250)&(t<3625))))
                np.savetxt(f,values,delimiter=",",header=",".join(analog),comments="")
                return ramp(f,1,5,5,drain=True)["findings"]
            self.assertFalse(capture(1.59))
            self.assertIn("switch current",capture(1.63))

    def test_replayed_units(self):
        a,b=records("x-missions.csv"),records("w-missions.csv")
        self.assertEqual(len(a),800)
        for x,y in zip(a,b,strict=True):
            for k in ("group","seed","beam","phase_us","ppm","servo_setting_V","bus_slack_us"):
                self.assertEqual(x[k],y[k])
        stats=result("study")["missions"]
        self.assertEqual((stats["passed"],stats["units"],stats["off"]),(704,320,96))
        self.assertLess(stats["median_J"],0)
        self.assertEqual(sum(int(r["pass"]) for r in a),704)
        self.assertTrue(all(r["power_end"]==r["torque_enabled_end"]=="0" for r in a))
