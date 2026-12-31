"""AU · Same input as AT, separate estimates for a fitted or failed cooler."""
from itertools import product
import json
import numpy as np
from ag_plant import Cooler,FITTED,steady,EXPOSED,Pair
from ag_study import heat,cutoff,trace,VL
from design import OUT,table

# Each geometry uses the same lower path for the paired comparison.
# A lost bond leaves the original obstruction in place without credit for
# heat transfer via the air gap. A detached mass is a mechanical fault too.
LOST=FITTED._replace(contact=0.)
WEAK=Cooler(top=60.,contact=.5,exchange=.25,card=.35)
RUNS=(("fitted",FITTED,12.,1.),("weak",WEAK,12.,1.),("lost",LOST,12.,1.),
      ("small",FITTED,12.,.5),("slow",FITTED,24.,.5),("bare_slow",None,24.,.5))


def compare():
    trips=[]
    traces=[]
    for room,h in product((25,35,45),(10,20,40,80)):
        cases=[]
        for key,top,r,d in RUNS:
            stop=cutoff(room,h,cooler=top,package=r,spread=d)
            trips.append([key,room,h,*stop.values()])
            for load in ("idle","peak","latched","release"):
                samples,switch=trace("revised",room,h,load,stop,r,d,top)
                times=np.arange(len(samples))*.5
                hit=np.where(samples[:,3:7].max(axis=1)>=62)[0]
                limit=times[-1] if samples[-1,:2].max()>=125 else None
                pick=(times<=60)|(times%5==0)|(times==times[-1])
                series=np.column_stack((times[pick],samples[pick]))
                if switch is not None:
                    series=np.insert(series,np.searchsorted(series[:,0],switch[0]),switch,axis=0)
                cases.append(dict(design=key,load=load,guard=stop,limit=limit,
                    bond=times[hit[0]] if hit.size else None,curve=series.round(3).tolist()))
        traces.append(dict(ambient=room,h=h,profiles=cases))
    table(OUT/"au-trips.csv",["design","ambient","h",*stop],trips)
    # One compact line per group so browsers can load this without pretty-print whitespace.
    (OUT/"au-traces.json").write_text("[\n"+",\n".join(json.dumps(g,separators=(',',':'),
        allow_nan=False) for g in traces)+"\n]\n",encoding="utf-8",newline="\n")
    print("Stops",len(trips),sorted(set(row[3] for row in trips)),flush=True)


def limits():
    rows=[]
    for h,r,spread in product((10,20,40,80),(6.,12.,24.),(.5,1.,2.)):
        for label,top in (("bare",None),("fitted",FITTED),("weak",WEAK),("lost",LOST)):
            args=dict(h=h,package=r,spread=spread,cooler=top)
            unit=steady((1.,0.,0.),**args)
            for eff,room,residual in product((.85,.9,.93),(25,35,45),(0.,.1,.25)):
                # Residual is a sensitivity in W of heat each at the unloaded
                # actuator regulator and the motor converter. No switch movement
                # inferred from software stopping. AT assumed both sources zero.
                background=steady((0.,residual,.35*residual),**args)
                above=room+background
                final=above+heat("logic",eff)[0]*unit
                screen=(125.-above[0])/(VL*(1./eff-1)*unit[0])
                margin=(115.-above[0])/(VL*(1./eff-1)*unit[0])
                rows.append([label,h,r,spread,eff,room,residual,*np.round([unit[0],screen,margin,
                    final[0],final[1],final[5:9].max()],5),round(final[9],5) if top else "",
                    int(final[0]<125.)])
    table(OUT/"au-limit.csv",("design h package_K_W spread efficiency ambient residual_W_each K_W "
           "at_125_A at_115_A logic_C servo_C bond_C sink_C below_125").split(),rows)
    print("Cases",len(rows),flush=True)


def sweep():
    # Vary top resistance, efficiency of the interface and local air
    # exchange independently of obstruction to the board itself.
    rows=[]
    for h,r,spread,path,contact,air,card in product((10,40),(12.,24.),(.5,1.),
           (10.,30.,60.),(1.,.5,0.),(.25,.5,.75,1.),(.35,.7,1.)):
        top=Cooler(path,contact,air,card)
        watts=heat("logic",.85)
        t=steady(watts,h,package=r,spread=spread,cooler=top)
        # Compare to the same bare board with no added shadow.
        bare=steady(watts,h,package=r,spread=spread)
        q=t[-1]*h*EXPOSED*air
        assert abs((t[0]-t[-1])*top.conductance()-q)<1e-8
        rows.append([h,r,spread,path,contact,air,card,*np.round([t[0]+45,t[9]+45,q,bare[0]-t[0]],5)])
    table(OUT/"au-path.csv",("h package_K_W spread top_K_W wet fraction_air fraction_card "
                              "logic_C sink_C through_sink_W improvement_C").split(),rows)
    print("Thermal paths",len(rows),flush=True)


if __name__=="__main__":
    limits()
    sweep()
    compare()
