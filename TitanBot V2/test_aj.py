"""Electrical and mechanical regression checks for the AJ deck and AH bench."""
from itertools import product
import json
import subprocess
import unittest
from zipfile import ZipFile
from xml.etree import ElementTree as ET

import numpy as np

from ag_profile import SERVO,LOCAL_LEAK
from aj_scope import difference,fit
from aj_transient import HOT,SPLITS,copper,envelope,limits,response,waves
from compact_bus import LEAK,solve,SOURCE_R,network
from compact_power import peak
from deck import OUT,FAB,ROOT,read


def report(stem):
    return json.loads((OUT/(stem+".json")).read_bytes())


class Assembly(unittest.TestCase):
    def test_edge(self):
        rows=read(OUT/"ah-tools.csv")
        self.assertEqual({(r["station"],r["bolt"]) for r in rows},set(product(("FL","FR","RL","RR"),"01")))
        for r in rows:
            self.assertEqual(float(r["flat_handle_gap_mm"])<0,r["bolt"]=="1")
            self.assertGreater(float(r["edge_shank_gap_mm"]),1.59)
            self.assertGreater(float(r["edge_grip_gap_mm"]),45)
        with ZipFile(FAB/"Motor-kit.zip") as z:
            for name in z.namelist():
                self.assertEqual(z.read(name),(FAB/name).read_bytes())

    def test_factory_mounting_holes(self):
        from mechanics import oem
        # Group the actual full Ø3 cylinder faces across the two case halves.
        import math
        holes={}
        for solid in oem(3777):
            for face in solid.Faces():
                if face.geomType()!="CYLINDER":continue
                cyl=face._geomAdaptor().Cylinder()
                if abs(cyl.Radius()-1.5)>1e-6 or abs(cyl.Axis().Direction().Y())<.9999:continue
                p=cyl.Location()
                box=face.BoundingBox()
                self.assertAlmostEqual(face.Area(),3*math.pi*box.ylen,places=4)
                holes.setdefault((round(p.X(),4),round(p.Z(),4)),[]).append(
                    (round(box.ymin,4),round(box.ymax,4)))
        full=[(-9.3,0.),(0.,9.3)]
        self.assertEqual({k:sorted(v) for k,v in holes.items()},
                         {(-8.8,-20.6):full,(8.8,-20.6):full,(0.,14.):[(-1.4,0.),(0.,1.4)]})

    def test_centering_fork(self):
        from compact_controls import inspect_stl
        make={r["id"]:r for r in read(FAB/"make.csv")}
        inspect_stl(FAB/"AH06.stl",float(make["AH06"]["volume_mm3"]))
        self.assertEqual(make["AH06"]["quantity"],"1")
        self.assertFalse(any(n.startswith("AH06") for n,*_ in report("af-model")["parts"]))
        with ZipFile(FAB/"Motor-kit.zip") as z:
            for name in ("AH06.stl","AH06.step"):
                self.assertEqual(z.read(name),(FAB/name).read_bytes())
        rows=read(OUT/"ah-fork.csv")
        self.assertEqual(len(rows),100)
        for tag in ("FL","FR","RL","RR"):
            cases={p["check"]:p for p in rows if p["station"]==tag}
            self.assertEqual(len(cases),25)
            self.assertEqual({k for k,p in cases.items() if float(p["clash_mm3"])>0},
                             {"guide_-11","guide_11","jam_-2","jam_2"})
            def gap(key):return float(cases[key]["gap_mm"])
            self.assertEqual(gap("sweep_print"),.1)
            self.assertEqual(gap("sweep_gearbox"),0)
            for n in range(-2,3):
                self.assertEqual(gap("slide_"+str(n)),0)
            for side in ("1","-1"):
                self.assertEqual(gap("both_faces_"+side),0)
                self.assertEqual(gap("guide_"+side+"0"),0)
                for screw in ("roof","foot"):
                    self.assertGreater(gap(screw+"_sweep"),5.19)
                    for surface in ("print","motor"):
                        self.assertEqual(gap(screw+"_"+surface+"_"+side),.09)

    def test_fork_motion(self):
        motion=(ROOT/"web/cradle_motion.js").read_text(encoding="utf-8")
        subprocess.run(["node","--input-type=module"],check=True,input=motion+r"""
import assert from 'node:assert/strict';
const close=(a,b)=>assert(Math.abs(a-b)<1e-8,[a,b]);
for(let k=0;k<=10000;k++){
  const t=k/100,q=forkPose(t),stuck=forkPose(t,true);
  assert(stuck.assembly<22);
  close(stuck.shift,.2);
  if(t>=25)close(stuck.lift,.2/Math.sqrt(3));
  // Minimum signed distance to either sloping face, minus boss radius.
  const gap=(4/Math.sqrt(3)+q.lift)*Math.sqrt(3)/2-q.shift*.5-2;
  assert(gap>=-1e-9);
  if(t>=25&&t<=82)close(gap,0);
  for(const j of [0,1]){
    const screw=crossPose(q.assembly,j);
    assert(!screw.holder&&!screw.tool&&!screw.nutVisible);
    if(screw.visible)close(q.shift,0);
    if(t>=82)close(screw.headGap,0);
  }
}
close(forkPose(0).lift,17);
close(forkPose(100).lift,17);
assert(dryPass(0,0,0,.06,.10).every(p=>p.clear&&Math.abs(p.minimum-.09)<1e-8));
const nominal=forkFit(4.40,4.20,0);
close(nominal.play,.10);
assert(nominal.angle>.190&&nominal.angle<.192);
close(forkFit(4.4,4.2,.02).play,.12);
assert.equal(forkFit(4.45,4.15,.04).angle,0);
assert(forkFit(4.40,4.20,.10).stop);
assert(forkFit(4.01,3.8,.02).stop);
assert.equal(forkFit(NaN,4.2,.02),null);
assert.equal(forkFit(4.4,4.2,-.01),null);
for(const s of [0,.04,.09,.12,.15])for(const h of [0,.10,.14,.19,.20]){
  for(const d of [-.12,0,.16]){
    const a=contactAngle(0,d,s,h);
    if(!a)assert(dryPass(0,d,0,s,h).some(q=>!q.clear));
    else{
      assert(dryPass(0,d,a-1e-5,s,h).every(q=>q.clear));
      assert(dryPass(0,d,a+1e-5,s,h).some(q=>!q.clear));
    }
  }
}
""",text=True)

    def test_screws_before_nuts(self):
        rows=read(OUT/"ah-sequence.csv")
        for station in ("FL","FR","RL","RR"):
            gaps={r["check"]:float(r["gap_mm"]) for r in rows if r["station"]==station}
            self.assertEqual(len(gaps),25)
            self.assertEqual(gaps["lower_0"],0)
            self.assertGreater(gaps["pass_with_first_in"],13)
            for j in (0,1):
                self.assertEqual(gaps[f"pass_{j}_motor"],.25)
                self.assertEqual(gaps[f"pass_{j}_cradle"],.15)
                self.assertEqual(gaps[f"nut_{j}_tip"],1.)
                self.assertEqual(gaps[f"nut_{j}_path"],0.)
            for j in range(4):
                self.assertGreater(gaps[f"foot_{j}_after_bolts"],2.36)
                self.assertEqual(gaps[f"foot_{j}_slot"],0.)

    def test_assembly_motion(self):
        # Exercise exactly the trajectory consumed by the WebGL renderer.
        motion=(ROOT/"web/cradle_motion.js").read_text(encoding="utf-8")
        subprocess.run(["node","--input-type=module"],check=True,input=motion+r"""
import assert from 'node:assert/strict';
const close=(a,b)=>assert(Math.abs(a-b)<1e-8,[a,b]);
assert.match(checkHeight(2,NaN,27.175,.005),/Enter both/);
assert.match(checkHeight(6,9.475,27.075,.020),/in range/);
assert.match(checkHeight(2,9.575,27.175,.021),/exceeds/);
assert.match(checkHeight(6,9.475,27.094,.005),/too close/);
assert.match(checkHeight(2,9.475,27.075,.005),/below/);
assert.match(checkHeight(6,9.575,27.175,.005),/above/);
for(const j of [0,1]){
  const at=t=>crossPose(t,j);
  assert(at(35).visible&&!at(35).nutVisible);
  close(at(35).headGap,0);
  close(at(42).headGap,4);
  close(at(65).headGap,2.55);
  close(at(89).headGap,0);
  close(at(35).turns-at(65).turns,1);
  close(at(35).turns-at(89).turns,3/.45);
  for(let k=1;k<=10000;k++){
    const t=k/100,p=at(t),q=at(t-.01);
    assert(!(p.tool&&crossPose(t,1-j).tool));
    assert(!(p.holder&&crossPose(t,1-j).holder));
    if(p.holder){
      assert(p.nutVisible && p.headGap>=2.55-1e-9);
      if(p.headGap>2.55)close(p.holderTravel,p.nutTravel);
      if(p.holderTravel>p.nutTravel)close(p.headGap,2.55);
    }
    if(p.nutTravel>0&&p.nutVisible)assert(p.holder);
    if(p.headGap>2.55&&p.headGap<4&&p.nutVisible)assert(p.holder);
    if(p.headGap<2.55&&p.nutVisible)assert(!p.holder);
    assert(p.headGap>=-1e-9);
    if(p.nutVisible&&p.nutTravel>0)close(p.headGap,4);
    if(p.turns!==q.turns){
      assert(p.tool&&p.nutVisible);
      close(p.nutTravel,0);
      close(p.lift,0);
      close(q.headGap-p.headGap,.45*(q.turns-p.turns));
    }
  }
}
""",text=True)

    def test_holder(self):
        from compact_controls import inspect_stl
        paths=read(OUT/"ah-setter.csv")
        self.assertEqual({(p["station"],p["bolt"],float(p["nut_mm"])) for p in paths},
                         set(product(("FL","FR","RL","RR"),"01",(1.75,2.))))
        for p in paths:
            self.assertGreaterEqual(float(p["sweep_gap_mm"]),.4)
            self.assertAlmostEqual(float(p["radial_gap_mm"]),.0315)
            self.assertAlmostEqual(float(p["one_turn_mm"]),float(p["nut_mm"])-.8-.45)
            self.assertLess(float(p["three_turn_mm"]),0)
            height=(8.6 if p["bolt"]=="1" else 26.2) - (.1 if p["station"] in ("RL","FR") else 0)
            self.assertAlmostEqual(float(p["pilot_height_mm"]),height+.065)
        make={r["id"]:r for r in read(FAB/"make.csv")}
        with ZipFile(FAB/"Motor-kit.zip") as kit:
            for g in ("G2","G6"):
                code="AH05-"+g
                vol=float(make[code]["volume_mm3"])
                for suffix,v in (("",vol),("-blank",vol+2*8*12*.15)):
                    name=code+suffix
                    self.assertIn(name+".stl",kit.namelist())
                    self.assertIn(name+".step",kit.namelist())
                    inspect_stl(FAB/(name+".stl"),v)
        self.assertFalse(any(name.startswith("AH05") for name,*_ in report("af-model")["parts"]))

    def test_setter_tolerances(self):
        grid=read(OUT/"ah-setter-limits.csv")
        self.assertEqual(len(grid),216)
        matched=[r for r in grid if r["grade"]==r["setter"]]
        shared=[r for r in grid if r["setter"]=="shared"]
        def passes(points,ideal=False):
            return sum(int(r["clear"]) for r in points if not ideal or
                       float(r["height_error_mm"])==float(r["diameter_error_mm"])==0)
        self.assertEqual((passes(shared,True),passes(matched,True)),(5,8))
        self.assertEqual((passes(shared),passes(matched)),(42,58))
        finished=read(OUT/"ah-setter-finish.csv")
        self.assertEqual(len(finished),144)
        for r in finished:
            amount=float(r["lap_mm"])
            self.assertTrue(.059<amount<.241)
            pin=1.82+float(r["diameter_error_mm"])
            offset=.065+.15+float(r["height_error_mm"])-amount
            top=offset+pin/2
            self.assertAlmostEqual(top,.975+float(r["top_residual_mm"]))
            dropped=top-float(r["minor_mm"])/2
            self.assertAlmostEqual(float(r["entry_mm"]),(5.24-float(r["flat_mm"]))/2-abs(dropped))
            self.assertAlmostEqual(float(r["center_mm"]),float(r["minor_mm"])/2-pin/2-abs(offset))
            self.assertGreaterEqual(min(float(r["entry_mm"]),float(r["center_mm"])),.006)

    def test_paired_bores(self):
        # Compare the JavaScript clearance calculation to solid gauges in
        # the supplier gearbox. The gauge only touches the gearbox, while
        # the UI also includes the two printed walls.
        rows=read(OUT/"ah-pair.csv")
        self.assertEqual(len(rows),48)
        self.assertEqual({(p["station"],p["screw"]) for p in rows},
                         set(product(("FL","FR","RL","RR"),("roof","foot"))))
        motion=(ROOT/"web/cradle_motion.js").read_text(encoding="utf-8")
        code=motion+"\nconst cases="+json.dumps(rows)+";"+r"""
import assert from 'node:assert/strict';
for(const r of cases){
  const pair=dryPass(+r.roof_offset_mm,+r.spacing_error_mm,+r.tilt_deg);
  const q=pair[r.screw==='roof'?0:1];
  assert.equal(q.bore<0,+r.clash_mm3>0);
  assert(Math.abs(Math.max(q.bore,0)-r.gap_mm)<.000002);
}
assert.deepEqual(dryPass(.1,.15,.1).map(r=>r.clear),[true,false]);
assert.deepEqual(dryPass(-.2,.15,.2).map(r=>r.clear),[false,true]);
assert.deepEqual(dryPass(.1,-.15,.1).map(r=>r.clear),[true,true]);
assert.equal(dryPass(0,.25,0)[1].clear,false);
assert.equal(dryPass(0,0,.4)[1].limit,'far wall');
"""
        subprocess.run(["node","--input-type=module"],check=True,input=code.encode("utf-8"))

    def test_off_center_hand(self):
        rows=read(OUT/"ah-hand.csv")
        self.assertEqual(len(rows),96)
        self.assertEqual({(r["station"],r["screw"],r["target"]) for r in rows},
                         set(product(("FL","FR","RL","RR"),("roof","foot"),("wall","motor"))))
        motion=(ROOT/"web/cradle_motion.js").read_text(encoding="utf-8")
        code=motion+"\nconst cases="+json.dumps(rows)+";"+r"""
import assert from 'node:assert/strict';
for(const r of cases){
  const q=dryPass(+r.roof_offset_mm,+r.spacing_error_mm,+r.tilt_deg,+r.slip_mm)[r.screw==='roof'?0:1];
  const gap=r.target==='wall'?q.wall:q.bore;
  assert.equal(gap<0,+r.clash_mm3>0);
  // STEP measures normal to the inclined cylinder. The plot uses
  // radial clearance in a cross-section normal to the screw seat.
  assert(Math.abs(Math.max(gap,0)*Math.cos(r.tilt_deg*Math.PI/180)-r.gap_mm)<.000002);
}
const offAxis=dryPass(0,0,0,.06,.20);
assert.deepEqual(offAxis.map(r=>r.clear),[false,false]);
assert(offAxis.every(r=>Math.abs(r.minimum+.01)<1e-6&&Math.abs(r.wall-.09)<1e-6));
assert(dryPass(0,0,0,.06).every(r=>r.clear&&Math.abs(r.minimum-.09)<1e-6));
assert.equal(dryPass(0,0,0,.15)[0].clear,false);
assert.equal(dryPass(0,0,0,.15)[0].limit,'entry');
assert.deepEqual(dryPass(.1,.1,.1,.08).map(r=>r.clear),[true,false]);
assert.deepEqual(dryPass(0,0,.2,.08).map(r=>r.limit),['far wall','far wall']);
"""
        subprocess.run(["node","--input-type=module"],check=True,input=code.encode("utf-8"))

    def test_misalignment(self):
        rows={(float(r["case_offset_mm"]),float(r["screw_tilt_deg"])):r for r in read(OUT/"ah-start.csv")}
        self.assertEqual(len(rows),30)
        self.assertAlmostEqual(float(rows[.2,0]["bore_margin_mm"]),.05)
        self.assertEqual(rows[.2,.2]["free_pass"],"0")
        self.assertEqual(rows[0,.3]["free_pass"],"1")
        self.assertEqual(rows[0,.4]["free_pass"],"0")
        self.assertEqual(rows[.3,0]["free_pass"],"0")

    def test_polarity(self):
        rows=read(FAB/"buy.csv")
        self.assertEqual([(r["id"],r["quantity"]) for r in rows if "6SEPC560MW" in r.values()],[("AJ01","2")])
        model=report("af-model")
        nodes={(n.get("ref"),n.get("pin")):net.get("name").removeprefix("/")
               for net in ET.parse(OUT/"Deck.xml").findall(".//net") for n in net.findall("node")}
        for ref in ("C4","C5"):
            for j,net in enumerate(["VS","GND"],1):
                self.assertEqual(nodes[ref,str(j)],net)
                name=ref+"."+str(j)
                self.assertEqual(model["pads"][name][0],net)
                self.assertIn(name,report("af-plane")["sheets"][net]["ports"])
            mark=next(r for r in model["parts"] if r[0]==ref+"_negative")
            self.assertGreater(mark[5][0],model["pads"][ref+".2"][1])
        self.assertGreater(fit()[-1],.7)
        self.assertEqual(report("af-installed")["groups"]["Bypass"],72)
        tracks=report("af-plane")["tracks"]
        for net,layer in (("VS",0),("V5",1)):
            self.assertEqual({q[-1] for q in tracks if q[0]==net},{layer})


class Electrical(unittest.TestCase):
    def test_dc(self):
        r=copper()
        self.assertGreater(np.linalg.eigvalsh(r).min(),0)
        self.assertLess(r[0,0]+r[1,1]-2*r[1,0],.005)
        for i in range(4):
            x=peak(11.2,max(SERVO),index=i,**HOT)
            self.assertAlmostEqual(x["reservoir_A"],2*LEAK)
            self.assertLess(max(x["reservoir_V"]),x["source_servo_V"])
            off=peak(11.2,max(SERVO),index=i,reservoir_A=0.,**HOT)
            self.assertGreater(x["pack_A"],off["pack_A"])
            s=max(SERVO)
            base=solve(11.2,1.54,2.30,[0]*3,(s/9800+1e-6,)*3,3*(s-.9)/489,
                       drive=3.432,servo=s,logic_v=5.,eff=.85,eta_vm=.85,**HOT)
            est=np.r_[base["reservoir_V"],base["servos"]]-(r[:,2:]+SOURCE_R)@(3*SPLITS[i]+LOCAL_LEAK)
            # Recover the common ground shift from independent input watts.
            def input_amps(point,load):
                return np.array([5.*1.54,3.432*2.30,
                    s*(load+2*LEAK+3*((s-.9)/489+s/9800+1e-6))])/.85/point["inputs"]
            transfer=network(**HOT)[0][[19,20,4,5,6],1:4]
            est+=transfer@(input_amps(x,3+3*LOCAL_LEAK)-input_amps(base,0))
            np.testing.assert_allclose(est,np.r_[x["reservoir_V"],x["servos"]],rtol=0,atol=1.e-8)

    def test_time_domain(self):
        scope=report("aj-scope")
        self.assertEqual(scope["pcb"],report("af-plane")["pcb"])
        self.assertLess(difference(),1.e-5)
        for sample in scope["cases"]:
            for tr in sample["traces"]:
                b=tr["pair"]
                t,v=response(b,25,sample["load"],2,dt=.05)
                a,c=waves(t,v,b,3,0,8)
                for key,x in (("apply",a),("release",c)):
                    np.testing.assert_allclose(tr[key],x[:,-3],atol=6.e-7,rtol=0.)

    def test_limits(self):
        p=report("aj-power")
        self.assertEqual(len(read(OUT/"aj-step.csv")),1296)
        for k,v in limits().items():
            self.assertAlmostEqual(p[k],v)
        self.assertLess(p["cut_ms"],180)
        self.assertGreater(p["wrong_side_ms"],250)
        self.assertLess(p["start_A"],2.1)
        for g in p["groups"]:
            self.assertEqual(g["cases"],54)
            if g["load_uF"]==3:
                self.assertLess(g["passed"],54)
            elif g["pair_uF"]:
                self.assertEqual(g["passed"],54)
                self.assertGreater(g["low"],4.8)
                self.assertLess(g["high"],5.5)
            elif g["load_uF"]==30:
                self.assertLess(g["passed"],54)
        test=list(envelope(896,25,30,2))
        self.assertTrue(all(r[-1] for r in test))
