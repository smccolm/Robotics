"""AD overturning demand at the supports and interruption while translating."""
from concurrent.futures import ProcessPoolExecutor
import numpy as np
from design import OUT,table
from edge_payload import coast,FIELDS
from buffered import drive
from verified_trials import evaluate
from saddle_trials import untouched,toes
from saddle import fit

# 34 N is below the smallest pad load in the compliant cap sweep.
# Lower face inner edge at 8.4 mm, outboard stop spans 6.7 to 8.7 mm.
PRELOAD=34.
MIN_ARM=15.1
END=(1,-1,1,-1)


class Overturn:
    def __init__(self):
        self.contacts=[]
        self.samples=[]

    def observe(self,r):
        if r.now==10:
            self.old=r.wrench_probe
            r.wrench_probe=self
            self.anchors=np.array([[.0604 if i<2 else -.0604,
                               .0171*s,(-11.2+h)*.001] for i,(h,s) in
                                enumerate(zip(r.drive.level.offsets,END))])
        if r.now==2000:
            assert r.gate.drive and r.tool.enabled and r.armed
            for cutoff,tail in ((1001,None),(2660,None),(1001,9.)):
                self.samples.append(coast(r,"AA",cutoff,"residual",.5,tail_ms=tail))

    def __call__(self,r):
        self.old(r)
        if r.now>=4250:return
        # Inertial frame origin for the spatial wrench is the subtree COM.
        d=r.d
        force=-d.cfrc_int[r.rims]
        rot=d.xmat[1].reshape(3,3)
        lever=(d.xpos[1]-d.subtree_com[1])@rot+self.anchors
        torque=force[:,:3]@rot
        load=force[:,3:]@rot
        mx=(torque[:,0]-lever[:,1]*load[:,2]+lever[:,2]*load[:,1])*1000*END
        self.contacts.append((mx,load))


def simulate(args,*,rear="balanced"):
    i,u,pick=args
    seed=u[0]
    level,_,ok=fit(drive(seed,"o-trial").wheels,seed)
    if rear=="ag_live":
        from ag_profile import MOUNT_KG
        from dataclasses import replace
        level=replace(level,kg=MOUNT_KG)
    assert ok
    m=Overturn()
    row,_=evaluate(("broad",i,u,pick),"edge",foot=toes(i),level=level,rear=rear,probe=m.observe)
    moments=np.array([item[0] for item in m.contacts])
    loads=np.array([item[1] for item in m.contacts])
    j,k=np.unravel_index(np.argmax(moments),moments.shape)
    M=moments[j,k]
    stop=max(0.,(M-8.4*PRELOAD)/MIN_ARM)
    if rear=="ag_live":
        # No foam on AH01. Charge the full moment to the roof reaction.
        stop=max(0.,M/MIN_ARM)
    return [seed,row[33],row[6],level.code,10+j,k,M,stop,loads[:,:,2].max(),
            np.linalg.norm(loads[:,:,:2],axis=2).max(),moments.min()],m.samples


if __name__=="__main__":
    units,picks=untouched()
    rows=[]
    cuts=[]
    with ProcessPoolExecutor(max_workers=12) as pool:
        for r,s in pool.map(simulate,[(i,u,picks[i]) for i,u in enumerate(units)]):
            rows.append(r)
            cuts.extend([[r[0],*v] for v in s])
            if len(rows)%20==0:
                print(len(rows),sum(x[1] for x in rows),max(x[7] for x in rows),
                      sum(x[-1]>=0 for x in cuts),flush=True)
    table(OUT/"ad-reaction.csv",("seed pass strafe_m code peak_ms wheel overturn_Nmm stop_N "
                        "peak_axle_N peak_shear_N min_moment_Nmm").split(),rows)
    table(OUT/"ad-cuts.csv",["seed",*FIELDS[3:]],cuts)
