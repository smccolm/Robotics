"""Replay first contact with the P60 printed journal. No post-bottoming extrapolation."""
import csv
from math import radians,cos,sin,sqrt
from hashlib import sha256
import numpy as np
from . import print_fea, landing
from .print_inspect import load
from .viewer_build import put,read,OUT
from .viewer_release import keyset, HERE


def inputs():
    return keyset({HERE/name for name in ("print_fea.py","p60_analysis.py","landing.py",
        "drop.py","studio/compact-wheels.json","print-wheel/parts/silicone.step",
        "print-wheel/parts/rim-FR-RL.step","print-wheel/working-load.csv")})


def compliance(side,stream):
    cases={}
    def store(a):
        pos=len(stream)
        stream.extend(a.tobytes())
        return pos
    def record(m,label,disp,dev,v):
        # Volume-weight the incident element tensors at each surface node.
        if not cases:
            f=m.facets[:,m.boundary_facets()].T.copy()
            a,b,c=m.p.T[f].transpose(1,0,2)
            centers=m.p.T[m.t.T[m.f2t[0,m.boundary_facets()]]].mean(axis=1)
            flip=(np.cross(b-a,c-a)*(centers-a)).sum(axis=1)>0
            f[flip]=f[flip,::-1]
            ids,faces=np.unique(f.ravel(),return_inverse=True)
            cases.update(count=len(ids),size=faces.size,ids=ids,
                positions=store(m.p.T[ids].astype("<f4")),indices=store(faces.astype("<u4")))
        def avg(s):
            return np.bincount(m.t.ravel(),np.tile(s,4))[cases["ids"]]
        weights=avg(v)
        tensor=np.stack([avg(v*dev[i,j])/weights for i,j in ((0,0),(1,1),(2,2),(0,1),(0,2),(1,2))],axis=1)
        cases[label]=store(np.column_stack([disp[cases["ids"]],tensor]).astype("<f4"))
    cases_list=list(print_fea.fea(print_fea.mesh_source(side),.21,record))
    cases.pop("ids")
    cases.update(stats=cases_list)
    return cases


def tread():
    face=max(load("silicone").Faces(),key=lambda f:f.Area())
    edge=max(face.Edges(),key=lambda e:e.BoundingBox().zlen)
    p=np.array([edge.positionAt(t).toTuple() for t in np.linspace(0,1,301)])
    p=p[np.argsort(p[:,2])]
    return p[:,2],np.hypot(*p[:,:2].T),3.04


def contact(phase,weight,profile):
    # Integrate one quarter of the vehicle weight against the three nearest
    # rollers. End at first 75% local compression or rigid floor clearance.
    records=[]
    for offset in (0,-40,40):
        _,row=landing.roller(phase+offset,0,np.array([0.,1.24]),grid=65,tread=6.,profile=profile)
        if row is not None:records.append(row)
    limit=min(1.24,min(g[len(g)//2:].min() for g,*_ in records))
    gap=min(g.min() for g,*_ in records)
    x=np.linspace(gap,limit,121)
    force=work=0
    for j,(g,k,a,b,c) in enumerate(records):
        n=len(g)//2
        dx=np.maximum(0,x[:,None]-g[None,:n])
        q=dx*k[:n]
        force+=q.sum(axis=1)
        work+=.5*(dx*q).sum(axis=1)
        if j==0:
            outer=q@(.5+a[:n]/28.2)
            inner=q.sum(axis=1)-outer
    speed=np.sqrt(2*.00980665*(200+x-gap-work/weight))
    assert np.isfinite(speed).all()
    t=np.r_[0,np.cumsum(2*np.diff(x)/(speed[1:]+speed[:-1]))]
    a=radians(phase)
    rows=np.column_stack((t,x-gap,force,outer*cos(a),-outer*sin(a)/sqrt(2),
                          inner*cos(a),inner*sin(a)/sqrt(2),work*.001))
    return rows.round(7).tolist()


def main():
    with (HERE/"print-wheel/working-load.csv").open() as f:
        weight=float(next(csv.DictReader(f))["load_N"])
    profile=tread()
    data={str(a):contact(a,weight,profile) for a in range(-20,21,5)}
    with (OUT/"p60-impact.csv").open("w",newline="") as f:
        w=csv.writer(f,lineterminator="\n")
        w.writerow("phase_deg time_ms stroke_mm normal_N outer_radial_N outer_transverse_N inner_radial_N inner_transverse_N work_J".split())
        for a,history in data.items():
            w.writerows([[a,*row] for row in history])
    stream=bytearray()
    models={}
    for side in ("outer","inner"):
        models[side]=compliance(side,stream)
        print(side,models[side]["count"],flush=True)
    (OUT/"p60-fea.bin").write_bytes(stream)
    put("p60-fea",dict(variant="P60",wheel=read("compact-wheels")["sha256"],
        sha256=sha256(stream).hexdigest(),inputs=inputs(),models=models,history=data,energy=weight*.2))

if __name__=="__main__":main()
