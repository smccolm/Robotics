"""Cross-check board topology, equivalent networks, rail margins and the AF live rig."""
import asyncio
import csv
import hashlib
import json
import unittest

import numpy as np
from aiohttp import ClientSession, WSServerHandshakeError
from aiohttp.test_utils import TestServer,unused_port

from compact_bus import network,solve
from compact_plane import artwork,PCB
from compact_power import peak,case
from design import OUT
from lab import Bench,app


class CompactPower(unittest.TestCase):
    def test_copper_release(self):
        data=json.loads((OUT/"af-plane.json").read_bytes())
        self.assertEqual(data["pcb"],hashlib.sha256(PCB.read_bytes().replace(b"\r\n",b"\n")).hexdigest())
        regions,pads,tracks=artwork()
        self.assertEqual(data["tracks"],tracks)
        self.assertEqual(set(regions),{"V5","VS","GND"})
        self.assertEqual(len(pads),264)
        for name,sheet in data["sheets"].items():
            self.assertLess(sheet["max_change_mOhm"],dict(VS=.16,GND=.05,V5=.9)[name])
            self.assertEqual(len(sheet["levels"]),3)
            for level in sheet["levels"]:
                z=np.array(level["impedance"])
                self.assertEqual(z.shape[0],len(sheet["ports"])-1)
                self.assertTrue(np.allclose(z,z.T))
                self.assertGreater(np.linalg.eigvalsh(z).min(),0)
                self.assertLess(level["residual_A"],1e-7)
            self.assertTrue(all(pads[k][0]==name for k in sheet["ports"]))
        self.assertLess(data["sheets"]["VS"]["levels"][-1]["impedance"][0][0],.0062)

    def test_solve(self):
        _,motor,vm,residual=network()
        self.assertLess(residual,1e-8)
        self.assertGreater(min(motor[2:]),max(motor[:2]))
        m0=network(xh=.01)[1]
        np.testing.assert_allclose(np.subtract(motor,m0),.020,atol=1e-9)
        self.assertLess(vm.max(),.039)
        off=solve(11.4,0,0,(0,0,0),(0,0,0),0)
        self.assertAlmostEqual(off["bus"],11.4)
        self.assertAlmostEqual(off["pack_A"],0)
        self.assertAlmostEqual(off["source_loss_W"],0)
        for side in (0,.5,1):
            x=peak(split=side)
            self.assertGreater(x["pack_A"],x["act_A"])
            self.assertGreater(x["source_loss_W"],.1*x["pack_A"]**2)
            self.assertAlmostEqual(x["source_loss_W"]+x["rail_W"],11.4*x["pack_A"])
            self.assertGreater(x["bus"],max(x["inputs"]))
            self.assertGreater(x["inputs"][0],x["inputs"][2])
        self.assertRaises(ValueError,peak,split=2)

    def test_paired_load(self):
        old=case(11.4,5.04,5.,reinforced=False)
        new=case(11.4,5.04,5.)
        self.assertEqual(old[-1],"servo")
        self.assertEqual(new[-1],"")
        self.assertGreater(new[3]-old[3],.055)
        self.assertGreater(new[4]-old[4],.14)
        self.assertLess(new[3],4.81)
        self.assertIn("servo",case(11.4,5.,5.)[-1])
        self.assertIn("logic",case(11.4,5.08,4.8)[-1])
        self.assertIn("trip",case(10.5,5.08,5.08)[-1])
        # BD ground wire gains 1.5 mV. A 1 mOhm contact change still fails.
        mild=case(11.1,5.04,5.,foil=.8,pack=.15,contact=.02)
        self.assertEqual(mild[-1],"")
        self.assertAlmostEqual(mild[3],4.801200,places=5)
        loss=case(11.1,5.04,5.,foil=.8,pack=.15,contact=.02,servo_contact=.011)
        self.assertEqual(loss[-1],"servo")
        self.assertAlmostEqual(mild[3]-loss[3],.003,places=6)
        self.assertIn("servo",case(11.1,5.04,5.,foil=.8,pack=.15,contact=.02,servo_contact=.02)[-1])
        corner=case(11.1,5.08,5.,foil=.8,pack=.15,contact=.02,servo_contact=.02)
        self.assertGreater(corner[3],4.80)
        self.assertAlmostEqual(corner[3],4.811205,places=5)
        for i in range(3):
            stressed=case(11.1,5.08,5.08,pack=.15,contact=.02,level=i)
            self.assertEqual(stressed[-1],"")
            self.assertGreater(stressed[3],4.835)
        with (OUT/"af-threshold.csv").open() as f:
            rows=list(csv.DictReader(f))
        self.assertEqual(len(rows),291)
        for r,sw,v in ((.10,.01,10.85),(.15,.01,11.025),(.15,.02,11.075)):
            for row in rows:
                if float(row["pack_ohm"])==r and float(row["switch_ohm"])==sw:
                    self.assertEqual(not row["failures"],float(row["ocv_V"])>=v)

    def test_motion_results(self):
        with (OUT/"af-live-new.csv").open() as f:
            rows=list(csv.DictReader(f))
        self.assertEqual(len(rows),640)
        self.assertEqual(len({(r["seed"],r["variant"]) for r in rows}),640)
        for row in rows:
            self.assertEqual(row["pass"],"1",row)
            for k,limit in (("min_servo_V",4.8),("min_vm_V",3.),("min_logic_V",4.75),("min_bus_V",10.05)):
                self.assertGreaterEqual(float(row[k]),limit)
            self.assertLess(float(row["peak_pack_A"]),4.5)
            self.assertEqual((row["timeout_ms"],row["brake_ms"]),("160","250"))
        with (OUT/"af-live-plan.csv").open() as f:
            plan=list(csv.DictReader(f))
        self.assertEqual(len(plan),800)
        self.assertEqual(len({(r["seed"],r["group"]) for r in plan}),800)
        injected={"fault","read_error","release_bus"}
        for group in injected:
            self.assertEqual(sum(r["group"]==group for r in plan),32)
        for row in plan:
            if row["group"] in injected:
                self.assertEqual(tuple(row[k] for k in ("pass","latched","power_end","torque_enabled_end")),
                                 ("0","1","0","0"))
            else:
                self.assertEqual(row["pass"],"1",row)
        with (OUT/"af-live-cuts.csv").open() as f:
            cuts=list(csv.DictReader(f))
        self.assertEqual(len(cuts),960)
        summary=json.loads((OUT/"af-live.json").read_bytes())
        self.assertAlmostEqual(summary["cuts"]["max_drop"],max(float(r["max_drop_mm"]) for r in cuts))
        self.assertLess(summary["cuts"]["max_drop"],5)
        self.assertEqual(summary["plan"]["stopped"],96)

    def test_fixture(self):
        b=Bench(compact=True)
        owner=object()
        b.command(owner,dict(op="supply",mode="levelled"))
        self.assertTrue(b.compact and b.levelled)
        for mode in ("reset","payload"):
            b.command(owner,dict(op=mode))
            self.assertEqual(b.r.af_R,network()[1])
            self.assertTrue(b.r.drive_supply.three_series)
            self.assertAlmostEqual(b.r.m.body("AF_controls").mass[0],.060)
            for _ in range(20):b.r.step()
            self.assertTrue(b.r.power_sample["pack_drop_V"]>0)
            self.assertEqual(b.r.power_sample["contact_solver"],mode=="payload")
            if mode=="reset":
                b.command(owner,dict(op="inspect",session=b.r.ctrl.session))


class CompactSocket(unittest.IsolatedAsyncioTestCase):
    async def test_two_clients(self):
        port=unused_port()
        origin=f"http://127.0.0.1:{port}"
        async def until(ws,condition):
            async with asyncio.timeout(6):
                while True:
                    s=await ws.receive_json()
                    if condition(s):return s
        async with TestServer(app(port),host="127.0.0.1",port=port) as server,ClientSession() as http:
            async with http.get(origin+"/monitor-load.json") as response:
                current=[row for row in (await response.json())["monitor"]
                         if row["layout"]=="4195" and row["C"]==85]
                self.assertEqual([row["nominal_um"] for row in current],[35])
                self.assertLess(current[0]["path_mOhm"],6.5)
            for retired in ("/sim","/catalog.json","/compact/TitanBot-AF.zip","/studio/cardENC.png","/ar-drive.json"):
                async with http.get(origin+retired) as response:
                    self.assertEqual(response.status,404)
            url=origin+"/af-sim"
            with self.assertRaises(WSServerHandshakeError):
                await http.ws_connect(url,origin="http://example.invalid")
            async with http.ws_connect(url,origin=origin) as first,http.ws_connect(url,origin=origin) as second:
                s=await until(first,lambda r:r["t"]>=.35)
                self.assertTrue(s["compact"] and s["power"]["pack_drop_V"]>0)
                await first.send_json(dict(op="inspect",session=s["session"]))
                await until(first,lambda r:r["jaw_phase"]==2)
                await first.send_json(dict(op="arm"))
                await first.send_json(dict(op="axes",axes=[1,0,0,0,0]))
                moving=await until(first,lambda r:r["owner"] and r["speed"]>.005 and any(r["hub64"]))
                self.assertTrue(any(moving["motor576"]))
                self.assertAlmostEqual(moving["VM"],5.,delta=.3)
                await second.send_json(dict(op="reset"))
                observer=await until(second,lambda r:r["busy"])
                self.assertFalse(observer["owner"])
                await first.close()
                stopped=await until(second,lambda r:not r["busy"] and not r["gate"]["power"])
                self.assertNotEqual(stopped["trip"],"armed")
                self.assertTrue(all(v==0 for v in stopped["out"][:4]))
