"""AW. Bench fixtures for shared FAULT_N, test the actual latch and permit code."""
from itertools import product
from math import pi
from control import API,Controller
from deck import OUT,table,save

# S3 foreground checks straddle the regular PCA write plus readback.
# 12 PWM bytes + 2 framing, 16 verification bytes + 3 framing. Each byte
# including ACK has nine clocks. This excludes overhead, stretching and UDP.
GAP=(12+2+16+3)*9*10
SAMPLE,EDGE,TIMER,DRIVE,BRAKE,OFF=range(6)
EN,OE_ACTIVE,READY,LOCK,PENDING,EXPIRED=1,2,4,8,16,32
# Width, assumed falling-edge service delay, periodic sampling enabled.
CASES={
    "normal":("No fault",0,None,True),
    "trip":("Overcurrent retry",1350,40,True),
    "timer":("Edge missed",1350,None,True),
    "late":("Delayed interrupt",1350,1550,False),
    "short":("Short low pulse",120,40,True),
    "lost":("Short pulse, edge missed",120,None,True),
    "blind":("Both interrupts masked",1350,None,False)
}


class Rig:
    def __init__(self,c=None):
        self.c=c or Controller()
        self.handle=API.make_driver()

    def event(self,us,event=SAMPLE,high=True):
        return API.driver_event(self.handle,self.c.obj,us,event,int(high))

    def __enter__(self):return self
    def __exit__(self,*_):API.free_driver(self.handle)


def trial(key,start,phase):
    _,width,delay,periodic=CASES[key]
    end=start+width
    def high(t):return not (start<=t<end)
    baseline=0 if not high(0) else GAP if not high(GAP) else None
    events=[(0,SAMPLE),(GAP,SAMPLE),(GAP,DRIVE),(5000,SAMPLE)]
    if periodic:events.extend((t,TIMER) for t in range(phase,5001,1000))
    if delay is not None:events.append((start+delay,EDGE))
    with Rig() as rig:
        rig.event(0)
        assert rig.event(250000)&READY
        assert rig.c.send(255,1)
        assert rig.event(255000,DRIVE)&EN
        cut=reason=None
        for t,op in sorted(events):
            state=rig.event(260000+t,op,high(t))
            if not state&EN and cut is None:
                cut,reason=t,("foreground","edge","timer","publish")[op]
            if cut is not None:assert not state&(EN|OE_ACTIVE)
        if cut is not None:
            assert state&LOCK and API.current_trip(rig.c.obj)==6
            assert not rig.event(268000,BRAKE)&EN
        return baseline,cut,reason


def simulate():
    groups=[]
    for k,(label,width,delay,periodic) in CASES.items():
        summary=[]
        for phase in range(0,1000,50):
            data=[(s,*trial(k,s,phase)) for s in range(0,GAP,10)]
            events=[(t-s,source) for s,_,t,source in data if t is not None]
            original=sum(b is not None for s,b,t,_ in data)
            summary.append([k,phase,len(data),original,len(events),
                     sum(dt<width for dt,_ in events),max((dt for dt,_ in events),default=None)])
        groups.append(dict(id=k,label=label,width=width,delay=delay,timer=periodic,
                           trials=sum(r[2] for r in summary),old=sum(r[3] for r in summary),
                           cut=sum(r[4] for r in summary),early=sum(r[5] for r in summary),
                           max_us=max((r[6] for r in summary if r[6] is not None),default=None)))
        print(groups[-1],flush=True)
        if k=="normal":sweep=[]
        sweep.extend(summary)
    table(OUT/"aw-phases.csv","case phase_us trials polled latched before_release max_cut_delay_us".split(),sweep)
    # Save native-code results for interactive phase inspection without a
    # hardware connection. Pairs are absolute times within the I2C window.
    for c in groups:
        c["traces"]=[[s,*trial(c["id"],s,500)] for s in range(0,GAP,10)]
    save("aw-scope.json",dict(gap=GAP,phase=500,cases=groups))


def electrical():
    # Nominal 47k pull-up on each stock 2130 and one external 1k8 per card.
    # Open-drain FAULT_N returns through R3, independently of SLEEP.
    rows=[]
    paths={"intact":(2,2),"one_bias":(1,2),"both_bias":(0,2),
           "legacy_SLP_post":(0,1),"one_SLP_post":(1,1)}
    for vm,tol,opened in product((2.7,3.3,3.432),(-.05,0.,.05),paths):
        rup=47000*(1+tol)
        pull,cards=paths[opened]
        # Worst external pull-down at +1%. Also report with no internal
        # pull-down, to avoid treating its typical value as a guarantee.
        def volts(r):
            up=cards/rup
            return vm*up/(up+pull/1818+cards*r)
        value=volts(1/500000)
        bound=volts(0)
        rows.append([opened,vm,tol,round(value,5),round(bound,5),int(bound<=.5)])
    table(OUT/"aw-bias.csv","path VM_V pullup_error estimate_V without_internal_V below_low_limit".split(),rows)
    # Full post length as conservative current path. 70 C copper scenario.
    rho=1.724e-5*(1+.00393*50) # ohm mm
    link=rho*5.60/(pi*.32**2)
    values=[]
    for a,b,r in product((.4,1.,1.6),(.4,1.,1.6),(0,.002,.010)):
        resistance=link+2*r
        # All supply current through VIN and PG. Ignore SG sharing here.
        values.append([a,b,r,round(1000*link,5),round(2000*(a+b)*resistance,5),
                       round(2000*(a+b+a)*resistance,5),round(1000*resistance*(a+b)**2,5)])
    table(OUT/"aw-links.csv","A_A B_A joint_ohm post_mOhm input_drop_mV A_total_drop_mV VIN_mW".split(),values)


if __name__=="__main__":
    simulate()
    electrical()
