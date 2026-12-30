"""Paired original and tapered shoe study. Keeps every motion and cutoff row."""
from concurrent.futures import ProcessPoolExecutor
from collections import Counter
from math import inf
import sys
import numpy as np
from design import OUT, table
from edge_payload import coast, FIELDS, CASES
from support_foot import Foot, AB
from validation import setup
from verified_trials import PLAN, COLUMNS, evaluate
from window_trials import Window
from drain_study import profile
from recovery_study import run_one

HEADER=COLUMNS+"handoffs truncated_left truncated_right width_mm stand_gap_mm gap_time_ms stand_contact".split()
WAVE="ms left_deg right_deg x_mm y_mm z_mm left_Nmm right_Nmm drop_mm".split()


class Stand:
    """A lower bound on separation, by projection onto the stand's world Y axis."""
    def __init__(self):
        self.gap=inf
        self.hit=False
        self.ids=None
        self.count=0

    def __call__(self,r):
        d=r.d
        if self.ids is None:
            f=r.tool.foot or Foot(8.5,8.5)
            self.width=r.tool.g.width
            self.ids=[r.m.body(f'jaw{i}').id for i in range(2)]
            self.verts=np.array([[[x+r.tool.g.radius-7,y,z] for x,y in f.outline(s)
                                   for z in (-17.75,-15.75)] for s in (1,-1)])
            self.half=f.stand/2
            self.sign=np.array([1,-1])
            self.tray=r.tool.tray_id
        self.count+=1
        if self.tray in d.contact.geom:
            for a,b in d.contact.geom:
                if self.tray in (a,b) and r.tool.geom_id not in (a,b):
                    self.hit=True
        # Rotations at the start of this substep correspond to contact.geom.
        y=1000*(d.xpos[self.ids,1]-d.geom_xpos[self.tray,1])
        corners=y[:,None]+np.einsum("ik,ijk->ij",d.xmat[self.ids,3:6],self.verts)
        gap=np.min(self.sign[:,None]*corners)-self.half
        if gap<self.gap:
            self.gap=gap
            self.ms=(self.count-1)*r.dt*1000


def solve(job):
    name,foot,mode,spec=job
    group,i,unit,pick=spec
    probe=Stand()
    branches=[]
    trace=[]
    def cutoff(r):
        if r.now!=2000 or (mode in ("all","mobile","tuned","final","balanced") and group!="broad"):
            return
        assert r.gate.q and r.gate.drive and r.tool.enabled and r.armed
        assert abs(r.tool.final_z)<5 and np.linalg.norm(r.d.qvel[:2])>.03
        for step in ((.5,.25) if mode=="replay" else (1.,)):
            for case in (("immediate","loaded","residual") if mode=="replay" else ("residual",)):
                cuts=(0,) if case=="immediate" else CASES if mode=="replay" else (1001,2660)
                for t in cuts:
                    save=mode=="replay" and step==.25 and group=="broad" and i==6 and case=="residual" and t==1001
                    row=coast(r,"AA",t,case,step,trace=trace if save else None)
                    branches.append([name,unit[0],group,*row])

    if mode=="replay":
        result,_=run_one((group,group,.5,unit,pick),
                          window=Window(phase=0,servo=5.06),timing=profile(),
                          three_series="edge",probe=cutoff,foot=foot,stand_probe=probe)
    else:
        result,_=evaluate(spec,"edge",foot=foot,probe=cutoff,stand_probe=probe,rear=mode if mode in ("tuned","final","balanced") else mode=="mobile")
    assert probe.count==600/result[3]
    result.extend([probe.width,probe.gap,probe.ms,int(probe.hit)])
    return [name,*result],branches,trace

def run(mode):
    if mode=="check":
        return challenge()
    cases=[("AB",AB)]
    if mode in ("mobile","tuned","final","balanced"):
        cases=[("AC",AB)]
    elif mode!="all":
        cases.insert(0,("AA",None))
    groups=PLAN if mode in ("all","mobile","tuned","final","balanced") else {"broad":320} if mode=="stock" else {"broad":8,"narrow":8}
    if mode=="stock":
        cases=cases[:1]
    jobs=[]
    for group,n in groups.items():
        units,picks=setup("o-trial","narrow" if group=="narrow" else "broad")
        for i in range(n):
            for name,foot in cases:
                jobs.append((name,foot,mode,(group,i,units[i],picks[i])))
    trials=[]
    cuts=[]
    with ProcessPoolExecutor(max_workers=12) as pool:
        for motion,branches,trace in pool.map(solve,jobs):
            trials.append(motion)
            cuts.extend(branches)
            if trace:
                table(OUT/f"ab-{motion[0].lower()}-drop.csv",WAVE,np.round(trace,7))
            if len(trials)%40==0 or len(trials)<=4 or len(trials)==len(jobs):
                print(len(trials),motion[:3],Counter(r[35] for r in trials),
                      "gap",min(r[-3] for r in trials),"contacts",sum(r[-1] for r in trials),
                      "lost",Counter(r[0] for r in cuts if r[-1]>=0),flush=True)
    table(OUT/f"ab-{mode}.csv",["foot",*HEADER],trials)
    table(OUT/f"ab-{mode}-cuts.csv",["foot",*FIELDS[1:]],cuts)


def other(job):
    i,unit,pick=job
    # Separate O-match specimens. Finished toe dimensions +/- 0.20 mm,
    # stand width +/- 0.10 mm. Alternate the four endpoint combinations.
    root=AB.root+(.20 if i&1 else -.20)
    tip=AB.tip+(.20 if i&2 else -.20)
    stand=6.+(.10 if i&4 else -.10)
    foot=Foot(root,tip,stand)
    cuts=[]
    probe=Stand()
    def cutoff(r):
        if r.now!=2000: return
        assert r.gate.drive and r.tool.enabled and r.armed
        for tail in (None,9.):
            row=coast(r,"AA",1001,"residual",.5,tail_ms=tail)
            cuts.append([unit[0],root,tip,stand,"tail9" if tail else "residual",*row])
    row,_=evaluate(("broad",i,unit,pick),"edge",rear="balanced",foot=foot,
                   probe=cutoff,stand_probe=probe)
    row.extend([probe.width,probe.gap,probe.ms,int(probe.hit)])
    return ["AC",*row],cuts


def challenge():
    units,picks=setup("o-match","broad")
    trials=[];cuts=[]
    with ProcessPoolExecutor(max_workers=8) as pool:
        for r,c in pool.map(other,[(i,u,picks[i]) for i,u in enumerate(units)]):
            trials.append(r)
            cuts.extend(c)
            if len(trials)%40==0:
                print(len(trials),Counter(x[35] for x in trials),min(x[-3] for x in trials),
                      Counter(x[4] for x in cuts if x[-1]>=0),flush=True)
    table(OUT/"ab-check.csv",["foot",*HEADER],trials)
    table(OUT/"ab-check-cuts.csv",["seed","root","tip","stand","test",*FIELDS[3:]],cuts)


if __name__=="__main__":
    run(sys.argv[1])
