"""Paired two-way UDP model. Uncalibrated channels and transport delays."""
from concurrent.futures import ProcessPoolExecutor
import heapq
import math
import numpy as np

from control import Controller
from design import OUT,table,save
from feedback import Receiver
from pilot import Pilot
from rig import link


# 200 ms shared shadow blocks, separate fades in each direction. Each row is
# a 10 ms bin. Columns are command, status and timestamp. Packet losses apply
# after any link-layer retries. The queue delay options are engineering priors.
def channel(seed,m,extra,interference=0):
    rng=np.random.default_rng(seed)
    base=link(m,excess=extra)[0]
    block=rng.normal(3,4,50).repeat(20)
    busy=(rng.random(100)<interference).repeat(10)
    rssi=base-block[:,None]-rng.normal(0,2,(1000,3))-6*busy[:,None]
    losses=rng.random(rssi.shape)<1/(1+np.exp((rssi+78)/2.3))
    lag=rng.choice([1,2,3,5],size=rssi.shape,p=[.93,.05,.015,.005])+busy[:,None]*3
    return np.where(losses,0,lag).tolist()


def run(slots,period,age=0):
    # Start with a successful neutral arm and acknowledgment for both paths.
    # Setup failures are tested separately. Once interrupted, never re-arm.
    c=Controller()
    rx=Receiver(c,age)
    p=Pilot()
    def status(ms):
        state=dict(trip=c.state,session=c.session,seq=rx.sequence,ms=ms)
        if period:state.update(wire=3,late=rx.rejected)
        return state
    p.report(0,status(0))
    if period:p.beacon(0,rx.issue(0))
    p.arm(0)
    packet=p.output(0)
    if period:assert rx.receive(0,packet)
    else:assert c.rx(0,packet)
    c.tick(0)
    p.report(.001,status(1))
    assert p.driving
    p.axes[0]=.4
    due=[]
    worst=0
    for k,(up,report,beacon) in enumerate(slots):
        now=k*10
        if not k%5 and k>0 and report:
            heapq.heappush(due,(k+report,k,1,status(now)))
        if period and not now%period:
            b=rx.issue(now)
            if beacon:heapq.heappush(due,(k+beacon,k,2,b))
        # Firmware processes one queued command per loop. This 10 ms grid
        # permits multiple fast receive passes between control task ticks.
        while due and due[0][0]<=k:
            _,sent,kind,data=heapq.heappop(due)
            if kind==1:p.report(now/1000,data)
            elif kind==2:p.beacon(now/1000,data)
            elif period:rx.receive(now,data)
            else:c.rx(now,data)
        if k%2:
            packet=p.output(now/1000)
            if not p.driving:
                return "pilot",now,worst,rx.rejected
            if up:heapq.heappush(due,(k+up,k,0,packet))
        if k:
            c.tick(now,ticks=(k,)*4)
        worst=max(worst,now-rx.last)
        if c.state!=1:
            assert c.state==2,c.state
            return "timeout",now,worst,rx.rejected
    return "held",10000,worst,rx.rejected


def trial(job):
    label,d,e,busy,seed=job
    slots=channel(seed,d,e,busy)
    return [[label,d,seed,period,*run(slots,period)] for period in (0,50,20)]


def study(n=320):
    cases=[("external",m,2,0.) for m in (1,3,5,8,10,15,20)]
    cases.extend([("inside",5,16,0.),("busy",5,2,.05),("busy10",5,2,.10)])
    work=[(*case,seed) for case in cases for seed in range(2460000,2460000+n)]
    with ProcessPoolExecutor(max_workers=8) as pool:
        rows=[r for samples in pool.map(trial,work,chunksize=8) for r in samples]
    table(OUT/"al-radio.csv","profile distance_m seed beacon_ms result elapsed_ms max_age_ms rejected".split(),rows)
    summary=[]
    for label,d,e,busy in cases:
        item=dict(profile=label,distance=d,n=n)
        for period in (0,50,20):
            q=[r for r in rows if (r[0],r[1],r[3])==(label,d,period)]
            held=sum(r[4]=="held" for r in q)
            x=held/n
            z=1.96
            lower=(x+z*z/(2*n)-z*math.sqrt((x*(1-x)+z*z/(4*n))/n))/(1+z*z/n)
            item[str(period)]=dict(held=held,pilot=sum(r[4]=="pilot" for r in q),
                 timeout=sum(r[4]=="timeout" for r in q),p95_age=float(np.percentile([r[6] for r in q],95)),
                 lower=round(max(0,lower),5))
        summary.append(item)
        print(label,d,[item[str(p)]["held"] for p in (0,50,20)],flush=True)
    save("al-radio.json",summary)


if __name__=="__main__":
    study()
