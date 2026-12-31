"""Independent checks on the geometry and trajectory shipped to the lab."""
import json
import unittest
import numpy as np
from deck import OUT,FAB,read
from compact_controls import inspect_stl
from pan_route import point,end,route,length,STRIP,RUN


def report(stem):
    return json.loads((OUT/(stem+".json")).read_bytes())


class PanAssembly(unittest.TestCase):
    def test_as_built(self):
        parts=report("am-parts")
        installed=report("af-installed")
        ids={p[0] for p in report("af-model")["parts"]}
        self.assertFalse(ids&{"Base/Pan_hub_1","Base/Camera_mount_1","Base/Camera_ESP32_1","Base/Lens_1"})
        self.assertTrue({"Base/M2x4_1","Base/MG90D_spline_3","AM_01","AM_optics"}<=ids)
        self.assertEqual(set(parts),{k for k in ids if k.startswith("AM_")})
        self.assertEqual(installed["groups"]["PanHead"],len(parts))
        self.assertEqual(installed["items"],1911-4+len(parts))
        make={p["id"]:p for p in read(FAB/"make.csv")}
        self.assertFalse({"D046","D047"}&make.keys())
        for code in ("AM01","AM03"):
            inspect_stl(FAB/make[code]["additional"],float(make[code]["volume_mm3"]))
        self.assertTrue((FAB/"AM02.step").is_file())
        self.assertEqual(len([n for n in parts if n.startswith("AM_pad_")]),16)
        self.assertEqual(len([n for n in parts if n.startswith("AM_FPC_contact_")]),24)
        checks=read(OUT/"am-contact.csv")
        self.assertGreater(len(checks),90)
        self.assertFalse(any(float(q["interference_mm3"])>1e-6 for q in checks))

    def test_connections(self):
        wires={p["name"]:p for p in report("af-wires")}
        parts=report("am-parts")
        for j,pin in enumerate(("V5","GND")):
            w=wires["CAM"+str(j+1)]
            self.assertEqual((w["start"],w["end"],w["net"]),("CAM."+str(j+1),"CAM."+pin,pin))
            pad=parts["AM_pad_"+str(8-j)]
            center=(np.array(pad["low"])+pad["high"])*.5
            np.testing.assert_allclose(center,[104.5,-11.43,115.31+j*2.54],atol=.001)
            np.testing.assert_allclose(center,w["points"][-1]+np.array([.5,0.,0.]),atol=.001)
            np.testing.assert_allclose(w["outer"][-1],end(j)-[STRIP,0.,0.])
            np.testing.assert_allclose(w["control"],route(j,0))
            self.assertEqual(w["mm"],RUN[j])

    def test_geometry_and_frames(self):
        fit=report("am-fit")
        self.assertAlmostEqual(fit["shell_gap_mm"],.40)
        self.assertAlmostEqual(fit["screw_gap_mm"],1.)
        self.assertGreater(fit["tool_block_mm3"],1.)
        self.assertGreater(fit["edge_mm"],.19)
        self.assertGreater(fit["component_mm"],.38)
        self.assertLess(fit["carrier_g"],3.)
        rows=read(OUT/"am-sweep.csv")
        self.assertEqual([float(p["angle_deg"]) for p in rows],list(np.arange(-36,36.01,.25)))
        for q in rows:
            for field in ("pair_mm","static_mm","surface_mm"):
                self.assertGreater(float(q[field]),.35,field)
            self.assertLess(float(q["step_mm"]),.07)
            for j,field in enumerate(("bend_5V_mm","bend_GND_mm")):
                actual,r=length(route(j,float(q["angle_deg"])))
                self.assertGreater(r,4.)
                self.assertAlmostEqual(actual,RUN[j],places=6)
                self.assertAlmostEqual(r,float(q[field]),places=5)
        view=report("am-motion")
        self.assertEqual([p["deg"] for p in view["frames"]],list(range(-36,37)))
        self.assertLess(view["metrics"]["interpolation_mm"],.005)
        for f in view["frames"]:
            for j,pts in enumerate(f["paths"]):
                np.testing.assert_allclose(pts[0],[97+2.5*j,-33,55.8])
                tip=point(end(j)-[STRIP,0.,0.],f["deg"])
                np.testing.assert_allclose(pts[-1],tip,atol=.0001)
                self.assertLess(abs(np.linalg.norm(np.diff(pts,axis=0),axis=1).sum()+STRIP-RUN[j]),.03)

    def test_rail_sensitivity(self):
        rows=read(OUT/"am-fea.csv")
        self.assertEqual(len(rows),18)
        self.assertEqual({p["case"] for p in rows},{"spread","side_5g","lift"})
        for p in rows:
            self.assertLess(float(p["imbalance_N"]),1.e-5)
            if p["case"]=="spread":
                self.assertAlmostEqual(float(p["tip_mm"]),1.25)
                self.assertGreater(float(p["N"]),0.)
            elif p["case"]=="side_5g":
                self.assertLess(float(p["tip_mm"]),1.05)
