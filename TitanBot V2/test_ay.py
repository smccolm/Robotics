"""Independent checks on the S3 one-shot output, recovery and Z02 paths."""
import json
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory
import unittest
import numpy as np
from deck import read,OUT,ROOT
from timing_study import compile_board,pulse_cases,SOFTWARE
from pulse_scope import netlist,CIR,CASES


def rows(name):
    return read(OUT/("ay-"+name+".csv"))


class HardwarePermit(unittest.TestCase):
    def test_real_firmware(self):
        (ROOT/".cache").mkdir(exist_ok=True)
        with TemporaryDirectory(dir=ROOT/".cache") as tmp:
            binary=compile_board(Path(tmp),False)
            self.assertEqual(pulse_cases(binary),[list(r.values()) for r in rows("pulse")])
            lines=subprocess.check_output([binary,"resume"],cwd=tmp,text=True).splitlines()
            self.assertEqual([r.split(",") for r in lines],[list(r.values()) for r in rows("resume")])

    def test_missed_service_and_frozen_processor(self):
        old,cur=[json.loads((OUT/f"ax-{k}.json").read_bytes()) for k in ("software","compact")]
        self.assertEqual(old["source"],SOFTWARE)
        for mode in ("timer_masked","freeze_after"):
            self.assertEqual(old["groups"][mode]["enabled"],400)
            g=cur["groups"][mode]
            self.assertEqual((g["enabled"],g["cases"],g["stale"]),(0,400,0))
            self.assertEqual(g["renewed"],0 if mode=="timer_masked" else 400)
        for x in cur["examples"]["after"]:
            a=x["first_off_us"]
            self.assertEqual(a,x["remaining_us"]-256)
            self.assertEqual(x["watchdog"],0)
            self.assertEqual([k for t,k,v in x["events"] if t==a],["compare","EN","OE"])
        self.assertEqual(cur["groups"]["lost_brake"]["renewed"],400)

    def test_margin(self):
        old,new=rows("early"),rows("pulse")
        self.assertEqual(len(old),2107)
        late=[]
        for x,y in zip(old,new,strict=True):
            self.assertEqual(list(x.values())[:3],list(y.values())[:3])
            if y["condition"] not in ("drive","braking","expiry"):continue
            late.append(int(x["cut_us"])-int(x["due_us"]))
            self.assertTrue(0<int(y["cut_us"])<int(y["due_us"]))
            self.assertEqual((y["compare"],y["enabled"],y["inhibit"]),("1","0","1"))
            # The trace starts during motion. Exactly one rising inhibit
            # edge is needed on entry to braking and none on refresh.
            if y["condition"]=="braking":self.assertEqual(y["oe_edges"],"1")
        self.assertEqual(len(late),1500)
        self.assertGreater(max(late),150)

    def test_hardware_failures(self):
        records=rows("pulse")
        self.assertEqual(len([r for r in records if r["ready"]=="0"]),7)
        for r in records:
            c=r["condition"]
            self.assertEqual(r["restarts"],"0")
            if c=="halt_all":
                self.assertEqual((r["enabled"],r["inhibit"],r["cut_us"]),("1","0","-1"))
                continue
            self.assertEqual((r["enabled"],r["inhibit"]),("0","1"))
            if c=="no_compare":
                self.assertEqual((r["compare"],r["peak"]),("0","1"))
                self.assertLess(int(r["cut_us"]),int(r["due_us"]))
            if c=="direct_cut":self.assertEqual(r["fault"],"1")
            if c in ("halt_refresh","ignore_sync","serviced"):self.assertEqual(r["watchdog"],"1")
            if c.endswith("_boot"):self.assertEqual(r["ready"],"0")

    def test_resumption(self):
        trials=rows("resume")
        self.assertEqual(len(trials),96)
        self.assertEqual({int(r["interrupt_first"]) for r in trials},{0,1})
        self.assertEqual({int(r["dropped"]) for r in trials},{0,1})
        for r in trials:
            self.assertEqual(tuple(r[k] for k in ("woke","tripped","enabled","inhibit")),("0","1","0","1"))

    def test_loaded_receivers(self):
        self.assertEqual(netlist(),CIR.read_text(encoding="ascii"))
        cases=json.loads((OUT/"ay-scope.json").read_bytes())
        self.assertEqual(set(cases),set(CASES))
        for k,v in cases.items():
            a=np.asarray(v["volts"])
            t=np.asarray(v["ns"])
            self.assertEqual(a.shape,(len(t),5))
            self.assertTrue(np.all(np.diff(t)>0))
            self.assertGreater(min(a[0,2:4]),2.5)
            self.assertLess(a[0,4],.84)
            for name,failed,bad in (
                ("sleep_ns",("enheld","both","shift"),a[:,2:4].max(axis=1)>.5),
                ("oe_ns",("both",),a[:,4]<2.74)):
                if k in failed:
                    self.assertIsNone(v[name])
                    self.assertTrue(bad[-1])
                else:
                    self.assertAlmostEqual(t[np.where(bad)[0][-1]+1],v[name],delta=t[1]-t[0])
        self.assertGreater(cases["open"]["oe_ns"],1000)
        self.assertGreater(cases["heavy"]["sleep_ns"],cases["normal"]["sleep_ns"])


if __name__=="__main__":unittest.main()
