"""Replay the opt-in S3 slow-clock expiry and inspect the receiver voltages."""
import csv
import json
import unittest
from collections import Counter
from rtc_study import OUT, FIELDS, SCAN, compile_trials
from rtc_scope import circuit, CASES, CIR


def read(key):
    with (OUT/(key+".csv")).open(newline="",encoding="utf-8-sig") as f:
        return list(csv.DictReader(f))


def load(key):
    return json.loads((OUT/(key+".json")).read_bytes())


def trials(key="watchdog"):
    return [{k:(int(v) if k!="case" else v) for k,v in x.items()}
            for x in read("bb-"+key)]


class RtcTests(unittest.TestCase):
    def test_board_replay(self):
        for prototype,name in [(True,"initial"),(False,"watchdog")]:
            rows,train,scans=compile_trials(prototype)
            saved=read("bb-"+name)
            self.assertEqual(list(saved[0]),FIELDS)
            self.assertEqual(len(rows),10610)
            for x,y in zip(rows,saved,strict=True):
                self.assertEqual(x,list(y.values()))
            if not prototype:
                saved=read("bb-scans")
                self.assertEqual(list(saved[0]),["group",*SCAN])
                for x,y in zip(scans,saved,strict=True):
                    self.assertEqual(x,list(y.values()))
                self.assertEqual([x.split(",") for x in train.splitlines()],
                                 [list(x.values()) for x in read("bb-healthy")])

    def test_deadlines(self):
        old,new=trials("initial"),trials()
        errors=Counter()
        slacks=[]
        resets=0
        fields="case rc_hz pad_delay_us phase_us lag_us scan_us budget_us".split()
        for a,b in zip(old,new,strict=True):
            self.assertEqual([a[k] for k in fields],[b[k] for k in fields])
            if b["case"] not in ("halt_all","expiry","brake"):
                continue
            self.assertEqual((a["hold"],b["hold"]),(237,193))
            self.assertEqual((b["enabled"],b["inhibit"],b["feeds"],b["rises"]),(0,1,0,0))
            self.assertGreaterEqual(b["release_us"],0)
            if a["release_us"]>a["budget_us"]:
                errors["delayed" if a["lag_us"] else a["case"]]+=1
            slacks.append(b["budget_us"]-b["release_us"])
            if b["reset_us"]<0:
                self.assertLessEqual(b["release_us"],b["lag_us"])
                continue
            resets+=1
            self.assertEqual(b["release_us"],b["reset_us"]+b["pad_delay_us"])
            # Two slow ticks per raw count. Quantize the feed phase and
            # the reset instant independently of the C++ implementation.
            ticks=(b["reset_us"]-b["last_feed_us"])*b["rc_hz"]/1e6
            self.assertTrue(385<ticks<386.17)
        self.assertEqual(errors,{"expiry":139,"delayed":1508})
        self.assertEqual((resets,len(slacks),min(slacks)),(7700,9500,108))

    def test_unsafe_controls_and_startup(self):
        rows=trials()
        refused=[x for x in rows if not x["ready"]]
        self.assertEqual({r["case"] for r in refused},
            set("warm reset foreign bootloader wrong_clock delay zero short long ignore".split()))
        for x in refused:
            self.assertEqual((x["enabled"],x["inhibit"],x["feeds"],x["hold"]),(0,1,0,0))
        for case in "no_rc only_rc counter_live pads frozen_time register mux serviced fault stuck_cut stop".split():
            block=[r for r in rows if r["case"]==case]
            self.assertEqual(len(block),100)
            for r in block:
                unsafe=case in ("pads","no_rc")
                self.assertEqual((r["enabled"],r["inhibit"]),(int(unsafe),int(not unsafe)))
                self.assertEqual(r["release_us"]<0,unsafe)
                self.assertEqual(r["reset_us"]<0,case in ("no_rc","only_rc","serviced","fault","stop"))
                self.assertEqual(r["failed"],int(case in ("register","mux")))
                self.assertLessEqual(r["release_us"],r["budget_us"])

    def test_motion_and_brake(self):
        runs=read("bb-healthy")
        self.assertEqual(len(runs),64)
        self.assertEqual(runs,read("ax-run-compact"))
        rows=read("bb-scans")
        self.assertEqual(len(rows),10318)
        self.assertFalse(any(int(x["late_pwm"]) for x in rows))
        for group,expected,n in [("lost_brake","111",400),("driving_late","001",2800),
                                 ("first_late","001",2800)]:
            states=["".join(x[k] for k in ("enabled","brake","inhibit")) for x in rows if x["group"]==group]
            self.assertEqual(Counter(states),{expected:n})

    def test_trace_thresholds(self):
        self.assertEqual(CIR.read_text(encoding="ascii"),circuit())
        data=load("bb-scope")
        self.assertEqual(set(data),set(CASES))
        records=read("bb-receivers")
        self.assertEqual([x["case"] for x in records],list(CASES))
        for row in records:
            k=row["case"]
            trace=data[k]
            self.assertEqual([float(v) for v in list(row.values())[3:]],trace["final"])
            for name,bad in (("sleep_ns",lambda v:max(v[2:4])>.5),("oe_ns",lambda v:v[4]<2.74)):
                last=max(t for t,v in zip(trace["ns"],trace["volts"],strict=True) if bad(v))
                cut=trace[name]
                if last==trace["ns"][-1]:
                    self.assertIsNone(cut)
                    self.assertEqual(row[name],"")
                else:
                    self.assertEqual(cut,float(row[name]))
                    self.assertTrue(last<=cut<=last+5.5)
        self.assertEqual({k for k,r in data.items() if r["sleep_ns"] is None},{"held","oehighz","offset"})
        self.assertEqual({k for k,r in data.items() if r["oe_ns"] is None},{"held"})
        self.assertLess(max(data["release"][n] for n in ("sleep_ns","oe_ns")),181)

    def test_linked_image(self):
        m=load("bb-image")
        self.assertEqual(m["firmware"],load("firmware-rtc"))
        self.assertEqual(m["firmware"]["environment"],"compact_rtc_3v3")
        self.assertFalse(m["firmware"]["upload"])
        self.assertEqual(m["sections"]["guardRTC"]["section"],".dram0.bss")
        self.assertEqual(set(m["direct_calls"]),{"checkPermit(void*)","opened()","bridgeFell()"})
        for name,calls in m["direct_calls"].items():
            for function in [name,*calls]:
                self.assertEqual(m["sections"][function]["section"],".iram0.text")
