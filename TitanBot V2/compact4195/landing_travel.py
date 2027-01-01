"""Locate hard interference during a prescribed inward translation.
Fixed vertices from the installed assembly, inside the exact steel or band.
Check only the axisymmetric regions for independence of roller phase.
"""
import json
import numpy as np
from .landing_fit import read, classify, solids
from .landing_cad import OUT, load

def sweep():
    parts=read("af-model")["parts"]
    labels={n:k for k,v in classify(parts).items() for n in v}
    fixed=[p for p in parts if not labels[p[0]].endswith((".wheel",".retainer")) and
           max(abs(p[5][1]),abs(p[5][1]+65535*p[6][1]))>36]
    vertices=list(solids(fixed))
    rings={n:load(n) for n in ("L31","L33")}
    result={}
    for station in ("FL","FR","RL","RR"):
        sx,sy=[1 if i in 'FL' else -1 for i in station]
        candidates=[]
        for name,v,_ in vertices:
            r=np.hypot(v[:,0]-sx*60.4,v[:,2]-(15.1 if sx*sy==1 else 15.2))
            z=sy*v[:,1]-62
            valid=(r>18.1)&(r<29.86)&(z>-23.5)&(z<-16.1)
            if not valid.any():continue
            # Earliest possible axial contact with each surface.
            depth=-z-np.select([r<21.2,r<24.7],[17.3,17.76],default=18.48)
            for i in np.flatnonzero(valid):
                candidates.append((float(depth[i]),float(r[i]),float(z[i]),name,v[i].tolist()))
        candidates.sort()
        for shift in np.arange(.0,4.8,.05):
            for d,r,z,name,point in candidates:
                if d>shift:break
                local=z+shift
                if local>-16.09:continue
                for key,part in rings.items():
                    if key=="L33" and r<24.7:continue
                    if key=="L31" and -local>17.76:continue
                    if all(part.isInside((r,0.,local+dz),1.e-6) for dz in (0.,-.01,.01)):
                        result[station]=dict(inward_mm=round(float(shift),3),component=name,
                           vertex_mm=point,hit=key,r_mm=r,local_z_mm=float(local))
                        break
                if station in result:break
            if station in result:break
    (OUT/"travel.json").write_text(json.dumps(result,indent=2)+"\n")
    print(result)
    return result

if __name__=="__main__":sweep()
