"""Compact host wiring. Verify cut dimensions, STEP, access and heat screens."""
import json
import unittest
import cadquery as cq
import numpy as np
from compact_audit import FAB, OUT, read, route_hash
from compact_ends import spans, ends
from host_form import exercise
from host_leads import TAGS, spec
from host_study import rod, GAUGES, RHO, CP, T, ALPHA, thermal, lap_checks, bore_checks
from lab import ASSETS


def saved(file):
    return json.loads((OUT/file).read_bytes())


class FiveLinks(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.audit=saved("az-check.json")
        cls.study=saved("bd-access.json")
        cls.wires={w["name"]:w for w in saved("af-wires.json")}
        cls.cuts=read(FAB/"host-leads.csv")

    def test_revision(self):
        self.assertEqual(self.study["step"],self.audit["step"])
        self.assertEqual(self.study["source"],route_hash())
        for n in ("host.js","bd-access.json","bd-heat.csv","bd-seat.csv","bd-tool.csv","bd-form.csv",
                  "bd-lap.csv","bd-bores.csv","compact/host-leads.csv","compact/Host.md",
                  "compact/BD02.step","compact/BD02.stl","studio/hostBD.png"):
            self.assertTrue(ASSETS["/"+n].is_file(),n)

    def test_pin_order_and_cuts(self):
        supply={r["part_no"]:r for r in read(FAB/"buy.csv")}
        harness={r["id"]:r for r in read(FAB/"harness.csv")}
        self.assertEqual([r["deck"] for r in self.cuts],list(TAGS))
        for i,row in enumerate(self.cuts):
            k=TAGS[i]
            w=self.wires[k]
            pin="J1."+str(i+1)
            self.assertEqual(w["net"],["GND","PWM_OE","SCL","SDA","V33"][i])
            self.assertEqual(row["servo_pad"],pin)
            self.assertEqual(self.audit["wires"][k]["to_parts"][-1],"Servo/AA01_land_"+pin+"_1")
            awg,r,core,limit,code=spec(k)
            self.assertEqual((awg,code),(int(row["AWG"]),row["wire"]))
            self.assertEqual((w["awg"],w["r"]),(awg,r))
            self.assertEqual(int(harness[k]["AWG"]),awg)
            self.assertTrue(supply[code]["url"].startswith("https://"))
            self.assertGreater(w["bend"]-r,limit)
            a,mid,b=spans(w)
            self.assertAlmostEqual(sum(e.Length() for e in a)+2.02,2.72)
            self.assertAlmostEqual(sum(e.Length() for e in b),3.50)
            self.assertAlmostEqual(sum(e.Length() for e in mid),float(row["jacket_mm"]),places=3)
            self.assertAlmostEqual(sum(e.Length() for e in a+mid+b)+2.02,float(row["finished_mm"]),places=3)
            self.assertEqual(float(row["blank_mm"]),35)
            self.assertAlmostEqual(a[0].tangentAt(0).z,1)
            self.assertAlmostEqual(b[-1].tangentAt(1).y,1)
            self.assertAlmostEqual(b[-1].endPoint().z-core,59.68)
            self.assertAlmostEqual(b[-1].endPoint().y,-29.21+.78)
            self.assertAlmostEqual(b[-1].endPoint().x,54.525+i*2.54)
            self.assertEqual({name for name,body,_ in ends(w) if body.isValid() and len(body.Solids())==1},{"A","B"})

    def test_gauge(self):
        tool=cq.importers.importStep(str(FAB/"BD02.step")).val()
        self.assertTrue(tool.isValid())
        self.assertEqual(len(tool.Solids()),1)
        b=tool.BoundingBox()
        np.testing.assert_allclose([b.xlen,b.ylen,b.zlen],[40,23,3.5],atol=1e-5)
        rows=exercise(tool,[self.wires[k] for k in TAGS[:2]])
        self.assertEqual(len(rows),18)
        self.assertEqual(sum(r[3]==0 for r in rows),14)
        self.assertEqual([[str(x) for x in r] for r in rows],
                         [list(r.values()) for r in read(OUT/"bd-form.csv")])

    def test_insertion(self):
        travel=self.study["travel"]
        self.assertEqual(self.study["lift_mm"],12)
        self.assertEqual(len(travel),15)
        self.assertEqual({(r[0],r[1]) for r in travel},
                         {(k,part) for k in TAGS for part in ("lap","jacket","through")})
        for name,kind,other,gap,n in travel:
            self.assertGreater(gap,.03)
            self.assertGreater(n,2100)
            if kind=="through":
                self.assertEqual(other,"AF01")
                self.assertAlmostEqual(gap,1.05/2-spec(name)[2])
        self.assertEqual([[str(x) for x in r] for r in travel],
                         [list(r.values()) for r in read(OUT/"bd-seat.csv")])

    def test_tool_order(self):
        cases=self.study["tools"]
        self.assertEqual(len(cases),75)
        self.assertEqual([[str(x) for x in r] for r in cases],
                         [list(r.values()) for r in read(OUT/"bd-tool.csv")])
        rows={(r[0],r[1],r[2]):r for r in cases}
        for k in TAGS:
            for d in (2.,3.):
                self.assertEqual(rows[k,"loose deck",d][3],1)
                self.assertEqual(rows[k,"before plugs",d][3],1)
                self.assertEqual(rows[k,"on chassis",d][3],0)
                self.assertIn("AH01-FR-",rows[k,"on chassis",d][4])
                for step in ("after plugs","built"):
                    self.assertEqual(rows[k,step,d][3],int(k!="AA1.5"))
                    if k=="AA1.5":self.assertIn("Leads/W044",rows[k,step,d][4])
            self.assertIn("AZ_AA1.",rows[k,"loose deck",5.5][4])
            if k!="AA1.1":self.assertIn("AZ_AA1.",rows[k,"before plugs",5.5][4])

    def test_laps_and_bores(self):
        lap=lap_checks()
        tight=[r for r in lap if abs(r[1])<=.10 and abs(r[2])<=.10 and abs(r[3])<=2]
        self.assertEqual((len(lap),sum(r[-1] for r in lap),len(tight)),(625,345,135))
        self.assertGreater(min(r[-2] for r in tight),.058)
        bores=bore_checks()
        fit=[r for r in bores if r[1]>=1. and r[3]<=1 and r[4]<=.05]
        self.assertEqual((len(bores),sum(r[-1] for r in bores),len(fit)),(960,885,270))
        self.assertGreater(min(r[-2] for r in fit),.007)
        for tag,rows in (("lap",lap),("bores",bores)):
            self.assertEqual([[str(x) for x in r] for r in rows],
                             [list(r.values()) for r in read(OUT/("bd-"+tag+".csv"))])


class WireHeating(unittest.TestCase):
    def test_adiabatic_energy_balance(self):
        # With no end losses, conduction cancels in the volume average.
        for awg,mm in ((22,22.608),(26,28.07)):
            area,dcr=GAUGES[awg]
            amps,base,joint=3.08,45.,.005
            heat_capacity=RHO*CP*area*mm*1.e-9
            watts=amps**2*dcr*mm*.001
            initial=watts*(1+ALPHA*(base-20))+amps**2*(.001+joint)
            a=watts*ALPHA/heat_capacity
            expect=base+initial*np.expm1(a*T)/(watts*ALPHA)
            temp,eigen=rod(awg,mm,amps,base,0,joint)
            self.assertAlmostEqual(eigen,a,places=8)
            np.testing.assert_allclose(temp.mean(axis=1),expect,rtol=1.e-8)

    def test_refinement(self):
        for awg,mm in ((22,22.608),(26,28.07)):
            for sink in (0,40,160,400):
                coarse,_=rod(awg,mm,3.0787616,65,sink,.025)
                fine,_=rod(awg,mm,3.0787616,65,sink,.025,80)
                np.testing.assert_allclose(coarse.max(axis=1),fine.max(axis=1),
                                           rtol=0,atol=.27 if awg==22 else .83)

    def test_fault_limits(self):
        rows=thermal(saved("bc-paths.json"))
        expected=np.array([list(r.values()) for r in read(OUT/"bd-heat.csv")],float)
        np.testing.assert_allclose(rows,expected,atol=1.e-6,rtol=1.e-7)
        self.assertEqual(len(rows),96)
        for awg,one,minute in ((26,46,34),(22,48,35)):
            sample=[r for r in rows if r[0]==awg]
            self.assertEqual(len(sample),48)
            self.assertEqual(sum(r[8]<=105 for r in sample),one)
            self.assertEqual(sum(r[-2] for r in sample),minute)
            self.assertTrue(all(np.all(np.diff(r[7:13])>=0) for r in sample))
        hot=[r for r in sample if not r[-2] and r[4]]
        self.assertEqual([(r[3],r[4],r[5]) for r in hot],[(45,400,25),(65,400,25)])
        self.assertAlmostEqual(max(r[12] for r in sample if r[4] and r[5]<=5),80.6196,places=3)
