"""AT bench challenges. Compare like loads. C++ decides the stop in each run."""
from itertools import product
import json
import numpy as np
from ag_plant import Pair,steady
from ag_profile import SERVO,LOGIC,LOCAL_LEAK
from compact_bus import LEAK
from compact_power import peak
from control import Controller
from local_plant import LocalPlant
from protocol import TRIPS
from design import OUT,table,save

# Nominal 3 A mixed servo request plus optos, bleed resistors and leakage.
VA,VL=max(SERVO),max(LOGIC)
ILOAD=3.+3*LOCAL_LEAK+3*(VA/9800+.000001)+3*(VA-.9)/489+2*LEAK
BOARDS=("previous","rerouted","revised")
OFF=0.  # assume actuator rail disabled by fixture after a successful stop


def heat(mode,eff):
    q=(1/eff-1)
    if mode=="idle":return (.944*5.02*q,OFF,0.)
    if mode=="logic":return (1.54*VL*q,OFF,0.)
    assert mode=="peak"
    return (1.54*VL*q,VA*ILOAD*q,.35*2.30*3.432*(1/.85-1))


def boundary():
    rows=[]
    for design,mode,eff,ambient,h,r,area in product(BOARDS,("idle","logic","peak"),(.85,.90,.93),
            (25,35,45),(10,20,40,80),(6.,12.,24.),(.5,1.,2.)):
        w=heat(mode,eff)
        t=steady(w,h,design,r,area)+ambient
        # Limit means the equation crossed the screen. Pure extrapolation
        # above the rating is not a prediction of a physical temperature.
        rows.append([design,mode,eff,ambient,h,r,area,*np.round(t[:3],4),
                     round(float(t[5:].max()),4),int(t[:2].max()<125),int(t[5:].max()<62)])
    table(OUT/"at-limit.csv",("layout load eff ambient h package_K_W spread logic_C servo_C deck_C "
                                "bond_C below_125 below_62").split(),rows)
    # Invert the steady model with the servo off to expose the logic-only
    # current at which the junction screen is reached. No safety factor.
    limits=[]
    for design,h,r,area in product(BOARDS,(10,20,40,80),(6.,12.,24.),(.5,1.,2.)):
        t=steady((1.,0.,0.),h,design,r,area)
        limit=(125-45)/t[0]/VL/(1/.85-1)
        limits.append([design,h,r,area,*np.round([t[0],limit,t[5],t[6]],5)])
    table(OUT/"at-logic.csv","layout h package_K_W spread K_W crossing_A primary_K_W second_K_W".split(),limits)


def cutoff(ambient,h,*,cooler=None,package=12.,spread=1.):
    # Isolate energy protection with a good tach even under restricted flow.
    # A fixture requests continuous demand regardless of commanded velocity.
    ctrl=Controller()
    ctrl.use_three_series()
    ctrl.transitions(10)
    ctrl.use_response()
    scan=LocalPlant(ctrl,ambient,True,compact=True)
    board=Pair(ambient,package=package,spread=spread,cooler=cooler)
    dc=peak(11.4,VA,VL)
    assert ctrl.send(0,1)
    for step in range(1000):
        ms=10*step
        scan.step(ms,ms*150//1000,ambient,ambient)
        if step%5==0:assert ctrl.send(ms,2,(.5,0,0,0,0))
        ctrl.tick(ms,v=dc["bus"],a=dc["pack_A"],temp=scan.temp.max(),ticks=[step]*4)
        if ctrl.state!=1:
            assert not any(ctrl.out)
            return dict(ms=ms,code=ctrl.state,trip=TRIPS[ctrl.state],energy=ctrl.response()["energy_J"],
                        volts=dc["bus"],amps=dc["pack_A"],measured=max(ctrl.local_readings()),
                        servo=float(board.temps[1]))
        t=board.advance(heat("peak",.85),h)
        scan.temp[2:4]=t[[5,7]]
        scan.backup_ag=t[[6,8]]
    raise AssertionError("Requested overload did not stop")


def trace(design,ambient,h,profile,stop,package=12.,spread=1.,cooler=None):
    board=Pair(ambient,design,package,spread,cooler)
    # Exact switching instant in a uniformly sampled 10 minute trace.
    cut=stop["ms"]*.001
    rows=[]
    at=0.
    trip_sample=None
    for end in np.arange(0,600.01,.5):
        end=float(end)
        if profile in ("release","latched") and at<cut<end:
            board.advance(heat("peak",.85),h,cut-at)
            t=board.temps
            trip_sample=[cut,t[0],t[1],t[2],*t[5:]]
            at=cut
        mode=profile
        if profile in ("release","latched"):
            mode="peak" if at<cut else ("logic" if profile=="latched" else "idle")
        eff=.90 if mode=="idle" else .85
        if end>at:board.advance(heat(mode,eff),h,end-at)
        at=end
        t=board.temps
        rows.append([t[0],t[1],t[2],*t[5:]])
        # End a hypothetical overload at first crossing, no model of device
        # shutdown or operation above the recommended junction range.
        if max(t[:2])>=125:break
    return np.asarray(rows),trip_sample


def study():
    records=[]
    peaks=[]
    for ambient,h in product((25,35,45),(10,20,40,80)):
        stop=cutoff(ambient,h)
        peaks.append([ambient,h,*stop.values()])
        for load in ("idle","peak","release","latched"):
            series=[]
            for design in BOARDS:
                samples,trip_sample=trace(design,ambient,h,load,stop)
                # Full .5 s resolution through the first minute, then 5 s.
                steps=sorted(set([*range(min(121,len(samples))),*range(130,len(samples),10),len(samples)-1]))
                compact=np.column_stack([np.array(steps)*.5,samples[steps]])
                if trip_sample is not None:
                    ix=np.searchsorted(compact[:,0],trip_sample[0])
                    compact=np.insert(compact,ix,trip_sample,axis=0)
                touched=np.where(samples[:,3:].max(axis=1)>=62)[0]
                series.append(dict(design=design,curve=np.round(compact,3).tolist(),
                    limit=.5*(len(samples)-1) if samples[-1,:2].max()>=125 else None,
                    bond=float(touched[0]*.5) if len(touched) else None))
            records.append(dict(ambient=ambient,h=h,load=load,profiles=series,guard=stop))
    table(OUT/"at-trips.csv",["ambient","h",*stop.keys()],peaks)
    save("at-traces.json",records)


if __name__=="__main__":
    print("Servo current",ILOAD,flush=True)
    boundary()
    study()
