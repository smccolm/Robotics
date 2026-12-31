"""TB-N01 release checks from KiCad through the Compact V2 load cases."""
import csv
import json
import unittest

import numpy as np
from sexpdata import loads

from compact_display import read, stamp
from compact_plane import thickness
from design import ROOT, OUT
from harness_check import N_PATH, pulse_test
from monitor_board import BOARD_MM, COPPER_UM, DIR, ROUTE, stackup
from monitor_copper import path, sheet_ohm
from monitor_load import LIMIT_A
from protocol import TRIPS


def table(path):
    with path.open(encoding="utf8") as f:
        return list(csv.DictReader(f))


class MonitorLoad(unittest.TestCase):
    def test_stack_from_design_to_inspector(self):
        text = (DIR/"Monitor.kicad_pcb").read_text()
        self.assertIn(stackup(),text)
        self.assertIn(ROUTE,(DIR/"Monitor.kicad_sch").read_text())
        design = thickness(loads(text))
        self.assertEqual(design,{"F.Cu":.07,"B.Cu":.07})
        job = json.loads((ROOT/"exports/cam/monitor/Monitor-job.gbrjob").read_bytes())
        cards = read("compact-cards")
        info = cards["boards"]["N01"]
        for layers,name,kind,gauge in ((job["MaterialStackup"],"Name","Type","Thickness"),
                                        (info["layers"],"name","type","thickness")):
            self.assertEqual({l[name]:l[gauge] for l in layers if l[kind]=="Copper"},design)
            self.assertEqual([l[gauge] for l in layers if l[kind]=="Dielectric"],[1.44])
            self.assertAlmostEqual(sum(l.get(gauge,0) for l in layers),BOARD_MM)
        self.assertEqual(job["GeneralSpecs"]["BoardThickness"],BOARD_MM)
        self.assertEqual(info["thickness"],BOARD_MM)
        self.assertEqual(info["counts"],dict(pad=6,via=5,mount=2))
        # Copper belongs inside the laminate. Only the solder finish reaches
        # the retained U1 feet. Suppress all legacy copper and barrel meshes.
        name = "Base/Monitor_PCB_1"
        code, pose = cards["mounts"][name]
        self.assertEqual(code,"N01")
        upper = pose[-1]+info["thickness"]/2
        self.assertAlmostEqual(upper,53.90)
        front, = (l for l in info["layers"] if l["name"]=="F.Cu")
        _, solder, start = info["finish"]
        self.assertAlmostEqual(start,front["z"]+front["thickness"]/2)
        leads = []
        for part in read("af-model")["parts"]:
            if part[0].startswith(("Base/Monitor_Copper_","Base/Monitor_Barrel_")):
                self.assertEqual(cards["replaced"][part[0]],name)
            if part[0].startswith("Base/Monitor_U1_lead_"):
                leads.append(part[5][2])
        self.assertEqual(len(leads),16)
        for z in leads:
            self.assertAlmostEqual(pose[-1]+start+solder,z,places=4)
        self.assertEqual(read("monitor-load")["selected_um"],COPPER_UM)
        for source in ("registered","integrated","current","compact"):
            row, = (r for r in table(ROOT/"fabrication"/source/"make.csv") if r["id"]=="TB-N01")
            self.assertEqual(row["route"],ROUTE)
        self.assertIn("Found 0 DRC violations",(OUT/"monitor-drc.txt").read_text())
        self.assertIn("Found 0 unconnected pads",(OUT/"monitor-drc.txt").read_text())
        self.assertIn("ERC messages: 0",(OUT/"monitor-erc.txt").read_text())

    def test_budget(self):
        report = read("monitor-load")
        for file,digest in report["sources"].items():
            self.assertEqual(stamp(ROOT/file),digest,file)
        squares = sum(path(n,.025)[0] for n in ("SW","RAW"))
        self.assertEqual(report["budget_mOhm"],N_PATH*1000)
        self.assertEqual(report["ceiling_A"],LIMIT_A)
        self.assertLess(35,report["required_nominal_um"])
        self.assertLess(report["required_nominal_um"],70)
        rows = table(OUT/"monitor-load.csv")
        self.assertEqual(len(rows),36)
        for r in rows:
            gauge = float(r["nominal_um"])*float(r["copper_ratio"])
            estimate = squares*sheet_ohm(gauge,float(r["temp_C"]))*1000
            self.assertAlmostEqual(float(r["copper_mOhm"])/estimate,1,delta=.005)
            self.assertAlmostEqual(float(r["copper_mW"]),float(r["copper_mV"])*float(r["current_A"]))
            self.assertAlmostEqual(float(r["estimated_path_mOhm"])+float(r["margin_mOhm"]),6.5)
        for um,adverse in report["adverse"].items():
            self.assertEqual(adverse["margin_mOhm"]>0,um=="70")
            self.assertAlmostEqual(adverse["copper_drop_mV"],adverse["copper_mOhm"]*LIMIT_A)
        self.assertEqual(report["physical_checks"],0)

    def test_thermal_refinement(self):
        rows = table(OUT/"monitor-pulse.csv")
        self.assertEqual(len(rows),32)
        for net in ("SW","RAW"):
            for um in ("35","70"):
                for f in ("0.8","1.0"):
                    subset = [r for r in rows if (r["net"],r["nominal_um"],r["copper_ratio"])==(net,um,f)]
                    self.assertEqual(len(subset),4)
                    rise = {}
                    for r in subset:
                        self.assertLess(float(r["energy_error_fraction"]),1e-6)
                        pair = np.array([float(r[k]) for k in ("self_rise_K","total_coupling_rise_K")])
                        self.assertTrue(0<pair[0]<pair[1])
                        rise[float(r["grid_mm"]),float(r["timestep_ms"])]=pair
                    np.testing.assert_allclose(rise[.025,10],rise[.0125,10],rtol=.015)
                    np.testing.assert_allclose(rise[.025,10],rise[.025,5],rtol=.01)

    def test_controller_and_corners(self):
        data = read("monitor-load")
        drives = table(OUT/"ag-new.csv")+table(OUT/"ag-plan.csv")
        mission = data["missions"]
        self.assertEqual(mission["cases"],len(drives))
        self.assertEqual(mission["peak_A"],max(float(r["peak_pack_A"]) for r in drives))
        self.assertLess(mission["peak_A"],data["acceptance_model"]["highest_accepted_A"])
        for sample in data["controller"]:
            ms,code = pulse_test(dict(shunt_V=11.2,pack_A=sample["reading_A"]),three_series=True)
            self.assertEqual((ms,TRIPS[code]),(sample["trip_ms"],sample["state"]))
        self.assertEqual([r["state"] for r in data["controller"]],["armed"]+["overcurrent"]*3)
        rows = table(OUT/"monitor-corners.csv")
        self.assertEqual(len(rows),432)
        base = table(OUT/"ag-dc.csv")
        self.assertEqual(len(base),144)
        for ref,spec,light,heavy in zip(base,rows[:144],rows[144:288],rows[288:],strict=True):
            for key,value in ref.items():
                if key in ("path","trip","ms","failures"):
                    self.assertEqual(value,spec[key])
                else:
                    self.assertAlmostEqual(float(value),float(spec[key]),places=7)
            for key in ("path","ocv_V","servo_setting_V","logic_setting_V"):
                self.assertEqual(spec[key],light[key])
                self.assertEqual(spec[key],heavy[key])
            self.assertGreater(float(heavy["bus_V"]),float(light["bus_V"]))
            if float(ref["ocv_V"])>=11.2:
                self.assertFalse(any(r["failures"] for r in (spec,light,heavy)))
        self.assertTrue(any(r["failures"] for r in base))
        self.assertTrue(all(c["highest_accepted_A"]<LIMIT_A for c in data["comparison"]))


if __name__=="__main__":
    unittest.main()
