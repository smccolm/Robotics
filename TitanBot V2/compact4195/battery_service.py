"""Supported bottom service, checked against every P60 phase and the installed harness."""
from collections import defaultdict
import itertools
import json
import numpy as np
from .check_service import kernel, scan, solids
from .viewer_release import read, FAB, HERE, keyset
from .service_motion import FRAME_MOUNTS, STATIONS, CORNERS, component, bay_group, battery_steps
from .wheel_clearance import INBOARD


def inputs():
    return keyset([HERE/"battery_service.py",HERE/"battery_cad.py",HERE/"Y22.step",HERE/"check_service.py",HERE/"service_check.cpp",
                   HERE/"service_motion.py",HERE/"wheel_clearance.py",HERE/"cad/Y12.stl",
                   FAB/"af-model.json",FAB/"compact-display.json",FAB/"service.json",FAB/"service.bin"])


def plan(service,parts):
    groups=defaultdict(list)
    for p in parts:groups[bay_group(p[0]) or "fixed"].append(p[0])
    steps=[]
    for i,(remove,install,move,camera,seconds) in enumerate(battery_steps()):
        source=service["steps"][i]
        assert source["move"]==move and set(source["curves"])==({"BAT1","BAT2"} if not i else set())
        steps.append(dict(label=remove,fit=install,move=move,camera=camera,seconds=seconds,curves=source["curves"]))
    return dict(groups=groups,steps=steps,anchors=service["anchors"],
                fasteners={f"screw{i}":[x,y] for i,(x,y) in enumerate(STATIONS,1)},pitch=.5,engagement=6)


def rotation_bounds(parts,steps):
    # Contain each wheel in a half-infinite cylinder at all angles. Each
    # triangle translated through an entire operation lies inside the AABB
    # of its six endpoint vertices, independent of easing and direction.
    wheel={p[0]:component(p)[:2] for p in parts if component(p).endswith((".wheel",".retainer"))}
    check=[p for p in parts if p[0] in wheel or bay_group(p[0]) or p[0].startswith(("Bay/Y06","Bay/Y12","Bay/Y17","Bay/Y16"))]
    counts=dict.fromkeys(CORNERS,0)
    limits={k:{} for k in CORNERS}
    axes={}
    for k in CORNERS:
        sx,sy=(1 if k[0]=="F" else -1),(1 if k[1]=="L" else -1)
        axes[k]=sx*60.4,sy,15.1 if sx*sy==1 else 15.2
    for n,v,f in solids(check):
        if n in wheel:
            k=wheel[n]
            x,s,z=axes[k]
            assert (s*v[:,1]).min()>=INBOARD and np.hypot(v[:,0]-x,v[:,2]-z).max()<=30.01
            counts[k]+=1
            continue
        unit=bay_group(n) or "gates"
        tri=v[f]
        lo,hi=tri.min(axis=1),tri.max(axis=1)
        if unit.startswith("screw"):
            # The complete head cylinder also encloses the rotating hex recess.
            x,y=STATIONS[int(unit[-1])-1]
            assert np.hypot(v[:,0]-x,v[:,1]-y).max()<2.751
            lo,hi=np.array([[x-2.751,y-2.751,-6.001]]),np.array([[x+2.751,y+2.751,9.001]])
        offset=np.zeros(3)
        for index,op in enumerate([dict(move={}),*steps]):
            if index and unit not in op["move"]:continue
            end=offset+op["move"].get(unit,[0,0,0])
            a,b=lo+np.minimum(offset,end),hi+np.maximum(offset,end)
            for k,(x,s,z) in axes.items():
                dx=x-np.clip(x,a[:,0],b[:,0])
                dz=z-np.clip(z,a[:,2],b[:,2])
                axial=np.maximum(0,INBOARD-(b[:,1] if s==1 else -a[:,1]))
                radial=np.maximum(0,np.hypot(dx,dz)-30.01)
                gap=float(np.hypot(axial,radial).min())
                label="screws" if unit.startswith("screw") else unit
                if gap<limits[k].get(label,{}).get("mm",1e3):
                    limits[k][label]=dict(mm=float(np.floor(gap*1000)/1000),part=n,step=index)
            offset=end
    for k in CORNERS:
        assert counts[k]>0 and set(limits[k])=={"pack","hatch","screws","gates","BAT"}
    return dict(bounds=limits,solids=counts,minimum_mm=min(v["mm"] for row in limits.values() for v in row.values()))


def print_check(path):
    # Binary STL. Check both incidence and winding of each oriented edge.
    data=path.read_bytes()
    facets=int.from_bytes(data[80:84],"little")
    tri=np.frombuffer(data,dtype=[("n","<3f"),("v","<9f"),("attr","<u2")],offset=84)["v"].reshape(-1,3,3)
    assert len(tri)==facets and np.isfinite(tri).all()
    v,ids=np.unique(tri.reshape(-1,3),axis=0,return_inverse=True)
    f=ids.reshape(-1,3)
    edges=np.vstack([f[:,[i,i-1]] for i in range(3)])
    assert np.all(edges[:,0]!=edges[:,1])
    assert np.unique(edges,axis=0).shape[0]==len(edges)
    assert (np.unique(np.sort(edges,axis=1),axis=0,return_counts=True)[1]==2).all()
    return dict(facets=facets,vertices=len(v),closed=True)


def installed_fit():
    """Check exported solids, including fixed pairs skipped by a motion sweep."""
    from . import battery_cad as cad
    shapes=cad.cq.importers.importStep(str(HERE/"Y22.step")).solids().vals()
    names=[*cad.original(),*cad.parts()]
    assert len(shapes)==len(names)==40
    items={}
    for shape,(name,_,source) in zip(shapes,names):
        size=cad.bounds(shape)
        assert np.allclose(size,cad.bounds(source),atol=.001),name
        items[name]=(shape,size)
    checks=skipped=0
    for (a,(v,l)),(b,(f,h)) in itertools.combinations(items.items(),2):
        # The connector pilot is a solid fit gauge inside the mating shell.
        if {a,b}=={"PackLeads/XM_collar_1","PackLeads/XF_pilot_1"}:
            skipped+=1
            continue
        checks+=1
        if np.any(l[:3]+l[3:]<=h[:3]+1e-5) or np.any(h[:3]+h[3:]<=l[:3]+1e-5):continue
        overlap=v.intersect(f).Volume()
        assert overlap<1e-4,(a,b,overlap)
    assert skipped==1
    hatch=items["Bay/Y11_Hatch_1"][1][3:]
    crowns=[d for name,(_,d) in items.items() if name.startswith("Bay/Y16_")]
    assert len(crowns)==2 and np.allclose(hatch,[85,77,3])
    assert all(np.allclose(d[[1,3,4,5]],[-24.5,3,49,2.5]) for d in crowns)
    return dict(solids=len(items),checkedPairs=checks,matedGauges=skipped,
                hatch_mm=hatch.round(3).tolist(),crown_mm=crowns[0][3:].round(3).tolist())


def gate_build(parts):
    """Inverted bare keel fixture. Support the frame with side and end liners bonded."""
    pick=[p for p in parts if p[0].startswith(("Bay/Y01","Bay/Y06","Bay/Y12","Bay/Y13","Bay/Y14","Bay/Y16","Bay/Y17"))]
    groups=defaultdict(list)
    centers={}
    for n,_,_,_,_,lo,d,*_ in pick:
        unit={"Y01":"keel","Y16":"crown","Y06":"mount"}.get(n[4:7],"frame")
        if n.startswith("Bay/Y17_"):
            unit="sideNuts" if int(n.split("_")[-1])<=len(STATIONS) else "endNuts"
        groups[unit].append(n)
        if unit=="mount":
            # Use the CAD axis for rotation. Tessellation can bias the mesh bounds.
            axis=FRAME_MOUNTS[int(n.split("_")[-1])-1]
            assert np.allclose((np.array(lo)+np.array(d)*32767.5)[:2],axis,atol=.002)
            centers[n]=list(axis)
    assert set(map(tuple,centers.values()))==set(FRAME_MOUNTS)
    assert len(groups["sideNuts"])==len(groups["endNuts"])==8 and len(groups["crown"])==2
    steps=[
        dict(fit="Center both 49 mm crown pads under the lips",label="Peel off the crown pads",
             move={"crown":[0,0,-24]},camera="crown",seconds=2.5),
        dict(fit="Seat four side locknuts nylon first",label="Recover side locknuts",
             move={"sideNuts":[0,0,-15]},camera="sideNuts",seconds=2.5),
        dict(fit="Seat four end locknuts nylon first",label="Recover end locknuts",
             move={"endNuts":[0,0,-15]},camera="endNuts",seconds=2.5),
        dict(fit="Trap all eight nuts with the Y01 keel",label="Lift keel on inverted fixture",
             move={"keel":[0,0,-68]},camera="trap",seconds=2.6),
        dict(fit="Secure frame with four M3 x 8 screws",label="Back out frame screws",
             move={"mount":[0,0,-84]},camera="anchor",seconds=4.2)]
    dll,triangles=kernel(pick)
    pos=np.zeros((len(pick),3))
    result=np.empty((len(pick)**2,3))
    for op in reversed(steps):
        names=groups[next(iter(op["move"]))]
        delta=np.array([next(iter(op["move"].values())) if p[0] in names else [0,0,0] for p in pick],float)
        for i,j,t in result[:dll.rigid(pos,delta,result)]:
            a,b=pick[int(i)][0],pick[int(j)][0]
            raise ValueError(("Bench motion",a,b,t))
        pos+=delta
    return dict(groups=groups,steps=steps,centers=centers,engagement=5,triangles=triangles)


def run():
    service=read("service")
    parts=read("af-model")["parts"]
    job=plan(service,parts)
    report=scan(job,(FAB/"service.bin").read_bytes(),read("af-wires"),parts)
    errors=[r for r in report["findings"] if r[-1] in ("crossing","overlap") or
            (r[-1]=="tight" and r[3] in ("BAT1","BAT2"))]
    report["wheel"]=rotation_bounds(parts,job["steps"])
    print(report["wheel"],errors,flush=True)
    assert report["wheel"]["minimum_mm"]>=3 and not errors
    report["gate"]=print_check(HERE/"cad/Y12.stl")
    report["fit"]=installed_fit()
    job["bench"]=gate_build(parts)
    job["groups"].pop("fixed")
    job.pop("anchors")
    job.update(inputs=inputs(),digest=service["digest"],report=report)
    (FAB/"battery-service.json").write_text(json.dumps(job,separators=(",",":"))+"\n",encoding="utf8",newline="\n")


if __name__=="__main__":run()
