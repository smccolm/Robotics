"""AD. Prove selection, mass, contact, paired outcomes and lab data independently."""
import csv
from hashlib import sha256
import json
from math import nan,inf
import unittest
import cadquery as cq
import numpy as np
from design import ROOT,OUT
from mounted_report import rows
from saddle import grade,Level,fit,BUDGET
from buffered import drive
from lab import Bench,ASSETS


class Mounts(unittest.TestCase):
    def test_grade(self):
        self.assertEqual(grade([14.8]*4),0)
        for bad in ([],[15,15,15,nan],[15,inf,15,15],[16,14,14,16],[15,15,14,100]):
            self.assertRaises(ValueError,grade,bad)
        for i in range(-4,5):
            lev=Level(i)
            self.assertEqual(grade(np.array(lev.offsets)+14.8),i)
        self.assertEqual(grade([14.755,14.848,14.916,14.762]),-2)
        self.assertEqual(grade([14.85,14.825,14.825,14.85]),1)
        for c in (5,-6,True):
            self.assertRaises(ValueError,Level,c)

    def test_parts_and_contacts(self):
        path=ROOT/"fabrication/saddle"
        for name,key in json.loads((OUT/"ad-solid.json").read_bytes()).items():
            self.assertEqual(sha256((path/name).read_bytes()).hexdigest(),key)
        station=json.loads((OUT/"ad-station.json").read_bytes())
        full=path/"Mount.step"
        self.assertEqual(station["sha256"],sha256(full.read_bytes()).hexdigest())
        assembly=cq.importers.importStep(str(full)).val()
        self.assertTrue(assembly.isValid())
        self.assertEqual(len(assembly.Solids()),25)
        self.assertEqual(station["solids"],25)
        np.testing.assert_allclose(station["min_mm"],[.30,.45,.20],atol=1e-6)
        driver=rows("ad-driver")
        self.assertEqual(len(driver),9)
        for r in driver:
            self.assertEqual(float(r["angle_deg"]),min(5,float(r["withdraw_mm"]))*720)
            self.assertAlmostEqual(float(r["pilot_gap_mm"]),.010)
            for k in ("post_mm3","cap_mm3","pilot_mm3"):
                self.assertLess(float(r[k]),1e-6)
        with (path/"grades.csv").open() as f:
            grades=list(csv.DictReader(f))
        self.assertEqual(len(grades),9)
        for i,row in enumerate(grades):
            self.assertAlmostEqual(float(row["shoe_mm"])-.95,float(row["pocket_mm"])-.205)
            self.assertLess(float(row["extra_g"]),1000*BUDGET)
            for kind in (1,2):
                shape=cq.importers.importStep(str(path/f"AD0{kind}-G{i}.step")).val()
                self.assertEqual(len(shape.Solids()),1)
                self.assertTrue(shape.isValid())
                if kind==2:
                    self.assertAlmostEqual(shape.BoundingBox().zlen,float(row["shoe_mm"]),5)
                else:
                    for x in (73,96):
                        for y in (-14.5,14.5):
                            self.assertFalse(shape.isInside((x,y,29)))
                            self.assertTrue(shape.isInside((x+2,y,29)))
        seat=rows("ad-seat")
        self.assertEqual(len(seat),90)
        self.assertEqual(sum(int(r["intended"]) for r in seat),45)
        for r in seat:
            self.assertLess(float(r["overlap_mm3"]),1e-6)
            self.assertEqual(float(r["clearance_mm"])<1e-5,r["intended"]=="1")
        self.assertEqual(len(rows("ad-jackets")),144)
        for key in ("ad-jackets","ad-adjacent"):
            self.assertGreater(min(float(r["lower_mm"]) for r in rows(key)),.40)

    def test_fea(self):
        fe=rows("ad-fea")
        self.assertEqual(len(fe),108)
        for r in fe:
            self.assertLess(float(r["residual_N"]),1e-6)
            self.assertGreater(float(r["strain_min_pct"]),0.)
            if not float(r["stop_N"]):
                self.assertGreater(float(r["total_N"]),34.)
        for k in (0,4,8):
            check=[float(r["deflect_mm"]) for r in fe if int(r["grade"])==k and
                   float(r["stop_N"]) and int(r["cfd_kPa"])==415]
            self.assertEqual(len(check),3)
            self.assertLess(abs(check[-1]-check[-2]),.02)

    def test_live(self):
        b=Bench()
        s=object()
        b.command(s,dict(op="supply",mode="levelled"))
        self.assertTrue(b.levelled and b.mobile)
        for rig in (b.r,):
            level=rig.drive.level
            self.assertEqual(level.code,-2)
            for j,w in enumerate(("FL","FR","RL","RR")):
                self.assertAlmostEqual(rig.m.body(w).pos[2]*1000,level.offsets[j],6)
                self.assertAlmostEqual(rig.m.body("AD_"+w).mass[0],level.kg)
            for _ in range(24):rig.step()
            self.assertGreater(rig.plate_forces.sum(axis=1).mean(),12.)
        b.command(s,dict(op="supply",mode="mobile"))
        self.assertTrue(b.mobile)
        self.assertFalse(b.levelled)
        self.assertIsNone(b.r.drive.level)
        for name in ("/saddle.js","/ad/AD01-G2.step","/ad/AD02-G6.step","/ad/kit.csv","/ad-view.json"):
            self.assertTrue(ASSETS[name].is_file())

    def test_paired(self):
        a=rows("ad-paired")
        self.assertEqual(len(a),640)
        old={r["seed"]:r for r in a if r["variant"]=="AC"}
        now={r["seed"]:r for r in a if r["variant"]=="fit"}
        self.assertEqual(len(now),320)
        self.assertEqual(set(old),set(now))
        for r in rows("ab-check"):
            s=r["seed"]
            for k in ("strafe_m","forward_m","turn_rad","pass"):
                self.assertEqual(old[s][k],r[k])
            self.assertEqual(now[s]["pass"],"1")
            level,_,ok=fit(drive(int(s),"o-trial").wheels,int(s))
            self.assertTrue(ok)
            self.assertEqual(level.code,float(now[s]["code"]))
        self.assertEqual(sum(r["pass"]=="0" for r in old.values()),3)

    def test_force_resolution(self):
        cases=rows("ad-refine")
        self.assertEqual(len(cases),45)
        for dt in (1.,.5,.25):
            bad=[r for r in cases if float(r["step_ms"])==dt and r["variant"]=="inverse"]
            self.assertEqual(sum(r["pass"]=="0" for r in bad),3)
            for variant in ("fit","stress"):
                trial=[r for r in cases if float(r["step_ms"])==dt and r["variant"]==variant]
                self.assertEqual(sum(r["pass"]=="1" for r in trial),3)
        summary=json.loads((OUT/"ad-view.json").read_bytes())
        self.assertAlmostEqual(summary["trace"][-1][2],summary["after"])
        self.assertEqual(summary["ac"],0.)
        self.assertGreater(summary["ad"],700.)

    def test_missions(self):
        plan=rows("ad-plan")
        self.assertEqual(len(plan),800)
        intended=[r for r in plan if r["group"] in ("broad","narrow","slow","fast")]
        failed=[r for r in plan if r not in intended]
        self.assertEqual(len(failed),96)
        self.assertTrue(all(r["latched"]=="1" and r["power_end"]=="0" for r in failed))
        other=rows("ad-new")
        self.assertEqual(len(other),640)
        self.assertFalse(set(r["seed"] for r in other)&set(r["seed"] for r in plan+rows("ad-paired")))
        for r in intended+other:
            self.assertEqual(float(r["fit_ok"]),1.)
            self.assertEqual(float(r["stand_contact"]),0.)
            self.assertEqual(r["pass"],"1")
        self.assertTrue(all(r["shortage"]=="0" and r["optics"]==r["fit"]=="1" for r in rows("ad-lot")))
        self.assertTrue(any(float(r["overlap_ms"])==0 for r in other))
        baseline={r["seed"]:r["strafe_m"] for r in other if r["variant"]=="fit"}
        reaction=rows("ad-reaction")
        self.assertEqual(len(reaction),320)
        for r in reaction:
            self.assertEqual(baseline[r["seed"]],r["strafe_m"])
            self.assertLess(float(r["stop_N"]),125)
        cuts=rows("ad-cuts")
        self.assertEqual(len(cuts),960)
        self.assertTrue(all(float(r["first_25mm_ms"])<0 for r in cuts))

    def test_after_seating(self):
        from saddle_recheck import adjust
        primary={(r["seed"],r["variant"]):r for r in rows("ad-new")}
        seen={}
        for r in rows("ad-recheck"):
            key=(r["seed"],r["source"])
            source=primary[key]
            self.assertEqual(float(source["code"]),int(r["code"]))
            for metric in ("pass","strafe_m","overlap_ms","stand_gap_mm","peak_N"):
                self.assertEqual(float(source[metric]),float(r["before_"+metric]))
            seen.setdefault(key,[]).append(r)
        self.assertEqual(set(seen),set(primary))
        for (seed,source),records in seen.items():
            meta,choices=adjust(drive(int(seed),"o-trial").wheels,int(seed),source)
            kinds=[k for k,_ in choices] or ["unchanged"]
            self.assertEqual(sorted(kinds),sorted(r["type"] for r in records))
            for r in records:
                self.assertAlmostEqual(float(r["gauge_mm"]),meta[4])
                self.assertEqual(int(r["correction"]),meta[5])
                self.assertEqual(int(r["final_code"]),meta[6])
                self.assertLessEqual(abs(meta[6]),4)
                if r["type"]=="unchanged":
                    self.assertEqual(r["before_overlap_ms"],r["after_overlap_ms"])
        trouble=seen[("1930046","stress")]
        self.assertEqual({r["type"] for r in trouble},{"fixed","reseat"})
        for r in trouble:
            self.assertEqual(float(r["before_overlap_ms"]),0.)
            self.assertGreater(float(r["gauge_mm"]),.020)
            self.assertEqual(int(r["final_code"]),0)
            self.assertGreater(float(r["after_overlap_ms"]),700.)
        sweep=rows("ad-gauge")
        self.assertEqual(len(sweep),10)
        for r in sweep:
            selected=[]
            count=0
            for (_,source),data in seen.items():
                if r["source"]!=source:
                    continue
                use=(r["rule"]!="original" and len(data)==2 and
                     (r["rule"]=="half" or abs(float(data[0]["gauge_mm"]))>.020))
                count+=use
                if use:
                    hit,=[v for v in data if v["type"]==r["type"]]
                    selected.append([float(hit["after_"+k]) for k in ("overlap_ms","pass")])
                else:
                    selected.append([float(data[0]["before_"+k]) for k in ("overlap_ms","pass")])
            time,passed=np.array(selected).T
            self.assertEqual(count,int(r["changed"]))
            self.assertEqual(len(time),320)
            self.assertAlmostEqual(time.mean(),float(r["mean_four_ms"]))
            self.assertEqual(time.min(),float(r["min_four_ms"]))
            self.assertEqual(int(r["pass"]),passed.sum())
            self.assertEqual(passed.sum(),320)
            if r["rule"]=="guard":
                self.assertGreater(time.min(),0.)
