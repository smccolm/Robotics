"""Independent AV geometry, PCB, control and returned data tests."""
import json
import math
import unittest
from deck import OUT,ROOT,FAB,layout,read
from imu_trials import Fixture,G,M,run,CASES
from compact_controls import inspect_stl


class MotionBus(unittest.TestCase):
    def poll(self,f,at=100,**values):
        f.inject(**values)
        f.tick(at-20)
        f.tick(at)
        return f.packet(at+10)

    def test_configuration_and_decode(self):
        with Fixture() as f:
            self.assertEqual([(a,reg,payload) for _,a,w,reg,_,_,payload in f.log if w=="W"],
                [(G,18,"44"),(G,17,"30"),(M,34,"03"),(M,32,"74"),(M,33,"00"),
                 (M,35,"0c"),(M,36,"40"),(M,34,"00")])
            self.assertFalse(self.poll(f,50)["gyro_ok"])
            d=self.poll(f,gz=-24901,x=-619,y=17103)
            self.assertEqual((d["gyro_ok"],d["mag_ok"],d["gz_raw"],d["mag_xy"]),(1,1,-24901,[-619,17103]))
            self.assertEqual(d["sensor_ms"],100)
            self.assertEqual([(a,r,n) for t,a,_,r,n,*_ in f.log if t==100],[(G,30,1),(G,34,6),(M,167,7)])
            self.assertFalse(f.packet(161)["mag_ok"])
            self.assertTrue(f.packet(160)["gyro_ok"])
            f.tick(180)
            self.assertFalse(f.packet(190)["gyro_ok"])

    def test_identity_and_each_failed_write(self):
        with Fixture() as f:
            writes=[(a,r,int(data,16)) for ts,a,op,r,_,_,data in f.log if op=="W"]
        for a in (G,M):
            with Fixture(**({"mid":0x3c} if a==M else {"gid":0x6a})) as f:
                self.assertFalse(any(k==a and op=="W" for _,k,op,*_ in f.log))
                self.poll(f,50)
                d=self.poll(f)
                self.assertEqual((d["mag_ok"],d["gyro_ok"]),(int(a!=M),int(a!=G)))
        for fail in writes:
            with Fixture(fail=fail) as f:
                self.poll(f,50)
                d=self.poll(f)
                self.assertEqual((d["mag_ok"],d["gyro_ok"]),(int(fail[0]!=M),int(fail[0]!=G)))

    def test_short_transfers_and_resynchronization(self):
        for a,reg,total in ((G,17,2),(M,160,5),(G,30,1),(G,34,6),(M,167,7)):
            for length in range(total):
                with self.subTest(address=a,reg=reg,got=length),Fixture() as f:
                    self.poll(f,50)
                    f.short=(a,reg,length)
                    bad=self.poll(f,100)
                    f.short=None
                    first=self.poll(f,150)
                    second=self.poll(f,200)
                    for d in (bad,first):
                        self.assertEqual((d["mag_ok"],d["gyro_ok"]),(int(a!=M),int(a!=G)))
                    self.assertEqual((second["mag_ok"],second["gyro_ok"]),(1,1))

    def test_status_range_and_rollover(self):
        with Fixture() as f:
            # Establish the 50 ms cadence before crossing the wrap. An
            # unverified sample after a long gap must invalidate both axes.
            f.tick(2**32-70)
            missed=f.packet(2**32-60)
            self.assertEqual((missed["mag_ok"],missed["gyro_ok"]),(0,0))
            flushed=self.poll(f,2**32-20)
            self.assertEqual((flushed["mag_ok"],flushed["gyro_ok"]),(0,0))
            d=self.poll(f,30)
            self.assertEqual((d["mag_ok"],d["gyro_ok"]),(1,1))
            for j,flags in enumerate((dict(mag=0),dict(mag=0x8f),dict(mag=0x18),dict(x=-27368),
                                      dict(y=27368),dict(z=32767),dict(gyro=0),dict(gz=-28571))):
                d=self.poll(f,80+50*j,**flags)
                self.assertEqual((d["mag_ok"],d["gyro_ok"]),(int(j>=6),int(j<6)))
                if j<6:self.assertEqual(d["mag_xy"],[0,0])
                else:self.assertEqual(d["gz_raw"],0)

    def test_lab_traces(self):
        report=json.loads((OUT/"av-sensors.json").read_bytes())
        self.assertEqual([r["id"] for r in report["cases"]],list(CASES))
        traces={}
        for r in report["cases"]:
            samples,events=run(r["id"])
            self.assertEqual(samples,r["points"])
            self.assertLessEqual(r["maxClocks"],207)
            traces[r["id"]]={row[0]:row[2:] for row in samples}
        self.assertIsNone(traces["wrong"][410][1])
        self.assertIsNone(traces["reset"][510][0])
        self.assertIsNone(traces["partial"][510][1])
        self.assertIsNotNone(traces["partial"][570][1])
        self.assertIsNone(traces["clip"][510][1])
        self.assertIsNone(traces["overrun"][510][1])
        self.assertEqual(traces["stale"][510],[None]*3)
        g,x,y=traces["turn"][510]
        self.assertAlmostEqual(g*.00875,90,places=2)
        self.assertAlmostEqual(math.hypot(x,y)/68.42,30,delta=math.sqrt(2)*.5/68.42)
        self.assertEqual(traces["field"][510][1]-x,round(60*68.42))


class MotionHardware(unittest.TestCase):
    def test_deck_and_purchase(self):
        layout()
        parts={x["id"]:x for x in read(FAB/"buy.csv")}
        self.assertFalse({"B16","B17"}&parts.keys())
        self.assertEqual([parts["AV0"+str(i)]["part_no"] for i in range(2,6)],
                         ["2862","SFE-M2-8-N","HPN-M2-N","8021 000100"])
        make={x["id"]:x for x in read(FAB/"make.csv")}
        self.assertNotIn("D024",make)
        inspect_stl(FAB/"AV01.stl",float(make["AV01"]["volume_mm3"]))
        pins=read(OUT/"av-pins.csv")
        self.assertEqual([p["carrier"] for p in pins],["SCL","SDA","GND","VIN","VDD","SA0"])
        self.assertEqual([p["net"] for p in pins],["SCL","SDA","GND","V33","",""])
        contacts=read("electronics/deck/contacts.csv")
        self.assertTrue(all("DNP" in p["value"] for p in contacts if p["ref"]=="X55"))
        for r,p in zip(pins,[x for x in contacts if x["ref"]=="X53"],strict=False):
            self.assertEqual((p["net"],p["x_mm"],p["y_mm"]),(r["net"],r["x_mm"],r["y_mm"]))
        self.assertEqual(sum(x["ref"]=="X53" for x in contacts),4)
        self.assertFalse(any("MAG." in r[k] for r in read(FAB/"migration.csv") for k in ("new_a","new_b")))

    def test_mount(self):
        f=json.loads((OUT/"av-fit.json").read_bytes())
        self.assertGreater(min(x[1] for x in f["nearest"].values()),0)
        self.assertGreater(f["package_mm"],0)
        self.assertAlmostEqual(f["tip_mm"],1.284,places=3)
        self.assertEqual(len(f["seats"]),7)
        self.assertTrue(all(v[3]==0 for v in f["seats"]))
        for row in read(OUT/"av-pins.csv")[:4]:
            self.assertAlmostEqual(float(row["post_mm"]),6.6)
            self.assertGreater(float(row["module_gap_mm"]),.18)
