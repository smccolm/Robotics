"""4195 studio. Use qualified reference geometry only for unchanged pieces."""
from pathlib import Path
import sys, json, csv, math, re
from hashlib import sha256
import numpy as np
HERE=Path(__file__).resolve().parent
ROOT=HERE.parent
sys.path.insert(0,str(ROOT))
from compact_display import read as seed, stamp, FAB as REF, wheel_pose
OUT=HERE/"studio"
OUT.mkdir(exist_ok=True)
def read(name):
    return json.loads((OUT/(name+".json")).read_bytes())
def put(name,data):
    (OUT/(name+".json")).write_text(json.dumps(data,separators=(",",":"),allow_nan=False)+"\n",encoding="utf8",newline="\n")
def rows(name):
    with (HERE/name).open(encoding="utf-8-sig") as f:return list(csv.DictReader(f))
def deck():
    import compact_pcb as p
    p.PCB=HERE/"boards/Deck/Deck.kicad_pcb"
    p.CAM=HERE/"cam/Deck"
    p.BINARY,p.MANIFEST=OUT/"pcb.bin",OUT/"compact-pcb.json"
    p.build()

def cards():
    import compact_cards as c
    c.BINARY,c.MANIFEST=OUT/"cards.bin",OUT/"compact-cards.json"
    lib=c.Library()
    c.purchased(lib,motor5=True)
    def changed(k,label,d,notes,finish=0):
        lib.cam(k,label,HERE/"cam"/d,notes,finish,pcb=HERE/"boards"/d/(d+".kicad_pcb"))
    for name,(k,m) in list(lib.mounts.items()):
        m[11]+=dict(B56=.11,AV02=4.61,B09=6.11).get(k,0)
    lib.mounts["Base/R2850_PCB_1"]=lib.mounts.pop("Base/R2849_PCB_1")
    lib.boards['B56']['notes']="5 V motor rail. Reconstructed carrier envelope and external features. Verify the populated module."
    for side,y,volts in (("L",-22.5,5.02),("S",22.5,5.324)):
        k="AG"+side
        changed(k,("Logic" if side=="L" else "Servo")+" buck","AG01",
                f"Shared AG01 artwork · {volts} V. Filled and capped thermal vias are open for inspection.",.055)
        lib.mount(k,"AG_"+side+"_Board",(-98,y,53.8974),replace=["AG_"+side+"_Lands"])
    changed("AA01","Servo controller","Edge","J1, J2, J3 and J7 plug into AF01. J3 carries VS and the high-current return. J4 to J6 feed the servos.")
    lib.mount("AA01","Servo/AA01_laminate_1",(56.95,-3.4425,58.785),replace=[r"Servo/AA01_land_.*"])
    changed("N01","Current monitor","Monitor","35 µm finished foil. Widened SW and RAW fields. Measure hot resistance at J1.",.07)
    lib.mount("N01","Base/Monitor_PCB_1",(-65,22,54.67),replace=[r"Base/Monitor_(Copper|Barrel)_.*"])
    changed("Q01","Temperature ADC","Paired","Two five-way inputs and a four-way bus socket. All ten probes return through AF01 copper.",.035)
    lib.mount("Q01","Thermal/Q01",(99.25,.5,54.67),replace=[r"Thermal/J\d+-\d+"])
    changed("Z02","Permit return","Return","19.5 mm wide for vertical removal between the jaws.")
    lib.mount("Z02","Permit/Permit_PCB_1",(84.75,0,61.8))
    changed("AX","Axle decoder","Axle","Identical front and rear cards read two motor and two hub quadrature pairs each.")
    changed("HA","Hub pickup","Hub","TMAG5110B2 · 16 pole pairs · 64 signed edges per wheel turn.")
    for side,s in zip("FR",(1,-1)):
        lib.mounts["Axle/"+side]=["AX",[0,0,s,43.9*s,s,0,0,0,0,1,0,18.8]]
        for hand,sign in zip("LR",(1,-1)):
            z=15.1 if sign==s else 15.2
            lib.mounts["Hall/"+side+hand]=["HA",[-sign,0,0,s*60.4,0,0,sign,sign*47.05,0,1,0,z+9.425]]
    lib.save()

def blobs():
    b=bytearray()
    def pack(vertices,faces,flat=False):
        low=vertices.min(axis=0)
        step=np.maximum(np.ptp(vertices,axis=0),1e-5)/65535
        q=np.rint((vertices-low)/step).astype("<u2")
        surface=faces.size
        if flat:
            cap=np.max(abs(vertices[faces,2]),axis=1)<1.e-5
            faces=np.concatenate((faces[~cap],faces[cap]))
            surface=int((~cap).sum())*3
        b.extend(bytes((-len(b))%4))
        off=len(b)
        b.extend(q.tobytes())
        b.extend(bytes((-len(b))%4))
        idx=len(b)
        b.extend(faces.astype("<u2" if len(vertices)<65536 else "<u4").tobytes())
        return [len(vertices),faces.size,low.tolist(),step.tolist(),off,idx,surface]
    return b,pack

def triangles(s,detail=.13):
    v,t=s.tessellate(.006,detail)
    return np.array([p.toTuple() for p in v]),np.array(t)
def wheels():
    import cadquery as cq
    from compact_wheel import section
    w=seed("compact-wheels")
    old=(REF/"wheels.bin").read_bytes()
    assert sha256(old).hexdigest()==w["sha256"]
    b,pack=blobs()
    geometry={}
    for name,(n,size,lo,step,off,idx,surf) in w["geometry"].items():
        if re.search('encoder|/shaft$|Axle_sleeve|Axle_long_drawbar|^hold$',name):continue
        if name in w["normals"]:
            a=w["normals"][name]
            w["normals"][name]=len(b)
            b.extend(old[a:a+n*6])
        b.extend(bytes((-len(b))%4))
        start=len(b)
        b.extend(old[off:idx+size*(2 if n<65536 else 4)])
        geometry[name]=[n,size,lo,step,start,start+idx-off,surf]
    stud=cq.importers.importStep(str(HERE/"cad/DriveStud.step")).val().translate((0,0,36.05-62))
    def tube(ro,ri,a,z):
        s=cq.Solid.makeCylinder(ro,z-a,(0,0,a-62))
        return s.cut(cq.Solid.makeCylinder(ri,z-a,(0,0,a-62))) if ri else s
    shaft=tube(2.7,0,14.2,43.8).intersect(cq.Solid.makeBox(6,3.7,31,(-3,-1.85,-48)))
    for corner,hand in [("FL",-1),("FR",1)]:
        for tag,shape in [("Axle_stud",stud),("Axle_shaft",shaft),("Magnet_1",tube(10.25,6.5,49.6,51.1)),("Bond_1",tube(10.25,6.5,51.1,51.2))]:
            geometry[corner+"/"+tag]=pack(*triangles(shape,.09))
            geometry[corner+"/axle/"+tag]=pack(*triangles(section("axle",shape,hand),.09),True)
    w["geometry"]=geometry
    w["sha256"]=sha256(b).hexdigest()
    w.pop("step",None)
    w["tools"]={k:v for k,v in w["tools"].items() if k in ("socket","press")}
    (OUT/"wheels.bin").write_bytes(b)
    put("compact-wheels",w)

def chassis():
    import cadquery as cq
    from ag_cooler import cooler
    from functools import lru_cache
    model=seed("af-model")
    source=(REF/"compact.bin").read_bytes()
    assert sha256(source).hexdigest()==model["sha256"]
    wheels,cards,pcb=map(read,("compact-wheels","compact-cards","compact-pcb"))
    b,pack=blobs()
    parts,instances=[],{}
    from compact4195 import loom
    pads=model["pads"]
    loom.padmap(pads)
    assert {(p[1],p[2],p[4]) for p in pads.values()}=={(x,y,d) for x,y,d,k in pcb["holes"] if k=="pad"}
    def instance(n,c):
        key,pose=wheel_pose(n)
        nv,size,low,step,*_=wheels["geometry"][key]
        bounds=np.array([low,np.add(low,np.multiply(step,65535))])
        from itertools import product
        v=np.array(list(product(*bounds.T)))@np.reshape(pose,(3,4))[:,:3].T+pose[3::4]
        parts.append([n,"drive",c,0,0,v.min(axis=0).tolist(),(np.ptp(v,axis=0)/65535).tolist(),0,0])
        instances[n]=[key,pose]
    for n,g,c,nv,size,low,step,off,idx in model["parts"]:
        if n.startswith(("AZ_AA2", "Servo/AA01_J3", "Thermal/Foot-", "Base/Monitor_Fill", "AK_")) or n=="AF09":continue
        if n.startswith("Base/Monitor"):low[2]+=1.57
        if n.startswith("Thermal/") and not n.startswith(("Thermal/Bead-", "Thermal/Bond-", "Thermal/Q02-")):
            low[2]+=6.47
            if n=="Thermal/Q01":
                low[:2]=[82.5,-8]
                step=np.divide([33.5,17,1.6],65535).tolist()
        if n.startswith(("Thermal/Bead-","Thermal/Bond-")):
            low[1]+={0:1.35,5:-1.35,2:1.55,7:-1.55}.get(int(n.split('-')[1]),0)
        if n in cards["replaced"] or re.match(
            r"AV01$|Base/(Encoder_|Optical_fork_|Aperture_|Foil_|Fork_spacer_)|AH01|AF07|AF08|Base/Monitor_INA[.]|AU0|"
            r"Link_(L|M|S|Z1|Z2|MON|SENSE|TEMP|QT\d+)\.|AV_link|AW[LR]_(post|fillet)|"
            r"ROE|AZ_(FL|FR|RL|RR|ENC|AA[134]|P\d|Q\d)",n):continue
        if g=="drive":
            if re.search("/(Encoder_|TT_terminal|TT_shaft|Axle_sleeve|Axle_long_drawbar)",n):continue
            if "/TT_" not in n:
                instance(n,c)
                continue
            if "_motor_can" not in n:c="#139fd2"
        n=n.replace("R2849","R2850")
        if n=="Servo/AA01_laminate_1":
            low=[40.2,-38,58]
            step=np.divide([33.5,69.115,1.57],65535).tolist()
        if n=="Permit/Permit_PCB_1":step[0]=19.5/65535
        if n.startswith(("Base/R2850","AG_")):low[2]+=.11
        if n=="AV_screw":
            # AV03 is M2 x 12. Extend only the shank below the head.
            v=np.frombuffer(source,"<u2",nv*3,off).reshape(-1,3)*step+low
            v[:,2]+=4.61-.5*np.maximum(0,49.52-v[:,2])
            f=np.frombuffer(source,"<u2" if nv<65536 else "<u4",size,idx).reshape(-1,3)
            parts.append([n,g,c,*pack(v,f)[:6]])
            continue
        if n in ("AWL_bias","AWR_bias"):low[2]-=.65
        if n.startswith("AV_") and not n.startswith(("AV_bottom","AV_nut")):low[2]+=4.61
        if n.startswith(("AWL_","AWR_","Thermal/Q02-1-","Thermal/Q02-2-")) and "_back_" not in n:low[2]+=6.11
        if re.match(r"Thermal/(Bead|Bond)-",n):low[2]+=6.11 if n.split("-")[1] in ("0","1","5","6") else .11
        if n=="AF01" or n in cards["mounts"]:
            parts.append([n,g,c,0,0,low,step,0,0])
            continue
        b.extend(bytes((-len(b))%4))
        start=len(b)
        b.extend(source[off:idx+size*(2 if nv<65536 else 4)])
        parts.append([n,g,c,nv,size,low,step,start,start+idx-off])
    dark,body,white,gold,silver,ice="#232931","#36495a","#eeeade","#d2a354","#bfc9ce","#159dce"
    def add(n,g,c,shape):
        parts.append([n,g,c,*pack(*triangles(shape))[:6]])
    def step(k):
        return cq.importers.importStep(str(HERE/"cad"/(k+".step"))).val()
    @lru_cache(None)
    def block(d,r):
        a=cq.Workplane().box(*d)
        if r:a=a.edges().fillet(min(r,min(d)*.44))
        return pack(*triangles(a.val(),.35))[:6]
    def cube(n,g,c,p,d,r=.12):
        shape=block(d,r).copy()
        shape[2]=np.add(shape[2],p).tolist()
        parts.append([n,g,c,*shape])
    @lru_cache(None)
    def receptacle(d, holes):
        a=cq.Workplane().box(*d).edges().fillet(.12)
        for size,center in holes:
            a=a.cut(cq.Workplane().box(*size).translate(center))
        return pack(*triangles(a.val(),.25))[:6]
    def socket(n,g,c,p,d,holes):
        shape=receptacle(d,tuple(holes)).copy()
        shape[2]=np.add(shape[2],p).tolist()
        parts.append([n,g,c,*shape])
    def card(n,g,p,d):
        parts.append([n,g,"#184639",0,0,np.subtract(p,np.multiply(d,.5)).tolist(),np.divide(d,65535).tolist(),0,0])
    add("AF08","power","#b6976c",step("MonitorSupport"))
    add("AF07","power",body,step("SocketCarrier"))
    add("IMU seat","imu",body,step("ImuSpacer"))
    add("AU01","cooling","#e37a1b",step("CoolingTray").translate((-88.5,0,69)))
    sink=cooler()
    for side,shift in zip("LS",(0,45)):
        add("AU02_"+side,"cooling",silver,sink.translate((0,shift,.06)))
        cube("AU03_"+side,"cooling",white,(-99.3,-22.15+shift,58.8773),(4,4,.075),0)
    from compact4195.header import populate
    populate(cards,pads,add,cube)
    terminals={}
    for a,s in zip("FR",(1,-1)):
        card("Axle/"+a,"feedback",(43.9*s,0,18.8),(1.6,28,30))
        def chip(n,p,d,c=dark):
            x,y,z=p
            cube("Decoder/"+a+"/"+n,"feedback",c,(s*x,s*y,z),d)
        chip("U1",(45.64,0,19.8),(1.88,7.5,12.8))
        for j in (-1,1):
            chip(f"C{j}",(45.07,j*4.7,27.5),(.74,.74,1.6),"#bda67f")
        for i in range(4):
            y=(i-1.5)*2.5
            chip("J1.pin_"+str(i),(43.91,y,31.3),(2.28,1.06,1.06),silver)
            terminals[f"{a}.J1.{i+1}"]=(42.9*s,y*s,31.3)
        for h,t in zip("LR",(1,-1)):
            k=a+h
            if a=="F":add("Shim/"+h,"drivers",body,step("BridgeShim").translate((65,t*14,46)))
            for tag,c in (("Axle_stud",silver),("Axle_shaft",silver),("Magnet",dark),("Bond","#88888a")):
                instance(k+"/"+tag+"_1",c)
            x,z=s*60.4,15.1 if s==t else 15.2
            add("AH01-"+k,"frame",body,step(k+"-Cradle"))
            card("Hall/"+k,"feedback",(x,t*47.05,z+9.425),(6,.8,7))
            def pickup(n,p,d,c=dark):
                u,v,w=p
                cube("Pickup/"+k+"/"+n,"feedback",c,(x-t*u,t*v,z+w),d)
            pickup("film",(0,46.60,8.6),(5.8,.10,5.15),white)
            pickup("U1",(0,48.2,8.375),(3.2,1.5,3.2))
            for j in (-1,1):
                for i in (-1,0,1):
                    if j<0 or i:pickup(f"lead{j}.{i}",(1.46*j,47.7,8.375+.95*i),(.76,.5,.38),silver)
            pickup("C1",(-1.1,47.72,10.445),(1.54,.54,.58),"#bda67f")
            for i in range(4):
                u=(i-1.5)*1.3
                pickup(f"joint{i}",(u,46.52,11.775),(.44,2.14,.44),silver)
                pickup(f"relief{i}",(u,45.94,11.775),(1.12,1.35,1.23),"#38434c")
                terminals[f"{k}.Hub.J1.{i+1}"]=(x-t*u,t*45.51,z+11.775)
            cube(k+"/TT_4195","motor",ice,(s*119,t*25,15.1),(8,15,18),.8)
            cube(k+"/PH header","motor",white,(119*s,t*25,25.7),(5,14,3.2),.24)
            socket(k+"/PH plug","motor","#e4dfcc",(119*s,t*25,29.45),(4.8,13.6,4.3),
                   [((.92,.92,3.1),(0,j,-.85)) for j in range(-5,6,2)])
            cube(k+"/PH lock","motor",white,(s*121.5,t*25,28.5),(1,7,2))
            for i in range(6):
                y=t*(20+2*i)
                cube(k+"/PH blade"+str(i),"motor",gold,(119*s,y,28.45),(.54,.54,2.30),.04)
                cube(k+"/PH pin_"+str(i),"motor",dark,(119*s,y,31.56),(1.5,1.48,.19))
                cube(k+"/PH crimp"+str(i),"motor",silver,(119*s,y,31.64),(1.23,1.18,.11))
                terminals[f"{k}.PH.{i+1}"]=(119*s,y,31.61)
            for i in range(10):
                chip(f"lead{h}{i}",(45.03,t*4.38,19.8+1.27*(i-4.5)),(.58,1.6,.48),silver)
            for j in range(2):
                no=(2 if t>0 else 4)+j
                y=-t*10.6
                top=30.2-8.5*j
                chip("J"+str(no),(46.25,y,top-2.25),(3.1,4,6.8),white)
                socket("Decoder/"+a+"/ZH"+str(no),"feedback","#d6d5c5",(49.9*s,s*y,top-2.25),(4.2,3.65,6.4),
                       [((2.8,.8,.8),(-s*.96,0,2.25-1.5*i)) for i in range(4)])
                for i in range(4):
                    chip("blade"+str(no)+"."+str(i),(48.77,y,top-i*1.5),(2.1,.46,.46),gold)
                chip("Latch"+str(no),(49.8,y+1.89,top-2.25),(3.45,.6,3),white)
                chip("R"+str(no),(45,-t*(8-1.3*j),15.3),(.6,.75,1.7))
                for i in range(4):
                    chip(f"J{no}.{i}",(51.95,y,top-i*1.5),(.18,1.12,1.1))
                    terminals[f"{a}.J{no}.{i+1}"]=(52*s,y*s,top-i*1.5)
    loom.hardware(pads,cube,socket,add)
    packed=b
    old=seed("af-wires")
    leads={i["name"]:i for i in old}
    endpoints={i["end"]:i for i in old if i["group"]!="NTC"}
    wires=[]
    def smooth(route):
        p=np.array(route,float)
        path=[p[0]]
        for a,b,c in zip(p,p[1:],p[2:]):
            u,v=a-b,c-b
            r=min(np.linalg.norm(u)*.44,np.linalg.norm(v)*.44,4)
            if r<.001:continue
            for f in np.linspace(0,1,9):
                path.append(b+r*((1-f)**2*u/np.linalg.norm(u)+f**2*v/np.linalg.norm(v)))
        return np.round([*path,p[-1]],4).tolist()
    for circuit,row in enumerate(rows("connections.csv"),1):
        start,end,net,awg,g,pin,allowance=row.values()
        i=int(pin)-1
        if awg=="post":
            if g.startswith("AA") or g in loom.GROUPS:continue
            _,x,y,*_=pads[g+"."+pin]
            z=61 if g in ("Z1","Z2") else 53.11
            socket(f"Post/{g}/{pin}/socket","service",dark,(x,y,48.285),(2.48,2.48,4.57),
                   [((.90,.90,4.10),(0,0,.60))])
            for label,lo,hi,d,c in [("tail",43.5,46.95,.64,gold),("shoulder",z-2.54,z,2.48,body),("pin",47,z+2.3,.64,gold)]:
                cube(f"Post/{g}/{pin}/{label}","service",c,(x,y,(lo+hi)/2),(d,d,hi-lo),.06)
            continue
        k=g+pin
        color={"V33":"#f38c25","GND":"#20232b","B":"#3980c2","V5":"#db3926","VS":"#dd4430","SW":"#ee6632","RAW":"#c62726","SDA":"#3486c1","SCL":"#f6cd58"}.get(net,"#36af8d")
        def lead(name,path,r=.47):
            points=smooth(path)
            wires.append(dict(name=name,group=g,points=points,r=r,color=color,mm=round(float(np.linalg.norm(np.diff(points,axis=0),axis=1).sum()),2)))
        if g.endswith(("-M","-H")):
            a=terminals[start]
            b=terminals[end]
            s,t=np.sign(a[:2])
            x,y,z=a
            # Rise above the cradle before crossing it. Fan in through
            # the central channel, clear of the inside bearing supports.
            hub=g.endswith("-H")
            height=35.1+1.06*i
            xx=s*((55 if hub else 66)+i*1.25)
            if hub:
                path=[a,(x,t*44.16,28.4),(x,t*44.16,33.0),(xx,t*38,height)]
            else:
                path=[a,(x,y,height),(s*101,t*(19+i*1.45),height),(xx,t*(19+i*1.45),height)]
            # Stay on this half of the chassis. Offset the turn farther
            # from the plug for strain relief and access behind the latch.
            lane=t*((1.15 if hub else 5.9)-.87*(i if not hub else -i))
            lead(k,[*path,(xx,lane,height),(xx,lane,b[2]),(s*52.95,lane,b[2]),(s*52.95,b[1],b[2]),b],.42)
        elif g.startswith("ENC"):
            a=terminals[start]
            b=leads[k]["points"][0]
            # Fold back inside the free strip between the battery crown and AF01.
            # Keep the four tracks parallel. The 25 mm deck lift consumes the loop.
            s=math.copysign(1,a[0])
            lead(k,[a,*[(s*x,a[1],z) for x,z in (
                (37,30.7),(19,30.7),(19,41.8),(31.6,41.8),(31.6,33.1),(37,33.1))],b])
        elif g in ("FL","FR","RL","RR"):
            a=leads[k]["points"][0]
            b=terminals[end]
            s=np.sign(a[0])
            color=leads[k]["color"]
            lead(k,[a,(a[0],a[1],31-i*1.3),(b[0]+s*(4+1.6*i),a[1],31-i*1.3),(b[0]+s*(4+1.6*i),a[1],36+i*1.6),(b[0],b[1],36+i*1.6),b],.61)
        elif g=="PING":
            # One U bend below the XH outlet. Avoid doubling back through the down-leg.
            w=endpoints[end].copy()
            a,b=w["insulation"][0],w["insulation"][-1]
            from scipy.interpolate import CubicSpline
            l=np.array([a,[118.5,a[1],30],[108.5,a[1],27],[106.5,a[1],21],
                        [111,a[1],17.5],[117,a[1],18.7],[121.8,a[1],28],b])
            s=np.r_[0.,np.cumsum(np.linalg.norm(np.diff(l,axis=0),axis=1))]
            path=CubicSpline(s,l,bc_type=((1,[0,0,-1]),(1,[1,0,0])))(np.linspace(0,s[-1],85))
            w["points"]=[*path.round(5).tolist(),w["points"][-1]]
            w["insulation"]=w["points"][:-1]
            w["mm"]=round(np.linalg.norm(np.diff(path,axis=0),axis=1).sum()+1.25,3)
            w["control"]=l.tolist()
            wires.append(w)
        elif g.startswith("NT"):
            k=start.split()[-1]
            b=packed
            points=loom.route(k,leads[k]["points"][0],(*pads[end][1:3],51.76),cube,add)
            color=("#429c92","#414650","#d4934c","#525665")[i]
            wires.append(dict(name=k,group=g,points=points,r=.27,color=color,
                              mm=round(float(np.linalg.norm(np.diff(points,axis=0),axis=1).sum()),2)))
        else:
            wires.append(endpoints[end].copy())
        wires[-1].update(circuit=circuit,group=g,start=start,end=end,net=net,awg=awg)
    assert len(set(t["name"] for t in wires))==len(wires)
    assert len(set(p[0] for p in parts))==len(parts)
    assert cards["mounts"].keys()<={p[0] for p in parts}
    from compact4195.dress import dress
    from compact4195.service_motion import DOCKS
    dress([w for w in wires if w["group"] not in DOCKS],parts)
    b=packed
    model.update(parts=parts,sha256=sha256(b).hexdigest(),variant="4195",drives={c:sum(p[0].startswith(c+"/") for p in parts) for c in model["drives"]})
    (OUT/"compact.bin").write_bytes(b)
    put("af-model",model)
    put("connections",rows("connections.csv"))
    studies()
    for name,d in [("cards",cards),("wheels",wheels)]:
        d["model"]=model["sha256"]
        put("compact-"+name,d)
    put("compact-display",dict(model=model["sha256"],pcb=pcb["sha256"],wheels=wheels["sha256"],
        cards=cards["sha256"],cardManifest=stamp(OUT/"compact-cards.json"),pcbManifest=stamp(OUT/"compact-pcb.json"),
        wheelManifest=stamp(OUT/"compact-wheels.json"),deckZ=45.2,instances=instances))
    from compact4195.form import polish
    polish(wires,parts)
    put("af-wires",wires)
    from compact4195.viewer_release import keyset,sources,check_links
    check_links()
    put("inputs",keyset(sources()))
    print(len(parts),"parts,",len(wires),"leads,",len(b),"bytes")

def studies():
    put("studies",dict(thermal=[r for r in rows("checks/converters.csv") if r["layout"]=="bonded"],
                       dc=rows("checks/power.csv")))

if __name__=="__main__":
    for task in sys.argv[1:] or ["deck","cards","wheels","chassis"]:
        globals()[task]()
