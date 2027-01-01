"""Normal equilibrium on a level floor before any drop."""
import csv
import numpy as np
from . import landing as sim

def run():
    rows=[]
    for family in ("rib","wide"):
        from . import landing_pad
        if family=="wide":landing_pad.select_wide()
        else:landing_pad.select_rib()
        sim.RADIUS=landing_pad.RADIUS
        weight=sim.mass(family)[0]*sim.G/4
        displacements=np.arange(0.,.6,.0001)
        rings=sum(sim.guard(s,0,displacements,family,n=80)[0] for s in sim.PROFILES)
        for p in np.arange(-20,20.01,.25):
            force=sum(sim.roller(p+shift,0,displacements,grid=90)[0] for shift in np.arange(-160,161,40))
            dx=np.interp(weight,rings+force,displacements)
            rows.append(dict(trial=family,phase_deg=p,weight_N=weight,drop_mm=dx,
                 band_load_N=np.interp(dx,displacements,rings),band_clearance_mm=30-sim.RADIUS-dx))
    with (sim.OUT/"rolling.csv").open("w",newline="") as f:
        writer=csv.DictWriter(f,fieldnames=rows[0],lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)
    print(min(rows,key=lambda r:r["band_clearance_mm"]),max(rows,key=lambda r:r["band_clearance_mm"]))

if __name__=="__main__":run()
