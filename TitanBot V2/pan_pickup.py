"""Test optical coverage on the live compact 50 g carry sequence.

Simulation only. Examine the upper witness stripe on the camera-facing
side of a free token at the same 40 ms cadence as browser telemetry.
"""
import json
import numpy as np
from scipy.spatial.transform import Rotation
from deck import OUT, table
from grasp import RELEASE_MS,END_MS
from lab import Bench
from pan_route import point,rotation,tilt
from pan_vision import project,margin

CASES=range(42004,42036)


def carry(seed):
    b=Bench(compact=True,payload_seed=seed)
    owner=object()
    b.command(owner,dict(op="inspect",session=b.r.ctrl.session))
    b.command(owner,dict(op="payload"))
    r=b.r
    assert b.owner is owner and r.armed and r.tool
    motion=json.loads((OUT/"am-motion.json").read_bytes())
    rows=[]
    # Marker endpoints, on the face of the 18 mm deep MuJoCo free body.
    width=r.tool.g.width
    strip=np.array([[-9.,y,z] for z in (9.425,10.575) for y in (-width/2,width/2)])
    stop=None
    while r.now<END_MS+500:
        if r.armed:
            b.carry()
        r.step()
        r.tool.observe(r,False)
        if not r.armed and stop is None:
            stop=r.now
        if r.now%40:continue
        # Use qpos for chassis and xpos/xquat for token, as in lab.py.
        d=r.d
        frame=Rotation.from_quat(np.roll(d.qpos[3:7],-1)).as_matrix()
        k=r.tool.body_id
        vertices=strip@d.xmat[k].reshape(3,3).T
        vertices+=(d.xpos[k]-d.qpos[:3])*1000
        body=vertices@frame+[0,0,15.15]
        angle=r.gate.pan*36
        pose=rotation(angle)
        eye=point(motion["eye"],angle)
        new=pose@tilt(motion["pitch"])
        old=point([115.,0,123.7],angle)
        edge=[margin(project(body,eye,new,f)).min() for f in (50,54,62)]
        level=margin(project(body,old,pose,62)).max()
        rows.append([seed,r.now,int(d.mocap_pos[0,2]>0),int(r.signal),int(r.armed),
                     *np.degrees(d.qpos[r.tool.joints]),angle,r.tool.final_z,
                     *edge,level,*body.mean(axis=0),r.amps,r.volts])
    m=np.asarray(rows)
    run=m[(m[:,1]>RELEASE_MS)&(m[:,1]<=END_MS)]
    return ([seed,width,stop,r.state()["trip"],int(r.collision),min(run[:,8]),max(abs(run[:,7])),
             *np.min(run[:,9:12],axis=0),max(run[:,12]),max(m[:,16]),min(m[:,17])],rows)


def check():
    summary=[]
    trace=[]
    for seed in CASES:
        row,samples=carry(seed)
        summary.append(row)
        if seed==CASES.start:trace=samples
        print(seed,row[2:5],np.round(row[5:],2),flush=True)
    table(OUT/"an-pickup.csv",
          "seed width_mm stop_ms trip contact min_dz_mm max_pan_deg min50_px min54_px min62_px level_best_px peak_A min_V".split(),
          [[round(x,6) if isinstance(x,float) else x for x in row] for row in summary])
    table(OUT/"an-token.csv",
          "seed ms support signal armed left_deg right_deg pan_deg dz_mm min50_px min54_px min62_px level_best_px x_mm y_mm z_mm A V".split(),
          [np.round(row,6) for row in trace])


if __name__=="__main__":
    check()
