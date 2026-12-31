"""AP · Compare the same controller, pilot and camera over paired RF schedules."""
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from itertools import product
import math

from design import OUT, save, table
from rf_holdout import attempt
from video_study import LINKS, frames, schedule

LINK={r[0]:r for r in LINKS}
CANDIDATES={"AL":None,"20/20":(2,2),"10/50":(1,5),"10/30":(1,3),"10/20":(1,2),"10/10":(1,1)}
HEADER="seed m link busy jitter_ms timing result reason worst_age_ms rejected uplinks".split()


def compare(job):
    seed,m,link,busy,jitter,options,sizes=job
    channel,_,_=schedule(seed,LINK[link],sizes,"capped",period=125,jitter=7)
    for name in options:
        trace={}
        r=attempt((seed,m,busy,1),channel,cadence=CANDIDATES[name],jitter=jitter,diagnostics=trace)
        yield [seed,m,link,busy,jitter,name,r[3],trace["reason"],r[8],r[9],r[11]]


def batch(job):
    return list(compare(job))


def study(name,seeds,conditions,options):
    sizes=frames("q32")
    jobs=[(seed,*scenario,options,sizes) for scenario,seed in product(conditions,seeds)]
    with ProcessPoolExecutor(max_workers=8) as pool:
        rows=[row for group in pool.map(batch,jobs,chunksize=4) for row in group]
    table(OUT/f"ap-{name}.csv",HEADER,rows)
    summary=[]
    for scenario in conditions:
        baseline=None
        for timing in options:
            q=[r for r in rows if tuple(r[1:6])==(*scenario,timing)]
            results=Counter(r[7] for r in q)
            success={r[0] for r in q if r[6]=="held"}
            if baseline is None:baseline=success
            n=len(q)
            z=1.96
            x=len(success)/n
            low=(x+z*z/(2*n)-z*math.sqrt(x*(1-x)/n+z*z/(4*n*n)))/(1+z*z/n)
            summary.append(dict(zip(HEADER[1:6],(*scenario,timing)),n=n,outcomes=dict(results),
                                recovered=len(success-baseline),lost=len(baseline-success),lower=low))
            print(scenario,timing,dict(results),round(low,4),flush=True)
    save(f"ap-{name}.json",summary)


def select():
    study("compare",range(7280000,7280400),[(8,"weak",0.,0)],tuple(CANDIDATES))


def holdout():
    scenarios=[(m,name,0.,0) for m in (5,8) for name in LINK]
    scenarios.extend([(5,"weak",.05,2),(8,"weak",0.,2),(8,"slow",.05,2),
                      (10,"weak",0.,2),(15,"off",0.,2)])
    study("holdout",range(8462000,8462400),scenarios,("AL","10/20"))


if __name__=="__main__":
    select()
    holdout()
