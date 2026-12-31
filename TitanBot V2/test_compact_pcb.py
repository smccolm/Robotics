"""Geometry checks against the actual binary served in the Compact PCB view."""
from hashlib import sha256
import json
import unittest

import numpy as np
import shapely as sh
from sexpdata import loads

from compact_pcb import BINARY, MANIFEST, PCB, FOILS, drills, field, fields, xy


class PCBStack(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.info = json.loads(MANIFEST.read_bytes())
        cls.raw = BINARY.read_bytes()

    def profile(self, index):
        m = self.info["meshes"][index]
        n, size, start = m["points"], m["indices"], m["offset"]
        points = np.frombuffer(self.raw, "<f4", 2*n, start).reshape(-1,2).astype(float)
        ids = np.frombuffer(self.raw, "<u4", size, start+8*n)
        rings = np.frombuffer(self.raw, "<i4", m["rings"], start+8*n+4*size)
        self.assertEqual(abs(rings).sum(), n)
        return points[ids].reshape(-1,3,2), rings

    def test_stack(self):
        self.assertEqual(sha256(self.raw).hexdigest(), self.info["sha256"])
        layers = self.info["layers"]
        self.assertEqual([l["name"] for l in layers], [
            "F.SilkS","F.Mask","F.Cu","FR4.1","In1.Cu","FR4.2",
            "In2.Cu","FR4.3","B.Cu","B.Mask","B.SilkS"])
        upper = .8
        for layer in layers:
            self.assertAlmostEqual(layer["z"] + layer["thickness"]/2, upper)
            upper -= layer["thickness"]
            self.assertTrue(layer["parts"])
            if layer["type"] == "Dielectric":
                _, rings = self.profile(layer["parts"][0][0])
                self.assertEqual(sum(rings < 0), 325)
                self.assertEqual(sum(rings > 0), 24)  # perimeter plus NPTH
        self.assertAlmostEqual(upper, -.8)

    def test_all_drill_clearances(self):
        holes = drills()
        self.assertEqual({(x,y):(d,k) for x,y,d,k in self.info["holes"]}, holes)
        self.assertEqual(self.info["counts"], dict(via=61, pad=264, mount=23))
        # The round-hole chord and coordinate error are below 0.002 mm.
        gauges = sh.STRtree([sh.Point(p).buffer(d/2-.002,quad_segs=32) for p,(d,_) in holes.items()])
        for index, mesh in enumerate(self.info["meshes"]):
            triangles, _ = self.profile(index)
            polys = sh.polygons(triangles)
            self.assertAlmostEqual(sh.area(polys).sum(), mesh["area"], delta=.005)
            self.assertEqual(gauges.query(polys,predicate="intersects").size, 0, index)

    def test_trace_coverage(self):
        # Check the width and round termination of each KiCad segment
        # outside the drill regions, on its own net and foil.
        board = loads(PCB.read_text(encoding="utf8"))
        nets = {v[1]:v[2].lstrip("/") for v in fields(board, "net")}
        probes = {}
        for seg in fields(board, "segment"):
            name = field(seg, "layer")[0], nets[field(seg, "net")[0]]
            a,b = [np.array(xy(*field(seg, k))) for k in ("start","end")]
            radius = field(seg, "width")[0]/2-.002
            angle = np.arange(24)*np.pi/12
            circle = radius*np.column_stack([np.cos(angle),np.sin(angle)])
            probes.setdefault(name, []).extend([a+circle, b+circle, (a+b)/2+circle])
        cuts = sh.union_all([sh.Point(p).buffer(d/2+.002,quad_segs=32) for p,(d,_) in drills().items()])
        sh.prepare(cuts)
        self.assertEqual(self.info["segments"], 541)
        for layer in self.info["layers"]:
            if layer["name"] not in FOILS:
                continue
            for index, net in layer["parts"]:
                group = probes.pop((layer["name"],net), None)
                if group is None:
                    continue
                pts = np.vstack(group)
                samples = sh.points(pts[~sh.intersects_xy(cuts,*pts.T)])
                tris,_ = self.profile(index)
                hits,_ = sh.STRtree(sh.polygons(tris)).query(samples,predicate="intersects")
                self.assertEqual(len(np.unique(hits)),len(samples), (layer["name"],net))
        self.assertFalse(probes)
