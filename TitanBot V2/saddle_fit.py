"""Installed AD clearances using independent envelopes and OEM surfaces."""
import cadquery as cq
import numpy as np
import json
from shapely import Polygon,points,distance,box
from loop_fit import revision
from wire_grid import meshes,sample
from design import ROOT,OUT,table
from saddle_cad import cap,foot,motor,pads,DEST
from saddle import STEP,ORDER

PITCH=.05

def outline(wire):
    # Lines exact. For these circular arcs the maximum chord length is
    # .05 mm at radii >=.5 mm. Allow .001 mm for each chord.
    pieces=[[v.toTuple()[:2] for v in edge.sample(2 if edge.geomType()=="LINE" else 1+int(np.ceil(edge.Length()/.05)))[0]]
            for edge in wire]
    path=pieces.pop()
    while pieces:
        dist,k,rev=min((np.linalg.norm(np.subtract(path[-1],p[end])),i,end)
                       for i,p in enumerate(pieces) for end in (0,-1))
        assert dist<1e-5
        p=pieces.pop(k)
        if rev:p.reverse()
        path.extend(p[1:])
    assert np.linalg.norm(np.subtract(path[-1],path[0]))<1e-5
    poly=Polygon(path)
    assert poly.is_valid
    return poly


def envelopes():
    body=cap(0)
    # The largest flat underside is the full outside contour.
    faces=body.faces("-Z").vals()
    face=max(faces,key=lambda f:f.Area())
    assert abs(face.Center().z-27)<.0001
    upper=outline(face.outerWire())
    # Keep pad pockets and screw holes solid in the envelope. The central
    # through window between ties is available to the rear motor pair.
    window=outline(max(face.innerWires(),key=lambda w:w.Length()))
    assert window.area>200
    yield "bridge",upper.difference(window),27,30
    yield "rib",box(54,-9,80,9),30,31.10
    yield "lands",box(55,-9,83,9),26.23,27
    yield "shoe",outline(foot(4).faces(">Z").val().outerWire()),3,4.07


def jacket():
    routes=revision()["wires"]+json.loads((OUT/"q-kit.json").read_bytes())["wires"]
    solids=list(envelopes())
    rows=[]
    for w in routes:
        p=sample(w["points"],PITCH)
        x,y,z=np.abs(p).T
        xy=points(x,y-25.5)
        choices=[]
        for name,poly,low,high in solids:
            dz=np.maximum(np.maximum(low-z,z-high),0)
            dist=np.hypot(distance(poly,xy),dz)
            idx=dist.argmin()
            # A tapered adaptation to a moving motor endpoint can shift
            # each point by no more than .120 mm over the screened range.
            motion=.120 if w["end"].split(".")[0] in ORDER else 0
            margin=dist[idx]-w["width"]-PITCH/2-.001-motion
            choices.append((margin,name,*p[idx]))
        rows.append([w["name"],*min(choices)])
    rows.sort(key=lambda row:row[1])
    table(OUT/"ad-jackets.csv","wire lower_mm nearest x_mm y_mm z_mm".split(),rows)
    print("jackets",len(rows),rows[:3],flush=True)
    assert rows[0][1]>.4


def static():
    parts=list(envelopes())
    rows=[]
    for n,p,meta in meshes(ROOT/"exports/assembly.bin"):
        if n.startswith(("TT tie ","Shim ","Clamp pad ","TT housing ","TT shaft ","TT motor ",
                         "TT end cap ","TT terminal ","Keel ","Saddle pillar24 ")):
            continue
        x,y,z=p.T
        if (n.startswith("M3x8 ") and abs(meta["pos"][0]) in (73,96)
                                and abs(meta["pos"][1]) in (11,40)):
            continue
        lo,hi=(p.min(axis=0),p.max(axis=0))
        for u in (-1,1):
            for v in (-1,1):
                poly=box((x*u).min(),(y*v).min()-25.5,(x*u).max(),(y*v).max()-25.5)
                if poly.distance(box(54,-18,99.5,18))>5:continue
                for region,outline,low,high in parts:
                    gap=np.hypot(poly.distance(outline),max(0,low-hi[2],lo[2]-high))-.001
                    rows.append([gap,n,region,u,v])
    rows.sort()
    table(OUT/"ad-adjacent.csv","lower_mm part region xsign ysign".split(),rows)
    print("neighbors",rows[:6],flush=True)
    assert rows[0][0]>.1


if __name__=="__main__":
    static()
    jacket()
