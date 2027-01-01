"""Re-couple refined inner flanges with both contact laws at governing tilts."""
from . import landing as sim
import csv
import numpy as np

def run(family):
    rows=[]
    angles=np.unique(np.r_[np.arange(-90,-9,1.),[-8,-5,-4,-3,-2,-1,-.875,-.75,-.625,-.5,-.25,0,.25,5,8,90]])
    phases=[-20,-19,-18,-17.5,-17,-16.5,-15,-7,0,7,15,17,20]
    for h in (.285,.22,.17):
        for law in (False,True):
            cases=sim.evaluate(angles,phases,family,h=h,nonlinear=law)
            data=sim.response("inside",family,h)
            for case in cases:
                opening=case["inside_N"]*np.interp(max(-case["tilt_deg"],0),data["tilt_deg"],data["opening_N_N"])
                rows.append(dict(family=family,mesh_mm=h,nonlinear=law,preload_lower_N=opening,**case))
            s=sim.summarize(cases)["corner"]
            print(family,h,law,s["inside_MPa"],s["compression"],s["axle_MPa"],flush=True)
    with (sim.OUT/f"{family}-coupled.csv").open("w",newline="") as f:
        writer=csv.DictWriter(f,fieldnames=rows[0],lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)

if __name__=="__main__":
    import sys
    run(sys.argv[1])
