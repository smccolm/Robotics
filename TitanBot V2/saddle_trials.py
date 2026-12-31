"""AD loaded four-corner leveling, rigid AC control and untouched motion thresholds."""
from concurrent.futures import ProcessPoolExecutor
from collections import Counter
import sys
import numpy as np
from buffered import drive
from design import OUT,table
from foot_trials import Stand
from saddle import Level,fit,ORDER
from support_foot import Foot,AB
from verified_trials import COLUMNS,PLAN,evaluate
from validation import setup

NEW=(1930000,12573819)
FIX=(165,305,233)
HEADER=["variant",*COLUMNS,"handoffs","truncated_left","truncated_right","fit_ok","code",
        "bracket_g","stand_gap_mm","stand_contact","overlap_ms","peak_N","loaded_delta_mm",
        *(f"{k}_{w}" for k in ("read","lift","force","touch") for w in ORDER)]
SCOPE="ms x_mm y_mm yaw_deg fl_N fr_N rl_N rr_N fl_rad_s fr_rad_s rl_rad_s rr_rad_s amps".split()


class Load:
    """Sum world-Z contact force on the rollers under each wheel at every solver step."""
    def __init__(self):
        self.log=[]

    def attach(self,r):
        self.probe=r.wrench_probe
        self.members=np.array([[r.m.body(w+'_'+str(i)).id for i in range(9)] for w in ORDER])
        self.force=np.zeros((r.substeps,4))
        r.wrench_probe=self

    def __call__(self,r):
        self.probe(r)
        if 1600<=r.now<2600:
            self.force[self.i]=r.d.cfrc_ext[self.members,5].sum(axis=1)
            self.i+=1

    def tick(self,r):
        if r.now==1600:
            self.attach(r)
            self.i=0
        if 1600<r.now<=2600:
            assert self.i==r.substeps
            self.i=0
            x,y,a=r.pose()
            self.log.append([r.now,1000*x,1000*y,np.degrees(a),*self.force.mean(axis=0),
                             *r.d.qvel[r.v],r.amps])
            self.loads.append(self.force.copy())
        if r.now==1600:
            self.loads=[]


def toes(i):
    return Foot(11.1+(.2 if i&1 else -.2),9.+(.2 if i&2 else -.2),6.+(.10 if i&4 else -.10))


def job(args, *, installed=None, rear="balanced"):
    mode,dt,group,i,unit,pick=args
    seed=unit[0]
    load=Load()
    stand=Stand()
    wheels=drive(seed,"o-trial").wheels
    stress=mode=="stress"
    level,seen,ok=fit(wheels,seed,error=.025 if stress else .01,settle=.020 if stress else .008)
    if rear=="ag_live":
        from ag_profile import MOUNT_KG
        from dataclasses import replace
        level=replace(level,kg=MOUNT_KG)
    if installed is not None:
        level=installed
    elif mode=="AC":
        level=None
    elif mode=="flat":
        level=Level(0)
    elif mode=="inverse":
        level=Level(-level.code)
    offset=level.offsets if level else (0.,)*4
    # The board is stationary. A Z shift is tangential to the encoder slot.
    # Move the phase without generating an artificial startup edge.
    if level:
        from copy import deepcopy
        from math import atan2
        from axle import READ_RADIUS
        pick=deepcopy(pick)
        for ch,h in zip(pick,offset):
            ch.zero=atan2(h,READ_RADIUS)
            ch.angle=ch.zero
    row,_=evaluate((group,i,unit,pick),"edge",foot=AB if mode=="plan" else toes(i),dt=dt,
                   rear=rear,level=level,probe=load.tick,stand_probe=stand)
    loads=np.concatenate(load.loads)
    support=loads>.25
    extra=[int(ok),level.code if level else 0,level.kg*1000 if level else 0,
           stand.gap,int(stand.hit),dt*support.all(axis=1).sum(),loads.max(),
           np.ptp([w.dr-h for w,h in zip(wheels,offset)]),*seen,*offset,*loads.mean(axis=0),*support.mean(axis=0)]
    trace=load.log if seed==1250165 and dt==.25 and mode in ("AC","fit") else []
    return [mode,*row,*np.round(extra,8)],trace


def untouched(*, write=True):
    from fit_station import station
    from regulated import specimens
    import fork_lot,pickup
    first,stream=NEW
    fit=station(first,320)
    units=specimens(320,first,pairs=3,registration=fit)
    raw=fork_lot.select(stream)
    m=pickup.measure(raw,pickup.FINAL,"bright")
    rows=[]
    for i,(u,miss) in enumerate(zip(units,raw["shortage"],strict=True)):
        rows.append([u[0],int(u[1]),int(miss),int(m["ok"][i]),m["clearance"][i],m["margin"][i]])
    if write:table(OUT/"ad-lot.csv","seed fit shortage optics gap_mm margin_V".split(),rows)
    return units,pickup.channels(raw,m)


def study(tag):
    jobs=[]
    if tag=="plan":
        for group,n in PLAN.items():
            units,picks=setup("o-trial","narrow" if group=="narrow" else "broad")
            jobs.extend(("plan",1.,group,i,units[i],picks[i]) for i in range(n))
    elif tag=="refine":
        units,picks=setup("o-match","broad")
        jobs=[(mode,dt,"broad",i,units[i],picks[i])
              for dt in (1.,.5,.25) for mode in ("AC","flat","inverse","fit","stress") for i in FIX]
    elif tag in ("paired","new"):
        units,picks=untouched() if tag=="new" else setup("o-match","broad")
        jobs=[(mode,1.,"broad",i,u,picks[i]) for i,u in enumerate(units)
              for mode in (("fit","stress") if tag=="new" else ("AC","fit"))]
    else:
        raise ValueError(tag)
    samples=[]
    with ProcessPoolExecutor(max_workers=14) as pool:
        for r,trace in pool.map(job,jobs):
            samples.append(r)
            if trace:
                table(OUT/("ad-"+r[0].lower()+"-trace.csv"),SCOPE,np.round(trace,7))
            if len(samples)%40==0 or len(samples)==len(jobs) or tag=="refine":
                print(tag,len(samples),r[0],r[2],r[7],r[35],Counter((p[0],p[35]) for p in samples),flush=True)
    assert all(len(x)==len(HEADER) for x in samples)
    table(OUT/f"ad-{tag}.csv",HEADER,samples)


if __name__=="__main__":
    for target in sys.argv[1:] or ["refine","paired","plan","new"]:
        study(target)
