"""Compact power entry geometry, installed contacts and adverse insertion cases."""
import hashlib
import json
import unittest

import cadquery as cq
from compact_audit import FAB, OUT, read, route_hash
from compact_bus import lead
from lab import ASSETS
import power_entry as pe
import power_fit as pf
from power_form import GO, PITCH


class PowerEntry(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.study=json.loads((OUT/"ba-entry.json").read_bytes())
        cls.audit=json.loads((OUT/"az-check.json").read_bytes())

    def test_revisions(self):
        record=self.study
        self.assertEqual(record["routes"],route_hash())
        self.assertEqual(record["step"],self.audit["step"])
        payload=(OUT/"ba-tools.json").read_bytes().replace(b"\r\n",b"\n")
        self.assertEqual(record["tools"],hashlib.sha256(payload).hexdigest())
        for mesh in json.loads(payload).values():
            self.assertTrue(all(len(v)==3 for v in mesh["v"]))
            self.assertLess(max(mesh["t"]),len(mesh["v"]))
            self.assertEqual(len(mesh["t"])%3,0)
        for k in ("power_entry.js","ba-entry.json","ba-tools.json","compact/PowerEntry.md",
                  "compact/power-entry.csv","compact/BA04.step","compact/BA04.stl","studio/powerBA.png"):
            self.assertTrue(ASSETS["/"+k].is_file(),k)

    def test_belden(self):
        rows={r["id"]:r for r in read(FAB/"power-entry.csv")}
        self.assertEqual(set(rows),{"BAT1","BAT2","AA2.1","AA2.2"})
        self.assertEqual({k for k,r in rows.items() if float(r["former_radius_mm"])-float(r["jacket_r_mm"])<pe.MIN_INNER},
                         {"BAT1","AA2.1","AA2.2"})
        harness={w["name"]:w for w in json.loads((OUT/"af-wires.json").read_bytes())}
        for k,blank in zip(("BAT1","BAT2","AA2.1","AA2.2"),(105,115,35,35)):
            w=harness[k]
            self.assertAlmostEqual(w["bend"]-w["r"],6.5,places=4)
            self.assertGreater(w["bend"]-w["r"],pe.MIN_INNER)
            self.assertEqual(int(rows[k]["rough_blank_mm"]),blank)
            self.assertEqual(lead(20,w["mm"]),lead(20,(blank-11)/1.05))
            if k.startswith("AA"):
                self.assertAlmostEqual(float(rows[k]["finished_mm"]),30.75)
                self.assertAlmostEqual(float(rows[k]["remote_strip_mm"]),pe.STRIP)

    def test_path_to_board(self):
        for i,net in enumerate(("VS","GND"),1):
            name=f"AA2.{i}"
            w=self.audit["wires"][name]
            self.assertEqual(w["net"],net)
            self.assertEqual(w["to_parts"],[f"AZ_{name}_B",f"Servo/BA_bar_{i}",f"Servo/AA01_J3_post_{i}_1",
                                            f"Servo/BA_joint_{i}",f"Servo/AA01_land_J3.{i}_1"])
            core=pe.strand(pe.YS[i-1])
            for body in (pe.busbar(pe.YS[i-1]),pe.yoke(pe.YS[i-1])):
                self.assertLess(core.distance(body),1.e-6)
                self.assertLess(abs(core.intersect(body).Volume()),1.e-6)

    def test_driver_and_clamp(self):
        frames=self.study["positions"]
        self.assertEqual(len(frames),1001)
        for index,f in enumerate(frames):
            self.assertEqual(f,pf.pose(index*.1))
            tools=sum(int(w["driver"]) for w in f["wires"])+int(f["transfer"] is not None)
            self.assertEqual(tools,int(22<=f["t"]<=72))
            for w in f["wires"]:
                self.assertAlmostEqual(w["gap"],pe.OPEN+w["turn"]*pe.PITCH/360,places=6)
                if 0<w["gap"]<pe.OPEN:
                    self.assertTrue(w["driver"])
                    self.assertEqual(w["lift"],0)
                if f["deck"]>-pf.LIFT:
                    self.assertEqual(w["gap"],0)
                    self.assertFalse(w["driver"])
            if f["solder"]:self.assertEqual(f["deck"],0)
        self.assertEqual(self.study["geometry"]["max_common_mm3"],0)
        self.assertGreaterEqual(self.study["geometry"]["clash_checks"],538)
        for row in read(OUT/"ba-jaws.csv"):
            self.assertGreaterEqual(min(float(row[k]) for k in ("bottom_mm","top_mm")),0)
            if float(row["travel"])==1:
                self.assertEqual(float(row["screw_deg"]),-450)
                self.assertEqual(float(row["bottom_mm"])+float(row["top_mm"]),0)

    def test_gauge_transfer(self):
        trials=read(OUT/"ba-alignment.csv")
        self.assertEqual(len(trials),540)
        self.assertTrue(any(int(t["previous_1_20_clear"]) and not int(t["transfer_clear"]) for t in trials))
        accepted=[t for t in trials if int(t["gauge_clear"])]
        self.assertEqual(len(accepted),self.study["alignment"]["screened"])
        self.assertTrue(any(float(t["hole_mm"])==1.30 and float(t["offset_mm"])==0 and
                            float(t["pitch_error_mm"])==0 and float(t["tilt_deg"])==0 for t in accepted))
        self.assertTrue(all(int(t["transfer_clear"]) and int(t["clear"]) for t in accepted))
        g=cq.importers.importStep(str(FAB/"BA04.step")).val()
        self.assertTrue(g.isValid())
        self.assertAlmostEqual(g.Volume(),self.study["gauge"]["volume_mm3"],places=3)
        for y in (14.,14.+PITCH):
            pin=pe.vertical(pe.CORE,17.,y,1.08,3.80)
            self.assertAlmostEqual(pin.distance(g),GO/2-pe.CORE,places=5)
            self.assertGreater(pin.translate((0,.15,0)).intersect(g).Volume(),.001)

    def test_entire_harness(self):
        from wire_solids import summary
        installed=json.loads((OUT/"af-installed.json").read_bytes())
        proof=json.loads((OUT/"ba-solids.json").read_bytes())
        self.assertEqual(proof,summary(self.audit,installed["items"]))
        self.assertEqual(proof["step"],installed["step"])
        self.assertEqual(len(proof["counts"]),72)
        self.assertGreater(proof["lead_pairs"],10)
        self.assertGreater(proof["measured"],2000)
        self.assertGreater(proof["pairs"],160000)
        self.assertEqual(sum(proof["counts"].values()),proof["measured"]+proof["lead_pairs"])
        for path in ("/ba-solids.csv","/ba-solids.json"):
            self.assertTrue(ASSETS[path].is_file())
        for r in read(OUT/"ba-solids.csv"):
            if r["other"].startswith("Leads/"):
                self.assertGreater(float(r["gap_mm"]),0)
                self.assertEqual(float(r["common_mm3"]),0)

    def test_closest_jackets(self):
        from math import dist
        from wire_spacing import nearest
        study=json.loads((OUT/"ba-spacing.json").read_bytes())
        self.assertEqual(study["step"],self.audit["step"])
        self.assertEqual(study["source"],self.audit["source"])
        near=study["nearest"]
        self.assertEqual(set(near),set(self.audit["wires"]))
        self.assertEqual(study["pairs"],72*71//2)
        for k,v in near.items():
            self.assertNotEqual(k,v["other"])
            self.assertAlmostEqual(v["gap_mm"],dist(v["a"],v["b"]),places=6)
            self.assertGreater(v["gap_mm"],.05)
        for p in ("P2A","Q2A"):
            self.assertGreater(near[p]["gap_mm"],.11)
        self.assertAlmostEqual(near["AA2.1"]["gap_mm"],1.86)
        # Compare the pruning logic against an exhaustive set on a small layout.
        trial={str(i):pe.vertical(.2,x,y,0,2) for i,(x,y) in enumerate(((0,0),(4,0),(3,2),(1,1),(4,4)))}
        best=nearest(trial)["nearest"]
        for n,s in trial.items():
            self.assertAlmostEqual(best[n]["gap_mm"],min(s.distance(t) for t in trial.values() if t is not s),places=6)

    def test_midspan_fault_detection(self):
        from wire_solids import compare
        from contextlib import redirect_stdout
        import io
        wire=pe.axial(.08,-16.,16.,0.,1.)
        test={"A":{"group":"test"},"B":{"group":"test"}}
        # Cross the middle far from both ends. Reject even an almost tangential
        # contact whose overlap volume falls below the general CAD threshold.
        for depth in (.0001,0.,-.003):
            other=cq.Solid.makeCylinder(.08,20.,(0.,-10.,1.16-depth),(0,1,0))
            with redirect_stdout(io.StringIO()):
                rows,bad=compare({"Leads/A":wire,"Leads/B":other},test,factory=())
            if depth<0:
                self.assertFalse(bad)
            else:
                self.assertEqual(len(bad),1)
                self.assertLess(bad[0][3],1.e-5)
                self.assertEqual(rows,bad)

    def test_seat_and_bridge(self):
        result=self.study["seat"]
        self.assertLess(result["blocked_at_mm"],result["approach_mm"])
        self.assertGreater(result["overlap_mm3"],1)
        self.assertGreater(result["driver_pairs"],0)
        self.assertGreater(result["tool_above_mm"],0)
        table=read(OUT/"ba-seat.csv")
        self.assertEqual([float(r["clearance_mm"]) for r in table if r["moving"].startswith("tail")],[.17,.17])
        self.assertTrue(all(float(r["clearance_mm"])>0 or "_film_" in r["moving"] for r in table))
