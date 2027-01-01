"""Release-level tests. Run from TitanBot V2 with python -m unittest compact4195.test_studio."""
import math
from collections import Counter
from unittest import TestCase
from unittest.mock import patch
from compact4195 import viewer_release as release
from compact4195.viewer_release import read
from lab import COMPACT_ASSETS

class Studio(TestCase):
    def test_all_stills_and_downloads(self):
        paths=release.checked(COMPACT_ASSETS)
        release.validate(paths)
        self.assertEqual(len(read("compact-studio")),40)
        self.assertIn("/studio/hatchY11.png",paths)
        self.assertEqual(paths["/compact/buy.csv"],release.FAB/"buy.csv")
        self.assertEqual(paths["/Deck.kicad_pcb"],release.HERE/"boards/Deck/Deck.kicad_pcb")
        self.assertNotIn("/compact/TitanBot-AF.zip",paths)
        self.assertNotIn("/studio/cardENC.png",paths)
        for path in ("compact/O03.step","compact/DriveStud.step","compact/MR52ZZ.step","drop.json","post-spin.json"):
            self.assertNotIn("/"+path,paths)
        for hand in ("FL-RR","FR-RL"):
            for item in ("face","rim"):
                for ext in ("stl","step"):
                    self.assertIn(f"/p60/parts/{item}-{hand}.{ext}",paths)

    def test_wheels_and_modules(self):
        display=release.verify()
        instances=display["instances"]
        wheels=read("compact-wheels")
        self.assertEqual(wheels["variant"],"P60")
        self.assertAlmostEqual(wheels["inertia"]["assembly_g"],62.3463,places=3)
        self.assertEqual(read("compact-demo")["wheel"],wheels["sha256"])
        self.assertEqual(read("p60-fea")["wheel"],wheels["sha256"])
        for hand,parts in wheels["parts"].items():
            self.assertEqual(Counter(p["kind"] for p in parts),dict(rim=1,face=1,drive=1,shaft=1,
                screw=3,nut=3,magnet=1,silicone=9,core=9,rod=9,bush=18))
            self.assertIn("face-"+hand,wheels["geometry"])
        geometry=set(wheels["geometry"])
        self.assertFalse(any("drawbar" in k or "encoder" in k or "Axle_sleeve" in k for k in geometry))
        self.assertEqual(Counter(n[:2] for n in instances),{w:56 for w in ("FL","FR","RL","RR")})
        names={p[0] for p in read("af-model")["parts"]}
        self.assertNotIn("AV01",names)
        self.assertIn("IMU seat",names)
        self.assertFalse(any("2849" in n or "Encoder_" in n for n in names))
        for key,(shape,matrix) in instances.items():
            self.assertIn(key,names)
            self.assertIn(shape,geometry)
            self.assertEqual(len(matrix),12)
        for w in ("FL","FR","RL","RR"):
            for tag in ("Axle_shaft","Drive","Magnet","Face","Pin","Outer_bush","Inner_bush"):
                key=instances[f"{w}/{tag}_1"][0]
                self.assertIn(key.replace("/","/axle/"),geometry)
            self.assertIn(w+"/TT_4195",names)
            self.assertIn("AH01-"+w,names)
        cards=read("compact-cards")
        self.assertEqual(len(cards["boards"]),17)
        self.assertTrue(cards["mounts"].keys()<=names)
        counts=Counter(k for k,_ in cards["mounts"].values())
        self.assertEqual((sum(counts.values()),counts["AX"],counts["HA"]),(22,2,4))
        self.assertNotIn("ENC",counts)
        for board in ["AX","HA","N01","AGL","AGS","Z02","AA01","Q01"]:
            foil=[layer["thickness"] for layer in cards["boards"][board]["layers"] if layer["type"]=="Copper"]
            self.assertEqual(foil,[.035]*(4 if board in ("AGL","AGS","AA01") else 2),board)
        self.assertEqual([layer["thickness"] for layer in read("compact-pcb")["layers"] if layer["type"]=="Copper"],[.035]*4)

    def test_contacts_and_stale_detection(self):
        self.assertEqual(len(read("connections")),175)
        self.assertEqual(len(read("af-wires")),93)
        release.check_links()
        wrong=read("af-wires")
        wrong[0]["end"]="wrong"
        with patch.object(release,"read",side_effect=lambda key:wrong if key=="af-wires" else read(key)):
            with self.assertRaisesRegex(ValueError,"Broken path"):release.check_links()
        with patch.object(release,"inventory",return_value={"old":"version"}):
            with self.assertRaisesRegex(ValueError,"changed"):release.checked(COMPACT_ASSETS)

    def test_fixture_calibration(self):
        from .calibrate_hub import fit, ORDER
        from .hub import AX, AY, PHI, LSB
        for station in ORDER:
            rows=[]
            for deg in [*range(361),*range(359,-1,-1)]:
                a=math.radians(deg+27)*(1 if station[1]=="L" else -1)
                u=AX*LSB*math.cos(a)
                v=AY*LSB*math.sin(a)
                rows.append((deg,round(347+u*math.cos(PHI)+v*math.sin(PHI)),
                             round(-293+v*math.cos(PHI)-u*math.sin(PHI))))
            trim,error=fit(station,rows)
            self.assertEqual(trim,(347,-293,533))
            self.assertLess(error,.03)
            with self.assertRaises(ValueError):fit(station,rows[:361])
            with self.assertRaises(ValueError):fit(station,[(a,x,-y) for a,x,y in rows])
            with self.assertRaises(ValueError):fit(station,[(a,x,0) for a,x,y in rows])
            rows[-50]=(49,32767,0)
            with self.assertRaises(ValueError):fit(station,rows)

    def test_stock_hub_datum(self):
        import csv
        from .hub import RADIAL, TANGENT, AXIAL
        from .p60_studio import HANDS
        from .viewer_release import HERE, FAB
        def rows(path):
            with path.open(encoding="utf-8-sig",newline="") as f:
                return list(csv.DictReader(f))
        orders={r["id"]:r for r in rows(FAB/"buy.csv")}
        self.assertEqual(orders["HA-U"]["part_no"],"TMAG5273A1QDBVR")
        self.assertEqual(orders["HA-U"]["quantity"],"4")
        self.assertIn("9042",orders["P60-B8"]["part_no"])
        self.assertEqual(orders["P60-B8"]["quantity"],"4")
        self.assertFalse({"R4195","H4195","P60-target"} & {r["id"] for r in rows(FAB/"make.csv")})
        placement=next(r for r in rows(HERE/"boards/Hub/placement.csv") if r["Ref"]=="U1")
        self.assertEqual(orders["HA-U"]["part_no"],placement["Val"])
        cards=read("compact-cards")
        for token in ("TMAG5273A1","9042"):
            self.assertIn(token,cards["boards"]["HA"]["notes"])
        parts={p[0]:p for p in read("af-model")["parts"]}
        # Check the quantized mesh bounding boxes, including the real DBV
        # Hall datum, against both installed hands and the calculation.
        _,_,lo,step,*_=read("compact-wheels")["geometry"]["magnet"]
        localZ=lo[2]+32767.5*step[2]
        self.assertAlmostEqual(localZ,-13.9,places=4)
        self.assertAlmostEqual(65535*step[0],6,places=4)
        self.assertAlmostEqual(65535*step[2],2.5,places=4)
        display=read("compact-display")["instances"]
        for station in HANDS:
            _,matrix=display[station+"/Magnet_1"]
            sensor=parts["Pickup/"+station+"/U1"]
            x,y,z=(a+32767.5*b for a,b in zip(sensor[5],sensor[6]))
            self.assertAlmostEqual(x,matrix[3],places=4)
            self.assertAlmostEqual(z+1.46-1.85-matrix[11],RADIAL,places=4)
            self.assertAlmostEqual(32767.5*sensor[6][0]-.68,TANGENT,places=4)
            self.assertAlmostEqual(abs(y)+.08-abs(matrix[7]+matrix[6]*localZ),AXIAL,places=4)

    def test_drive_uses_installed_wheel(self):
        from compact4195.vehicle import StudioBench
        from compact4195.p60_studio import HANDS, mount
        from mecanum import tangent, WHEEL_RHO
        bench=StudioBench(compact=True)
        rig=bench.r
        w=read("compact-wheels")
        nodes=list(bench.wheelset().contact_nodes())
        last=math.atan(nodes[-1][0]/WHEEL_RHO)
        self.assertAlmostEqual(tangent(last)[0],12.,places=6)
        for name in HANDS:
            hub=rig.m.body(name)
            self.assertAlmostEqual(rig.m.body_subtreemass[hub.id]*1000,w["inertia"]["assembly_g"])
            for j,offset in enumerate((0,0,15.15)):
                self.assertAlmostEqual(1000*hub.pos[j]+offset,mount(name)[j,3])
            for i in range(9):
                roller=rig.m.body(f"{name}_{i}")
                self.assertEqual(roller.geomnum[0],len(nodes))
                self.assertAlmostEqual(math.hypot(*roller.pos)*1000,24.8)
        for _ in range(150):rig.step()
        mm=sum(30-rig.d.body(name).xpos[2]*1000 for name in HANDS)/4
        self.assertAlmostEqual(mm,.176,delta=.01)

    def test_executed_course(self):
        log=read("compact-demo")
        self.assertEqual(log["sources"],release.vehicle_sources())
        self.assertEqual(log["model"],read("af-model")["sha256"])
        self.assertLess(log["closure_mm"],2)
        self.assertLess(log["peak_mm"],15)
        self.assertLess(log["pivot"]["drift_mm"],3)
        self.assertAlmostEqual(log["pivot"]["degrees"],360,delta=.25)
        self.assertGreater(len(log["frames"]),3500)
        moving=[False]*4
        for sample in log["frames"]:
            self.assertEqual(sample["motor576"],[round(r*576/math.tau) for r in sample["shafts"]])
            for i,(rotor,wheel) in enumerate(zip(sample["shafts"],sample["hubs"])):
                play=abs(math.degrees(rotor-wheel))
                moving[i] |= play>2.
                self.assertLess(play,2.7)  # solver compliance at the stops
                self.assertLess(abs(sample["hub64"][i]-wheel*64/math.tau),.60)
            self.assertAlmostEqual(sample["VM"],5,delta=.3)
        self.assertTrue(all(moving))
