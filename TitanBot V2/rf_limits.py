"""Evaluate delayed feedback using the same offered traffic and fixed 160 ms cutoff."""
from concurrent.futures import ProcessPoolExecutor
from rf_return import channel,run
from design import OUT,table


def trial(job):
    seed,load=job
    s=channel(seed,5,2,load)
    return [[load,seed,age,*run(s,20,age)] for age in (80,100,120)]


if __name__=="__main__":
    with ProcessPoolExecutor(max_workers=6) as pool:
        rows=[r for group in pool.map(trial,[(k,b) for b in (.05,.10) for k in range(2460000,2460320)],
                                      chunksize=8) for r in group]
    table(OUT/"al-limits.csv","busy seed admission_ms result elapsed_ms max_age_ms rejected".split(),rows)
    for load in (.05,.10):
        for age in (80,100,120):
            print(load,age,sum(r[0]==load and r[2]==age and r[3]=="held" for r in rows))
