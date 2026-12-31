"""AF passive interconnect deck. X forward, Y left, Z up. Millimetres."""
import csv, json, math, hashlib, subprocess, shutil, os
from collections import defaultdict
from pathlib import Path
from design import ROOT, OUT, save, table

FAB = ROOT/"fabrication/compact"
ELEC = ROOT/"electronics/deck"
PADS = {}
MECH = []
PARTS = {}
LAYERS = ["F.Cu","B.Cu","In2.Cu"]
AMP = {"PACK":1.65, "FUSED":1.65, "SW":1.65, "RAW":1.65, "ACT":1.65,
       "VS":1.7,"VM":1.7,"V5":1.15,"V33":.45}


def read(path):
    with (ROOT/path).open(encoding="utf-8-sig") as f:
        return list(csv.DictReader(f))


def pin(key, net, x, y, dia=1.76, drill=1.05, role=""):
    assert key not in PADS and dia-drill>=.35,(key,dia,drill)
    PADS[key]=(net,round(x,4),round(y,4),dia,drill,role or key)


def row(ref, label, nets, x, y, dx=2.54, dy=0, dia=1.76, drill=1.05, names=None):
    PARTS[ref]=label
    nets=nets.split() if isinstance(nets,str) else nets
    for i,n in enumerate(nets):
        pin(f"{ref}.{i+1}","" if n=="-" else n,x+i*dx,y+i*dy,dia,drill,names[i] if names else "")


def layout():
    import mechanics as m
    PADS.clear(); MECH.clear(); PARTS.clear()
    # The two obsolete controller header cutouts and four pillars go away.
    for x,y in m.POSTS+m.BLOWER+m.NOSE+m.PERMIT_MOUNTS:
        MECH.append((x,y,3.8,3.5))
    for x in (-147,-136):
        MECH.extend((x,y,3.4,3.25) for y in (-35,35))
    for key,y,nets in (("SW1",-19,["","FUSED","SW","","",""]),
                       ("SW2",19,["","RAW","ACT","","LOOP","RUN_OK"])):
        PARTS[key]="7201SYCQE"
        for j,n in enumerate(nets):
            pin(f"{key}.{j+1}",n,-142.5+(j%3-1)*4.70,y+(-2.415 if j<3 else 2.415),3.,1.85)
    pop=read("electronics/population.csv")
    for ref in ("J1","J3"):
        r=[k for k in pop if k["part"]==ref]
        assert len(r)==22
        row(ref,"PPTC221LFBN-RC",[k["net"] for k in r],-26.67,float(r[0]["y_mm"]))
    for j in [*range(1,10),11,12]:
        ref=("C"+str(j-10)) if j>10 else "R"+str(j)
        for i,r in enumerate(k for k in pop if k["part"]==ref):
            PARTS[ref]=r["value"]
            pin(f"{ref}.{i+1}",r["net"],6.5 if ref=="R9" else float(r["x_mm"]),float(r["y_mm"]),1.55,.85)
    for s in read("electronics/power-pins.csv"):
        d={"logic":"L","motor":"M","servo":"S"}[s["station"]]
        k=int(s["pad"])
        PARTS[d]="Pololu "+s["product"] if d=="M" else "AG01-"+d
        net=["","RAW" if d=="L" else "ACT","GND","GND",{"L":"V5","M":"VM","S":"VS"}[d]][k-1]
        pin(f"{d}.{k}",net,float(s["x"]),float(s["y"]),1.90,1.05)
    row("BAT","XT30U flying pair","PACK GND",-56,-26,0,5,2.8,1.45)
    row("F1","0251007.MXL","PACK FUSED",-59,-19,-13,0,2.3,1.0)
    row("MON","INA260 power","SW RAW",-71,15,0,10,2.55,1.25,["INA.IN","INA.OUT"])
    row("SENSE","INA260 I2C","V33 GND SDA SCL",-65,29,names=["INA.V33","INA.GND","INA.SDA","INA.SCL"])
    # Direct driver and permit daughtercard footprints.
    for side,s in (("L",1),("R",-1)):
        ref="DRV"+side
        PARTS[ref]="Pololu 2130"
        for i,t in enumerate("FLT SLP AIN1 AIN2 BIN2 BIN1 VMM SG BISEN AISEN AOUT1 AOUT2 BOUT2 BOUT1 VIN PG".split()):
            n=dict(PG="GND",SG="GND",SLP="SLEEP",FLT="FAULT_N",VIN="VM",BISEN="",AISEN="",VMM="").get(t)
            if n is None:n=("F" if t[0]=="A" else "R")+side+("_" if "IN" in t else "_OUT")+("A" if t[-1]=="1" else "B")
            x,y=56.11+2.54*(i%8),14*s+(5.08 if i<8 else -5.08)
            pin(f"{ref}.{i+1}",n,x,y,1.85,1.05,ref+"."+t)
        row("C"+side,"470u","VM GND",83.,14*s+1.75,0,-3.5,1.95,.90)
        for end,x in (("R",-106),("F",107)):
            wh=end+side
            row(wh,"Motor "+wh,wh+"_OUTA "+wh+"_OUTB",x,10.5*s,0,s*2.5,1.95,1.0,[wh+".A",wh+".B"])
        row("PD"+side,"DNP - 1k8 on 2130","SLEEP GND",58.65,14*s+8.08,6.35,0,1.55,.85)
    for r in read("electronics/return/placement.csv"):
        ref=r["reference"]
        if ref.startswith("J"):
            k="Z"+ref[1:]
            PARTS[k]="Z02 "+ref
            pin(k+"."+r["pin"],r["net"],86.5+float(r["x_mm"]),-float(r["y_down_mm"]),
                role="PER."+ref+"."+r["pin"])
    row("AA1","Edge host","GND PWM_OE SCL SDA V33",54.525,-36,
        names=["PCA.GND","PCA.PWM_OE","PCA.SCL","PCA.SDA","PCA.V33"])
    row("AA2","Edge power","VS GND",42.25,-1.8,0,3.5,2.55,1.3,["PCA.VS","PCA.RET"])
    row("AA3","Edge send","LOOP",45,20.415,names=["PCA.LOOP"])
    row("AA4","Edge OE pull-up","V5",45,29.21,names=["PCA.V5"])
    # 74AHCT125 channel 1 translates TRIG. Tie the remaining enables high
    # and their inputs low. Leave their outputs open.
    nets="GND TRIG TRIG5 V5 GND - GND - GND V5 - GND V5 V5".split()
    PARTS["U5"]="SN74AHCT125N"
    for i,n in enumerate(nets):
        pin("U5."+str(i+1),n if n!="-" else "",-14+(i if i<7 else 13-i)*2.54,
            19 if i<7 else 26.62,1.65,.90)
    row("C3","100n","V5 GND",-14,30.5,2.54,0,1.55,.85)
    row("PING","Sonar","V5 TRIG5 ECHO5 GND",120,3.75,0,-2.5,1.75,.95)
    for end,s in (("F",1),("R",-1)):
        row("ENC"+end,"Encoder "+end,["ENC_"+end+"R","GND","V33","ENC_"+end+"L"] if s==1
            else ["ENC_RL","GND","V33","ENC_RR"],37*s,-3.75*s,0,2.5*s,1.75,.95)
    # AF01 AV. Pololu #2862, component side up. X53 follows pins 1..4
    # in the vendor schematic. No post under VDD (pin 5) or SA0.
    row("IMU","MinIMU-9 v6","SCL SDA GND V33",-30.63,29.50,-2.54,
        names=["2862.SCL","2862.SDA","2862.GND","2862.VIN"])
    MECH.append((-31.90,12.99,2.50,2.55))  # Insulating M2 clamp
    row("TEMP","I2C TEMP","V33 GND SCL SDA",87,-5)
    row("MAG","I2C test DNP","V33 GND SCL SDA",30,-20)
    row("BLE","Radio","V33 GND BLE_RX BLE_TX",-77,-31,2.5,0,1.75,.95)
    row("FAN","Cooling","GND V5 FAN_TACH",-51.5,22,2.5,0,1.75,.95)
    row("CAM","Camera","V5 GND",97,-33,2.5,0,1.85,1.)
    # Local thermistor tails and matching feedthroughs under Q01. The old
    # cross-chassis runs now use a trace and the continuous return plane.
    for i in range(10):
        x=85.08 if i<5 else 101.08
        y=6.92-2.24*(i%5)
        nets=[f"T{i}","GND"]
        row("QT"+str(i),"Q01 J"+str(i+2),nets,x,y,0,-1.10,.85,.45)
        side=-1 if i%5==0 else 1
        tx,ty=(52,side*14) if i%5<2 else (-81.5,{2:-21,3:23,4:0}[i%5])
        row("NT"+str(i),"Bead "+str(i),nets,tx,ty+(2.25 if i<5 else -.75),0,-1.5,1.10,.55)
    # AJ revision. Keep the local reservoir upstream of the AA01 kill switch.
    # Both cans load from below. Pad 1 is positive on the controller side.
    for ref,y in (("C4",-4.25),("C5",4.25)):
        row(ref,"6SEPC560MW","VS GND",47.25,y,2.5,0,1.95,1.)
    return PADS

def executable():
    name="af-"+hashlib.sha256((ROOT/"deck_router.cpp").read_bytes()).hexdigest()[:12]
    folder=ROOT/".cache"/"router"
    folder.mkdir(parents=True,exist_ok=True)
    path=folder/(name+(".exe" if os.name=="nt" else ""))
    if not path.exists():
        if os.name=="nt":
            vs=Path(os.environ["ProgramFiles(x86)"])/"Microsoft Visual Studio/Installer/vswhere.exe"
            base=subprocess.check_output([vs,"-latest","-products","*","-requires",
                "Microsoft.VisualStudio.Component.VC.Tools.x86.x64","-property","installationPath"],text=True).strip()
            setup=Path(base)/"VC/Auxiliary/Build/vcvars64.bat"
            subprocess.run(f'call "{setup}" >nul && cl /nologo /EHsc /O2 /std:c++17 ../../deck_router.cpp /Fe:{path.name}',
                           shell=True,cwd=folder,check=True)
        else:
            subprocess.run(["c++","-O3","-std=c++17","../../deck_router.cpp","-o",path.name],cwd=folder,check=True)
    return path


def todo():
    nets=defaultdict(list)
    for k,(n,*_) in PADS.items():
        if n:nets[n].append(k)
    jobs=[]
    for net,pads in nets.items():
        if net=="GND":continue
        assert len(pads)>1,(net,pads)
        rem=set(pads[1:])
        while rem:
            d,a,b=min((math.dist(PADS[a][1:3],PADS[b][1:3]),a,b)
                      for a in set(pads)-rem for b in rem)
            width=AMP.get(net,.85 if "_OUT" in net else .25)
            jobs.append((net,a,b,width,d))
            rem.remove(b)
    return sorted(jobs,key=lambda r:(-r[3],r[4])),{s:i+1 for i,s in enumerate(sorted(nets))}


def route():
    jobs,num=todo()
    objects=[(num.get(n,-1),x,y,diam/2) for n,x,y,diam,_,_ in PADS.values()]
    objects.extend((-1,x,y,r) for x,y,_,r in MECH)
    for i,(n,x,y,r) in enumerate(objects):
        for j,(_,u,v,t) in enumerate(objects[:i]):
            if math.hypot(x-u,y-v)<r+t+.20:
                raise ValueError(i,j, list(PADS)[i] if i<len(PADS) else "hole",list(PADS)[j],x,y,u,v)
    request=[(len(objects),len(jobs)),*objects]
    request.extend((num[n],*PADS[a][1:3],*PADS[b][1:3],w,
                    {"VS":0,"V5":1}.get(n,-1)) for n,a,b,w,_ in jobs)
    response=subprocess.check_output([executable()],input="".join(" ".join(map(str,r))+"\n" for r in request),text=True)
    routes=[]
    for line in response.splitlines():
        j,*coords=map(float,line.split())
        n,a,b,w,_=jobs[int(j)]
        points=[(x,y,int(z)) for x,y,z in zip(coords[::3],coords[1::3],coords[2::3])]
        if not points:print("Unrouted",n,a,b,w,flush=True)
        routes.append(dict(net=n,a=a,b=b,width=w,path=points))
    assert len(routes)==len(jobs)
    return routes


if __name__=="__main__":
    layout()
    runs=route()
    print(len(PADS),len(PARTS),len(runs))
    save("af-routes.json",runs)
