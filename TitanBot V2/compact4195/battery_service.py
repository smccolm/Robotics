"""Independent, reversible battery service path on a lifted, restrained chassis."""
from collections import defaultdict
import json
import numpy as np
from .check_service import scan, solids
from .viewer_release import read, FAB, HERE, keyset


def group(n):
    if n.startswith(("Bay/Y22_", "PackLeads/XF_", "PackLeads/W00")):return "pack"
    if n.startswith("Bay/Y11_"):return "skid"
    if n.startswith(("Base/Quick_keeper","Bay/Y14_End_1")):return "gate"
    if n.startswith("Base/Detent_pin"):return "pin"+n[-1]
    if n.startswith("Base/Retaining_clip"):return "clip"+n[-1]
    if n.startswith("PackLeads/XM"):return "BAT"
    return "fixed"


def inputs():
    return keyset([HERE/"battery_service.py",HERE/"check_service.py",HERE/"service_check.cpp",
                   FAB/"af-model.json",FAB/"service.json",FAB/"service.bin"])


def plan(service,parts):
    groups=defaultdict(list)
    for p in parts:groups[group(p[0])].append(p[0])
    plug=service["steps"][0]
    assert plug["move"]=={"BAT":[0,10,0]} and set(plug["curves"])=={"BAT1","BAT2"}
    steps=[]
    def step(remove,install,move,camera,seconds,curves=None):
        steps.append(dict(label=remove,fit=install,move=move,camera=camera,seconds=seconds,curves=curves or {}))
    step("Isolate power and separate XT30 housings","Mate XT30 by the housings with MAIN off",
         plug["move"],"plug",2.8,plug["curves"])
    for i in ("2","1"):
        step("Remove E-ring "+i,"Seat E-ring "+i+" in the upper groove",{"clip"+i:[0,-37,0]},"clips",1.45)
        step("Withdraw pin "+i,"Insert pin "+i+" from below",{"pin"+i:[0,0,-37]},"pins",1.75)
    step("Withdraw padded keeper","Fit padded keeper against the skid stop",{"gate":[0,-19,0]},"keeper",1.8)
    step("Clear the slide path","Bring keeper and rings to the bay",
         {k:[0,0,-36] for k in ("gate","clip1","clip2")},"keeper",1.65)
    step("Support the skid and withdraw","Slide pack and skid between guides",
         {k:[0,-115,0] for k in ("pack","skid")},"slide",3.7)
    step("Lift sealed pack from skid","Set sealed pack on the skid",{"pack":[0,0,25]},"load",2.1)
    return dict(groups=groups,steps=steps,anchors=service["anchors"])


def snap_fit(parts):
    # Approximate symmetric elastic opening. Work on the actual clip mesh.
    # A 1.70 mm throat has to cross the 2 mm groove, then relax in place.
    travel=[0,.28,2.12,3.35]
    spread=[0,.215,.215,0]
    gap=10.
    for name,v,f in solids([p for p in parts if p[0].startswith("Base/Retaining_clip")]):
        p=v[:,:2]-[-19 if name.endswith("1") else 19,-40.25]
        a,b=np.unique(np.sort(np.vstack([f[:,[i,i-1]] for i in range(3)]),axis=1),axis=0).T
        profile=np.clip(p[:,0]/.85,-1,1)*np.clip((p[:,1]+1.5)/1.7,0,1)
        for d in np.linspace(0,3.5,351):
            q=p-[0,d]
            q[:,0]+=profile*np.interp(d,travel,spread)
            u=q[b]-q[a]
            t=np.clip(-(u*q[a]).sum(1)/np.maximum((u*u).sum(1),1e-12),0,1)
            gap=min(gap,float(np.linalg.norm(q[a]+u*t[:,None],axis=1).min())-1)
    if gap<0:raise ValueError(("Pin interferes with spread ring",gap))
    return dict(travel=travel,spread=spread,min_gap_mm=round(gap,5),step_mm=.01)


def run():
    service=read("service")
    parts=read("af-model")["parts"]
    job=plan(service,parts)
    report=scan(job,(FAB/"service.bin").read_bytes(),read("af-wires"),parts)
    for row in report["findings"]:
        if row[0] and row[-1] in ("crossing","overlap","tight"):print(row)
    # Conservative horizontal projection over all tread heights at service index.
    wheel=[p for p in parts if p[0].startswith(("FR/","RR/"))]
    report["skid_to_wheel_mm"]=round(min(float(abs(v[:,0]).min()) for n,v,f in solids(wheel))-29.5,4)
    report["snap"]=snap_fit(parts)
    job["groups"].pop("fixed")
    job.pop("anchors")
    job.update(inputs=inputs(),digest=service["digest"],report=report)
    (FAB/"battery-service.json").write_text(json.dumps(job,separators=(",",":"))+"\n",encoding="utf8",newline="\n")


if __name__=="__main__":run()
