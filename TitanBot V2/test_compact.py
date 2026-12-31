"""Independent checks of the exported AF deck, installation and simulation record."""
import unittest
import json
import zipfile
import hashlib
import xml.etree.ElementTree as ET
from collections import Counter
import numpy as np
from deck import layout, MECH, PADS, FAB, OUT, read, ROOT
from compact_wires import migration
from compact_controls import inspect_stl


def report(key):
    return json.loads((OUT/("af-"+key+".json")).read_bytes())


class Compact(unittest.TestCase):
    def test_schematic_netlist(self):
        layout()
        contacts=read("electronics/deck/contacts.csv")
        self.assertEqual(len(contacts),len(PADS))
        nodes={(node.get("ref"),node.get("pin")):net.get("name").lstrip("/")
               for net in ET.parse(OUT/"Deck.xml").findall(".//net")
               for node in net.findall("node")}
        for r in contacts:
            k=r["group"]+"."+r["pin"]
            self.assertEqual(PADS[k][0],r["net"])
            if r["net"]:self.assertEqual(nodes[r["ref"],r["pin"]],r["net"],k)
        drc=(OUT/"af-drc.txt").read_text()
        for key in ["DRC violations","unconnected pads","Footprint errors"]:
            self.assertIn("Found 0 "+key,drc)
        self.assertIn("ERC messages: 0",(OUT/"af-erc.txt").read_text())
        self.assertEqual(len(report("routes")),110)
        for path in report("routes"):
            for point,pin in [(path["path"][0],"a"),(path["path"][-1],"b")]:
                net,x,y,*_=PADS[path[pin]]
                self.assertEqual(path["net"],net)
                np.testing.assert_allclose(point[:2],[x,y],atol=.126)

    def test_logic(self):
        p=layout()
        for ref,nets in {
            "SW1":["","FUSED","SW","","",""], "SW2":["","RAW","ACT","","LOOP","RUN_OK"],
            "F1":["PACK","FUSED"],"MON":["SW","RAW"],"R9":["ECHO5","ECHO3"],
            "R5":["ECHO3","GND"],"AA2":["VS","GND"],"AA3":["LOOP"],"AA4":["V5"],
            "BLE":["V33","GND","BLE_RX","BLE_TX"],"AA1":["GND","PWM_OE","SCL","SDA","V33"]
        }.items():
            self.assertEqual([p[ref+"."+str(i+1)][0] for i in range(len(nets))],nets)
        for i in range(10):
            for pin,n in enumerate((f"T{i}","GND"),1):
                for ref in ("NT","QT"):self.assertEqual(p[f"{ref}{i}.{pin}"][0],n)
        self.assertEqual(p["Z1.7"][0],p["J3.9"][0])
        self.assertEqual(p["J3.7"][0],"ECHO3")
        for i,n in zip("LMS",("V5","VM","VS")):
            self.assertEqual(p[i+".5"][0],n)
            self.assertEqual(p[i+".2"][0],"RAW" if i=="L" else "ACT")

    def test_harness(self):
        p=layout()
        w=report("wires")
        self.assertEqual(len(w),70)
        self.assertEqual(migration(w),[list(row.values()) for row in read(FAB/"migration.csv")])
        self.assertEqual(len(migration(w)),144)
        self.assertEqual(len({k["id"] for k in read(FAB/"migration.csv")}),144)
        for wire in w:
            self.assertGreater(wire["bend"],wire["r"])
            if wire["name"]=="RF":
                self.assertGreater(wire["bend"],10.4)
                self.assertAlmostEqual(wire["mm"]+2.69/2,150,places=5)
                self.assertEqual(wire["supplier_mm"],150)
            for end,point in [("start",wire["points"][0]),("end",wire["points"][-1])]:
                if wire[end] in p and (end=="start" or wire[end].startswith("NT")):
                    net,x,y,*_=p[wire[end]]
                    self.assertEqual(net,wire["net"])
                    np.testing.assert_allclose([x,y],point[:2])
        ports=read(FAB/"service.csv")
        self.assertEqual(len(ports),29)
        self.assertTrue(all(r["deck_pin"]!=r["device"] for r in ports))
        lower=[float(r["lift_reserve_mm"]) for r in ports if r["side"]=="lower"]
        self.assertEqual(len(lower),20)
        self.assertGreaterEqual(min(lower),7)
        rows=read("results/af-fit.csv")
        self.assertGreater(len(rows),20)
        self.assertTrue(all(float(r["gap_mm"])>0 for r in rows))
        self.assertGreater(report("comparison")["reduction_pct"],75)

    def test_print_and_structure(self):
        self.assertEqual(report("controls")["positions"],102)
        for ref in ("AF02","AF07","AF08"):
            file=FAB/(ref+".stl")
            volume=report("controls")["volume_mm3"] if ref=="AF02" else report("parts")[ref]["volume_mm3"]
            inspect_stl(file,volume)
        for key in ("fea","flex"):
            rows=read(OUT/("af-"+key+".csv"))
            self.assertEqual(len(rows),12)
            self.assertLess(max(float(r["residual_N"]) for r in rows),1e-4)
            self.assertLess(max(float(r["max_mm"]) for r in rows),.6)
        for r in read(FAB/"make.csv"):
            self.assertFalse(r["material"].startswith(("6061","7075")))
        layout()
        self.assertEqual(sum(x>-126 and d>=3 for x,y,d,r in MECH),16)
        self.assertEqual([(x,y,d) for x,y,d,r in MECH if d<3],[(-31.90,12.99,2.5)])

    def test_installed(self):
        model=report("model")
        self.assertEqual(model["sha256"],hashlib.sha256((FAB/"compact.bin").read_bytes()).hexdigest())
        drives=Counter(row[0].split("/")[0] for row in model["parts"] if row[1]=="drive")
        self.assertEqual(drives,{"FL":67,"FR":67,"RL":67,"RR":67})
        self.assertEqual({r[0] for r in model["parts"] if r[1]=="drive"},
            {r["path"] for r in read("fabrication/current/instances.csv")
             if r["path"].split("/")[0] in drives and "/AD0" not in r["path"]})
        proof=report("installed")
        self.assertEqual(proof["items"],len(model["parts"])+len(report("wires")))
        with zipfile.ZipFile(FAB/"TitanBot-AF.zip") as z:
            self.assertEqual(proof["step"],hashlib.sha256(z.read("TitanBot-AF.step")).hexdigest())

    def test_connector_envelopes(self):
        # Catch part-to-part overlaps that a jacket-only scan cannot find.
        boxes={n:(np.array(lo),np.array(lo)+np.array(scale)*65535)
               for n,g,c,nv,nt,lo,scale,off,idx in report("model")["parts"]}
        for n,(lo,hi) in boxes.items():
            features=("Header_","Plug_","Pin_","Terminal_","Core_","Sleeve_")
            if not n.startswith(features):continue
            ref=n.split("_")[1].split(".")[0]
            for other,(a,b) in boxes.items():
                # Mating parts share their bounding boxes. Their solid fits
                # and board bores are checked separately in test_xh.
                if other.startswith(features) and other.split("_")[1].split(".")[0]==ref:continue
                if n.startswith("Pin_") and (other=="AF01" or other=="AF07" and ref in ("RL","RR")):continue
                overlap=np.minimum(hi,b)-np.maximum(lo,a)
                self.assertLessEqual(float(min(overlap)),.005,(n,other))
        self.assertGreater(boxes["AV_board"][0][0]-boxes["Header_FAN"][1][0],1.5)

    def test_motion(self):
        for key,count in (("new",640),("reaction",320),("resistive",128)):
            rows=read(OUT/("af-"+key+".csv"))
            self.assertEqual(len(rows),count)
            self.assertEqual(sum(int(r["pass"]) for r in rows),count)
        a=read("results/af-plan.csv")
        self.assertEqual(len(a),800)
        for r in a:
            if r["group"] in ("fault","read_error","release_bus"):
                self.assertEqual([r[k] for k in ("latched","power_end","torque_enabled_end")],["1","0","0"])
            else:self.assertEqual(r["pass"],"1")
        cuts=read("results/af-cuts.csv")
        self.assertEqual(len(cuts),960)
        self.assertLess(max(float(r["max_drop_mm"]) for r in cuts),5)
