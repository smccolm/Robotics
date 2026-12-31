"""AO · B14 load replacement and paired two-radio sensitivity, no observations."""
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from itertools import product
import csv
import math
import random

from ag_profile import LOGIC, SERVO
from aj_transient import HOT
from compact_power import peak, case
from design import OUT, save, table
from rf_holdout import attempt

REFERENCE=1.54*.28
CURRENTS=(0.,.18,.31,REFERENCE,.50,.65,1.,1.4,2.)
# Mbps is payload goodput, not a negotiated PHY rate. Packet loss and
# response turnaround are separate assumptions. Stress JPEG is 24 KiB
# before imposing the transmitter limit.
LINKS=(("off",0,0,False),("fast",12,6,False),("near",6,18,False),
       ("slow",2,18,False),("weak",1,18,False),("dense",6,18,True),
       ("blocking",2,30,False))
SEEDS=range(5918000,5918320)


def power():
    rows=[]
    for amp,ocv,sv,lv in product(CURRENTS,(10.8,11.2,11.4,12.6),SERVO,LOGIC):
        result=case(ocv,sv,lv,camera_A=amp,**HOT)
        cam=[peak(ocv,sv,lv,i,camera_A=amp,**HOT)["logic"][1] for i in range(4)]
        rows.append([amp,1.54-REFERENCE+amp,*result[:11],min(cam),max(cam),result[-1]])
    table(OUT/"ao-power.csv",("camera_A total_logic_A ocv_V servo_V logic_V min_servo_V min_logic_V "
          "bus_V pack_A actuator_A losses_W trip trip_ms min_camera_V max_camera_V failures").split(),rows)
    for amp in CURRENTS:
        q=[r for r in rows if r[0]==amp and r[2]>=11.2]
        print("A",amp, "min camera V", round(min(r[-3] for r in q),4),
              "peak A", round(max(r[8] for r in q),4),Counter(r[-1] or "clear" for r in q))


def frames(column='bytes'):
    with (OUT/"ao-frames.csv").open() as f:
        return [int(r[column]) for r in csv.DictReader(f)]


def spread(t,size,rate,width,interval):
    # Header allowance plus per-chunk overhead. Serialize if the link is
    # too slow to maintain gaps. The driver may further coalesce writes.
    end=t
    pieces=[]
    for i,start in enumerate(range(0,size,width)):
        lo=max(t+i*interval,end)
        amount=min(size-start,width)+78+(390 if not i else 0)
        end=lo+math.ceil(amount*8/(1000*rate))
        pieces.append((lo,end))
    return pieces


def schedule(seed,link,sizes,mode,width=1100,interval=14,period=125,jitter=0):
    # Model 12 s at the same millisecond resolution as the control radio.
    # Treat each contiguous interval as interference at both receivers.
    # The capped case bounds traffic IF compression succeeds. An oversize
    # capture would instead be refused on board, yielding no useful image.
    name,rate,penalty,dense=link
    extra=[0]*12000
    if not rate:return extra,0,0
    rng=random.Random(seed+92000)
    t=rng.randrange(period)
    attempts=0
    while t<12000:
        size=(4608 if mode=='capped' else 24576) if dense else rng.choice(sizes)
        if mode=='capped' and size>4608:raise ValueError("oversized capture")
        span=math.ceil((size+750)*8/(1000*rate))
        parts=spread(t,size,rate,width,interval) if mode=='chunks' else [(t,t+span)]
        duration=parts[-1][1]-t+rng.randint(4,12)
        for lo,hi in parts:
            end=min(hi,len(extra))
            if lo<end:extra[lo:end]=[penalty]*(end-lo)
        attempts+=1
        t+=max(period,4*duration if mode in ('backoff','capped') else duration+10)
        if jitter:t+=rng.randint(0,jitter)
    return extra,attempts,round(sum(d>0 for d in extra)/12000,6)


def compare(job):
    seed,meters,raw,light=job
    rows=[]
    for link in LINKS:
        for mode in (('raw','backoff','chunks','capped') if link[1] else ('off',)):
            overlap,n,duty=schedule(seed,link,light if mode=='capped' else raw,mode)
            r=attempt((seed,meters,0.,1),overlap)
            rows.append([seed,meters,*link[:3],mode,n,duty,r[3],r[8],r[9]])
    return rows


def study(seeds=SEEDS):
    raw,light=frames(),frames("q32")
    jobs=[(s,m,raw,light) for m in (5,8) for s in seeds]
    with ProcessPoolExecutor(max_workers=8) as pool:
        rows=[row for group in pool.map(compare,jobs,chunksize=3) for row in group]
    table(OUT/"ao-radio.csv",("seed distance_m link Mbps overlap_dB mode requests_12s duty result "
                              "worst_age_ms rejected").split(),rows)
    summary=[]
    for key in sorted({tuple(r[1:6]) for r in rows}):
        subset=[r for r in rows if tuple(r[1:6])==key]
        count=len(subset)
        modes=Counter(r[8] for r in subset)
        summary.append(dict(zip(("meters","link","Mbps","overlap_dB","mode"),key),
                       trials=count,outcomes=dict(modes),requests_per_s=sum(r[6] for r in subset)/12/count,
                       duty=sum(r[7] for r in subset)/count))
        print(key,dict(modes),round(summary[-1]["duty"],3),flush=True)
    save("ao-radio.json",summary)


def fresh(job):
    # Timing jitter avoids locking the entire experiment to multiples of
    # the 20 ms beacon period. Pair all policies with the very same channel.
    seed,meters,sizes=job
    rows=[]
    for link in LINKS:
        for period in ((125,180) if link[1] else (0,)):
            overlap,n,duty=schedule(seed,link,sizes,"capped",period=period,jitter=7)
            r=attempt((seed,meters,0.,1),overlap)
            rows.append([seed,meters,link[0],period,n,duty,r[3],r[8],r[9]])
    return rows


def holdout():
    sizes=frames("q32")
    jobs=[(s,m,sizes) for m in (5,8) for s in range(7280000,7280400)]
    with ProcessPoolExecutor(max_workers=8) as pool:
        rows=[row for group in pool.map(fresh,jobs,chunksize=4) for row in group]
    table(OUT/"ao-holdout.csv",("seed distance_m link period_ms requests_12s duty result "
                                 "worst_age_ms rejected").split(),rows)
    for key in sorted({tuple(r[1:4]) for r in rows}):
        group=[r for r in rows if tuple(r[1:4])==key]
        print(key,Counter(r[6] for r in group),round(sum(r[5] for r in group)/len(group),4))


if __name__=="__main__":
    power()
    study()
    holdout()
