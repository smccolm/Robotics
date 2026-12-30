"""AC compare sign of lateral trim and brake duration at fixed limits."""
from concurrent.futures import ProcessPoolExecutor
from design import OUT,table
from validation import setup
from support_foot import AB
from verified_trials import evaluate

CHOICES=[(0.,80),(0.,50),(-.035,80),(.035,80),(-.065,80),(.065,80),
         (-.035,50),(.035,50),(0.,110),(-.035,110)]
SEEDS=(288,132,93,10,13,147,249,90,163,294)

def check(job):
    settings,group,i,u,pick=job
    row,_=evaluate((group,i,u,pick),"edge",foot=AB,rear=settings)
    return [*settings,group,u[0],*row[5:8],row[25],row[33],row[34]]


if __name__=="__main__":
    u,p=setup("o-trial","broad")
    jobs=[(s,g,i,u[i],p[i]) for i,g in
          [(i,"broad") for i in SEEDS]+[(10,"slow"),(13,"fast"),(13,"slow")] for s in CHOICES]
    with ProcessPoolExecutor(max_workers=10) as pool:
        rows=[]
        for row in pool.map(check,jobs):
            rows.append(row)
            print(row,flush=True)
    table(OUT/"ac-trim.csv","bias brake_ms group seed forward_m strafe_m turn_rad peak_pack_A pass failures".split(),rows)
