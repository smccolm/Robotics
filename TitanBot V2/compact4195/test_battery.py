"""Current-model checks at the Y22 terminals, upstream of the INA260."""
from collections import Counter
import csv
import unittest
from statistics import mean
from .battery import DT, PACK, inputs, packaging, scan, sag_sweep
from .viewer_release import FAB, read


class Battery(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data=read("battery")

    def test_fit_and_artifacts(self):
        self.assertEqual(inputs(),self.data["inputs"])
        fit=packaging()
        self.assertEqual(fit,self.data["packaging"])
        self.assertEqual(fit["extent"],[58,72,21])
        self.assertEqual(fit["sku"],"3s1pmj1")
        self.assertLess(max(fit["lead_mm"])+6,80)
        self.assertEqual(fit["minimum_Ah"],3.35)

    def test_install(self):
        from .battery_service import inputs as checks, plan, rotation_bounds, gate_build, print_check, HERE
        service=read("service")
        bay=read("battery-service")
        parts=read("af-model")["parts"]
        self.assertEqual(bay["inputs"],checks())
        self.assertEqual(bay["steps"],plan(service,parts)["steps"])
        self.assertEqual(bay["steps"][0]["curves"],service["steps"][0]["curves"])
        self.assertEqual(len(bay["steps"]),9)
        r=bay["report"]
        self.assertEqual(r["wheel"],rotation_bounds(parts,bay["steps"]))
        self.assertGreaterEqual(r["wheel"]["minimum_mm"],3)
        for wheel in ("FL","FR","RL","RR"):
            self.assertEqual(r["wheel"]["solids"][wheel],50)
            for item in ("pack","gates","hatch","screws","BAT"):
                self.assertGreaterEqual(r["wheel"]["bounds"][wheel][item]["mm"],3)
        self.assertEqual(bay["bench"],gate_build(parts))
        self.assertEqual(bay["bench"]["engagement"]/bay["pitch"],10)
        self.assertEqual([next(iter(s["move"])) for s in bay["bench"]["steps"]],
                         ["crown","sideNuts","endNuts","keel","mount"])
        self.assertEqual(r["fit"],dict(solids=40,checkedPairs=779,matedGauges=1,
                                      hatch_mm=[85,77,3],crown_mm=[3,49,2.5]))
        self.assertEqual(r["gate"],print_check(HERE/"cad/Y12.stl"))
        self.assertEqual(len(bay["fasteners"]),4)
        self.assertEqual(bay["engagement"]/bay["pitch"],12)
        for i,s in enumerate(bay["steps"]):
            self.assertEqual(s["move"],service["steps"][i]["move"])
        self.assertEqual(bay["steps"][6]["move"],{"hatch":[0,0,-90],"pack":[0,0,-90]})
        self.assertEqual(bay["steps"][7]["move"],{"hatch":[0,-112,0],"pack":[0,-112,0]})
        self.assertFalse(any(p[0].startswith(("Base/Detent_pin","Base/Retaining_clip","Base/Quick_keeper",
                                             "Base/End_stop","Bay/Y11_Skid","Bay/Y12_Guide")) for p in parts))
        for n in ("BAT1","BAT2"):
            actual,goal=r["bends"][n]
            self.assertGreater(actual,goal)
        self.assertLess(r["maxLengthError"],.002)
        self.assertFalse([row for row in r["findings"] if row[-1] in ("crossing","overlap")])

    def test_gate_and_nut_fit(self):
        import cadquery as cq
        from .battery_cad import HERE, STATIONS, FRAME_MOUNTS, FORK_HEADS, fasteners, socket_screw, bounds
        load=lambda key:cq.importers.importStep(str(HERE/"cad"/(key+".step"))).val()
        gate,door,keel=map(load,("Y12","Y11","Y01"))
        self.assertTrue(gate.isValid() and len(gate.Solids())==1)
        nut,insert,screw=fasteners()
        self.assertEqual(bounds(door)[3:].round(3).tolist(),[85,77,3])
        self.assertEqual(set(STATIONS),{(x,y) for x in (-36,36) for y in (-22,22)})
        for x,y in FORK_HEADS:
            gauge=cq.Solid.makeCylinder(2.59,5,(x,y,-4))
            self.assertAlmostEqual(door.distance(gauge),.01,places=3)
        short=socket_screw(8,0)
        for x,y in (*STATIONS,*FRAME_MOUNTS):
            shift=(x,y,0)
            fastener=(screw if (x,y) in STATIONS else short).translate(shift)
            seat=door if (x,y) in STATIONS else keel
            self.assertAlmostEqual(seat.distance(fastener),0,places=3)
            # The frame locates the hex with 0.15 mm across each flat.
            hexnut=nut.translate(shift)
            self.assertAlmostEqual(gate.distance(hexnut),.15,places=3)
            self.assertAlmostEqual(keel.distance(hexnut),0,places=3)
            self.assertAlmostEqual(gate.distance(fastener),.45,places=3)
            for obj in (hexnut,insert.translate(shift),fastener):
                for fixed in (gate,door,keel):
                    self.assertLess(obj.intersect(fixed).Volume(),1e-6)
            # Positive controls. The shoulder closes off the top and the
            # keel blocks escape downward. The nut cannot turn 30 degrees.
            self.assertGreater(hexnut.translate((0,0,-1)).intersect(keel).Volume(),1)
            self.assertGreater(hexnut.translate((0,0,1)).intersect(gate).Volume(),1)
            self.assertGreater(hexnut.rotate(shift,(x,y,1),30).intersect(gate).Volume(),.1)

    def test_retained_heads(self):
        # Check the whole vertical withdrawal against the installed head
        # envelopes, including fasteners outside the battery STEP.
        import cadquery as cq
        from .battery_cad import HERE
        door=cq.importers.importStep(str(HERE/"cad/Y11.step")).val()
        counts=Counter()
        for name,_,_,_,_,lo,step,*_ in read("af-model")["parts"]:
            family=name.split("_")[0]
            minimum={"Base/M2x8":.70,"Base/M3x8":.99,"Bay/Y06":.80}.get(family)
            if not minimum or lo[2]>=0:continue
            dx,dy=[d*65535 for d in step[:2]]
            x,y=lo[0]+dx/2,lo[1]+dy/2
            if abs(x)>45 or abs(y)>43:continue
            head=cq.Solid.makeCylinder(max(dx,dy)/2,3,(x,y,-3))
            self.assertGreaterEqual(door.distance(head),minimum-.002,name)
            counts[family]+=1
        self.assertEqual(counts,{"Base/M2x8":4,"Base/M3x8":4,"Bay/Y06":4})

    def test_side_hatch_stiffness(self):
        from .hatch_fea import inputs as fea_inputs
        fea=read("hatch")
        self.assertEqual(fea["inputs"],fea_inputs())
        self.assertGreater(fea["deflection_reduction_pct"],60)
        self.assertGreater(fea["stiffness_gain_pct"],9)
        for name in ("end_reference","side"):
            data=fea[name]
            self.assertEqual(len(data["mesh"]),3)
            self.assertLess(max(data["relative_change"].values()),.01)

    def test_assembled_step(self):
        from .battery_service import installed_fit
        self.assertEqual(read("battery-service")["report"]["fit"],installed_fit())

    def test_duty(self):
        with (FAB/"battery-duty.csv").open() as f:
            duty=list(csv.DictReader(f))
        self.assertEqual(len(duty),1008)
        self.assertEqual({r["trip"] for r in duty},{"armed"})
        amps=max(float(r["pack_A"]) for r in duty)
        self.assertAlmostEqual(self.data["screen"]["design_max_A"],amps)
        self.assertLess(amps,3.9)
        self.assertGreater(min(float(r["bus_V"]) for r in duty),10.3)
        self.assertGreater(self.data["packaging"]["continuous_A"],2*amps)

    def test_course(self):
        frames=read("compact-demo")["frames"]
        course=self.data["scenarios"]["course"]
        self.assertEqual(len(frames)-1,len(course["values"]))
        self.assertEqual(frames[-1]["ms"]-frames[0]["ms"],round(course["stats"]["seconds"]*1000))
        for r,f in zip(course["values"],frames[1:],strict=True):
            self.assertEqual(r[1:], [round(f["supply"][k],6) for k in self.data["fields"]])
            self.assertEqual(course["phases"][r[0]],f["phase"])
        self.assertEqual(frames[course["stats"]["peak_tick"]+1]["phase"],"Strafe")

    def test_traces(self):
        scenarios=self.data["scenarios"]
        with (FAB/"battery-traces.csv").open() as f:
            counts=Counter(r["profile"] for r in csv.DictReader(f))
        for name,p in scenarios.items():
            stats=p["stats"]
            power=[r[1] for r in p["values"]]
            self.assertEqual(counts[name],len(power))
            self.assertAlmostEqual(stats["peak_W"],max(power),5)
            self.assertAlmostEqual(stats["avg_W"],mean(power),5)
            self.assertAlmostEqual(stats["Wh"],sum(power)*DT/3600,6)
            self.assertAlmostEqual(stats["peak_100ms_W"],
                max(mean(power[t:t+10]) for t in range(len(power)-9)),5)
            r=stats["at_peak"].get("pack_mOhm",150)*.001 if p["endurance"] is None else PACK
            for _,watts,i,terminal,bus,e,*_ in p["values"]:
                self.assertAlmostEqual(watts,i*terminal,delta=.00001)
                self.assertAlmostEqual(e-terminal,i*r,delta=.000002)
                self.assertGreater(terminal,bus)
                self.assertGreater(bus,10.15)
            if p["endurance"] is not None:
                self.assertLess(stats["avg_W"]*p["endurance"]["hours"],36.18)
        self.assertGreater(scenarios["mixed"]["stats"]["peak_W"],scenarios["course"]["stats"]["peak_W"])
        self.assertLess(scenarios["idle"]["stats"]["avg_W"],scenarios["watch"]["stats"]["avg_W"])

    def test_guard_and_peak(self):
        cases=scan()
        self.assertEqual(len(cases),1440)
        self.assertEqual(Counter(r["trip"] for r in cases[::4]),dict(armed=174,supply=182,overcurrent=4))
        extra=sag_sweep()
        self.assertEqual(extra,self.data["sag"])
        for resistance,first in ((100,11.225),(150,11.425),(200,11.6),(250,11.8)):
            self.assertEqual(min(r["ocv_V"] for r in extra if r["pack_mOhm"]==resistance and r["trip"]=="armed"),first)
        ok=[x for x in cases if x["accepted"]]+[x for x in extra if x["trip"]=="armed"]
        highest=max(ok,key=lambda x:x["terminal_W"])
        self.assertEqual(self.data["screen"]["accepted"],highest)
        self.assertEqual(self.data["scenarios"]["peak"]["stats"]["peak_W"],highest["terminal_W"])
        self.assertAlmostEqual(highest["terminal_W"],48.003,3)
        self.assertAlmostEqual(self.data["screen"]["rejected"]["terminal_W"],49.595,3)
        self.assertIsNone(self.data["scenarios"]["peak"]["endurance"])
        self.assertTrue(all(x["pack_A"]<4.401 for x in ok))
