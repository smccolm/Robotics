"""Independent checks on the geometry and trajectory shipped to the lab."""
import json
import unittest
import numpy as np
from deck import OUT,FAB,read
from compact_controls import inspect_stl
from pan_route import point,end,route,length,STRIP,RUN,NORMAL,mounted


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
        # Four earlier camera solids and the two RF placeholders were replaced.
        radio={k for k in ids if k.startswith("AQ_")}
        self.assertFalse(ids&{"Base/WROOM_shield_1","UFL_end"})
        self.assertEqual(len(radio),11)
        # A crimp, conductor and jacket now accompany each of the 29 XH posts.
        leads={p["start"] for p in report("af-wires") if "Pin_"+p["start"] in ids}
        self.assertEqual(len(leads),29)
        terminations={prefix+lead for prefix in ("Terminal_","Core_","Sleeve_") for lead in leads}
        self.assertTrue(terminations<=ids)
        # AU replaces the split Base tray + two guides with a fused tray
        # in Deck, plus the logic-only heat sink and its transfer tape.
        retired={"Base/ACM_plate_1","Base/BLE_rail_1","Base/BLE_rail_2"}
        self.assertFalse(retired&ids)
        cooler={k for k in ids if k.startswith("AU")}
        self.assertEqual(cooler,{"AU01","AU02","AU03"})
        self.assertEqual(installed["groups"]["Base"],len({k for k in ids if k.startswith("Base/")}))
        # AV removes two unbored carriers, the compass riser and eight
        # straight pins. The new assembly includes the actual 19 packages.
        retired.update({"Base/MPU6500_1","Base/Compass_riser_1","Base/QMC5883_1"})
        self.assertFalse(retired&ids)
        sensor={n for n in ids if n.startswith("AV_") or n=="AV01"}
        self.assertEqual(len(sensor),41)
        # AW retires five Base shapes per side, the two sets of header
        # pins and both deck resistors, including their links and bends.
        retired.update("Base/"+p+"_"+s for s in "12" for p in
                       ("DRV8833","Bridge_QFN","Bridge_bypass","Bridge_input","Bridge_ceramic"))
        removed={f"Link_DRV{s}.{i}" for s in "LR" for i in range(1,17)}
        removed.update({"PDL","PDR"})
        removed.update(f"{p}_PD{s}.{i}" for p in ("Link","Bend") for s in "LR" for i in "12")
        self.assertFalse((removed|retired)&ids)
        cards={n for n in ids if n.startswith(("AWL_","AWR_"))}
        for side in "LR":
            # PCB, ten packages, resistor, 16 pads and 13 double-soldered pins.
            self.assertEqual(sum(n.startswith("AW"+side+"_") for n in cards),1+10+1+16+13*3)
        deck_delta=len(cards)-len(removed)
        self.assertEqual(installed["groups"]["Deck"],334+len(terminations)+len(cooler)-8+len(sensor)+deck_delta)
        # Motor, encoder, sonar, BLE, blower, battery, edge links, servo and probe ends.
        term_count=8+8+4+4+3+2+18+12+9+20
        self.assertEqual(installed["groups"]["Terminations"],term_count)
        # Three ribbon envelopes and two solid USB blocks have been replaced.
        jackets={n for n in ids if n.startswith("Base/MG90D_pigtail_")}
        controller={n for n in ids if n.startswith("Base/B10_")}
        self.assertEqual(len(jackets),9)
        self.assertFalse(ids & {"Base/USB_1","Base/USB_2"})
        self.assertEqual(installed["items"],len(controller)+len(jackets)-5+term_count+6+1911-4-2+len(parts)+len(radio)+len(terminations)
                         -len(retired)+len(cooler)-8+len(sensor)+deck_delta)
        self.assertEqual(installed["items"],len(ids)+len(report("af-wires")))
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
            np.testing.assert_allclose(center,mounted([104.5,-11.43,115.31+j*2.54]),atol=.001)
            np.testing.assert_allclose(center,w["points"][-1]+.5*NORMAL,atol=.001)
            np.testing.assert_allclose(w["outer"][-1],end(j)-STRIP*NORMAL)
            np.testing.assert_allclose(w["control"],route(j,0))
            self.assertEqual(w["mm"],RUN[j])

    def test_geometry_and_frames(self):
        fit=report("am-fit")
        self.assertAlmostEqual(fit["shell_gap_mm"],.40)
        self.assertGreater(fit["screw_gap_mm"],2.5)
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
                tip=point(end(j)-STRIP*NORMAL,f["deg"])
                np.testing.assert_allclose(pts[-1],tip,atol=.0001)
                self.assertLess(abs(np.linalg.norm(np.diff(pts,axis=0),axis=1).sum()+STRIP-RUN[j]),.03)

    def test_optical_alignment(self):
        parts=report("am-parts")
        lens=report("am-motion")
        self.assertEqual((lens["pitch"],lens["hfov"]),(22.5,62))
        # Independently recover lens axis and optical face from the
        # tessellated annular barrel, not from the camera transform.
        buf=(FAB/"compact.bin").read_bytes()
        row=next(r for r in report("af-model")["parts"] if r[0]=="AM_barrel")
        n,g,c,nv,nt,lo,step,off,idx=row
        v=np.frombuffer(buf,"<u2",3*nv,off).reshape(-1,3)*step+lo
        d=np.array(lens["forward"])
        self.assertAlmostEqual(d[2],-np.sin(np.pi/8))
        p=v-lens["eye"]
        along=p@d
        self.assertAlmostEqual(along.min(),-5.328,places=3)
        self.assertAlmostEqual(along.max(),0.,places=3)
        radius=np.linalg.norm(p-along[:,None]*d,axis=1)
        self.assertLess(np.abs(radius[:,None]-[3.2,4.38]).min(1).max(),.001)
        self.assertLess(parts["AM_01"]["volume"]*.00115,3.)
        self.assertLess(report("am-fit")["radius_mm"],21.)

    def test_sight_lines(self):
        trade=read(OUT/"an-pitch.csv")
        nominal=[r for r in trade if float(r["hfov_deg"])==62]
        self.assertEqual(len(nominal),53)
        self.assertLess(float(nominal[0]["pad_max_px"]),0)
        self.assertEqual(float(max(nominal,key=lambda r:float(r["worst_px"]))["pitch_deg"]),22.5)
        self.assertGreater(max(float(r["worst_px"]) for r in nominal),18.)
        self.assertLess(max(float(r["worst_px"]) for r in trade if r["hfov_deg"]=="50"),0)
        rows=read(OUT/"an-sight.csv")
        self.assertEqual(len(rows),120)
        for r in rows:
            self.assertEqual(int(r["unobstructed"]),84)
            if int(r["hfov_deg"])>=62:
                self.assertEqual(int(r["seen"]),84)
                self.assertGreater(float(r["min_px"]),10.)
        self.assertTrue(any(int(r["seen"])<84 for r in rows if r["hfov_deg"]=="50"))
        projections=read(OUT/"am-view.csv")
        self.assertEqual(len(projections),4*73*4)
        for k,a in (("1","0"),("4","36")):
            row=next(r for r in projections if (r["hfov_deg"],r["target"],r["pan_deg"])==("62",k,a))
            self.assertEqual(row["center_in_frame"],"1")
            self.assertTrue(.06<float(row["v"])<.15)

    def test_focus_limits(self):
        rows=read(OUT/"an-focus.csv")
        self.assertEqual(len(rows),48)
        for row in rows:
            f=float(row["focal_mm"])
            u=float("inf") if row["focus_mm"]=="infinity" else float(row["focus_mm"])
            v=1/(1/f-1/u)
            self.assertAlmostEqual(v-f,float(row["extension_mm"]))
            for end in ("pad","front","left"):
                z=float(row[end+"_depth_mm"])
                ideal=1/(1/f-1/z)
                disk=abs(v-ideal)/ideal*f/float(row["f_number"])/.011
                self.assertAlmostEqual(disk,float(row[end+"_disk_px"]))
            if u==100 and row["f_number"]=="2.4":
                if row["hfov_deg"]=="62":
                    self.assertGreater(float(row["min_frame_px"]),15)
                    self.assertLess(float(row["pad_disk_px"]),3.1)
                if row["hfov_deg"]=="54":
                    self.assertLess(float(row["min_frame_px"]),0)

    def test_pickup(self):
        results=read(OUT/"an-pickup.csv")
        self.assertEqual([int(r["seed"]) for r in results],list(range(42004,42036)))
        for r in results:
            self.assertLess(float(r["level_best_px"]),0)
            self.assertGreater(float(r["min62_px"]),50)
            self.assertLess(float(r["max_pan_deg"]),1.)
            self.assertGreater(float(r["min_dz_mm"]),-2.)
            self.assertEqual(r["trip"],"timeout")
            self.assertTrue(3600<int(r["stop_ms"])<=3800)
        trace=read(OUT/"an-token.csv")
        self.assertTrue(float(trace[0]["support"]))
        self.assertFalse(float(trace[-1]["armed"]))
        self.assertFalse(float(trace[-1]["signal"]))
        self.assertTrue(any(abs(float(r["left_deg"])-float(r["right_deg"]))>.05
                            for r in trace if not float(r["support"])))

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
