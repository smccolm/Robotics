"""Release checks for the Compact-only viewer, CAD and actual controller replay."""
import json
import math
import re
from urllib.parse import urljoin
import shutil
import subprocess
import unittest
from hashlib import sha256

import numpy as np
from deck import OUT, FAB, ROOT, read
from lab import verify_compact, COMPACT_ASSETS
import wheel_motion


def load(filename):
    return json.loads((OUT/filename).read_bytes())


class CompactWheels(unittest.TestCase):
    def test_release(self):
        verify_compact()
        html=COMPACT_ASSETS["/"].read_text(encoding="utf-8")
        self.assertEqual(html.count("data-tab="),3)
        for key in ("assembled","cutaway","exploded","mesh","animation"):
            self.assertIn('data-wheel="'+key+'"',html)
        for uri in ("/lab.js","/rolling-assembly.mp4","/wheel-assembly.mp4","/hero.png","/current/TitanBot-AE.zip"):
            self.assertNotIn(uri,COMPACT_ASSETS)
            self.assertNotIn(uri,html)

    def test_browser_dependencies_are_served(self):
        html=COMPACT_ASSETS["/"].read_text(encoding="utf-8")
        for path in re.findall(r'(?:href|src)="(/[^"]*)"',html):
            self.assertIn(path,COMPACT_ASSETS)
        # Include dynamic imports and local transitive dependencies, e.g. STLLoader.
        local=r"""(?:from\s*|import\s*\(\s*)['"]([./][^'"]*\.js)['"]"""
        for url,file in COMPACT_ASSETS.items():
            if url.endswith(".js"):
                for path in re.findall(local,file.read_text(encoding="utf-8")):
                    self.assertIn(urljoin(url,path),COMPACT_ASSETS,url)

    def test_post_footprints(self):
        report=load("compact-rim-fit.json")
        rows=read("results/compact-roots.csv")
        self.assertEqual(len(rows),108)
        self.assertEqual(len({(r["hand"],r["side"],r["roller"],r["offset_mm"]) for r in rows}),108)
        self.assertFalse(any(float(r["missing_mm3"])>1.e-6 for r in rows))
        issued=read(FAB/"make.csv")
        for section in load("compact-sections.json").values():
            self.assertGreater(section["land"],.09)
            self.assertTrue(0<section["face"]<len(section["t"]))
            filename=section["file"]
            self.assertEqual(report["rims"][filename],sha256((FAB/filename).read_bytes()).hexdigest())
            self.assertEqual([r["quantity"] for r in issued if r["solid"]==filename],["2"])

    def test_tread_clearance_including_float(self):
        report=load("compact-clearance.json")
        rows=read("results/compact-clearance.csv")
        self.assertEqual(len(rows),44)
        samples={(r["rim"],int(r["roller"]),float(r["shift_mm"])) for r in rows}
        expected={(f"Rim-{half}-{hand}",i,shift)
                  for half in ("Inner","Outer") for hand in ("FL-RR","FR-RL")
                  for i in range(1,10) for shift in ((0,-.08,.08) if i==1 else (0,))}
        self.assertEqual(samples,expected)
        for r in rows:
            gap=float(r["gap_mm"])
            bound=float(r["lower_bound_mm"])
            self.assertAlmostEqual(gap-(.08 if not float(r["shift_mm"]) else 0),bound,places=6)
            self.assertGreaterEqual(bound,1.)
        self.assertEqual(report["lower_bound_mm"],min(float(r["lower_bound_mm"]) for r in rows))
        self.assertEqual(report["float_mm"],.08)
        for name,digest in report["files"].items():
            self.assertEqual(sha256((FAB/name).read_bytes()).hexdigest(),digest)

    def test_dimensioned_tread_section(self):
        # Intersect the visible section triangles at X=0. This catches a
        # clipped waist, a stale tread or a dimension outside the section.
        data=load("compact-wheels.json")["geometry"]
        buf=(FAB/"wheels.bin").read_bytes()
        for hand in ("FL","FR"):
            def intercepts(name):
                n,size,lo,step,off,ix,end=data[hand+"/roller/"+name+"_1"]
                v=np.frombuffer(buf,"<u2",3*n,off).reshape(-1,3)*step+lo
                faces=np.frombuffer(buf,"<u2" if n<65536 else "<u4",size,ix)[end:].reshape(-1,3)
                a=v[faces,:2].reshape(-1,2)
                b=v[np.roll(faces,1,axis=1),:2].reshape(-1,2)
                pick=(a[:,0]*b[:,0]<0)
                return a[pick,1]+(b[pick,1]-a[pick,1])*a[pick,0]/(a[pick,0]-b[pick,0])
            tyre=min(intercepts("Roller"))
            rim=max(intercepts("Hub"))
            self.assertAlmostEqual(tyre,-5.20,delta=.005)
            self.assertAlmostEqual(tyre-rim,1.10,delta=.01)

    def test_spline_post_and_recess(self):
        import cadquery as cq
        report=load("compact-roller.json")
        self.assertEqual(len(report["max_slope_change_deg"]),4)
        self.assertLess(max(report["max_slope_change_deg"].values()),.02)
        self.assertGreater(min(report["floor_margin_mm"].values()),.40)
        shaft=cq.importers.importStep(str(FAB/"O03.step")).val()
        self.assertTrue(shaft.isValid())
        self.assertAlmostEqual(17.27-shaft.BoundingBox().zmax,.22,places=5)
        self.assertAlmostEqual(shaft.BoundingBox().xlen,3.06,places=5)
        self.assertEqual(load("compact-rim-fit.json")["roller"]["O03.step"],
                         sha256((FAB/"O03.step").read_bytes()).hexdigest())
        data=load("compact-wheels.json")
        self.assertEqual(set(data["normals"]),{w+"/"+p+"_1" for w in ("FL","FR") for p in ("Rim","Hub")})
        buf=(FAB/"wheels.bin").read_bytes()
        for key,offset in data["normals"].items():
            n=data["geometry"][key][0]
            normals=np.frombuffer(buf,"<i2",3*n,offset).reshape(-1,3)/32767.
            np.testing.assert_allclose(np.linalg.norm(normals,axis=1),1,atol=3.e-5)

    def test_post_stress_display(self):
        for half in ("Inner","Outer"):
            data=load("post-"+half+".json")
            samples=read("results/post-"+half+".csv")
            self.assertEqual(len(samples),9)
            self.assertEqual(data["sha256"],sha256((FAB/data["source"]).read_bytes()).hexdigest())
            n=len(data["points"])//3
            self.assertLess(max(data["faces"]),n)
            self.assertGreaterEqual(min(data["faces"]),0)
            for row in samples:
                self.assertLess(float(row["residual_N"]),1.e-6)
                if float(row["pitch_mm"])!=data["pitch"]:continue
                case=data[row["direction"]]
                self.assertAlmostEqual(np.linalg.norm(case["force"]),10)
                self.assertEqual(len(case["level"]),n)
                self.assertTrue(np.isfinite(case["level"]).all())
                self.assertEqual(float(row["web_peak_MPa"]),case["peak"])
                self.assertEqual(float(row["web_p99_MPa"]),case["p99"])
                self.assertEqual(float(row["travel_mm"]),case["travel"])

    def test_roller_core_seats(self):
        report=load("compact-core.json")
        issued,=[r for r in read(FAB/"make.csv") if r["id"]=="O04"]
        self.assertEqual((issued["solid"],issued["additional"],issued["quantity"]),("O04.step","O04.stl","36"))
        self.assertAlmostEqual(float(issued["volume_mm3"]),report["volume_mm3"],places=4)
        self.assertEqual(report["sha256"],sha256((FAB/"O04.step").read_bytes()).hexdigest())
        self.assertEqual(report["step"],load("af-installed.json")["step"])
        self.assertEqual(report["sha256"],load("compact-rim-fit.json")["core"])
        rows=read("results/compact-core.csv")
        self.assertEqual(len(rows),72)
        self.assertEqual({(r["wheel"],int(r["roller"]),r["end"]) for r in rows},
                         {(w,i,e) for w in ("FL","FR","RL","RR") for i in range(1,10)
                          for e in ("blind","threaded")})
        for r in rows:
            for key in ("missing_mm3","tool_overlap_mm3","bearing_overlap_mm3","shoulder_gap_mm"):
                self.assertLess(abs(float(r[key])),1e-6,r)
            self.assertAlmostEqual(float(r["pin_gap_mm"]),.004,places=6)
            self.assertAlmostEqual(float(r["land_gap_mm"]),.080,places=6)
            self.assertAlmostEqual(float(r["overtravel_band_mm3"]),math.pi*(2.38**2-2.26**2)*.05,places=6)

    def test_resin_core_and_interlocks(self):
        from compact_cap import check_mesh
        check_mesh(FAB/"O04.stl")
        report=load("compact-roller.json")
        self.assertEqual(report["keys"]["keys"],6)
        self.assertGreater(min(report["floor_margin_mm"].values()),.35)
        self.assertAlmostEqual(report["keys"]["min_cover_mm"],.36066,places=4)
        trials=read("results/compact-keys.csv")
        self.assertEqual(len(trials),24)
        self.assertEqual(len({(r["key"],r["operation"],r["sign"]) for r in trials}),24)
        self.assertTrue(all(float(r["interference_mm3"])>.05 for r in trials))
        self.assertEqual(load("compact-core.json")["keys"],216)
        for n,digest in report["files"].items():
            self.assertEqual(digest,sha256((FAB/n).read_bytes()).hexdigest())
        webs=read("results/compact-webs.csv")
        self.assertEqual(len(webs),36)
        self.assertTrue(all(float(r["missing_mm3"])<1.e-6 for r in webs))

    def test_bearing_components(self):
        import cadquery as cq
        solids=cq.importers.importStep(str(FAB/"MR52ZZ.step")).val().Solids()
        self.assertEqual(len(solids),11)
        self.assertEqual(sum(abs(s.Volume()-4*math.pi*.4**3/3)<1.e-6 for s in solids),6)
        self.assertEqual(load("compact-core.json")["balls"],432)
        check=load("compact-roller.json")["bearing"]
        self.assertEqual(check["pairs"],55)
        self.assertGreater(check["min_gap_mm"],0)
        self.assertGreater(check["jam_mm3"],.01)
        geometry=load("compact-wheels.json")["geometry"]
        for w in ("FL","FR"):
            for end in ("Blind","Outer"):
                for part in ("balls","rings","shields","cage"):
                    key=f"{w}/roller/{end}_bearing_1_{part}"
                    self.assertGreater(geometry[key][1],geometry[key][-1],key)
            self.assertIn(f"{w}/keys/Core_1",geometry)

    @unittest.skipUnless(shutil.which("node"),"JavaScript runtime unavailable")
    def test_bearing_motion(self):
        data=load("compact-bearing.json")
        self.assertEqual(data["source"],load("compact-rim-fit.json")["roller"]["MR52ZZ.step"])
        self.assertEqual(len(data["centers"]),6)
        self.assertTrue(np.allclose(np.linalg.norm(data["centers"],axis=1),1.75))
        program="""
          import fs from 'node:fs';
          const code=fs.readFileSync('web/compact_bearing.js').toString('base64');
          const {rollingAngles}=await import('data:text/javascript;base64,'+code);
          process.stdout.write(JSON.stringify(Array.from({length:1001},(_,i)=>rollingAngles(i*.002*Math.PI,.8,3.5))));
        """
        for i,m in enumerate(json.loads(subprocess.check_output(["node","--input-type=module","-e",program],cwd=ROOT))):
            centre=m["cage"]*1.75
            self.assertAlmostEqual(centre-.4*m["spin"],0)
            self.assertAlmostEqual(centre+.4*m["spin"],i*.002*math.pi*2.15)

    def test_cutaway_shows_continuous_core(self):
        # Read the actual section triangles consumed by the WebGL viewer.
        # Sample the old recess, the shoulder and the intended bore on all
        # four quadrants of each hand. This also catches a stale cutaway.
        mesh=load("compact-wheels.json")["geometry"]
        binary=(FAB/"wheels.bin").read_bytes()
        for front in ("FL","FR"):
            n,size,lo,step,offset,ix,face=mesh[front+"/roller/Core_1"]
            v=np.frombuffer(binary,"<u2",3*n,offset).reshape(-1,3)*step+lo
            indices=np.frombuffer(binary,"<u2" if n<65536 else "<u4",size,ix)
            triangles=v[indices[face:].reshape(-1,3),:2]
            edges=np.roll(triangles,-1,axis=1)-triangles
            def covered(x,y):
                d=[x,y]-triangles
                cross=edges[:,:,0]*d[:,:,1]-edges[:,:,1]*d[:,:,0]
                return np.any((cross>=-1e-9).all(axis=1)|(cross<=1e-9).all(axis=1))
            for end in (-1,1):
                for side in (-1,1):
                    for x,y,solid in ((11.125,2.20,True),(11.30,2.35,True),
                                      (11.30,2.20,False),(11.60,2.40,False),
                                      (4,1.30,True),(4,1.10,False),(4,2.75,False),(9,2.75,True)):
                        self.assertEqual(covered(end*x,side*y),solid,(front,end,side,x,y))

    def test_core_gauge_catches_hidden_groove(self):
        import cadquery as cq
        from compact_core_fit import gauges
        from mecanum_cad import tube, O, Y
        core=cq.importers.importStep(str(FAB/"O04.step")).val()
        tools,wall=gauges()
        for angle in (0,180):
            end=core.rotate(O,Y,angle)
            self.assertLess(abs(wall.cut(end).Volume()),1e-6)
            self.assertLess(abs(end.intersect(tools).Volume()),1e-6)
            # The former groove passes the bore gauge but fails the wall check.
            defect=end.cut(tube(2.25,11.05,11.20,2.15).val())
            self.assertLess(abs(defect.intersect(tools).Volume()),1e-6)
            self.assertAlmostEqual(wall.cut(defect).Volume(),math.pi*(2.25**2-2.15**2)*.15,places=6)
            # A shallow seat obstructs a tool fed from this end.
            shallow=end.fuse(tube(2.51,11.40,11.45,2.25).val())
            self.assertGreater(shallow.intersect(tools).Volume(),.1)

    def test_spline_cap_and_thrust_land(self):
        report=load("compact-explosion.json")
        self.assertEqual(report["step"],load("compact-wheels.json")["step"])
        self.assertEqual(set(report["web"]),{"FL","FR","RL","RR"})
        for w in report["web"].values():
            self.assertAlmostEqual(w["filled_mm3"],math.pi*(4**2-1.72**2)*1.8)
            self.assertLess(w["missing_mm3"],1.e-6)
        for name,digest in report["cap"].items():
            self.assertEqual(sha256((FAB/name).read_bytes()).hexdigest(),digest)
        cap,=[item for item in read(FAB/"make.csv") if item["id"]=="K01-cap"]
        self.assertEqual((cap["solid"],cap["additional"]),("Compact-cap.step","Compact-cap.stl"))
        self.assertEqual(cap["quantity"],"4")

    @unittest.skipUnless(shutil.which("node"),"JavaScript runtime unavailable")
    def test_simultaneous_exploded_slider(self):
        from compact_explosion import positions,check
        path=positions()
        report=load("compact-explosion.json")
        self.assertEqual(len(path),1001)
        self.assertAlmostEqual(min(check(p) for p in path),report["axis_envelope_gap_mm"])
        self.assertGreater(report["axis_envelope_gap_mm"],1.9)
        for key in ("pin","bearing","lift","pinAngle"):
            self.assertTrue(np.all(np.diff([m[key] for m in path])>=0))
        # Break each prerequisite separately. These reproduce the former
        # diagonal extraction and other motion that would pass through solids.
        for bad,why in ((dict(path[200],lift=.1),"journal still in post"),
                        (dict(path[480],bearing=.1),"bearing through post"),
                        (dict(path[200],pinAngle=0),"pin pitch"),
                        (dict(path[200],boltAngle=0),"rim pitch"),
                        (dict(path[100],body=dict(Hub=-2,Rim=2,Spider=3)),"roller through separating rim")):
            with self.assertRaisesRegex(AssertionError,why):check(bad)

    def test_sweeps_and_fault_injections(self):
        for name,count,faults in (("paths",430,16),("register",142,22)):
            rows=read("results/compact-"+name+".csv")
            self.assertEqual(len(rows),count)
            self.assertEqual(sum(int(r["fault"]) for r in rows),faults)
            self.assertTrue(all(int(r["pass"]) for r in rows))
            self.assertEqual({r["hand"] for r in rows},{"FL-RR","FR-RL"})

    def test_installed_geometry(self):
        data=load("compact-wheels.json")
        for hand in ("FL","FR"):
            check=data["checks"][hand]
            for k in ("blind","outer"):self.assertEqual(check[k],[.08,0])
            for k in ("inBore","outBore"):self.assertEqual(check[k],[.004,0])
            for k in ("rim","spider","cap","pinSeat","shoulderIn","shoulderOut"):
                self.assertEqual(check[k],[0,0])
            self.assertEqual(check["end"],[.024,0])
            self.assertGreater(sum(s[1]//3 for n,s in data["geometry"].items()
                               if n.startswith(hand+"/") and n.count("/")==1),300000)
        for station in ("FL","FR","RL","RR"):
            self.assertIn(station+"/shaft",data["tools"])

    def test_drive_pose(self):
        log=load("compact-demo.json")
        rows=log["frames"]
        self.assertEqual(log["dt"],.01)
        self.assertGreaterEqual((len(rows)-1)*log["dt"],25.)
        xyh=np.array([r["xyh"] for r in rows])
        self.assertAlmostEqual(np.linalg.norm(np.diff(xyh[:,:2],axis=0),axis=1).sum(),log["metres"])
        self.assertGreater(log["metres"],2.8)
        self.assertLess(np.linalg.norm(xyh[-1,:2]-xyh[0,:2]),.002)
        self.assertLess(abs(xyh[-1,2]-xyh[0,2]),.01)
        self.assertLess(max(rows[i]["speed"] for i in (0,-1)),.002)
        # The two hard corners are stop-and-strafe transitions. Check the
        # recorded directions independently from the planned course.
        phases=np.array([r["phase"] for r in rows])
        for side in (np.arange(len(rows))<len(rows)//2,np.arange(len(rows))>len(rows)//2):
            straight=xyh[side & (phases=="Straight"),:2]
            strafe=xyh[side & (phases=="Strafe"),:2]
            self.assertLess(np.ptp(straight[:,1]),.004)
            self.assertLess(np.ptp(strafe[:,0]),.004)
            a,b=straight[-1]-straight[0],strafe[-1]-strafe[0]
            self.assertGreater(abs(a[0]),.44)
            self.assertGreater(abs(b[1]),.58)
            self.assertLess(abs(a@b)/(np.linalg.norm(a)*np.linalg.norm(b)),.015)
        delta=np.diff(xyh[:,:2],axis=0)/log["dt"]
        heading=xyh[:-1,2]
        forward=delta[:,0]*np.cos(heading)+delta[:,1]*np.sin(heading)
        lateral=delta[:,1]*np.cos(heading)-delta[:,0]*np.sin(heading)
        for velocities in (forward,lateral):
            self.assertGreater(velocities.max(),.07)
            self.assertLess(velocities.min(),-.07)
        self.assertTrue(np.all(np.ptp([r["hubs"] for r in rows],axis=0)>3))
        spins=np.array([r["rollers"] for r in rows])
        self.assertEqual(spins.shape,(len(rows),4,9))
        self.assertTrue(np.all(np.ptp(spins,axis=0)>.01))
        expected=["Straight","Square corner","Strafe","Spline","Exit","Settle"]
        self.assertEqual([p for i,p in enumerate(phases) if i==0 or p!=phases[i-1]],
                         expected+["360° pivot"]+expected)
        a,b=log["pivot"]["start"],log["pivot"]["end"]
        self.assertEqual(a+b,len(rows)-1)
        yaw=np.unwrap(xyh[:,2])
        self.assertAlmostEqual(math.degrees(yaw[b]-yaw[a]),360.,delta=.25)
        self.assertAlmostEqual(math.degrees(yaw[(a+b)//2]-yaw[a]),180.,delta=3.)
        self.assertLess(np.linalg.norm(xyh[a:b+1,:2]-xyh[a,:2],axis=1).max(),.003)
        self.assertLess(np.max(abs(yaw[:a])),.07)
        self.assertLess(np.max(abs(yaw[b:]-math.tau)),.07)
        goal=np.array([r["goal"] for r in rows])
        err=np.linalg.norm(goal[:,:2]-xyh[:,:2],axis=1)
        self.assertLess(err.max(),.015)
        self.assertLess(np.mean(err**2)**.5,.003)
        self.assertAlmostEqual(log["peak_mm"],1000*err.max())
        self.assertAlmostEqual(log["pivot"]["degrees"],math.degrees(yaw[b]-yaw[a]))

    def test_spline_joins(self):
        from compact_demo import curve, arc, leg, HALF_WIDTH, HALF_HEIGHT, LINE, CORNER, BEND
        for endpoint,tangent in ((0,[0,1]),(1,[-1,0])):
            d=curve(endpoint,1)
            self.assertTrue(np.allclose(d/np.linalg.norm(d),tangent))
            self.assertAlmostEqual(np.linalg.det([d,curve(endpoint,2)]),0.)
        self.assertTrue(np.all(np.diff(arc)>0))
        for tick,target in ((LINE,[HALF_WIDTH,0]),(LINE+CORNER,[HALF_WIDTH,0]),
                            (LINE+CORNER+BEND,[0,2*HALF_HEIGHT])):
            pos,vel,_=leg(tick)
            self.assertTrue(np.allclose(pos,target))
            self.assertTrue(np.allclose(vel,[0,0]))

    def test_demo_sensors(self):
        rows=load("compact-demo.json")["frames"]
        motion=np.array([s["motion"] for s in rows])
        self.assertEqual(set(np.diff(motion[:,0])),{0,50})
        self.assertTrue(all(0<=s["ms"]-s["motion"][0]<=60 for s in rows))
        self.assertGreater(motion[:,1].max()*.00875,50)
        self.assertTrue(np.allclose(np.hypot(*motion[:,2:].T)/68.42,30,atol=.02))
        actual=np.unwrap([s["xyh"][2] for s in rows])
        estimated=np.array([s["yaw"] for s in rows])
        self.assertLess(np.max(abs(actual-estimated)),math.radians(1))
        self.assertTrue(all(s["cm"]>21 and s["echo"]>0 and s["age"]<=70000 for s in rows))
        ticks=np.array([s["ticks"] for s in rows])
        self.assertTrue(np.all(np.diff(ticks,axis=0)>=0))
        self.assertTrue(np.all(ticks[-1]-ticks[0]>300))
        # Sensor feedback must alter steering even at identical XY coordinates.
        from compact_demo import command, target, HALF, SPIN
        from types import SimpleNamespace
        t=HALF+SPIN//2
        ref=target(t)
        def steering(yaw,rate):
            return command(t,ref,ref[0],SimpleNamespace(yaw=yaw,rate=rate))[2]
        self.assertGreater(steering(math.pi-.02,1),steering(math.pi+.02,1))
        self.assertGreater(steering(math.pi,.9),steering(math.pi,1.1))

    @unittest.skipUnless(shutil.which("node"),"JavaScript runtime unavailable")
    def test_bearing_press_sequence(self):
        # Compare the animated pusher with the axial feed envelope tested
        # against the two installed seats in compact_rim_fit.
        program="""
          import fs from 'node:fs';
          const code=fs.readFileSync('web/wheel_sequence.js').toString('base64');
          const {assemblyPose}=await import('data:text/javascript;base64,'+code);
          const rows=[];
          for(const h of [-1,1])for(let i=0;i<300;i++){
            const p=assemblyPose(i/100,h),r=p.rollers[0],tool=p.tools.press;
            rows.push([h,i,r.blind,r.outer,tool.tilt,tool.z,tool.origin,r.r,r.pin]);
          }
          process.stdout.write(JSON.stringify(rows));
        """
        rows=json.loads(subprocess.check_output(["node","--input-type=module","-e",program],cwd=ROOT))
        self.assertEqual(len(rows),600)
        for hand in (-1,1):
            last=[6.,6.]
            for h,t,blind,outer,tilt,tip,origin,lift,pin in rows:
                if h!=hand:continue
                self.assertEqual(origin,[0,24.8,0])
                self.assertFalse(pin or lift)
                self.assertTrue(0<=blind<=last[0] and 0<=outer<=last[1])
                inner=t<150
                self.assertAlmostEqual(tilt,h*math.pi/4+(math.pi if inner else 0))
                face=13.9+(blind if inner else outer)
                self.assertGreaterEqual(tip,face-1e-8)
                if [blind,outer]!=last:self.assertAlmostEqual(tip,face)
                if not inner:self.assertEqual(blind,0)
                last=[blind,outer]
            self.assertEqual(last,[0.,0.])

    @unittest.skipUnless(shutil.which("node"),"JavaScript runtime unavailable")
    def test_locknut_and_socket_follow_drawbar_pitch(self):
        program="""
          import fs from 'node:fs';
          const code=fs.readFileSync('web/wheel_sequence.js').toString('base64');
          const {assemblyPose}=await import('data:text/javascript;base64,'+code);
          const rows=[];
          for(const h of [-1,1])for(let i=0;i<=300;i++){
            const p=assemblyPose(94+i/100,h);
            const a=p.axle;
            rows.push([h,i,p.hub,a.Axle_locknut,a.Axle_lock_ring,p.tools.socket,
                       p.tools.hold,a.Axle_cup[0],a.Axle_spring[2]]);
          }
          process.stdout.write(JSON.stringify(rows));
        """
        samples=json.loads(subprocess.check_output(["node","--input-type=module","-e",program],cwd=ROOT))
        for hand,t,hub,nut,ring,socket,hold,cup,stretch in samples:
            z,phi=nut
            self.assertEqual(nut,ring)
            if t==300:
                self.assertIsNone(socket)
                self.assertIsNone(hold)
                continue
            self.assertEqual(hold["phi"],0)
            self.assertAlmostEqual(socket["phi"],phi)
            if t<=275:self.assertAlmostEqual(socket["z"]+hub,z+20.4)
            if t<=50:self.assertAlmostEqual(phi,8*math.tau)
            if t>=50:
                self.assertAlmostEqual(z,.35*phi/math.tau)
                self.assertGreaterEqual(z+1e-8,cup)
                self.assertAlmostEqual(14.6+hub+4.8*stretch,19.4+cup)
            if t>0:
                self.assertGreaterEqual(previous,phi)
                self.assertLessEqual(previous-phi,4*math.tau/100)
            if t>=275:self.assertAlmostEqual(phi,0.)
            previous=phi

    @unittest.skipUnless(shutil.which("node"),"JavaScript runtime unavailable")
    def test_browser_motion_matches_checked_screw_paths(self):
        # Sample both hands in the exact JS module the browser uses.
        program="""
          import fs from 'node:fs';
          const code=fs.readFileSync('web/wheel_sequence.js').toString('base64');
          const {assemblyPose}=await import('data:text/javascript;base64,'+code);
          const rows=[];
          for(const h of [-1,1])for(let tick=0;tick<=99*30;tick++){
            const t=tick/30,p=assemblyPose(t,h);
            for(const [k,g] of [['cross',p.screws],['hex',p.rollers]]){
              if(!p.tools[k])continue;
              for(const [i,v] of g.entries()){
                if(v.turns>0&&v.turns<(k==='hex'?5:13))
                  rows.push([h,t,k,i,v.z,v.phi,p.tools[k].z,p.tools[k].phi,p.tools[k].angle,p.index]);
              }
            }
          }
          process.stdout.write(JSON.stringify(rows));
        """
        samples=json.loads(subprocess.check_output(["node","--input-type=module","-e",program],cwd=ROOT))
        stations=set()
        for h,t,k,i,z,phi,tip,bit,angle,index in samples:
            stations.add((h,k,i))
            desired=(wheel_motion.screw if k=="cross" else wheel_motion.spindle)(t,i)
            self.assertTrue(desired.driving)
            self.assertAlmostEqual(z,desired.z)
            self.assertAlmostEqual(phi,math.radians(desired.degrees))
            self.assertAlmostEqual(tip,z)
            self.assertAlmostEqual(phi,bit)
            self.assertAlmostEqual(index+angle,0.)
        self.assertEqual(len(stations),28)


if __name__=="__main__":unittest.main()
