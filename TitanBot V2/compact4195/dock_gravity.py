"""Fixture shock test of one free connector. Chassis coordinates in mm, g, s."""
import csv
import json
import numpy as np
import mujoco as mj
from .viewer_release import HERE,FAB,keyset

DT=.00005
FRAMES=121

def sources():
    return keyset({HERE/"dock_gravity.py",HERE/"docks.csv",FAB/"af-model.json",
                   *(HERE/"cad").glob("Bank*.step"),*(HERE/"cad").glob("Cover*.step")})

def trial(d, loose=False, mass=6.):
    x,y=float(d["x"]),float(d["y"])
    height=8.5 if d["family"]=="MicroFit" else 2.5*int(d["ways"])+3
    def box(w,depth,h,u,v,z,name="",extra=""):
        return f'<geom type="box" name="{name}" pos="{u} {v} {z}" size="{w/2} {depth/2} {h/2}" {extra}/>'
    fixed=box(285,86,1.6,-10.5,0,45.2,"deck")
    for sign in (-1,1):
        fixed+=f'<geom name="wheel{sign}" type="cylinder" pos="{sign*60.4} 63.4 15.2" size="30.01 16.72" euler="90 0 0"/>'
    fixed+='<geom type="plane" name="floor" pos="0 0 -15" size="300 200 1"/>'
    # Fixed through-posts, no cable tension or adhesive. Keep the base
    # fixtured in the negative control so only the cover changes.
    fixed+=box(65,26,4,0,26,66,"platform")
    for s in (-1,1):
        # Use a horizontal capsule on the rounded fence crown. This avoids
        # degenerate box-edge contacts on near-parallel housing end faces.
        v=26+s*12.45
        fixed+=f'<geom type="capsule" name="end{s}" fromto="{x-3.8} {v} 68.71 {x+3.8} {v} 68.71" size=".55"/>'
        fixed+=box(1.40,20,1.85,x+s*5.08,26,68.925,"side"+str(s))
    if not loose:
        fixed+=box(6.5,8,22-height,x,26,68.22+height+(22-height)/2,"cover")
    payload=box(8.3,23.25,height,0,0,0,extra=f'mass="{mass}"')
    center=np.array([x,26,68+height/2])
    xml=f'<mujoco><option timestep="{DT}" gravity="0 0 -9806.65" iterations="80" cone="elliptic" impratio="5"/>'+(
        '<default><geom friction=".35 .01 .001" solref=".00035 1" solimp=".995 .999 .01"/></default><worldbody>'+fixed)
    xml+=f'<body name="housing" pos="{x} 26 {center[2]}"><freejoint/>{payload}</body>'
    model=mj.MjModel.from_xml_string(xml+"</worldbody></mujoco>")
    data=mj.MjData(model)
    times={}
    frames=[]
    deepest=peak=0.
    for i in range(200*(FRAMES-1)+1):
        # An assumed upward velocity step, then outward motion at 6 ms.
        # This is a comparative disturbance, not a vibration qualification.
        if i==2000:data.qvel[2]+=430
        if i==2120:data.qvel[1]+=380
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
            for name,free,mass in (("secured",False,6),("free",True,6),("heavy",False,12)):
                row=trial(d,free,mass)
                if name=="heavy":del row["frames"]
                cases[name]=row
            print(port,[c["drop"] for c in cases.values()],list(cases["free"]["contacts"]))
            results[port]=dict(x=float(d["x"]),height=(8.5 if d["family"]=="MicroFit" else 2.5*int(d["ways"])+3),side=int(np.sign(int(d["y"]))),**cases)
    path=FAB/"gravity.json"
    path.write_text(json.dumps(dict(inputs=sources(),gravity=9806.65,dt=DT,rate=100,tests=results),
                               separators=(",",":"),allow_nan=False)+"\n",encoding="utf8",newline="\n")
if __name__=="__main__":
    generate()
