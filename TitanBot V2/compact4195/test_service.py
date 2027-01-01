"""Test the deployed animation against the installed, cut-to-length harness."""
import unittest
import numpy as np
from .viewer_release import read, FAB
from .service_motion import sequence, classify, anchors, DOCKS, UNDER, SERVOS, CORNERS
from .flex import jacket, length
from .check_service import at, radius, trim, solids

class Service(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.plan=read("service")
        cls.data=np.fromfile(FAB/"service.bin",dtype="<f4").astype(float)
        cls.wires=read("af-wires")

    def test_groups(self):
        groups=classify(read("af-model")["parts"])
        self.assertEqual(groups,self.plan["groups"])
        actual=[{k:v for k,v in s.items() if k!="curves"} for s in self.plan["steps"]]
        self.assertEqual(actual,sequence(groups))
        for w in self.wires:
            self.assertEqual(list(anchors(w)),self.plan["anchors"][w["name"]])
            self.assertTrue(set(anchors(w)).issubset(groups))
        self.assertIn("FL/PH blade0",groups["base"])
        self.assertIn("FL/PH crimp0",groups["FL.PH"])
        self.assertIn("AZ_W045_sleeve",groups["JAW_L"])
        self.assertIn("Base/MG90D_pigtail_2_PWM1",groups["deck"])
        self.assertIn("Post/Z1/1/tail",groups["deck"])
        self.assertIn("Post/Z1/1/pin",groups["Z02"])
        self.assertIn("Base/DevKit_pins_2",groups["B10"])
        ports=[s["port"] for s in actual if s["port"]]
        expected=set(DOCKS+UNDER+SERVOS+("RF","FAN","CAM","BLE","BAT","Z1","Z2","AA1","AA2","AA3","AA4",
                                      "B10","IMU","L","M","S","DRVL","DRVR","MON","SENSE","ADC0","ADC1","TEMP"))
        expected.update(k+suffix for k in CORNERS for suffix in ("-H","-M",".PH"))
        self.assertCountEqual(" + ".join(ports).split(" + "),expected)
        for port,owner in zip(DOCKS,("DRVR","DRVL","L","S","M")):
            step=next(x for x in actual if port in x["port"].split(" + "))
            self.assertEqual(step["move"][owner],[0,0,5])
            self.assertIn(f"Dock/{port}/plug",groups[owner])
            self.assertIn(f"Dock/{port}/header",groups["deck"])
            bundle=[w for w in self.wires if w["group"]==port]
            self.assertEqual(len(bundle),4)
            for wire in bundle:
                self.assertEqual(anchors(wire),(owner,owner))
                self.assertIn("Probe/"+wire["name"]+"/fine",groups[owner])
                self.assertAlmostEqual(jacket(wire)[-1,2],51.76,places=4)

    def test_every_flex_interval(self):
        # Linear interpolation in each interval preserves both endpoints at
        # all intermediate times. Check continuity, including reverse playback.
        for wire in self.wires:
            p=jacket(wire)
            a,b=anchors(wire)
            current=p
            for step in self.plan["steps"]:
                d=step["move"]
                rel=np.subtract(d.get(b,[0]*3),d.get(a,[0]*3))
                track=step["curves"].get(wire["name"])
                if not track:
                    self.assertFalse(rel.any())
                    continue
                self.assertEqual((track[0][0],track[-1][0]),(0.,1.))
                np.testing.assert_allclose(at(track,0,self.data,len(p)),current,atol=.00002)
                last=current
                for t,off in track[1:]:
                    q=self.data[off:off+p.size].reshape(p.shape)
                    self.assertAlmostEqual(length(q),length(p),delta=.0005)
                    self.assertAlmostEqual(length((q+last)/2),length(p),delta=.0021)
                    np.testing.assert_allclose(q[[0,-1]],current[[0,-1]]+np.array([rel*0,t*rel]),atol=.00003)
                    last=q
                current=last

    def test_inboard_ph(self):
        """The rigid pin row and the cable exits must agree on all four hands."""
        from .motor import axis, signs, terminal, PULL
        from .check_service import solids
        mesh={n:v for n,v,_ in solids([p for p in read("af-model")["parts"]
              if p[0][:3] in {k+"/" for k in CORNERS} and p[0][3:].startswith(("PH ","TT_"))])}
        def bounds(key):
            v=mesh[key]
            return np.stack([v.min(axis=0),v.max(axis=0)])
        for k in CORNERS:
            s,t=signs(k)
            cover=bounds(k+"/TT_4195")
            np.testing.assert_allclose(cover[1]-cover[0], [22.2,19.5,25],atol=.015)
            np.testing.assert_allclose(cover.mean(axis=0),[106.5*s,25.5*t,axis(k)],atol=.01)
            cap=bounds(k+"/TT_end_cap")
            self.assertAlmostEqual(max(s*cap[:,0]),124.4,places=3)
            self.assertAlmostEqual(min(t*cap[:,1]),9.25,places=3)
            plug=bounds(k+"/PH plug")
            header=bounds(k+"/PH header")
            np.testing.assert_allclose(plug[1]-plug[0],[4.5,6.85,13.8],atol=.001)
            np.testing.assert_allclose(header[1]-header[0],[4.5,6,13.9],atol=.001)
            group=k+".PH"
            pull=next(o for o in self.plan["steps"] if o["port"]==group)
            self.assertEqual(pull["move"][group],[0,-PULL*t,0])
            self.assertLess(max(t*plug[:,1])-PULL,min(t*header[:,1]))
            for i in range(6):
                pin=f"{group}.{i+1}"
                wire,=[w for w in self.wires if pin in (w["start"],w["end"])]
                end=0 if wire["start"]==pin else -1
                self.assertEqual(anchors(wire)[end],group)
                point=jacket(wire)[end]
                np.testing.assert_allclose(point,terminal(k,i),atol=.0001)
                crimp=k+"/PH crimp"+str(i)
                blade=k+"/PH blade"+str(i)
                self.assertIn(crimp,self.plan["groups"][group])
                self.assertIn(blade,self.plan["groups"]["base"])
                for tag in (crimp,blade):
                    np.testing.assert_allclose(bounds(tag).mean(axis=0)[[0,2]],point[[0,2]],atol=.001)
                self.assertAlmostEqual(min(t*bounds(crimp)[:,1]),t*point[1],places=3)
                self.assertGreaterEqual(radius(jacket(wire)),6*wire["r"],pin)
                actual,goal=self.plan["report"]["bends"][wire["name"]]
                self.assertGreaterEqual(actual,goal,pin)

    def test_servo_taps(self):
        """Check the actual deployed end rings, including the first 1.5 mm
        intentionally excluded by the generic harness collision screen.
        """
        from .check_service import solids
        parts=[p for p in read("af-model")["parts"]
               if p[0].startswith(("Base/MG90D_pigtail_", "AK_", "AZ_W04"))]
        mesh={n:v for n,v,_ in solids(parts)}
        servo=[w for w in self.wires if w["group"] in SERVOS]
        self.assertEqual(len(servo),9)
        for w in servo:
            name=w["name"]
            channel=SERVOS.index(w["group"])
            prefix="AK_"+w["group"]+"_"
            owner=anchors(w)[1]
            tail=f"Base/MG90D_pigtail_{3-channel}_"+w["net"]
            self.assertIn(tail,self.plan["groups"][owner])
            p=jacket(w)
            self.assertGreaterEqual(radius(p),3.3)
            if w["net"].startswith("PWM"):
                self.assertNotIn("AZ_"+name+"_B",mesh)
                np.testing.assert_array_equal(p[-1],w["control"][-1])
                self.assertEqual(w["cutbacks"][1],0)
                v=mesh[tail]
                cap=mesh[prefix+"C1"]
                np.testing.assert_allclose(np.ptp(cap,axis=0),[4,5.5,7.5],atol=.001)
                for tag in ("mark_226","mark_M2C","seal",f"CH{channel}_seal"):
                    self.assertIn(prefix+tag,self.plan["groups"][owner])
                self.assertAlmostEqual(np.ptp(mesh[prefix+"seal"][:,0]),3.8)
                for pole in ("VS","GND"):
                    metal=mesh[prefix+"lead_"+pole]
                    self.assertAlmostEqual(np.ptp(metal[:,0]),.5,delta=.001)
            else:
                pole="VS" if w["net"]=="VOUT" else "GND"
                a,b=w["window_mm"]
                self.assertAlmostEqual(b-a,2.6)
                start=np.array(w["points"][-1])
                self.assertAlmostEqual(mesh[tail][:,0].max(),start[0],delta=.001)
                for piece,left,right in [("tail",0,a),("joint",a,b),("exit",b,6.6)]:
                    v=mesh[prefix+piece+"_"+pole]
                    np.testing.assert_allclose([v[:,0].min(),v[:,0].max()],
                                               start[0]+[left,right],atol=.001)
            d=v-p[-1]
            rim=d[abs(np.linalg.norm(d,axis=1)-w["r"])<.0001]
            self.assertGreater(len(rim),40,name)
            direction=p[-2]-p[-1]
            self.assertLess(np.max(abs(rim@(direction/np.linalg.norm(direction)))),.0001,name)
            for step in self.plan["steps"]:
                for _,off in step["curves"].get(name,[]):
                    q=self.data[off:off+p.size].reshape(p.shape)
                    np.testing.assert_allclose(q[-2]-q[-1],direction,atol=.00003,err_msg=name)
        for row in self.plan["report"]["findings"]:
            if row[4].startswith("AK_") or (row[3]=="W050" and row[4]=="Base/MG90D_shell_1"):
                self.assertGreaterEqual(row[5],.25,row)

    def test_aa01_header_engagement(self):
        # Compare every blade with both independent CAM drills, the solder
        # faces and both contact tips. The capsule trim is irrelevant here.
        from .header import PORTS
        from .check_service import is_interface
        model=read("af-model")
        parts={p[0]:p for p in model["parts"]}
        lib=read("compact-cards")
        key,mount=lib["mounts"]["Servo/AA01_laminate_1"]
        groups=self.plan["groups"]
        def bounds(n):
            p=parts[n]
            return np.array([p[5],np.add(p[5],np.multiply(p[6],65535))])
        def holes(board,x=0,y=0):
            return {(round(a+x,4),round(b+y,4)) for a,b,d,k in board["holes"] if d in (1.05,1.3) and k=="pad"}
        drilled=holes(lib["boards"][key],mount[3],mount[7]) & holes(read("compact-pcb"))
        arm=next(s for s in self.plan["steps"] if s["port"]=="AA1 + AA2 + AA3 + AA4")
        self.assertEqual(arm["move"]["AA01"],[0,0,6.2])
        self.assertNotIn("deck",arm["move"])
        self.assertFalse(any(w["group"] in (*PORTS,"EDGE") for w in self.wires))
        self.assertFalse(any(n.startswith(("Dock/EDGE/","AZ_AA1","AZ_AA3","AZ_AA4","ROE")) for n in parts))
        mates=set()
        for port,count in PORTS.items():
            base=f"Post/{port}/1/"
            socket=bounds(base+"socket")
            shoulder=bounds(base+"shoulder")
            self.assertAlmostEqual(shoulder[0,2]-socket[1,2],.95)
            self.assertAlmostEqual(shoulder[1,2],58.)
            for i in range(1,count+1):
                prefix=f"Post/{port}/{i}/"
                a=prefix+"pin"
                pin=bounds(a)
                self.assertIn(a,groups["AA01"])
                self.assertIn(prefix+"tail",groups["deck"])
                xy=tuple(model["pads"][f"{port}.{i}"][1:3])
                self.assertIn(xy,drilled)
                for contact in (pin,bounds(prefix+"tail")):
                    np.testing.assert_allclose(contact.mean(axis=0)[:2],xy,atol=1e-5)
                    self.assertLess(np.linalg.norm((contact[1]-contact[0])[:2]),1.05)
                engagement=socket[1,2]-pin[0,2]
                self.assertAlmostEqual(engagement,4.89)
                self.assertGreater(engagement,3.68)
                self.assertLess(engagement,6.35)
                self.assertAlmostEqual(bounds(prefix+"solder")[0,2],59.57)
                self.assertAlmostEqual(bounds(prefix+"tailSolder")[1,2],44.4)
                for j,side in enumerate((-1,1)):
                    b=prefix+"spring"+str(side)
                    self.assertIn(b,groups["deck"])
                    self.assertAlmostEqual(bounds(b)[1-j,0],pin[j,0],places=6)
                    self.assertTrue(is_interface(a,b))
                    self.assertFalse(is_interface(a,base+"socket"))
                    self.assertFalse(is_interface(a,b.replace(port,"AA9")))
                    mates.add((a,b))
        touching={(a,b) for _,_,k,a,b,_,status in self.plan["report"]["findings"]
                  if k=="solid" and status=="interface" and a.startswith("Post/AA")}
        self.assertSetEqual(touching,mates)
        # A seated-only check misses cables that cross the extraction column.
        lift=self.plan["steps"].index(arm)+1
        for index,_,_,a,b,_,status in self.plan["report"]["findings"]:
            if index==lift or a.startswith("Post/AA") or b.startswith("Post/AA"):
                self.assertNotIn(status,("crossing","overlap"),(index,a,b))
        self.assertFalse(any(w["group"] in ("VS","SENSE","TEMP","MON","ADC0","ADC1") for w in self.wires))

    def test_checks(self):
        rep=self.plan["report"]
        self.assertEqual(len(rep["stages"]),len(self.plan["steps"])+1)
        self.assertEqual(rep["frames"],sum(s["frames"] for s in rep["stages"]))
        self.assertTrue(all(s["frames"]>=3 for s in rep["stages"][1:]))
        self.assertLess(rep["maxLengthError"],.0021)
        self.assertEqual(set(rep["bends"]),{w["name"] for w in self.wires})
        # Match the actual inspection mesh, including all installed P60 instances.
        counts={name:len(f) for name,_,f in solids(read("af-model")["parts"])}
        self.assertEqual(rep["triangles"],sum(counts.values()))
        geometry=read("compact-wheels")["geometry"]
        for name,(key,_) in read("compact-display")["instances"].items():
            self.assertEqual(3*counts[name],geometry[key][1],name)
        for pos,stage in enumerate(rep["stages"]):
            for idx in stage["issues"]:
                step,t,kind,a,b,value,status=rep["findings"][idx]
                self.assertEqual(step,pos)
                self.assertTrue(0<=t<=1)
                self.assertNotIn(status,("crossing","overlap"),(step,a,b))
                if "ACM_column" in b:
                    self.assertGreaterEqual(value,0,(step,a,b))
        self.assertAlmostEqual(radius(np.array([[1.,0,0],[0,1,0],[-1,0,0]])),1)
        self.assertAlmostEqual(length(trim(np.array([[0.,0,0],[10.,0,0]]))),7)

    def test_local_zh_and_wheel_envelope(self):
        rep=self.plan["report"]
        names={w["name"] for w in self.wires if w["group"] in DOCKS}
        bounds=rep["wheelBounds"]
        self.assertEqual(len(names),20)
        self.assertEqual(set(bounds["movingJackets"]),names)
        self.assertGreater(min(bounds["movingJackets"].values()),0)
        expected={p[0] for p in read("af-model")["parts"] if p[0].startswith("Dock/")}
        self.assertEqual(set(bounds["hardware"]),expected)
        self.assertGreaterEqual(min(bounds["hardware"].values()),20)
        self.assertFalse(any(n.endswith(("seat","keeper")) for n in expected))
        for step,t,kind,a,b,gap,status in rep["findings"]:
            if step==0 and (a in names or b in names or b in expected):
                self.assertNotEqual(status,"overlap",(a,b,gap))
        self.assertFalse(any(p[0].startswith("Bank/") for p in read("af-model")["parts"]))
        self.assertFalse(any(s in ("overlap","crossing") for i,_,_,a,b,_,s in rep["findings"] if i==0))
        for n in names:
            actual,target=rep["bends"][n]
            self.assertGreaterEqual(actual,target)

    def test_underdeck_pull_tool(self):
        # Check a sleeve extending 1 mm beyond each housing over the
        # entire withdrawal. Exclude only the mating header and its pins.
        parts=read("af-model")["parts"]
        owner={name:g for g,members in self.plan["groups"].items() for name in members}
        offsets={g:np.zeros(3) for g in self.plan["groups"]}
        boxes={p[0]:np.array([p[5],np.add(p[5],np.multiply(p[6],65535))]) for p in parts}
        tested=set()
        for step in self.plan["steps"]:
            k=step["port"]
            if k in UNDER:
                tested.add(k)
                lo,hi=boxes["Plug_"+k]+offsets[k]
                lo-=np.array([1,1,-step["move"][k][2]])
                hi+=[1,1,0]
                for name,bounds in boxes.items():
                    if owner[name]==k or name.startswith(("Header_"+k,"Pin_"+k+".")):continue
                    a,b=bounds+offsets[owner[name]]
                    gap=np.linalg.norm(np.maximum(np.maximum(lo-b,a-hi),0))
                    self.assertGreater(gap,1.25,(k,name))
            for g,d in step["move"].items():offsets[g]+=d
        self.assertSetEqual(tested,set(UNDER))

    def test_local_socket_stack(self):
        from .docks import audit
        self.assertEqual(len(audit()),12)
        for trial in audit():
            self.assertGreater(trial["compared"],0)
            self.assertFalse(trial["overlaps"],trial["path"])

    def test_captive_docks_and_negative_control(self):
        d=read("gravity")
        self.assertEqual(set(d["tests"]),set(DOCKS))
        for port,cases in d["tests"].items():
            for key in ("secured","heavy"):
                record=cases[key]
                self.assertTrue(0<record["peak"]<.55)
                self.assertLess(record["penetration"],.05)
                self.assertNotIn("deck / housing",record["contacts"])
            released=cases["free"]
            self.assertIn("deck / housing",released["contacts"])
            self.assertGreater(released["drop"],cases["secured"]["drop"])
            self.assertEqual(len(cases["secured"]["frames"]),len(released["frames"]))
