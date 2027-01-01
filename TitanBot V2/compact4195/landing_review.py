"""Use independent refinements and fault gates before any drop release."""
import csv
import json
import numpy as np
from . import landing as sim
from .landing_cad import OUT
from .landing_journal import Bearing

def refine(family="back"):
    # Keep the heavy station, the transition, transfer to the opposite cheek
    # and the two pure side cases. Refine both numerical and physical inputs.
    rows=[]
    for name,extra in (
        ("nominal",{}),("half time and stroke",dict(dx=.005,dt=.001)),
        ("denser surface",dict(grid=50)),("middle flange mesh",dict(h=.38)),
        ("softer band",dict(pad=.8*sim.PAD)),("stiffer band",dict(pad=1.2*sim.PAD)),
        ("stiffer tyre",dict(tread=1.2*sim.drop.TREAD)),("stiffer station",dict(mount=360.))):
        result=sim.evaluate([-90,-80,-28,-2,-1,-.875,-.75,-.625,-.5,-.25,0,.625,3,30,90],
            [-20,-19.25,-18,-17.75,-17.5,-17.25,-17,-16.75,-15,-5,0,5,17,20],family,**extra)
        rows.extend(dict(trial=name,**r) for r in result)
        print(name,sim.summarize(result)["corner"]["axle_MPa"],flush=True)
    with (OUT/(family+"-refine.csv")).open("w",newline="") as f:
        w=csv.DictWriter(f,fieldnames=rows[0],lineterminator="\n")
        w.writeheader()
        w.writerows(rows)
    beam=[]
    for n in [47,93,185,369]:
        for k in [50000.,100000.,200000.]:
            pair=Bearing(n,k)
            for forces in ([100,1100],[1100,100],[550,550]):
                beam.append(dict(nodes=n,k=k,inside_N=forces[0],outside_N=forces[1],**pair.solve(forces)))
    with (OUT/"journal.csv").open("w",newline="") as f:
        w=csv.DictWriter(f,fieldnames=beam[0],lineterminator="\n")
        w.writeheader()
        w.writerows(beam)

if __name__=="__main__":refine()
