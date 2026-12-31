"""Unbonded bench test of the 4195 edge clip, keeper and loaded connector.
MuJoCo unit system is mm, g, s. No pinning of the three test bodies.
"""
import csv
import json
import math
import numpy as np
import mujoco as mj
from .viewer_release import HERE,FAB,read,keyset

DT=.00025
FRAMES=121
def sources():
    return keyset({HERE/"dock_gravity.py", HERE/"docks.csv", HERE/"cad/Dock.step",
                   FAB/"af-model.json",*(HERE/"cad").glob("Keeper*.step")})

def trial(d, loose=False, mass=6.):
    x,y,q=map(int,(d["x"],d["y"],d["ways"]))
    side=np.sign(y)
    height=8.5 if d["family"]=="MicroFit" else 2.5*q+3
    def box(w,depth,h,offset,z,x=0,extra=""):
        return f'<geom type="box" pos="{x} {offset} {z}" size="{w/2} {depth/2} {h/2}" {extra}/>'
    # Global coordinates reflected into the positive outboard half-space.
    fixed=box(285,86,1.6,0,45.2,-10.5,'name="deck"')
    for sign in [-1,1]:
        fixed+=f'<geom name="wheel{sign}" type="cylinder" pos="{sign*60.4} 63.4 {15.1 if sign==side else 15.2}" size="30 14" euler="90 0 0"/>'
    fixed+='<geom type="plane" name="floor" pos="0 0 -15" size="300 200 1"/>'
    # Split the slot into two cheeks and skins, leaving its entire throat open.
    shelf=box(19,4.55,1.85,-.275,-2.625)+box(19,1.65,1.70,1.375,-.85)
    shelf+=box(19,16.5,.625,6.25,.3125)+box(19,16.5,.725,6.25,2.6375)
    for s in (-1,1):
        shelf+=box(7.7,16.5,1.65,6.25,1.45,5.65*s)
    shelf+=box(3.6,1.4,1.65,-1.3,1.45)
    keeper=box(3.2,14,1.30,10,1.45)+box(3.2,1.55,1.05+height,16.225,2.625+height/2)
    keeper+=box(3.2,12.5,1.55,10.75,3.925+height)
    payload=box(23.25,8.3,height,8,3+height/2,extra=f'mass="{mass}"')
    # 3 mm outboard clears the return lip. The release test deliberately
    # removes edge engagement and any benefit of the adhesive or cable tension.
    origin=np.array([x,46 if loose else 43,46.])
    xml='<mujoco><option timestep=".00025" gravity="0 0 -9806.65" iterations="80" cone="elliptic"/>'+(
        '<default><geom density=".00114" friction=".35 .01 .001" solref=".0015 1" solimp=".995 .999 .01"/></default><worldbody>'+fixed)
    for name,geom in zip(("shelf","housing","keeper"),(shelf,payload,keeper)):
        xml+=f'<body name="{name}" pos="{x} {origin[1]} 46"><freejoint/>{geom}</body>'
    model=mj.MjModel.from_xml_string(xml+"</worldbody></mujoco>")
    data=mj.MjData(model)
    times={}
    frames=[]
    deepest=0.
    for i in range(40*(FRAMES-1)+1):
        mj.mj_step(model,data)
        if i%40==0:
            frames.append(np.round(np.c_[data.xpos[1:]-[x,43,46],data.xquat[1:]],6).tolist())
        for contact in data.contact:
            names=[]
            for g in contact.geom:
                b=model.geom_bodyid[g]
                names.append(model.body(b).name if b else model.geom(g).name)
            times.setdefault(" / ".join(sorted(names)),round(i*DT,6))
            deepest=max(deepest,-contact.dist)
    # Compute motion of the actual centre of the connector, not the body origin.
    z=data.xpos[2,2]+(data.xmat[2].reshape(3,3)@np.array([0,8,3+height/2]))[2]
    return dict(frames=frames,contacts=times,drop=round(float(49+height/2-z),4),
                penetration=round(deepest,5),mass=mass)

def generate():
    results={}
    with (HERE/"docks.csv").open() as f:
        for d in csv.DictReader(f):
            port=d["port"]
            cases={}
            for name,free,mass in (("hook",False,6),("free",True,6),("heavy",False,12)):
                row=trial(d,free,mass)
                if name=="heavy":del row["frames"]
                cases[name]=row
            print(port,[c["drop"] for c in cases.values()],list(cases["free"]["contacts"]))
            results[port]=dict(x=int(d["x"]),side=int(np.sign(int(d["y"]))),**cases)
    path=FAB/"gravity.json"
    path.write_text(json.dumps(dict(inputs=sources(),gravity=9806.65,dt=DT,rate=100,tests=results),
                               separators=(",",":"),allow_nan=False)+"\n",encoding="utf8",newline="\n")
if __name__=="__main__":
    generate()
