"""Read the verified AE STEP once. Store display meshes in chassis coordinates.
Compact-specific rim halves, inserts and rollers with bearings replace their source
parts at installation in compact_assembly and compact_model.
"""
from hashlib import sha256
import zipfile, json, re
import cadquery as cq
import numpy as np
from deck import ROOT, OUT, FAB

BASE=ROOT/".cache"/"TitanBot-AE.step"
CACHE=ROOT/".cache"/"af-mesh"
WHEELS={"FL","FR","RR","RL"}


def assembly():
    expected=json.loads((OUT/"ae-installed.json").read_bytes())["sha256"]
    if not BASE.exists() or sha256(BASE.read_bytes()).hexdigest()!=expected:
        BASE.parent.mkdir(exist_ok=True,parents=True)
        with zipfile.ZipFile(ROOT/"fabrication/current/TitanBot-AE.zip") as z:
            BASE.write_bytes(z.read(BASE.name))
    assert sha256(BASE.read_bytes()).hexdigest()==expected
    return cq.Assembly.load(str(BASE))


def mesh(item):
    v,t=item.tessellate(.045,.23)
    return np.asarray([q.toTuple() for q in v],dtype="<f4"), np.asarray(t,dtype="<u4")


def cache():
    CACHE.mkdir(exist_ok=True,parents=True)
    index={}
    for i,(item,path,loc,col) in enumerate(assembly()):
        n=path.split("/",1)[1]
        g,key=n.split("/")
        if g in ("Rear","LoopLeads"):continue
        if g=="Harness" and not key.startswith(("W04","W050","RF_")):continue
        if i%100==0:print(i,n,flush=True)
        part=item.moved(loc)
        color=("#"+"".join("%02x"%round(c*255) for c in col.toTuple()[:3])) if col else "#949da4"
        v,t=mesh(part)
        index[n]=dict(i=i,low=v.min(axis=0).round(4).tolist(),high=v.max(axis=0).round(4).tolist(),
                      color=color,position=loc.toTuple()[0],tri=len(t))
        np.savez(CACHE/f"{i}.npz",v=v,t=t)
    (CACHE/"index.json").write_text(json.dumps(index))
    print(len(index),sum(r["tri"] for r in index.values()))


if __name__=="__main__":
    cache()
