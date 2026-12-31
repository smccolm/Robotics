"""Independent event times and seeds. Establish subscription and arm from idle."""
from concurrent.futures import ProcessPoolExecutor
import heapq
import math
import random
import numpy as np

from control import Controller
from design import OUT,table,save
from feedback import Receiver
from pilot import Pilot
from rig import link


def attempt(args,overlap_db=None,*,cadence=None,diagnostics=None,jitter=0):
    """cadence is (return interval, full report interval) in control ticks.

    None retains the AL baseline. A combined status and clock has ONE
    chance to arrive and occupies ONE slot of the pilot receive queue.
    """
    seed,meters,busy,paced=args
    rng=random.Random(seed)
    # Common time-varying attenuation and contention for all three packet types.
    loss=[rng.gauss(3,4) for _ in range(70)]
    loaded=[rng.random()<busy for _ in range(140)]
    c=Controller()
    rx=Receiver(c)
    p=Pilot()
    q=[]
    # Match the channel at every millisecond across both host schedules.
    fields=np.random.default_rng(seed).random((12000,3,4))
    sent_count=0
    noise=np.random.default_rng(seed+1).normal(0,2,(12000,3))
    def packet(ms,kind,value):
        burst=loaded[ms//100]
        # Optional 1 ms video coexistence sensitivity at the two receivers.
        extra=2 if overlap_db is None else 2+overlap_db[ms]
        _,per=link(meters,loss[ms//200]+noise[ms,("up","beacon","report").index(kind)]+6*burst,excess=extra)
        u,v,w,z=fields[ms,("up","beacon","report").index(kind)]
        if u<per:return
        flight=3+int(10*v)+int(-3*math.log1p(-w))
        delay=22+int(17*z) if burst else 0
        heapq.heappush(q,(ms+flight+delay,ms,kind,value))

    next_poll=rng.randrange(20)
    subscribed=False
    armed_at=click=driving=None
    worst=0
    outcome="no feedback"
    mailbox=[]
    clock=random.Random(seed+46001)
    next_tick=tick=0
    last_beacon=last_report=0
    reason=None
    for ms in range(12000):
        while q and q[0][0]<=ms:
            arrived,sent,kind,payload=heapq.heappop(q)
            if kind!="up":
                mailbox.append((kind,payload))
            elif len(payload)==20 and payload[18]==3:
                subscribed=True
            elif rx.receive(ms,payload) and c.state==1 and armed_at is None:
                armed_at=ms
        if ms==next_tick:
            next_tick+=10+(clock.randrange(jitter+1) if jitter else 0)
            c.tick(ms,ticks=(ms,)*4)
            if subscribed:
                due=tick%cadence[0]==0 if cadence else (ms-last_beacon>=20 if jitter else ms%20==0)
                stamp=rx.issue(ms) if due else None
                if due:last_beacon=ms
                full=tick%cadence[1]==0 if cadence else ms-last_report>=50
                if stamp and not (full and cadence):
                    packet(ms,"beacon",stamp)
                if full:
                    report=dict(session=c.session,seq=rx.sequence,ms=ms,trip=c.state,
                                wire=3,late=rx.rejected)
                    packet(ms,"report",(report,stamp if cadence else None))
            if ms-last_report>=50:last_report=ms
            tick+=1
        if armed_at is not None:
            worst=max(worst,ms-rx.last)
            if c.state!=1:
                outcome="timeout" if c.state==2 else "disarmed"
                break
        if ms==next_poll:
            # Mirror the bounded GUI receive loop plus 0–5 ms callback time.
            # Only one operator arm request is permitted in this experiment.
            next_poll+=(5 if paced else 20)+rng.randrange(6)
            if p.expired(ms/1000):
                reason="status" if p.driving else "ack"
            for kind,payload in mailbox[:8]:
                if kind=="report":
                    report,stamp=payload
                    if p.report(ms/1000,report) and stamp:p.beacon(ms/1000,stamp)
                else:p.beacon(ms/1000,payload)
            del mailbox[:8]
            if click is None and ms>=300 and p.echo is not None:
                p.arm(ms/1000)
                if p.requested is not None:click=ms
            if p.driving:
                if driving is None:driving=ms
                p.axes[0]=.4
            data=p.transmit(ms/1000) if paced else p.output(ms/1000)
            if click is not None and not p.driving and p.requested is None:
                outcome="pilot" if driving is not None else "no arm ack"
                break
            if data is not None:
                sent_count+=1
                packet(ms,"up",data)
        if driving is not None and ms-driving>=10000:
            outcome="held"
            break
        if click is None and ms>=1200:break
    if diagnostics is not None:
        diagnostics["reason"]=(reason or "clock") if outcome in ("pilot","no arm ack") else outcome
    return [seed,meters,busy,outcome,click,armed_at,driving,ms,worst,rx.rejected,int(paced),sent_count]


def study():
    cases=[(5,0.),(5,.05),(5,.10),(8,0.),(15,0.)]
    jobs=[(s,d,b,paced) for d,b in cases for s in range(3854000,3854500) for paced in (0,1)]
    with ProcessPoolExecutor(max_workers=8) as pool:
        rows=list(pool.map(attempt,jobs,chunksize=10))
    table(OUT/"al-holdout.csv","seed distance_m busy result requested_ms armed_ms ack_ms end_ms worst_age_ms rejected paced sent".split(),rows)
    out=[]
    for m,b in cases:
        q=[r for r in rows if (r[1],r[2],r[10])==(m,b,1)]
        old=sum(r[3]=="held" for r in rows if (r[1],r[2],r[10])==(m,b,0))
        n=len(q)
        x=sum(r[3]=="held" for r in q)/n
        z=1.96
        lower=(x+z*z/(2*n)-z*math.sqrt(x*(1-x)/n+z*z/(4*n*n)))/(1+z*z/n)
        modes={k:sum(r[3]==k for r in q) for k in sorted(set(r[3] for r in q))}
        out.append(dict(distance=m,busy=b,n=n,timer=old,outcomes=modes,lower=lower))
        print(m,b,old,modes,round(lower,4))
    save("al-holdout.json",out)


if __name__=="__main__":
    study()
