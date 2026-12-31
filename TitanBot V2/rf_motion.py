"""Matched command-queue interruption on the installed compact MuJoCo plant."""
from concurrent.futures import ProcessPoolExecutor
from itertools import product
from math import degrees, hypot, atan2, sin, cos

from design import OUT, table, save
from feedback import Air
from protocol import INSPECTED
from lab import Bench


def run(case):
    axis,extra,fresh=case
    b=Bench(compact=True)
    r=b.r
    air=r.radio=Air(r.ctrl,fresh)
    air.lossless=True   # isolate timing. The separate link sweep includes losses.
    for _ in range(60):
        r.step()
    assert air.operator(r.now,INSPECTED) and r.arm()
    r.axes[axis]=.85
    air.freeze=r.now+1200
    first=low=None
    trace=[]
    base=None
    path=0.
    previous=r.pose()
    peak=0.
    for _ in range(230):
        ms=r.now-air.freeze
        if ms==-120:air.delay=extra
        if ms==0:base=r.pose()
        r.step()
        x,y,h=r.pose()
        v=hypot(*r.d.qvel[:2])
        if base is not None:
            path+=1000*hypot(x-previous[0],y-previous[1])
            peak=max(peak,v)
        previous=(x,y,h)
        if not r.armed and first is None:
            assert r.ctrl.state==2 and r.ctrl.brake,(case,ms,r.ctrl.state,r.gate.power)
            first=ms
        if first is not None and not r.gate.power and low is None and r.gate.voltage<=.5:
            low=ms+10
        if ms>=-200:
            trace.append([ms,air.age,air.accepted,air.rx.rejected,int(r.armed),int(r.ctrl.brake),
                          int(r.gate.power),round(r.gate.voltage,5),round(1000*v,3),round(1000*x,4),round(1000*y,4),round(degrees(h),4)])
    turn=degrees(atan2(sin(h-base[2]),cos(h-base[2])))
    row=[("forward","left","turn")[axis],extra,int(fresh),first,air.late_motion,air.rx.rejected,
         path,turn,1000*peak,1000*v,abs(r.d.qvel[5]),int(r.collision),float(r.gate.off/1000-air.freeze),low]
    assert first is not None and not r.armed and not r.ctrl.brake and low is not None
    return row,trace


def study():
    cases=list(product(range(3),(0,20,40,60,80,100,120,140,160,200),(False,True)))
    with ProcessPoolExecutor(max_workers=6) as pool:
        results=list(pool.map(run,cases))
    rows=[r for r,_ in results]
    table(OUT/"al-stop.csv","move delay_ms feedback cutoff_ms buffered_accepted stale_rejected path_mm turn_deg peak_mm_s final_mm_s final_yaw_rad_s contact servo_off_ms below_500mV_ms".split(),rows)
    keys="ms age_ms accepted rejected armed brake gate servo_V speed_mm_s x_mm y_mm yaw_deg".split()
    save("al-replay.json",dict(columns=keys,cases=[dict(move=r[0],delay=r[1],fresh=r[2],trip=r[3],
        path_mm=r[6],turn_deg=r[7],points=v) for r,v in results]))
    for r in rows:
        if r[1]==120:print(r)


if __name__=="__main__":
    study()
