"""Matched reruns of the AD programme with AE guard mass and contact geometry."""
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from functools import partial
from design import OUT,table
from saddle_trials import job,untouched,HEADER,PLAN,setup
from saddle_load import simulate,FIELDS


def missions(pool,tag,units,picks,rear="guard",prefix="ae"):
    trials=[]
    if tag=="plan":
        for group,n in PLAN.items():
            u,p=setup("o-trial","narrow" if group=="narrow" else "broad")
            trials.extend(("plan",1.,group,i,u[i],p[i]) for i in range(n))
    else:
        trials.extend((mode,1.,"broad",i,u,picks[i]) for i,u in enumerate(units)
                      for mode in ("fit","stress"))
    samples=[]
    for row,_ in pool.map(partial(job,rear=rear),trials):
        samples.append(row)
        if len(samples)%40==0:
            print(tag,len(samples),Counter(p[35] for p in samples),flush=True)
    table(OUT/(prefix+"-"+tag+".csv"),HEADER,samples)


def cutoff(pool,units,picks,rear="guard",prefix="ae"):
    reactions=[]
    cuts=[]
    work=[(i,u,picks[i]) for i,u in enumerate(units)]
    for r,s in pool.map(partial(simulate,rear=rear),work):
        reactions.append(r)
        cuts.extend([[r[0],*v] for v in s])
        if len(reactions)%40==0:print("cut",len(cuts),sum(x[-1]>=0 for x in cuts),flush=True)
    table(OUT/(prefix+"-reaction.csv"),("seed pass strafe_m code peak_ms wheel overturn_Nmm stop_N "
                            "peak_axle_N peak_shear_N min_moment_Nmm").split(),reactions)
    table(OUT/(prefix+"-cuts.csv"),["seed",*FIELDS[3:]],cuts)


if __name__=="__main__":
    import sys
    units,picks=untouched(write=False)
    with ProcessPoolExecutor(max_workers=12) as pool:
        options=sys.argv[1:]
        params=(("ag_live","ag") if "ag" in options else ("af_live","af-live") if "live" in options else
                ("compact","af") if "compact" in options else ("guard","ae"))
        for tag in [a for a in options if a not in ("compact","live","ag")] or ("new","plan","cut"):
            if tag=="cut":cutoff(pool,units,picks,*params)
            else:missions(pool,tag,units,picks,*params)
