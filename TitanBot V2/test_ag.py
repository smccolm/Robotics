"""Independent checks of installed AH01 interfaces and the AG01 power pair."""
import json
import unittest
import xml.etree.ElementTree as ET
import numpy as np
from deck import FAB,OUT,ROOT,PADS,layout,read
from compact_controls import inspect_stl
from ag_profile import SERVO,LOGIC,MOUNT_KG
from lab import Bench


def report(n):
    return json.loads((OUT/(n+".json")).read_bytes())


class Installed(unittest.TestCase):
    def test_stations(self):
        parts={p[0] for p in report("af-model")["parts"]}
        self.assertFalse(any(n.startswith(("Base/Saddle_pillar24","Base/R2851")) or "/AD0" in n for n in parts))
        for tag in ("FL","FR","RL","RR"):
            self.assertEqual(sum(n.startswith("AH_"+tag+"_") for n in parts),8)
            self.assertIn("AH02-"+tag,parts)
        for name,r in report("ah-shapes").items():
            if name.startswith("AH01"):
                self.assertIn(name,parts)
                inspect_stl(FAB/(name+".stl"),r["volume"])
                self.assertLess(r["volume"]*.00115,14)
        buy={r["id"]:r["quantity"] for r in read(FAB/"buy.csv")}
        self.assertEqual([buy[x] for x in ("B06","B62","AH03","AH04")],["54","22","8","8"])
        self.assertFalse(set(buy)&{"B21","AD03-stock"})
        self.assertEqual(sum(int(q) for k,q in buy.items() if k.startswith("AGB")),18)
        self.assertTrue(all((FAB/r["solid"]).exists() for r in read(FAB/"make.csv") if r["id"].startswith(("AH","AG"))))

    def test_printed_motor_orientation(self):
        # Read the actual printable STEP solids. Identify the long roof end,
        # head wall and flared channel independently of the station mapping.
        import cadquery as cq
        observed={}
        for path in sorted(FAB.glob("AH01-*.step")):
            s=cq.importers.importStep(str(path)).val()
            ends=[i for i in (-1,1) if s.isInside((18*i,0,27))]
            self.assertEqual(len(ends),1)
            end=ends[0]
            # Probe beside the bore at the height of its nut pocket.
            heads=[j for j in (-1,1) if s.isInside((-4.25*end,13.4*j,22.9))]
            slots=[j for j in (-1,1) if not s.isInside((5.1*end,10.4*j,10))]
            self.assertEqual(len(heads),1)
            self.assertEqual(len(slots),1)
            observed[path.stem.split("-")[1]]=(
                "left" if heads[0]!=end else "right",
                "near" if heads[0]==slots[0] else "far")
        self.assertEqual(observed,{"FL":("left","far"),"FR":("right","near"),
                                   "RL":("right","far"),"RR":("left","near")})

    def test_locating_slot_and_exported_bores(self):
        rows=read(OUT/"ah-register.csv")
        for tag in ("FL","FR","RL","RR"):
            data=[r for r in rows if r["station"]==tag]
            self.assertEqual(len(data),20)
            for r in data:
                dx=float(r["case_x_mm"])
                if abs(dx)>.20:
                    self.assertEqual(r["result"],"case")
                    self.assertGreater(float(r["case_clash_mm3"]),.007)
                    continue
                self.assertEqual(float(r["case_clash_mm3"]),0)
                miss=float(r["screw_x_mm"])
                gap=.25-abs(dx-miss)
                self.assertAlmostEqual(float(r["wall_gap_mm"]),.15-abs(miss))
                self.assertAlmostEqual(float(r["motor_gap_mm"]),max(0,gap))
                self.assertEqual(float(r["bore_clash_mm3"])>0,gap<0)
                self.assertEqual(r["result"],"bore" if gap<0 else "clear")
            for screw in ("roof","foot"):
                self.assertEqual(sum(r["screw"]==screw and r["result"]=="bore" for r in data),2)

    def test_tool_access(self):
        cases=read(OUT/"ah-fit.csv")
        self.assertEqual(len(cases),72)
        for hand in ("FL","FR"):
            data={r["check"]:r for r in cases if r["side"]==hand}
            self.assertEqual(len(data),36)
            for name,row in data.items():
                self.assertEqual(float(row["overlap_mm3"])>1e-5,name=="reversed_boss",name)
            self.assertGreater(float(data["encoder_sweep"]["gap_mm"]),.4)
            for j in (0,1):
                self.assertGreater(float(data[f"bolt{j}_driver"]["gap_mm"]),1.59)
                self.assertAlmostEqual(float(data[f"bolt{j}_bore"]["gap_mm"]),.25,places=5)
            self.assertEqual(sum(k.startswith("insert_") for k in data),10)

    def test_resin(self):
        rows=read(OUT/"ah-fea.csv")
        self.assertEqual(len(rows),60)
        self.assertEqual({float(r["E_MPa"]) for r in rows},{1500.,2500.})
        self.assertLess(max(float(r["imbalance_N"]) for r in rows),1e-7)
        demand=read(OUT/"ag-reaction.csv")
        for mode,field in (("lateral","peak_shear_N"),("outboard","stop_N"),("cross_bolt","peak_axle_N")):
            self.assertGreater(max(float(r["N"]) for r in rows if r["load"]==mode),
                               max(float(r[field]) for r in demand))
        for tag in ("AH01-FL-G2","AH01-FR-G6"):
            data=sorted((float(r["pitch_mm"]),float(r["travel_mm"])) for r in rows
                        if r["part"]==tag and float(r["E_MPa"])==2500 and float(r["N"])==125)
            self.assertEqual([p for p,t in data],[1.15,1.5,1.95])
            self.assertLess(abs(data[0][1]/data[1][1]-1),.15)

    def test_boards(self):
        layout()
        pinmap="VIN - BOOT BOOT OUT GND - OUT OUT FB GND RT - VIN - VIN GND GND GND GND".split()
        for var,cy,source,rail in (("L",-22.5,"RAW","V5"),("S",22.5,"ACT","VS")):
            key="AG"+var
            for suffix,expect in (("drc","Found 0 DRC violations"),("erc","ERC messages: 0")):
                self.assertIn(expect,(OUT/(key+"-"+suffix+".txt")).read_text())
            nodes={(p.get("ref"),p.get("pin")):net.get("name").removeprefix("/")
                   for net in ET.parse(OUT/(key+".xml")).findall(".//net") for p in net.findall("node")}
            for ref,expected in {"U1":pinmap,"R1":["FB","OUT"],"R2":["GND","FB"],"R3":["RT","GND"],
                                 "C5":["FB","OUT"],"C1":["VIN","GND"],"C2":["VIN","GND"],
                                 "C3":["OUT","GND"],"C4":["OUT","GND"]}.items():
                for i,net in enumerate(expected,1):
                    actual=nodes[ref,str(i)]
                    self.assertEqual("-" if actual.startswith("unconnected-") else actual,net)
            pads=read(f"electronics/ag/{var}/pads.csv")
            p={int(r["pin"]):r for r in pads if r["ref"]=="J1"}
            self.assertEqual(set(p),{2,3,4,5})
            for j,(inn,out) in enumerate(zip(("VIN","GND","GND","OUT"),(source,"GND","GND",rail)),2):
                self.assertEqual(nodes["J1",str(j)],inn)
                net,x,y,*_=PADS[var+"."+str(j)]
                self.assertEqual(net,out)
                np.testing.assert_allclose([x,y],[-98+float(p[j]["x_mm"]),cy-float(p[j]["y_mm"])])
            cam=ROOT/"exports/cam"/key
            placement=read(cam/"placement.csv")
            self.assertEqual(len(placement),9)
            self.assertEqual(float(next(r for r in placement if r["Ref"]=="U1")["Rot"]),180.)
            self.assertTrue({".gbl",".gtl",".g1",".g2",".gtp",".drl",".gts",".gbs",".gm1",".gto"}<={p.suffix for p in cam.iterdir()})
            self.assertTrue((ROOT/"exports"/(key+".pdf")).is_file())

    def test_source_limits(self):
        v=report("ag-power")
        self.assertEqual((v["servo"],v["logic"]),(list(SERVO),list(LOGIC)))
        self.assertLess(max(SERVO),5.5)
        self.assertLess(max(LOGIC),5.25)
        self.assertGreater(v["adverse_servo"],4.8)
        self.assertGreater(v["adverse_logic"],4.75)
        self.assertGreater(v["nominal"][3]-v["fixed"][3],.175)
        self.assertGreater(6-v["peak_servo_load_A"],2.95)
        self.assertGreater(v["trips"],0)
        self.assertTrue(0<v["step_within"]<v["step_cases"])
        b=Bench(compact=True)
        self.assertAlmostEqual(b.r.gate.p.output,5.22)
        self.assertAlmostEqual(b.r.gate.p.logic_v,5.02)
        self.assertAlmostEqual(b.r.drive.level.kg,MOUNT_KG)

    def test_trials(self):
        data=report("ag")
        for group,count in (("new",640),("plan",704),("reaction",320)):
            self.assertEqual(data[group]["passed"],count)
        self.assertEqual(data["plan"]["stopped"],96)
        self.assertEqual(data["cuts"]["cases"],960)
        self.assertLess(data["cuts"]["max_drop"],5)
        rows=read(OUT/"ag-new.csv")
        self.assertEqual(len(rows),640)
        self.assertEqual({float(r["bracket_g"]) for r in rows},{MOUNT_KG*1000})
        self.assertEqual({round(float(r["servo_setting_V"]),5) for r in rows},{round(v,5) for v in SERVO})
