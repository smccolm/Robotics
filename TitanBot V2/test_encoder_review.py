"""Regression checks for the offline Compact encoder investigation."""
import csv
import json
import unittest

import numpy as np
from encoder_review import OUT, compare, quantized_mse, viewer


def read(name):
    return json.loads((OUT/name).read_bytes())


class EncoderReview(unittest.TestCase):
    def test_quantization_with_reversals(self):
        # Integrate actual counters for moves through zero and whole pitches.
        start = (np.arange(1024)+.5)/1024
        for travel in (-5.,-2.25,-.875,0.,.375,1.,3.125):
            target = travel + .125
            result = np.floor(start+travel) - np.floor(start)
            self.assertAlmostEqual(np.mean((result-target)**2),quantized_mse(travel,target,1))

    def test_replay(self):
        summary,cases = compare()
        self.assertEqual(summary,read("encoder-replay.json"))
        with (OUT/"encoder-comparison.csv").open(encoding="utf8") as f:
            self.assertEqual(list(csv.DictReader(f)),[{k:str(v) for k,v in r.items()} for r in cases])
        self.assertEqual(viewer(cases),(OUT/"encoder-review.html").read_text(encoding="utf8"))
        worst = summary["worst_100ms"]
        frames = read("compact-demo.json")["frames"]
        i = worst["start_ms"]//summary["sample_ms"]
        wheel = ("FL","FR","RL","RR").index(worst["wheel"])
        self.assertEqual(worst["wheel"],"FR")
        self.assertAlmostEqual(worst["difference_mm"],4.465,places=3)
        self.assertEqual(frames[i]["ticks"][wheel],frames[i+10]["ticks"][wheel])

    def test_annulus(self):
        report = read("encoder-clearance.json")
        self.assertEqual(report["step_sha256"],read("af-installed.json")["step"])
        self.assertEqual(set(report["corners"]),{"FL","FR","RL","RR"})
        for corner in report["corners"].values():
            self.assertAlmostEqual(corner["land_fraction"],1)
            self.assertAlmostEqual(corner["ring_head_gap_mm"],.65)
            for label in ("ring","head","board"):
                item = corner[label]
                self.assertTrue(item["checked"])
                self.assertFalse(item["overlap_mm3"])
                self.assertGreater(item["nearest"][0][0],1.25)


if __name__=="__main__":
    unittest.main()
