"""Carrier placement, fail-open comparison and compact controller fault paths."""
import json
import unittest
import xml.etree.ElementTree as ET
from bridge_trials import API,Rig,READY,LOCK,EN,OE_ACTIVE,PENDING,EDGE,DRIVE,BRAKE,TIMER,OFF,trial
from deck import ELEC,FAB,OUT,read
from protocol import timed_frame,frame
from feedback import Receiver


class DriverCut(unittest.TestCase):
    def test_slow_decay(self):
        for d in range(-1023,1024):
            a,b=divmod(API.driver_ports(d),65536)
            self.assertEqual(a-b,d)
            self.assertEqual(max(a,b),1023 if d else 0)

    def test_idle_low_wrap_and_restart(self):
        with Rig() as rig:
            t=2**32-80000
            self.assertFalse(rig.event(t)&READY)
            self.assertFalse(rig.event(t+2100,TIMER,False)&LOCK)
            self.assertFalse(rig.event(t+250000)&READY)
            self.assertFalse(rig.event(t+499999)&READY)
            self.assertTrue(rig.event(t+500000)&READY)
            self.assertFalse(rig.event(t+500001,EDGE)&READY)
            self.assertFalse(rig.event(t+500002)&(LOCK|READY))
        with Rig() as fresh:
            self.assertFalse(fresh.event(12000)&READY)
            self.assertTrue(fresh.event(262000)&READY)

    def test_brake_and_drive_latch(self):
        for motion in (DRIVE,BRAKE):
            for interrupt in (EDGE,TIMER):
                with Rig() as rig:
                    rig.event(0)
                    self.assertTrue(rig.event(250000)&READY)
                    self.assertEqual(rig.event(250010,motion)&3,3 if motion==DRIVE else 1)
                    self.assertEqual(rig.event(250080,interrupt,interrupt==EDGE)&31,LOCK|PENDING)
                    rig.event(250090,OFF)
                    self.assertEqual(rig.event(250100),LOCK)
                    self.assertEqual(rig.event(900000,DRIVE),LOCK)
                    self.assertEqual(API.current_trip(rig.c.obj),6)

    def test_timed_command_and_stop(self):
        with Rig() as rig:
            c=rig.c
            c.use_three_series()
            c.transitions(10)
            c.use_recovery()
            rx=Receiver(c)
            for t in range(0,501,10):
                API.status_sensors(c.obj,t,t*3//20)
                rig.event(t*1000)
            def accept(t,s,q,m):
                rx.issue(t)
                return rx.receive(t+1,timed_frame(s,q,m,t),enabled=bool(rig.event(t*1000)&READY))
            self.assertTrue(accept(500,1,1,4))
            API.status_sensors(c.obj,520,78)
            self.assertTrue(accept(520,2,1,1))
            self.assertTrue(accept(530,2,2,2))
            self.assertEqual(rig.event(531100,DRIVE)&3,EN|OE_ACTIVE)
            self.assertTrue(rig.event(531900,EDGE)&LOCK)
            self.assertEqual(rig.event(532000),LOCK)
            self.assertTrue(rx.receive(534,frame(3,1,0),enabled=False))
            self.assertFalse(accept(540,3,2,1))
            self.assertEqual(rig.event(550000,DRIVE),LOCK)
            self.assertEqual(API.current_trip(c.obj),6)

    def test_pulse_during_i2c(self):
        self.assertEqual(trial("trip",700,500),(None,740,"edge"))
        self.assertEqual(trial("timer",700,500),(None,1500,"timer"))
        self.assertEqual(trial("blind",700,500),(None,None,None))
        report=json.loads((OUT/"aw-scope.json").read_text())
        cases={x["id"]:x for x in report["cases"]}
        self.assertEqual(cases["trip"]["early"],5940)
        self.assertEqual(cases["trip"]["old"],2700)
        self.assertEqual(cases["normal"]["cut"],0)
        self.assertEqual(cases["lost"]["cut"],924)
        self.assertLess(cases["late"]["early"],cases["late"]["cut"])

    def test_isolated_module(self):
        rows=read(OUT/"aw-bias.csv")
        for fault in ("intact","one_bias","both_bias","legacy_SLP_post","one_SLP_post"):
            v=[float(r["without_internal_V"]) for r in rows if r["path"]==fault]
            self.assertEqual(len(v),9)
            if fault in ("both_bias","legacy_SLP_post"):self.assertGreater(min(v),2.5)
            else:self.assertLess(max(v),.26)
        high=read(OUT/"aw-links.csv")[-1]
        self.assertGreater(float(high["input_drop_mV"]),120)
        self.assertEqual(float(high["joint_ohm"]),.01)

    def test_driver_stack(self):
        pins=read(OUT/"aw-pins.csv")
        self.assertEqual(len(pins),32)
        self.assertEqual(sum(bool(p["post_mm"]) for p in pins),22)
        self.assertEqual(sum(p["net"]=="open" for p in pins),6)
        self.assertEqual({p["connection"].split(" -> ")[-1] for p in pins if "OUT" in p["pin"]},
                         {m+"."+t for m in ("FR","RR","RL","FL") for t in "AB"})
        seats=read(OUT/"aw-seats.csv")
        self.assertEqual(len(seats),16)
        for p in seats:self.assertEqual(float(p["gap_mm"])+float(p["interference_mm3"]),0)
        forms=read(OUT/"aw-form.csv")
        self.assertEqual({p["empty_deck_ref"] for p in forms},{"X36","X41"})
        for r in forms:self.assertEqual(float(r["body_gap_mm"]),.85)
        assembly=ET.parse(OUT/"Deck.xml")
        board=(ELEC/"Deck.kicad_pcb").read_text()
        for ref in ("X36","X41","X55","X32","X37"):
            comp=assembly.find(f'.//comp[@ref="{ref}"]')
            properties={v.get("name") for v in comp.findall("property")}
            footprint=next(l for l in board.splitlines() if l.startswith(f'(footprint "AF:{ref}"'))
            for flag in ("exclude_from_bom","dnp"):
                self.assertEqual(flag in properties,ref in ("X36","X41","X55"))
                self.assertEqual(flag in footprint,flag in properties)
        buy={r["id"]:r for r in read(FAB/"buy.csv")}
        self.assertEqual(buy["AW01"]["quantity"],"22 cuts")
        self.assertEqual(buy["B34"]["quantity"],"2")


if __name__=="__main__":unittest.main()
