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
        from .battery_service import inputs as checks, plan, snap_fit
        service=read("service")
        bay=read("battery-service")
        parts=read("af-model")["parts"]
        self.assertEqual(bay["inputs"],checks())
        self.assertEqual(bay["steps"],plan(service,parts)["steps"])
        self.assertEqual(bay["steps"][0]["curves"],service["steps"][0]["curves"])
        self.assertEqual(len(bay["steps"]),9)
        r=bay["report"]
        self.assertGreater(r["skid_to_wheel_mm"],.8)
        self.assertEqual(r["snap"],snap_fit(parts))
        self.assertGreater(r["snap"]["min_gap_mm"],0.)
        for n in ("BAT1","BAT2"):
            actual,goal=r["bends"][n]
            self.assertGreater(actual,goal)
        self.assertLess(r["maxLengthError"],.002)
        # Rigid sweep identifies where the E-rings must spring open.
        self.assertEqual([(row[3],row[4]) for row in r["findings"] if row[-1] in ("crossing","overlap")],
                         [(f"Base/Retaining_clip_{i}",f"Base/Detent_pin_{i}") for i in (2,1)])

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
