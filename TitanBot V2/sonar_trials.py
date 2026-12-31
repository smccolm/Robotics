"""Independent B15 pulse and tick sensitivity. Synthetic timing and motion."""
from itertools import product
from random import Random
from math import pi
from deck import OUT,table
from control import Controller,API
from axle import SLOTS
from sonar import Capture,speed


def sample(seed,velocity,jitter,mode,*,fraction=.05,previous=False,span=None):
    # Simulate straight travel independently of the coupled drive. Compare
    # correctly changing distance, a stationary target value and motion
    # without forward command. Fixed nominal 60 mm wheel diameter.
    rng=Random(seed)
    sound=speed(rng.uniform(-10.,45.))
    phase=[rng.random() for _ in range(4)]
    slip=[rng.uniform(.75,1.25) for _ in range(4)]
    origin=rng.randint(0,0xffffffff)
    period=rng.randint(65000,73000)
    ctrl=Controller()
    assert ctrl.send(0,1)
    rx=Capture()
    if span:API.sonar_span(rx.ptr,span)
    now=0
    x=0.
    base=anchor=None
    count=0
    slow=mode=="drifting"
    axes={"strafe":(0,1,0),"turn":(0,0,1),"reverse":(-1,0,0)}.get(mode,(1,0,0))
    for step in range(64):
        t=origin+now
        active=step>=2
        ms=now//1000
        if active:
            assert ctrl.send(ms,2,[*axes,0,0])
        dist=760.-(x if mode=="approach" else x*fraction if slow else 0.)
        width=round(2000*dist/sound)+rng.randint(-jitter,jitter)
        assert rx.start(t)
        rise=t+rng.randint(200,650)
        rx.edge(rise,True)
        rx.edge(rise+width,False)
        ticks=[int(p+x*k*SLOTS/(pi*60)) for p,k in zip(phase,slip)]
        if previous:
            # First prototype. Count four similar returns, then require
            # three ticks on three encoders. Use identical pulses and motion.
            if active and mode in ("approach","frozen","drifting"):
                if not count or abs(width-anchor)>50:
                    count,base,anchor=1,ticks,width
                else:
                    count+=1
                    if count>=4 and sum(a-b>=3 for a,b in zip(ticks,base))>=3:
                        return round(x,3)
            cm=60.
        else:cm=rx.read(t+6200,ctrl,ticks)
        ctrl.tick(ms+6,cm=cm,ticks=ticks)
        if active and ctrl.state!=1:
            assert ctrl.state==10 and rx.state()["error"]=="unchanged"
            return round(x,3)
        if x>=160:break
        if active:x+=velocity*period/1e6
        now+=period
    return None


def sweep():
    rows=[]
    for speed_mm_s,jitter,mode in product((65,160,240,300),(0,25,75,150),
            ("approach","frozen","drifting","strafe","turn","reverse")):
        stops=[sample(960000+i,speed_mm_s,jitter,mode) for i in range(40)]
        first=[sample(960000+i,speed_mm_s,jitter,mode,previous=True) for i in range(40)]
        d=[s for s in stops if s is not None]
        rows.append([mode,speed_mm_s,jitter,len(stops),len(d),sum(x<=160 for x in d),
                     min(d,default=None),max(d,default=None),sum(x is not None and x<=160 for x in first)])
    table(OUT/"ar-trials.csv","mode speed_mm_s jitter_us count stops by_160mm first_mm last_mm initial_160mm".split(),rows)
    for m in ("approach","frozen","drifting","strafe","turn","reverse"):
        print(m,[(j,sum(r[5] for r in rows if r[0]==m and r[2]==j)) for j in (0,25,75,150)],flush=True)


def validation(start,n,span=None):
    output=[]
    for seed in range(start,start+n):
        rng=Random(seed+127)
        velocity=round(rng.uniform(60,300),1)
        for label,jitter,drift in (("fresh",rng.randrange(21,151),.05),
                ("stress",250,.30)):
            for mode in ("approach","frozen","drifting"):
                d=sample(seed,velocity,jitter,mode,fraction=drift,span=span)
                ok=d is None if mode=="approach" else d is not None and d<=160
                output.append([label,mode,seed,velocity,jitter,drift if mode=="drifting" else
                               int(mode=="approach"),d,int(ok)])
    return output


def holdout():
    grid=[]
    for span in (14,18,20,22,24,26):
        data=validation(975000,240,span)
        for key in product(("fresh","stress"),("approach","frozen","drifting")):
            samples=[r for r in data if tuple(r[:2])==key]
            grid.append([span/2,*key,len(samples),sum(r[-1] for r in samples),
                         max((r[-2] for r in samples if r[-2] is not None),default=None)])
        print(span,[row[4] for row in grid[-6:]],flush=True)
    table(OUT/"ar-window.csv","edges set mode trials pass max_trip_mm".split(),grid)
    # Maximise the weakest of the six pass counts, breaking ties by
    # shortest travel. Keep a separate seed range for final evaluation.
    chosen=max(range(0,len(grid),6),key=lambda i:min(row[4] for row in grid[i:i+6]))
    assert grid[chosen][0]==11
    output=validation(980000,320)
    table(OUT/"ar-holdout.csv","set mode seed speed_mm_s jitter_us fraction stop_mm pass".split(),output)
    for key in product(("fresh","stress"),("approach","frozen","drifting")):
        print(key,sum(r[-1] for r in output if tuple(r[:2])==key),flush=True)


if __name__=="__main__":sweep();holdout()
