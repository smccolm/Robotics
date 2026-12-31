"""AR. Paired drives to marker 01 using the compact plant and shared C++ echo guard."""
from concurrent.futures import ProcessPoolExecutor
from itertools import product
from functools import lru_cache
import json
import math
import numpy as np
from deck import OUT,table,save
from lab import Bench
from rig import base
from protocol import INSPECTED,TRIPS
from sonar import MODES,Ranging,waveform

# Air temperature profile, assumed timing bias, trigger phase, trigger period.
# Temperature here affects only acoustic flight, independently of the thermal fixture.
CASES=[(20,0,0,65000),(-10,30,1600,66000),(45,-30,5200,71000),(5,15,8800,68000)]
FAULT=1750
WALL=(base.BLOCKS[4][0]-.5*base.BLOCKS[4][2])*1000


@lru_cache(None)
def envelope():
    rows=json.loads((OUT/"af-model.json").read_bytes())["parts"]
    radius=0.
    for name,g,c,nv,nt,low,step,off,idx in rows:
        high=np.array(low)+np.array(step)*65535
        if not name.startswith("Jaws/"):continue
        pivot=22 if low[1]>0 else -22
        radius=max(radius,max(math.hypot(x-116,y-pivot) for x,y in
            product([low[0],high[0]],[low[1],high[1]])))
    assert 58<radius<60
    return radius


def clearance(r):
    # Maximum projection of either jaw box through all horizontal opening
    # angles. Also bound vertical tilt by the extrema from the jaw meshes.
    w,x,y,z=r.d.qpos[3:7]
    a,b,c=1-2*(y*y+z*z),2*(x*y-z*w),2*(x*z+y*w)
    tip=116*a+22*abs(b)+envelope()*math.hypot(a,b)+max(c*49.,c*70.)
    return WALL-r.d.qpos[0]*1000-tip


def run(case):
    scenario,j,old=case
    temp,bias,phase,period=CASES[j]
    b=Bench(compact=True)
    r=b.r
    r.ranger=rx=Ranging(legacy=old,temp=temp,bias=bias,phase=phase,period=period)
    rx.mode=scenario
    rx.start_at=1000*FAULT
    r.radio.lossless=True
    for _ in range(60):r.step()
    assert r.radio.operator(r.now,INSPECTED) and r.arm()
    r.axes[0]=1.
    rows=[]
    trip=stopped=off=None
    min_gap=1e4
    max_speed=0.
    while r.now<4400:
        ms=r.now
        r.step()
        speed=math.hypot(*r.d.qvel[:2])*1000
        max_speed=max(max_speed,speed)
        gap=clearance(r)
        min_gap=min(gap,min_gap)
        if not r.armed and trip is None:
            trip=ms
            assert r.ctrl.state==10 and r.ctrl.brake,(case,ms,r.ctrl.state)
        if trip is not None and not r.gate.power and off is None:off=ms+10
        if trip is not None and speed<5 and stopped is None:stopped=ms+10
        if j==0:
            rows.append([ms,round(rx.cm,3),round(speed,3),round(gap,3),int(r.armed),
                         int(r.ctrl.brake),int(r.gate.power),int(rx.line),6 if rx.capture.words[5] else rx.capture.words[1]])
        if gap<=0 or r.collision or (trip is not None and ms-trip>=1000):break
    fail=rx.fault_at
    return [scenario,j,int(old),temp,bias,phase,period,fail,trip,None if (fail is None or trip is None) else
            round(trip-fail/1000,3),off,stopped,round(max_speed,3),round(speed,3),round(min_gap,4),
            int(r.collision),TRIPS[r.ctrl.state],int(trip is not None and not r.armed and not r.ctrl.brake
            and speed<5 and off is not None and min_gap>0 and not r.collision)],rows


def study():
    cases=list(product(MODES,range(len(CASES)),(True,False)))
    log,display=[],[]
    with ProcessPoolExecutor(max_workers=6) as pool:
        for row,series in pool.map(run,cases):
            print(row,flush=True)
            log.append(row)
            if series:
                display.append(dict(mode=row[0],old=row[2],trace=series,trip=row[8],gap=row[14],
                    delay=row[9],ok=row[-1]))
    table(OUT/"ar-stop.csv",("mode profile legacy air_C bias_us phase_us period_us first_fault_us trip_ms "
        "delay_ms gate_low_ms first_slow_ms peak_mm_s end_mm_s min_gap_mm contact state pass").split(),log)
    # Representative isolated echo windows at the MCU input. Width and
    # order are independently exercised by the event-level tests.
    pulses={m:waveform(0,.45,mode=m) for m in MODES}
    save("ar-drive.json",dict(pulses=pulses,cases=display,columns="ms cm speed gap armed brake gate line error".split(),
                              radius_mm=envelope(),wall_mm=WALL,fault=FAULT))


if __name__=="__main__":study()
