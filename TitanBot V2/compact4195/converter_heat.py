"""Compare identical peak and cyclic workloads on the two actual AG stackups."""
from power_review import *
import ag_heat as heat
import ag_plant as plant
import numpy as np
from pathlib import Path
from tempfile import TemporaryDirectory

def run():
    base=plant.DATA
    rows=[]
    with TemporaryDirectory() as folder:
        try:
            plant.DATA=Path(folder)/"models.json"
            for diameter in (.50,.72):
                models={}
                for key,src in [("heavy",heat.path("S")),("common",HERE/"boards/AG01/AG01.kicad_pcb")]:
                    mesh=heat.grid(src,.2,diameter=diameter,standard=key=="common")
                    models[key],_=heat.reduce(mesh)
                models["dual"]=models["bonded"]=models["common"]
                put(plant.DATA,json.dumps(dict(models=models)))
                plant.reduced.cache_clear()
                plant.system.cache_clear()
                plant.transition.cache_clear()
                for key,h,eff,ambient,package in itertools.product(models,(20,40,80),(.85,.90,.93),(25,35,45),(6.,12.,24.)):
                    cooling=plant.Cooler(dual=key in ("dual","bonded"),interface=4. if key=="bonded" else 3.2/.18)
                    plant_pair=plant.Pair(ambient,key,package,cooler=cooling)
                    q=1/eff-1
                    peak=np.array([1.64*max(LOGIC)*q,3.04*max(SERVO)*q,.35*2*5.2*(1/.85-1)])
                    hold=ambient+plant.steady(peak,h,key,package,cooler=cooling)
                    idle=np.array([.944*5.02*q,0.,0.])
                    temp=[]
                    for second in range(120):
                        temp.append(plant_pair.advance(peak if second%5==0 else idle,h,dt=1.))
                    high=np.max(temp,axis=0)
                    rows.append(dict(layout=key,link_mm=diameter,h=h,eff=eff,ambient=ambient,package_K_W=package,
                        logic_C=round(high[0],3),servo_C=round(high[1],3),probes_C=round(max(high[5:9]),3),
                        cyclic_ok=int(max(high[:2])<125 and max(high[5:9])<62),
                        steady_ok=int(max(hold[:2])<125 and max(hold[5:9])<62)))
        finally:
            plant.DATA=base
            for f in (plant.reduced,plant.system,plant.transition):f.cache_clear()
    write('converters.csv',rows)
    for k in models:
        s=[x for x in rows if x["layout"]==k]
        print(k,len(s),sum(x["cyclic_ok"] for x in s),sum(x["steady_ok"] for x in s))

if __name__=="__main__":
    run()
