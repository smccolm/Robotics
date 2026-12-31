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
        self.assertEqual(paths["/compact/buy.csv"],release.HERE/"buy.csv")
        self.assertEqual(paths["/Deck.kicad_pcb"],release.HERE/"boards/Deck/Deck.kicad_pcb")
        self.assertNotIn("/compact/TitanBot-AF.zip",paths)
        self.assertNotIn("/studio/cardENC.png",paths)

    def test_wheels_and_modules(self):
        display=release.verify()
        instances=display["instances"]
        wheels=read("compact-wheels")
        self.assertEqual(set(wheels["tools"]),{"press","socket"})
        geometry=set(wheels["geometry"])
        self.assertFalse(any("drawbar" in k or "encoder" in k or "Axle_sleeve" in k for k in geometry))
        self.assertEqual(Counter(n[:2] for n in instances),{w:63 for w in ("FL","FR","RL","RR")})
        names={p[0] for p in read("af-model")["parts"]}
        self.assertNotIn("AV01",names)
        self.assertIn("IMU seat",names)
        self.assertFalse(any("2849" in n or "Encoder_" in n for n in names))
        for key,(shape,matrix) in instances.items():
            self.assertIn(key,names)
            self.assertIn(shape,geometry)
            self.assertEqual(len(matrix),12)
        for w in ("FL","FR","RL","RR"):
            for tag in ("Axle_shaft","Axle_stud","Magnet","Bond"):
                key=instances[f"{w}/{tag}_1"][0]
                self.assertIn(key.replace("/","/axle/"),geometry)
            self.assertIn(w+"/TT_4195",names)
            self.assertIn("AH01-"+w,names)
        cards=read("compact-cards")
        self.assertEqual(len(cards["boards"]),18)
        self.assertTrue(cards["mounts"].keys()<=names)
        counts=Counter(k for k,_ in cards["mounts"].values())
        self.assertEqual((sum(counts.values()),counts["AX"],counts["HA"]),(25,2,4))
        self.assertNotIn("ENC",counts)
        for board in ["AX","HA","N01","AGL","AGS","Z02","AA01","AK01","Q01"]:
            foil=[layer["thickness"] for layer in cards["boards"][board]["layers"] if layer["type"]=="Copper"]
            self.assertEqual(foil,[.035]*(4 if board in ("AGL","AGS","AA01") else 2),board)
        self.assertEqual([layer["thickness"] for layer in read("compact-pcb")["layers"] if layer["type"]=="Copper"],[.035]*4)

    def test_contacts_and_stale_detection(self):
        self.assertEqual(len(read("connections")),165)
        self.assertEqual(len(read("af-wires")),151)
        release.check_links()
        wrong=read("af-wires")
        wrong[0]["end"]="wrong"
        with patch.object(release,"read",side_effect=lambda key:wrong if key=="af-wires" else read(key)):
            with self.assertRaisesRegex(ValueError,"Broken path"):release.check_links()
        with patch.object(release,"inventory",return_value={"old":"version"}):
            with self.assertRaisesRegex(ValueError,"changed"):release.checked(COMPACT_ASSETS)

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
