"""Offline regression checks for Compact V2 4195. Run after regenerating the reports."""
import json,sys,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from boards import HERE,ROOT,DEST
from modules import read,stations
from bench_gate import evaluate,fields,tests
import re

def load(p):return json.loads((HERE/p).read_text(encoding="utf8"))
def pads(file):
    result={}
    ref=None
    for line in file.read_text(encoding="utf8").splitlines():
        start=re.match(r'\(footprint "\w+:([^"]+)"',line)
        if start:ref=start[1]
        p=re.match(r'\(pad "(\d+)".*?\(net \d+ "/?([^"]+)"',line)
        if p:result[f"{ref}.{p[1]}"]=p[2]
    return result

class Test4195(unittest.TestCase):
    def test_artwork(self):
        for k,n in dict(Deck=4,AG01=4,Return=2,Monitor=2,Hub=2,Axle=2,Edge=4,Paired=2).items():
            drc=(HERE/f"checks/{k}-drc.txt").read_text()
            for key in ("DRC violations","unconnected pads","Footprint errors"):
                self.assertIn("Found 0 "+key,drc)
            self.assertIn("Errors 0  Warnings 0",(HERE/f"checks/{k}-erc.txt").read_text())
            job=load(f"cam/{k}/{k}-job.gbrjob")
            self.assertEqual([x["Thickness"] for x in job["MaterialStackup"] if x["Type"]=="Copper"],[.035]*n)
            for r in job["FilesAttributes"]:self.assertTrue((HERE/"cam"/k/r["Path"]).is_file())
            src=(DEST/k/(k+".kicad_pcb")).read_text(encoding="utf8")
            self.assertEqual(len(re.findall(r'\(type "copper"\)\(thickness 0?\.035\)',src)),n)
        self.assertIn("Pololu 2850",(DEST/"Deck/Deck.kicad_pcb").read_text())
        for k,pn in zip("LS",["MCS04020D1002BE100","ERA-2AEB9761X"]):
            values={r["ref"]:r["part"] for r in read(DEST/f"AG01/{k}.csv")}
            self.assertEqual(values["R2"],pn)
    def test_continuity(self):
        src={k:pads(DEST/k/(k+".kicad_pcb")) for k in ("Axle","Hub","Deck","Monitor")}
        src["AA01"]=pads(DEST/"Edge/Edge.kicad_pcb")
        self.assertEqual([src["AA01"][k] for k in ("R99.1","R99.2")],["V5","PWM_OE"])
        src["Z02"]=pads(DEST/"Return/Return.kicad_pcb")
        src["Q01"]=pads(DEST/"Paired/Paired.kicad_pcb")
        wires=read(HERE/"connections.csv")
        self.assertEqual(len(wires),175)
        self.assertEqual(len({w[p] for w in wires for p in ("source","destination")}),350)
        self.assertEqual(len({(w["disconnect"],w["pin"]) for w in wires}),175)
        motor=["GND","A","B","V33","OUTA","OUTB"]
        for w in wires:
            a,b,n=w["source"],w["destination"],w["net"]
            for t in (a,b):
                if ".PH." in t:
                    signal=motor[int(t[-1])-1]
                    self.assertEqual(n,t[:2]+"_"+signal if signal.startswith("OUT") else signal)
                elif ".Hub." in t:self.assertEqual(src["Hub"][t.split(".Hub.")[1]],n)
                elif t.startswith(("F.J","R.J")):
                    net=src["Axle"][t[2:]]
                    if n in ("A","B","SDA","SCL"):
                        n={"SDA":"A","SCL":"B"}.get(n,n)
                        letter,part=w["disconnect"].split("-")
                        self.assertEqual(t[0],letter[0])
                        self.assertEqual(net,part+str(int(letter in ("FL","RR")))+n)
                    else:self.assertEqual(net,n)
                elif t.startswith(("N01.","Q01.","AA01.","Z02.")):
                    card,pin=t.split(".",1)
                    self.assertEqual(src["Monitor" if card=="N01" else card][pin],n)
                elif t.startswith(("X","QT","NT","AA1.","AA2.","AA3.","AA4.","Z1.","Z2.")) and not t.startswith("XM."):
                    alias={("ENCF","TX"):"ENC_FR",("ENCF","ID"):"ENC_FL",("ENCR","TX"):"ENC_RL",("ENCR","ID"):"ENC_RR"}
                    self.assertEqual(src["Deck"][t],alias.get((w["disconnect"],n),n),t)
        for k in ["FL","FR","RL","RR"]:
            self.assertEqual(sum(k+".PH." in w[p] for w in wires for p in ("source","destination")),6)
        self.assertEqual([src["Axle"][f"U1.{i}"] for i in [2,3,4,5,15,14,13,12]],
                         "M0A M0B H0A H0B M1A M1B H1A H1B".split())
    def test_mechanical(self):
        self.assertEqual(set(load("checks/mechanical.json")),set("FL FR RL RR".split()))
        trials=load("checks/access.json")["trials"]
        self.assertEqual(len(trials),39)
        docks=load("checks/docks.json")
        self.assertEqual(len(docks),12)
        for row in trials+docks:
            self.assertGreater(row["compared"],0,row["path"])
            self.assertFalse(row["overlaps"],row["path"])
        for r in read(HERE/"make.csv"):
            if r["solid"].startswith(("cad/","boards/")):self.assertTrue((HERE/r["solid"]).is_file())
        self.assertEqual(len(read(HERE/"docks.csv")),len(stations))
    def test_power(self):
        heat=read(HERE/"checks/heat.csv")
        self.assertEqual(len(heat),32)
        self.assertLess(max(float(r["error"]) for r in heat),1e-6)
        power=load("checks/power.json")
        self.assertEqual([r["pass_6p5"] for r in power["monitor"]],[0,0,1,1])
        self.assertEqual(sum(r["failed"] for r in power["full_load"]),0)
        rows=read(HERE/"checks/power.csv")
        self.assertEqual(len(rows),360)
        region=[r for r in rows if float(r["ocv_V"])>=11.6 and float(r["VM_A"])<=2.]
        self.assertEqual(len(region),108)
        self.assertFalse(any(r["failures"] for r in region))
        self.assertTrue(all("guard" in r["failures"] for r in rows if r["failures"]))
        self.assertTrue(any(r["failures"] for r in rows))
        s=load("checks/steps.json")
        self.assertEqual((s["cases"],s["pass_count"]),(13824,13824))
        self.assertTrue(4.8<=s["lowest_V"]<s["highest_V"]<=5.5)
    def test_converter_comparison(self):
        rows=read(HERE/"checks/converters.csv")
        index=lambda k:{tuple(r[f] for f in ("link_mm","h","eff","ambient","package_K_W")):r for r in rows if r["layout"]==k}
        heavy,light,bonded=map(index,("heavy","common","bonded"))
        self.assertEqual(len(heavy),162)
        self.assertEqual(heavy.keys(),bonded.keys())
        self.assertTrue(any(light[k]["cyclic_ok"]<heavy[k]["cyclic_ok"] for k in heavy))
        for label in ("cyclic_ok","steady_ok"):
            self.assertTrue(all(bonded[k][label]>=heavy[k][label] for k in heavy))
        guards=load("checks/cooling.json")
        self.assertEqual(len(guards),2)
        self.assertTrue(all(r["min_wall_mm"]>=1 and r["roof_mm"]>=2 for r in guards))
    def test_drive(self):
        data=read(HERE/"checks/drive.csv")
        self.assertEqual(len(data),60)
        self.assertEqual(sum(int(r["tracking_faults"]) for r in data),0)
        self.assertLessEqual(max(int(r["stop_ms"]) for r in data),300)
        self.assertEqual(len([r for r in data if r["drive"]=="4195@5"]),36)
        self.assertEqual({r["pattern"] for r in data},{"straight","strafe","pivot","crawl"})
        self.assertIn("720 starts",(HERE/"checks/native.txt").read_text())
    def test_first_article(self):
        self.assertTrue(evaluate(read(HERE/"first-article.csv")))
        simulated=[dict(zip(fields,[*key,key[1],70,4,1,11,4.95,5.42,5,40,200,1,1,1,1,5760,640,6,1])) for key in tests]
        self.assertFalse(evaluate(simulated))
        for field,value in dict(pack_peak_A=4.6,servo_min_V=4.7,fit_ok=0,service_ok=0,
                motor_10turn=5759,hub_10turn=639,stop_ms=310,temp_ok=0,loaded_rpm=65,logic_min_V=float("nan")).items():
            self.assertTrue(evaluate(simulated[:-1]+[{**simulated[-1],field:value}]))
    def test_system_budget(self):
        snapshot=load("checks/consolidation.json")
        current=snapshot["current"]
        self.assertEqual((current["boards"],current["artworks"],current["four_layer"]),(13,8,4))
        self.assertGreater(current["reduction_pct"],45)
        loom=read(HERE/"checks/loom.csv")
        self.assertEqual(len(loom),93)
        self.assertAlmostEqual(current["lead_mm"],sum(float(r['path_mm'])+float(r['bead_tail_mm']) for r in loom))
        for r in loom:
            self.assertLessEqual(float(r['path_mm'])+float(r['bead_tail_mm']),float(r['allowance_mm'])+.01)
        for corner,port in dict(FL=4,FR=2,RL=2,RR=4).items():
            for suffix,j in (("-M",port),("-H",port+1)):
                legs=[r for r in loom if r['branch']==corner+suffix]
                self.assertEqual(len(legs),4)
                self.assertTrue(all(r["destination"].startswith(corner[0]+".J"+str(j)+".") for r in legs))
    def test_lots(self):
        lots=read(HERE/"lots.csv")
        self.assertAlmostEqual(sum(float(r["USD"]) for r in lots),360.90)
        self.assertEqual(sum(int(r["qty"]) for r in lots if r["order"]=="AG01"),10)
        self.assertEqual([r["Cu_layers_35um"] for r in lots if r["order"]=="AA01"],["4"])
if __name__=="__main__":unittest.main()
