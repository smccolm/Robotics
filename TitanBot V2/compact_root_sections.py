"""Longitudinal sections through a post centre, measured at the outer cylinder."""
import json
from hashlib import sha256
import numpy as np
import cadquery as cq
from deck import OUT, FAB
from wheel_process import HANDS


def sample(hand,side):
    name=("Inner-" if side<0 else "Outer-")+HANDS[hand]
    path=FAB/("Rim-"+name+".step")
    shape=cq.importers.importStep(str(path)).val()
    # Align the support centreline locally at X=0 and face the outer lip right.
    s=shape.rotate((0,0,0),(0,0,1),hand*side*24.38)
    s=s.translate((0,-18.70,-side*11.22)).rotate((0,0,0),(0,1,0),90*side)
    section=s.intersect(cq.Solid.makeBox(13,14,6,(-7,-4,-6)))
    assert section.isValid() and len(section.Solids())==1
    v,t=section.tessellate(.0015,.075)
    v=np.array([p.toTuple() for p in v])
    t=np.array(t)
    plane=(abs(v[t,2]).max(axis=1)<1.e-5)
    assert plane.sum()>0
    # Outer cylinder p-curves at the root include the entire rolled transition.
    wall=next(f for f in shape.Faces() if f.geomType()=="CYLINDER"
              and abs(f._geomAdaptor().Cylinder().Radius()-18.70)<1e-5 and f.Area()>400)
    z=side*np.array([p.z for e in wall.Edges() if e.geomType()=="BSPLINE" for p in e.positions(np.linspace(0,1,181))])
    clearance=15.31-(.80 if side>0 else .74)-z.max()
    assert clearance>.05,clearance
    print(name,"min land",round(clearance,4),flush=True)
    return dict(file=path.name,sha=sha256(path.read_bytes()).hexdigest(),land=round(float(clearance),4),
                v=v.round(6).ravel().tolist(),t=np.concatenate([t[~plane],t[plane]]).ravel().tolist(),face=int(3*(~plane).sum()))


if __name__=="__main__":
    data={("FL" if hand<0 else "FR")+("/inner" if side<0 else "/outer"):sample(hand,side)
          for hand in HANDS for side in [-1,1]}
    (OUT/"compact-sections.json").write_text(json.dumps(data,separators=(",",":"))+"\n")
