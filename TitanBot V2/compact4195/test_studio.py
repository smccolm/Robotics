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
        self.assertEqual(len(read("compact-studio")),39)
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
        self.assertAlmostEqual(wheels["inertia"]["assembly_g"],62.6115,places=3)
        self.assertEqual(read("compact-demo")["wheel"],wheels["sha256"])
        self.assertEqual(read("p60-fea")["wheel"],wheels["sha256"])
        for hand,parts in wheels["parts"].items():
            self.assertEqual(Counter(p["kind"] for p in parts),dict(rim=1,face=1,drive=1,target=1,shaft=1,
                screw=3,nut=3,magnet=32,silicone=9,core=9,rod=9,bush=18))
            self.assertIn("face-"+hand,wheels["geometry"])
        geometry=set(wheels["geometry"])
        self.assertFalse(any("drawbar" in k or "encoder" in k or "Axle_sleeve" in k for k in geometry))
        self.assertEqual(Counter(n[:2] for n in instances),{w:88 for w in ("FL","FR","RL","RR")})
        names={p[0] for p in read("af-model")["parts"]}
        self.assertNotIn("AV01",names)
        self.assertIn("IMU seat",names)
        self.assertFalse(any("2849" in n or "Encoder_" in n for n in names))
        for key,(shape,matrix) in instances.items():
            self.assertIn(key,names)
            self.assertIn(shape,geometry)
            self.assertEqual(len(matrix),12)
        for w in ("FL","FR","RL","RR"):
            for tag in ("Axle_shaft","Drive","Magnet","Target","Face","Pin","Outer_bush","Inner_bush"):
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
        for sample in log["frames"]:
            for channel,key,cpr in (("shafts","motor576",576),("hubs","hub64",64)):
                self.assertEqual(sample[key],[round(r*cpr/math.tau) for r in sample[channel]])
            self.assertAlmostEqual(sample["VM"],5,delta=.3)
