"""Check shared Compact display assets against their installed positions."""
from hashlib import sha256
import unittest

import numpy as np

import compact_display as display


class InstalledDisplay(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.layout = display.verify()

    def test_board_seating(self):
        deck, = (p for p in display.read("af-model")["parts"] if p[0] == "AF01")
        layers = display.read("compact-pcb")["layers"]
        center = self.layout["deckZ"]
        self.assertAlmostEqual(center+layers[0]["z"], deck[5][2]+65535*deck[6][2], places=4)
        self.assertAlmostEqual(center+layers[-1]["z"], deck[5][2], places=4)

    def test_installed_wheels(self):
        # Compare decoded high-resolution vertices with the independent
        # bounds from the installed chassis export. Include both hands.
        buf = (display.FAB/"wheels.bin").read_bytes()
        wheel = display.read("compact-wheels")
        parts = {p[0]:p for p in display.read("af-model")["parts"]}
        instances = self.layout["instances"]
        for station in ("FL","FR","RL","RR"):
            self.assertEqual(sum(n.startswith(station+"/") for n in instances), 61)
        for name,(key,pose) in instances.items():
            with self.subTest(name=name):
                n,_,low,step,offset,*_ = wheel["geometry"][key]
                v = np.frombuffer(buf,"<u2",3*n,offset).reshape(-1,3)*step+low
                transform = np.array(pose).reshape(3,4)
                rotation = transform[:,:3]
                np.testing.assert_allclose(rotation.T @ rotation,np.eye(3),atol=1e-10)
                self.assertAlmostEqual(np.linalg.det(rotation),1)
                xyz = v @ rotation.T + transform[:,3]
                lo,spacing = map(np.array,parts[name][5:7])
                np.testing.assert_allclose([xyz.min(0),xyz.max(0)], [lo,lo+65535*spacing],
                                           atol=.05,rtol=0)

    def test_all_studio_frames(self):
        expected = display.studio_revision()
        expected.update(pcb=self.layout["pcb"], wheels=self.layout["wheels"], geometry=self.layout["model"])
        catalog = display.read("compact-studio")
        self.assertTrue({"compactAF","wiringAF","pcbAF","wheelCompact"} <= catalog.keys())
        for code in display.read("compact-cards")["boards"]:
            self.assertIn("card"+code,catalog)
        for name,frame in catalog.items():
            with self.subTest(frame=name):
                self.assertEqual({k:frame[k] for k in expected},expected)
                image = display.ROOT/"renders"/(name+".png")
                self.assertEqual(sha256(image.read_bytes()).hexdigest(),frame["image"])


if __name__ == "__main__":
    unittest.main()
