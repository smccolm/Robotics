"""Allow 60 g at the rear with both toggles, hardware and stiffener.
Leave the rest of the mass unchanged to isolate the rear module effect.
"""
from xml.etree.ElementTree import SubElement as add
from rear_mount import AXLE

MASS=.060
COM=(-141.,0.,55.)


def attach(chassis,vec):
    body=add(chassis,"body",name="AF_controls",pos=vec(0,0,-AXLE*.001))
    size=(.030,.086,.038)
    inertia=[MASS*sum(v*v for j,v in enumerate(size) if i!=j)/12 for i in range(3)]
    add(body,"inertial",mass=str(MASS),pos=vec(*(v*.001 for v in COM)),diaginertia=vec(*inertia))
    for name,center,full in (("extension",(-142.5,0,43),(21,86,6)),("canopy",(-142,0,61.5),(20,78,31))):
        add(body,"geom",type="box",name="AF_"+name,pos=vec(*(x*.001 for x in center)),
            size=vec(*(x*.0005 for x in full)))

def motor_resistance():
    from csv import DictReader
    from design import OUT
    from rig import base
    with (OUT/"af-copper.csv").open() as f:
        paths=list(DictReader(f))
    ohms=[]
    for w in base.WHEELS:
        pair=[float(p["mOhm_at70"]) for p in paths if p["net"].startswith(w+"_OUT")]
        assert len(pair)==2
        ohms.append(sum(pair)/1000)
    return ohms


if __name__=="__main__":
    from saddle_trials import untouched,HEADER,job
    from functools import partial
    from concurrent.futures import ProcessPoolExecutor
    from design import OUT,table
    u,p=untouched(write=False)
    print("Additional motor ohms",motor_resistance(),flush=True)
    # Stratify across the same untouched lots as the nominal and stress runs.
    trials=[(mode,1.,"broad",i,u[i],p[i]) for i in range(0,len(u),5) for mode in ("fit","stress")]
    with ProcessPoolExecutor(max_workers=10) as pool:
        rows=[x for x,_ in pool.map(partial(job,rear="af_copper"),trials)]
    table(OUT/"af-resistive.csv",HEADER,rows)
