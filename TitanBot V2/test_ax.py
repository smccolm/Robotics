"""Cross-check the real compact firmware loop against the AX traces."""
import json
import unittest
from deck import read
from timing_study import OUT,run,flags,EXAMPLES,plan


class Actuation(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.old=json.loads((OUT/"ax-previous.json").read_bytes())
        cls.now=json.loads((OUT/"ax-compact.json").read_bytes())

    def test_host_firmware(self):
        self.assertIn("COMMAND_FEEDBACK",flags())
        self.assertIn("VERIFIED_PWM",flags())
        names,cases=plan()
        # Recompile the current release. Do not rely on stored summary counts.
        traces=[(k,q) for k,q in zip(names,cases) if q[-1]]
        self.assertEqual(len(traces),20*len(EXAMPLES))
        for (name,q),(fields,events) in zip(traces,run([q for k,q in traces]),strict=True):
            self.assertEqual(self.now["examples"][name][q[4]//50],dict(**fields,events=events))

    def test_healthy_transactions(self):
        for data in (self.old,self.now):
            ok=data["examples"]["nominal"][0]
            self.assertEqual([x[2] for x in ok["events"] if x[1] in
                              ("ready","volts","amps","probeA","probeB","write","verify")],[5]*5+[14,19])
            self.assertEqual((ok["trip"],ok["age_ms"],ok["enabled"],ok["inhibit"]),(1,20,1,0))
            self.assertTrue(ok["pwm"]<0)
            self.assertEqual(ok["last_on_us"],58*90+7*30+20+8*3)
            self.assertEqual(data["groups"]["ordinary"]["cases"],2400)

        for mode in ("compact","previous"):
            runs=read(OUT/f"ax-run-{mode}.csv")
            self.assertEqual(len(runs),64)
            for r in runs:
                if mode=="compact" and int(r["overhead_us"])==800:
                    self.assertEqual((r["scans"],r["enabled"],r["trip"]),("1","0","7"))
                    continue
                self.assertGreaterEqual(int(r["duration_us"]),60000000)
                self.assertEqual((r["enabled"],r["trip"]),("1","1"))
                if mode=="compact":self.assertLess(int(r["max_publish_us"]),10000)
                if int(r["overhead_us"])<=250:
                    self.assertGreater(int(r["scans"]),5900)
                    self.assertEqual(int(r["work_over_10ms"]),0)

    def test_old_and_new_deadlines(self):
        before=self.old["groups"]
        after=self.now["groups"]
        for path in ("first_late","driving_late"):
            self.assertEqual(before[path]["late"],2800)
            self.assertEqual(after[path]["renewed"],0)
        self.assertEqual(before["boundary"]["writes"],72)
        self.assertEqual(after["boundary"]["writes"],0)
        self.assertEqual(after["boundary"]["renewed"],88)
        self.assertEqual(after["silence"]["cases"],400)
        self.assertGreater(before["silence"]["overrun"],15000)
        self.assertLess(after["silence"]["overrun"],1000)
        for x in self.now["examples"]["silent"]:
            self.assertTrue(0<=x["first_off_us"]-x["remaining_us"]<1000)
            self.assertEqual((x["enabled"],x["inhibit"]),(0,1))

    def test_braking_and_stop(self):
        for name,trip in (("brake",2),("range",10)):
            for x in self.now["examples"][name]:
                self.assertEqual((x["enabled"],x["inhibit"],x["trip"],x["brake"],x["pwm"]),(1,1,trip,1,0))
        for x in self.now["examples"]["stop"]:
            self.assertEqual((x["enabled"],x["inhibit"],x["trip"]),(0,1,0))

    def test_failure_controls(self):
        after=self.now["groups"]
        self.assertEqual(after["timer_masked"]["enabled"],400)
        for x in self.now["examples"]["bank"]:
            self.assertEqual((x["enabled"],x["inhibit"],x["bank"],x["trip"]),(0,1,1,7))
        for x in self.now["examples"]["post"]:
            self.assertLess(x["first_off_us"]-x["last_on_us"],20000)
            self.assertTrue(x["watchdog"])
        self.assertEqual(after["nack"]["enabled"],0)
        self.assertEqual(after["slow_brake"]["enabled"],0)


if __name__=="__main__":unittest.main()
