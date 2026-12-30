"""Branch a moving, loaded MuJoCo state at a hard loss of permission."""
from concurrent.futures import ProcessPoolExecutor
from copy import copy
from math import log, radians
import sys

import mujoco as mj
import numpy as np

from design import OUT, save, table
from drain_study import profile
from recovery_study import run_one
from validation import setup
from verified_pwm import TICK
from window_trials import Window

CASES = (0, 1001, 1200, 1450, 1610, 2100, 2660, 2840, 3100)
FIELDS = ("board seed beam step_ms cutoff_us case current_A cutoff_V paths tail_ms "
          "left_us right_us peak_torque_Nmm max_change_deg max_drop_mm first_5mm_ms "
          "first_25mm_ms").split()


def coast(r,board,cut,case,step,*,trace=None,tail_ms=None):
    # Branch the same loaded pose for every aligned cutoff. Both the
    # original mission and its controller continue unchanged after return.
    m,d=copy(r.m),copy(r.d)
    assert not np.shares_memory(m.actuator_gainprm,r.m.actuator_gainprm)
    assert not np.shares_memory(d.ctrl,r.d.ctrl)
    tool=r.tool
    d.ctrl[:4]=0
    pair=np.array(r.gate.drive)*TICK
    live=pair.copy()
    if case=="immediate":
        amps,limit,paths,ms=0.,5.06,3,0.
    else:
        # Constant load and 470 uF reservoir. Torque held to an assumed
        # brownout threshold, then disabled. Includes 150 us switch tail.
        amps,limit,paths=(tool.amps,4.8,3) if case=="loaded" else (.15,2.0,1)
        res=48.25/paths
        ms=.15+470e-3*res*log((5.06+amps*res)/(limit+amps*res))
        if tail_ms is not None:
            ms=tail_ms
        starts=np.array([0,pair[0] if board=="AA" else 0])
        pulses=np.clip(cut-starts,0,pair)
        live=np.where(pulses>=1000,pulses,pair)
        for i,s in enumerate((1,-1)):
            d.ctrl[4+i]=(radians(tool.g.travel+s*tool.skew)*s*(live[i]-307*TICK)/130)
    initial=d.qpos[tool.joints].copy()
    def z():
        return float((d.xmat[1].reshape((3,3)).T@(d.xpos[tool.body_id]-d.xpos[1]))[2]*1000)
    mj.mj_fwdPosition(m,d)
    base=z()
    peak=movement=drop=0.
    first=lost=-1.
    # Split at the actual modeled torque cutoff. Rounding a 0.27 ms
    # tail to the next model step can nearly double the live interval.
    elapsed=0.
    while elapsed<500-1e-9:
        if elapsed>=ms:
            m.actuator_gainprm[4:,0]=m.actuator_biasprm[4:,1]=0
        end=min(elapsed+step,ms if elapsed<ms else 500.)
        m.opt.timestep=(end-elapsed)*.001
        mj.mj_step(m,d)
        elapsed=end
        mj.mj_kinematics(m,d)
        peak=max(peak,1000*max(abs(d.actuator_force[4:])))
        movement=max(movement,float(np.max(abs(np.degrees(d.qpos[tool.joints]-initial)))))
        current_drop=base-z()
        drop=max(drop,current_drop)
        if trace is not None:
            rel=1000*(d.xmat[1].reshape((3,3)).T@(d.xpos[tool.body_id]-d.xpos[1]))
            trace.append([elapsed,*np.degrees(d.qpos[tool.joints]),*rel,
                          *d.actuator_force[4:]*1000,current_drop])
        if drop>=5 and first<0:
            first=elapsed
        if drop>=25:
            lost=elapsed
            break
    return [step,cut,case,amps,limit,paths,ms,*live,peak,movement,drop,first,lost]


def evaluate(job):
    board,beam,unit,pickup=job
    rows=[]
    def sample(r):
        if r.now!=2000:
            return
        assert r.gate.q and r.gate.drive and r.tool.enabled and r.armed
        assert abs(r.tool.final_z)<5 and np.linalg.norm(r.d.qvel[:2])>.03
        for dt in (.5,.25):
            for case in ("immediate","loaded","residual"):
                for t in ((0,) if case=="immediate" else CASES):
                    rows.append([board,unit[0],beam,*coast(r,board,t,case,dt)])
    row,_=run_one(("broad" if beam=="broad" else "narrow",beam,.5,unit,pickup),
                  window=Window(phase=0,servo=5.06),timing=profile(),
                  three_series="edge" if board=="AA" else "loop",probe=sample)
    assert rows and row[0] in ("broad","narrow")
    return rows


def run(n):
    jobs=[]
    for beam in ("broad","narrow"):
        units,picks=setup("o-trial",beam)
        for k in range(n):
            jobs.extend((board,beam,units[k],picks[k]) for board in ("Z","AA"))
    with ProcessPoolExecutor(max_workers=6) as pool:
        rows=[r for batch in pool.map(evaluate,jobs) for r in batch]
    result={}
    for board in ("Z","AA"):
        for case in ("immediate","loaded","residual"):
            sel=[r for r in rows if r[0]==board and r[3]==.5 and r[5]==case]
            summary=dict(n=len(sel),loss=sum(r[-1]>=0 for r in sel),
                         slip=sum(r[-2]>=0 for r in sel),movement=max(r[-4] for r in sel),
                         max_tail_ms=max(r[9] for r in sel))
            fine=[r for r in rows if r[0]==board and r[3]==.25 and r[5]==case]
            assert len(sel)==len(fine)>0 and all(a[1:3]+a[4:6]==b[1:3]+b[4:6] for a,b in zip(sel,fine))
            summary.update(fine_loss=sum(r[-1]>=0 for r in fine),
                           changed=sum((r[-1]>=0)!=(s[-1]>=0) for r,s in zip(sel,fine)))
            result[board+"_"+case]=summary
            print(board,case,summary,flush=True)
    if n>1:
        table(OUT/"aa-payload.csv",FIELDS,rows)
        save("aa-payload.json",result)


if __name__=="__main__":
    run(1 if "--quick" in sys.argv else 8)
