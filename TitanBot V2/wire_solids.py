"""Narrow phase of the full length Compact harness check on the installed STEP."""
from hashlib import sha256
import json
import numpy as np

from compact_audit import installed,route_hash,OUT,read
from deck import table,save


def compare(shapes,wires,verbose=False,factory=("W001","W002")):
    bounds=[]
    for s in shapes.values():
        b=s.BoundingBox()
        bounds.append([[b.xmin,b.ymin,b.zmin],[b.xmax,b.ymax,b.zmax]])
    lo,hi=np.array(bounds).transpose(1,0,2)
    keys=list(shapes)
    names={"Leads/"+n:n for n in wires}
    names.update({"PackLeads/"+n:n for n in factory})
    visited=set()
    rows=[]
    invalid=[]
    for name,wire in names.items():
        i=keys.index(name)
        candidates=np.nonzero(((hi>=lo[i]-.0001)&(lo<=hi[i]+.0001)).all(axis=1))[0]
        if verbose:print(name,len(candidates)-1,flush=True)
        for j in candidates:
            other=keys[j]
            if i==j or other in visited:continue
            a,b=shapes[name],shapes[other]
            d=a.distance(b)
            if not np.isfinite(d):raise ValueError((name,other))
            common=0.
            if d<=1.e-5:
                common=abs(a.intersect(b).Volume())
            # Only the same probe bead or its own factory core may contain jacket.
            if other in names:
                limit=0.
            elif wire.startswith("W00") and other in {name+"_tail_0",name+"_tail_1"}:
                limit=.01
            elif wire in wires and wires[wire]["group"]=="NTC" and other==wires[wire]["from_parts"][0]:
                limit=.005
            else:limit=1.e-5
            row=[wire,other,round(d,7),round(common,8),limit]
            rows.append(row)
            if not np.isfinite(common) or common>limit or (other in names and d<=1.e-6):
                print("Overlap",row,flush=True)
                invalid.append(row)
        visited.add(name)
    return rows,invalid


def summary(audit,items):
    """Bind the narrow-phase ledger to the STEP and route revisions."""
    from collections import Counter
    path=OUT/"ba-solids.csv"
    rows=read(path)
    counts=Counter()
    names={("PackLeads/" if k in ("W001","W002") else "Leads/")+k:k for k in audit["wires"]}
    pairs=set()
    for r in rows:
        wire=r["lead"]
        other=r["other"]
        assert float(r["common_mm3"])<=float(r["limit_mm3"])
        if float(r["gap_mm"])==0:
            info=audit["wires"][wire]
            allowed=set(info["from_parts"]+info["to_parts"])
            if wire in {f"W0{i}" for i in range(42,51)}:allowed.add("AZ_"+wire+"_sleeve")
            if wire in ("CAM1","CAM2"):allowed.add("AM_relief_"+info["net"])
            assert other in allowed,(wire,other)
        counts[wire]+=1
        if other in names:
            second=names[other]
            counts[second]+=1
            pair=tuple(sorted([wire,second]))
            assert wire!=second and pair not in pairs
            assert float(r["gap_mm"])>0,pair
            pairs.add(pair)
    assert set(counts)==set(audit["wires"])
    n=len(counts)
    return dict(step=audit["step"],source=audit["source"],pairs=n*(items-n)+n*(n-1)//2,
                measured=len(rows),lead_pairs=len(pairs),counts=dict(counts),
                csv=sha256(path.read_bytes().replace(b"\r\n",b"\n")).hexdigest())


def run(fitted=None):
    record,shapes=fitted or installed()
    audit=json.loads((OUT/"az-check.json").read_bytes())
    assert record["step"]==audit["step"] and route_hash()==audit["source"]
    runs={n:w for n,w in audit["wires"].items() if n not in ("W001","W002")}
    rows,faults=compare(shapes,runs,True)
    table(OUT/"ba-solids.csv","lead other gap_mm common_mm3 limit_mm3".split(),rows)
    assert not faults,faults
    save("ba-solids.json",summary(audit,record["items"]))
    print("Full solid sweeps",len(rows),flush=True)


def complete():
    # Validate one import of the actual installed STEP for all studies.
    import compact_audit
    import power_fit
    import wire_spacing
    import host_access
    fitted=installed()
    compact_audit.run(fitted)
    power_fit.run(fitted)
    run(fitted)
    host_access.run(fitted)
    wire_spacing.run(fitted)


if __name__=="__main__":
    import sys
    if "--all" in sys.argv:complete()
    else:run()
