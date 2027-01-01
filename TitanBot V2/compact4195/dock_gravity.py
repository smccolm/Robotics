"""Fixture shock test of one free connector. Chassis coordinates in mm, g, s."""
import csv
import json
import numpy as np
import mujoco as mj
from .viewer_release import HERE,FAB,keyset

DT=.00005
FRAMES=121

def sources():
    return keyset({HERE/"dock_gravity.py",HERE/"docks.csv",FAB/"af-model.json"})

def trial(d, loose=False, mass=1.):
    x,y=float(d["x"]),float(d["y"])
    height=4.10
    def box(w,depth,h,u,v,z,name="",extra=""):
        return f'<geom type="box" name="{name}" pos="{u} {v} {z}" size="{w/2} {depth/2} {h/2}" {extra}/>'
    fixed=box(285,86,1.6,-10.5,0,45.2,"deck")
    for sign in (-1,1):
        fixed+=f'<geom name="wheel{sign}" type="cylinder" pos="{sign*60.4} {63.4*(1 if y>=0 else -1)} 15.2" size="30.01 16.72" euler="90 0 0"/>'
    fixed+='<geom type="plane" name="floor" pos="0 0 -15" size="300 200 1"/>'
    # Secured test models an assumed compliant grip on the crimp housing.
    # The free comparison disables that grip but keeps the same header rim.
    fixed+=box(3.5,7.5,1.45,x,y,46.725,"base")
    for i in (-1,1):
        fixed+=box(.28,7.5,3.05,x+i*1.61,y,48.975,"side"+str(i))
        fixed+=box(2.94,.35,3.05,x,y+i*3.575,48.975,"end"+str(i))
    payload=box(2.76,6.59,height,0,0,0,extra=f'mass="{mass}"')
    center=np.array([x,y,49.85])
    xml=f'<mujoco><option timestep="{DT}" gravity="0 0 -9806.65" iterations="80" cone="elliptic" impratio="5"/>'+(
        '<default><geom friction=".35 .01 .001" solref=".00035 1" solimp=".995 .999 .01"/></default><worldbody>'+fixed)
    xml+=f'<body name="housing" pos="{x} {y} {center[2]}"><freejoint/>{payload}</body>'
    model=mj.MjModel.from_xml_string(xml+"</worldbody></mujoco>")
    data=mj.MjData(model)
    times={}
    frames=[]
    deepest=peak=0.
    for i in range(200*(FRAMES-1)+1):
        # An assumed upward velocity step, then outward motion at 6 ms.
        # This is a comparative disturbance, not a vibration qualification.
        if i==2000:data.qvel[2]+=430
        if i==2120:data.qvel[1]+=380*(1 if y>=0 else -1)
        # 2 N/mm and 1 N s/m are trial values in g, mm, s. Cable absent.
        if not loose:data.qfrc_applied[:3]=-2000000*(data.qpos[:3]-center)-1000*data.qvel[:3]
        mj.mj_step(model,data)
        delta=data.xpos[1]-center
        peak=max(peak,float(np.linalg.norm(delta)))
        if i%200==0:frames.append(np.round(np.r_[delta,data.xquat[1]],6).tolist())
        for contact in data.contact:
            names=[]
            for g in contact.geom:
                b=model.geom_bodyid[g]
                names.append(model.body(b).name if b else model.geom(g).name)
            times.setdefault(" / ".join(sorted(names)),round(i*DT,6))
            deepest=max(deepest,-contact.dist)
    return dict(frames=frames,contacts=times,drop=round(float(-delta[2]),4),
                peak=round(peak,4),penetration=round(deepest,5),mass=mass)

def generate():
    results={}
    with (HERE/"docks.csv").open() as f:
        for d in csv.DictReader(f):
            port=d["port"]
            cases={}
            for name,free,mass in (("secured",False,1),("free",True,1),("heavy",False,2)):
                row=trial(d,free,mass)
                if name=="heavy":del row["frames"]
                cases[name]=row
            print(port,[c["drop"] for c in cases.values()],list(cases["free"]["contacts"]))
            results[port]=dict(x=float(d["x"]),y=float(d["y"]),height=4.1,side=1 if float(d["y"])>=0 else -1,**cases)
    path=FAB/"gravity.json"
    path.write_text(json.dumps(dict(inputs=sources(),gravity=9806.65,dt=DT,rate=100,tests=results),
                               separators=(",",":"),allow_nan=False)+"\n",encoding="utf8",newline="\n")
if __name__=="__main__":
    generate()
