"""Validate Compact V2 card meshes against the export plots and installed CAD."""
import csv
from hashlib import sha256
import unittest

import numpy as np
import shapely as sh

from compact_cards import CAM, BINARY, drill_file, outline
from compact_display import FAB, ROOT, read, stamp


class Cards(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.info = read("compact-cards")
        cls.boards = cls.info["boards"]
        cls.model = {p[0]:p for p in read("af-model")["parts"]}
        cls.buf = BINARY.read_bytes()

    def test_revision(self):
        self.assertEqual(self.info["sha256"],sha256(self.buf).hexdigest())
        self.assertEqual(self.info["model"],read("af-model")["sha256"])
        for name,value in self.info["sources"].items():
            self.assertEqual(stamp(ROOT/name),value,name)
        self.assertEqual(len(self.boards),17)
        self.assertEqual(len(self.info["mounts"]),21)
        self.assertEqual({k for k,m in self.info["mounts"].values()},set(self.boards))
        for old,owner in self.info["replaced"].items():
            self.assertIn(old,self.model)
            self.assertIn(owner,self.info["mounts"])

    def test_stacks_and_drills(self):
        designs = {"AGL":"AGL","AGS":"AGS","AA01":"edge","AK01":"AK",
                   "N01":"monitor","Q01":"paired","Z02":"return","ENC":"encoder"}
        self.assertEqual({k for k,v in self.boards.items() if v["custom"]},set(designs))
        for key,spec in self.boards.items():
            z = spec["thickness"]/2
            for layer in spec["layers"]:
                self.assertAlmostEqual(layer["z"]+layer["thickness"]/2,z,places=6)
                self.assertTrue(layer["parts"])
                z -= layer["thickness"]
            self.assertAlmostEqual(z,-spec["thickness"]/2)
            copper = [l for l in spec["layers"] if l["type"]=="Copper"]
            if key not in designs:
                self.assertIn("Body",[l["name"] for l in spec["layers"]])
                self.assertFalse(any(l["name"].startswith("In") for l in copper))
                continue
            root = CAM/designs[key]
            origin,shape = outline(next(root.glob("*.gm1")))
            np.testing.assert_allclose(shape.bounds,spec["outline"])
            self.assertEqual(drill_file(next(root.glob("*.drl")),origin),
                             {(x,y):(d,k) for x,y,d,k in spec["holes"]})
            self.assertEqual(len(copper),4 if key in ("AA01","AGL","AGS") else 2)
            self.assertFalse(any(net.startswith(",") for l in copper for _,net in l["parts"]))
        for key in ("AGL","AGS"):
            spec = self.boards[key]
            self.assertEqual(spec["caps"][1],8)
            self.assertEqual(spec["counts"]["via"],33)
            self.assertEqual([l["thickness"] for l in spec["layers"] if l["type"]=="Copper"],
                             [.035,.07,.07,.035])
        self.assertEqual(self.boards["AA01"]["counts"]["via"],127)

    def test_terminal_positions(self):
        def installed(name):
            code,transform = self.info["mounts"][name]
            matrix = np.array(transform).reshape(3,4)
            pads = {(round(x,4),round(y,4)) for x,y,d,k in self.boards[code]["holes"] if k=="pad"}
            return matrix,pads

        # Compare the board-local drilled locations to the independent
        # pin schedules, including intentionally unconnected positions.
        for key,table in [("B09","aw-pins.csv"),("AV02","av-pins.csv")]:
            with (ROOT/"results"/table).open() as f:
                rows = list(csv.DictReader(f))
            for name,(code,_) in self.info["mounts"].items():
                if key!=code:
                    continue
                matrix,pads = installed(name)
                headers = {tuple(np.round((matrix@[x,y,0,1])[:2],4)) for x,y in pads}
                expected = {(float(r["x_mm"]),float(r["y_mm"])) for r in rows
                            if key=="AV02" or name.startswith("AW"+r["side"])}
                self.assertEqual(headers,expected,name)

        # At the sonar the leads terminate on the rear face. At the BLE
        # module they end at the outer edge of each top contact.
        for group,name in (("PING","Base/Sonar_board_1"),("BLE","Base/BLE_module_1")):
            matrix,pads = installed(name)
            wires = [w for w in read("af-wires") if w["group"]==group]
            self.assertEqual(len(wires),4)
            for w in wires:
                pt = (w["points"][-1]-matrix[:,3])@matrix[:,:3]
                if group=="PING":
                    self.assertIn(tuple(pt[:2].round(4)),pads)
                    self.assertAlmostEqual(pt[2],-.8)
                else:
                    np.testing.assert_allclose(pt,[13.45,-4+2.54*(int(w["name"][-1])-1),1.1],atol=1e-6)

    def test_openings(self):
        # Ray samples include the edge of each hole, not just its centre.
        for key,spec in self.boards.items():
            if not spec["holes"]:
                continue
            xy = np.array([row[:3] for row in spec["holes"]])
            a = np.arange(12)*np.pi/6
            pts = xy[:,None,:2]+.485*xy[:,None,2:]*np.stack((np.cos(a),np.sin(a)),axis=1)
            probes = sh.points(np.vstack([xy[:,:2],pts.reshape(-1,2)]))
            refs = {i for l in spec["layers"] for i,net in l["parts"]}
            if "finish" in spec:
                refs.add(spec["finish"][0])
            for index in refs:
                mesh = self.info["meshes"][index]
                n,offset = mesh["points"],mesh["offset"]
                v = np.frombuffer(self.buf,"<f4",2*n,offset).reshape(n,2)
                t = np.frombuffer(self.buf,"<u4",mesh["indices"],offset+8*n).reshape(-1,3)
                triangles = sh.polygons(v[t])
                self.assertAlmostEqual(sh.area(triangles).sum(),mesh["area"],delta=.003)
                tree = sh.STRtree(triangles)
                self.assertEqual(tree.query(probes,predicate="intersects").size,0,(key,index))

    def test_placement(self):
        buf = (FAB/"compact.bin").read_bytes()
        for name,(key,pose) in self.info["mounts"].items():
            with self.subTest(board=name):
                spec = self.boards[key]
                p = self.model[name]
                vertices = np.frombuffer(buf,"<u2",p[3]*3,p[7]).reshape(-1,3)*p[6]+p[5]
                mat = np.array(pose).reshape(3,4)
                self.assertAlmostEqual(np.linalg.det(mat[:,:3]),1)
                local = (vertices-mat[:,3]) @ mat[:,:3]
                np.testing.assert_allclose([*local.min(0)[:2],*local.max(0)[:2]],spec["outline"],atol=.002)
                # Some STEP substrates exclude their separate solder lands.
                self.assertLessEqual(max(abs(local[:,2])),spec["thickness"]/2+.002)
                for x,y,d,kind in spec["holes"]:
                    # AG01 thermal vias and B15's harness pads are absent from
                    # the coarse outline. Their CAM or wire data take priority.
                    if (key in ("AGL","AGS") and kind=="via") or key=="B15":
                        continue
                    radius = np.linalg.norm(local[:,:2]-[x,y],axis=1)
                    if key=="B14":
                        # pan_cad.flat_board bores the substrate to Ø1.00
                        # and adds a separate plated sleeve with Ø0.90 ID.
                        self.assertEqual(d,.9)
                        self.assertGreater((abs(radius-.5)<.002).sum(),8)
                        number = (8 if x<0 else 9)+round((y+15.64)/2.54)*(-1 if x<0 else 1)
                        pad = self.model["AM_pad_"+str(number)]
                        wall = np.frombuffer(buf,"<u2",pad[3]*3,pad[7]).reshape(-1,3)*pad[6]+pad[5]
                        local_pad = (wall-mat[:,3]) @ mat[:,:3]
                        radius = np.linalg.norm(local_pad[:,:2]-[x,y],axis=1)
                        self.assertAlmostEqual(radius.min(),d/2,places=3)
                    self.assertGreater((abs(radius-d/2)<.04).sum(),8,(name,x,y,d))


if __name__=="__main__":
    unittest.main()
