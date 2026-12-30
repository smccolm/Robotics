"""AD. A second independent fixture reading after seating, before the motion test."""
from concurrent.futures import ProcessPoolExecutor
import numpy as np
from buffered import drive
from design import OUT,table
from mounted_report import rows
from saddle import Level,STEP,SHAFT,SIGNS,grade,fit
from saddle_trials import untouched,job,HEADER

FIELDS="pass strafe_m overlap_ms stand_gap_mm peak_N".split()
CHECK="source seed code residual_mm gauge_mm correction final_code type".split()
KEYS=CHECK+[p+k for p in ("before_","after_") for k in FIELDS]


def adjust(wheels,seed,source):
    # Same primary fit as ad-new. Independently gauge the installed assembly.
    stress=source=="stress"
    seat=.020 if stress else .008
    current,_,ok=fit(wheels,seed,error=.025 if stress else .010,settle=seat)
    assert ok
    true=np.array([30-SHAFT+w.dr for w in wheels])-current.offsets
    read=true+np.random.default_rng(seed+35791).uniform(-.010,.010,4)
    change=grade(read)
    code=current.code+change
    meta=[source,seed,current.code,true@SIGNS/4,read@SIGNS/4,change,code]
    if not change or abs(code)>4:
        return meta,[]
    systematic=np.asarray(current.offsets)-STEP*current.code*np.array(SIGNS)
    fresh=np.random.default_rng(seed+35792).uniform(-seat,seat,4)
    return meta,[(key,Level(code,tuple(STEP*code*np.array(SIGNS)+err)))
                 for key,err in (("fixed",systematic),("reseat",fresh))]


def rerun(args):
    i,unit,pick,initial=args
    seed=unit[0]
    source=initial["variant"]
    meta,choices=adjust(drive(seed,"o-trial").wheels,seed,source)
    assert int(float(initial["code"]))==meta[2]
    before=[initial[k] for k in FIELDS]
    if not choices:
        assert meta[-2]==0,("out of range",meta)
        return [meta+["unchanged"]+before+before]
    data=[]
    for name,level in choices:
        row,_=job((source,1.,"broad",i,unit,pick),installed=level)
        record=dict(zip(HEADER,row,strict=True))
        assert record["seed"]==seed and record["code"]==meta[-1]
        data.append(meta+[name]+before+[record[k] for k in FIELDS])
    return data


def run():
    units,picks=untouched()
    original=rows("ad-new")
    tasks=[]
    for i,(u,pick) in enumerate(zip(units,picks,strict=True)):
        for r in original[2*i:2*i+2]:
            assert int(r["seed"])==u[0]
            tasks.append((i,u,pick,r))
    assert len(tasks)==640
    records=[]
    with ProcessPoolExecutor(max_workers=12) as pool:
        for i,block in enumerate(pool.map(rerun,tasks)):
            records.extend(block)
            if i%60==59:print(i+1,len(records),flush=True)
    table(OUT/"ad-recheck.csv",KEYS,records)
    summarize()


def summarize():
    records=rows("ad-recheck")
    out=[]
    for source in ("fit","stress"):
        subset=[r for r in records if r["source"]==source]
        for rule in ("original","half","guard"):
            for variant in (("unchanged",) if rule=="original" else ("fixed","reseat")):
                by_seed={}
                count=0
                for r in subset:
                    edit=rule!="original" and int(r["correction"])!=0 and (
                        rule=="half" or abs(float(r["gauge_mm"]))>.020)
                    if edit and r["type"]!=variant:continue
                    if r["seed"] in by_seed:
                        assert not edit
                        continue
                    count+=int(edit)
                    by_seed[r["seed"]]=[float(r[("after_" if edit else "before_")+k]) for k in FIELDS]
                assert len(by_seed)==320
                passes,travel,time,gap,peak=np.array(list(by_seed.values())).T
                out.append([source,rule,variant,count,int(passes.sum()),travel.min(),
                            time.min(),time.mean(),sum(time==0),gap.min(),peak.max()])
                print(source,rule,variant,count,passes.sum(),time.min(),time.mean(),flush=True)
    table(OUT/"ad-gauge.csv",("source rule type changed pass min_strafe_m min_four_ms "
                              "mean_four_ms zero_four stand_mm peak_N").split(),out)


if __name__=="__main__":
    run()
