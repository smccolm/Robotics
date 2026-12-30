"""Y harness substitution. Keep the fixed side at the loom, withdraw XF with the sled."""
import json
from math import pi
import numpy as np
from scipy.interpolate import CubicSpline
from scipy.spatial import cKDTree

from design import ROOT, OUT, table, save
from wire_grid import sample
from harness_check import measure

LEADS=("W001","W002","W003","W014")
Z=36.0
XF=-19.9
XM=XF+20.1
X=(6.,11.)
CENTRE=sum(X)/2
PACK=LEADS[:2]


def pigtail(x):
    # Straight vertical relief, a 90 degree arc, then straight to the cup.
    t=np.linspace(0,pi/2,65)
    y=-32.
    r=Z-28.7
    path=[[x,y,26.7],*[ [x,y+r*(1-np.cos(a)),28.7+r*np.sin(a)] for a in t],
          [x,XF-2,Z],[x,XF,Z]]
    return np.array(path)


def return_path(i,original):
    x=X[i]
    r=(6.6,8.5)[i]
    p=np.array([[x,XM,Z],*[[x+r*(np.cos(a)-1),XM+2+r*np.sin(a),Z] for a in np.linspace(0,pi/2,65)]])
    # Fitted to the original F1/ground end, with penalties for bend
    # radius, W061, adjacent return, the bridge and the cross-deck run.
    middle=([[-8.667,4.641,36.234],[-16.846,-6.554,33.875],[-19.695,-19.707,34.936],[-27.489,-22.652,34.833]],
            [[-5.336,10.567,33.763],[-16.953,.799,35.594],[-21.479,-9.885,34.988],[-28.29,-14.576,36.876]])[i]
    j=(15,16)[i]
    knots=np.array([p[-1],*middle,original[j]])
    s=np.r_[0,np.cumsum(np.linalg.norm(np.diff(knots,axis=0),axis=1))]
    end=original[j+1]-original[j-1]
    f=CubicSpline(s,knots,bc_type=((1,[-1,0,0]),(1,end/np.linalg.norm(end))))
    return np.vstack([p,f(np.linspace(0,s[-1],450)[1:-1]),original[j:]])


def revision():
    data=json.loads((OUT/"harness.json").read_bytes())
    leads=[]
    for w in data["wires"]:
        if w["name"] not in LEADS: continue
        j=LEADS.index(w["name"])
        old=measure(w)
        points=pigtail(X[j]) if j<2 else return_path(j-2,np.array(w["points"]))
        w["points"]=points.round(6).tolist()
        for field,point,axis in (("start",points[0],[0,0,1] if j<2 else [0,1,0]),("end",points[-1],[0,-1,0])):
            if field=="end" and j>=2:continue
            data["terminals"][w[field]].update(point=point.tolist(),axis=axis)
        length,cut,r,bend=measure(w)
        leads.append([w["name"],w["start"],w["end"],w["awg"],length,cut,r*1000,bend,old[1],(r-old[2])*1000])
    for p in data["parts"]:
        if not p["name"].startswith("XT30 "):continue
        lo,hi=(XF,XF+12.4) if p["name"]=="XT30 pack" else (XF+12.4,XM)
        p["at"]=[CENTRE,(lo+hi)/2,Z]
        p["size"]=[10.2,hi-lo,5.2]
    return data,leads


def distances(data, step=.06):
    allw=data["wires"]+json.loads((OUT/"q-kit.json").read_bytes())["wires"]
    paths={w["name"]:sample(w["points"],step) for w in allw}
    radius={w["name"]:w["width"] for w in allw}
    pairs=[]
    for n in LEADS:
        p=paths[n]
        tree=cKDTree(p)
        for m,b in paths.items():
            if m==n or np.maximum(p.min(0)-b.max(0),b.min(0)-p.max(0)).max()>4:continue
            ds,ind=tree.query(b)
            j=ds.argmin()
            pairs.append((round(float(ds[j])-radius[n]-radius[m]-step,4),n,m,
                          p[ind[j]].round(3).tolist(),b[j].round(3).tolist()))
    return sorted(pairs)


def qualify(data,leads,old):
    from surface_check import index_mesh, collisions
    from series_fit import REMOVED, DEST, gap, box, spacing
    from registered_fit import FILES, surfaces
    from wire_grid import meshes
    def source():
        for n,p,k in surfaces([*FILES[:2],"fabrication/integrated/integration.bin"],True):
            if not n.startswith(REMOVED+("PCA","Driver bond ","TMP102 ")):
                yield n,p,k
        yield from meshes(DEST/"series.bin")
        yield from meshes(ROOT/"fabrication/drain/drain.bin")
    new=[w for w in data["wires"] if w["name"] in LEADS]
    surface=collisions({"wires":new,"parts":data["parts"]},index_mesh(source=source))
    print("Close solids",surface,flush=True)
    assert all(r[4]>.413 for r in surface)
    adjacent=distances(data,.025)
    assert adjacent[0][0]>.4,adjacent[:3]
    assert min(r[7] for r in leads)>6
    # Rigid extrusion of both pack leads, including relief at both ends.
    # Entire moving connector and both tails against the fixed installation
    # at once. Mating pair accounted for separately by their union envelope.
    xf=box((CENTRE,XF+6.2,Z),(10.5,12.9,5.5))
    xf[0,1]-=116
    xm=box((CENTRE,XM-6.85,Z),(10.5,14.2,5.5))
    bundle=box((CENTRE,-25.95,31.35),(7.14,14.24,11.44))
    bundle[0,1]-=116
    pairs=[]
    for label,b in (("plug sweep",xf),("tails sweep",bundle),("socket",xm)):
        for n,v in old.items():
            if n.startswith("fixture XT30"):continue
            pairs.append([label,n,spacing(b,v)])
        for w in data["wires"]+json.loads((OUT/"q-kit.json").read_bytes())["wires"]:
            if w["name"] in PACK:continue
            cord=w["points"][1:] if label=="socket" and w["name"] in LEADS else w["points"]
            path=sample(cord,.05)
            pairs.append([label,w["name"],float(gap(path,b).min())-w["width"]-.025])
    tight=min(pairs,key=lambda r:r[2])
    print("Service clearance",tight,flush=True)
    assert tight[2]>.4, sorted(pairs,key=lambda p:p[2])[:5]
    # Existing equivalent 105 mOhm allowance is at the OLD BAT plane.
    # New wires and a stricter contact allowance are in the only path
    # before either branch. No parallel taps here. Reserve rounding slack.
    delta=sum(r[-1] for r in leads)+2*(1.2-1.)
    ceiling=105-delta
    assert ceiling>=100
    table(DEST/"leads.csv","wire start end awg route_mm cut_mm hot_mohm radius_mm prior_cut_mm change_mohm".split(),leads)
    table(OUT/"y-service.csv","object other lower_mm".split(),sorted(pairs,key=lambda p:p[2])[:16])
    terminals={w[k]:data["terminals"][w[k]] for w in new for k in ("start","end")}
    save("y-leads.json",dict(wires=new,terminals=terminals,
         parts=[p for p in data["parts"] if p["name"].startswith("XT30 ")]))
    return dict(pair=adjacent[0],motion=tight,series_increment_mohm=delta,
              factory_ceiling_mohm=ceiling,contact_pitch_mm=X[1]-X[0],
              closed_mm=round(XM-XF,2),mesh_lower_mm=round(min(float(r[4]) for r in surface)-.01255,5))


def connector():
    """Mating gauges, with 6 mm assumed insertion and no electrical internals."""
    import cadquery as cq
    from mechanics import Assembly
    a=Assembly()
    def shell(width,lo,hi,height):
        return (cq.Workplane("XY").box(width,hi-lo,height)
                .edges("|Y").chamfer(.45).translate((CENTRE,(lo+hi)/2,Z)))
    shoulder=XM-13.7
    end=XF+12.4
    # Envelopes only. The manufacturer's key and socket details must be gauged.
    a.add("XF collar",shell(10.2,XF,shoulder,5.2),(0,0,0),"gear","battery")
    a.add("XF pilot",shell(8.6,shoulder,end,3.6),(0,0,0),"gear","battery")
    a.add("XM collar",shell(10.2,shoulder,XM,5.2).cut(shell(9,shoulder-.5,end+.2,4)),(0,0,0),"gear","battery")
    return a


def fitted(data):
    import cadquery as cq
    from mechanics import export
    from series_fit import DEST,exact,shapes
    a=connector()
    exact(shapes(a))
    export(a,target=DEST/"plug.bin")
    assembly=cq.Assembly(name="Y_source")
    for n,s,loc,*_ in a.items:
        assembly.add(s,loc=loc,name=n.replace(" ","_"),color=cq.Color("#f3ab27"))
    for w in data["wires"]:
        if w["name"] not in LEADS:
            continue
        p=np.array(w["points"])
        # The check uses the scheduled polyline. This separate solid is a
        # smoothed insulation envelope for installation in downstream CAD.
        print("Routing",w["name"],flush=True)
        for i,(start,end) in enumerate((p[:2],p[-2:])):
            v0,v1=cq.Vector(*start),cq.Vector(*end)
            tail=cq.Solid.makeCylinder(w["core"],(v1-v0).Length,v0,v1-v0)
            assembly.add(tail,name=w["name"]+"_tail_"+str(i),color=cq.Color("#b9c4cc"))
        # Uniform chord spacing avoids tiny knots at joins in the arch.
        from scipy.interpolate import interp1d
        path=p[1:-1]
        s=np.r_[0,np.cumsum(np.linalg.norm(np.diff(path,axis=0),axis=1))]
        xyz=interp1d(s,path,axis=0)(np.linspace(0,s[-1],int(s[-1]/.55)+1))
        spine=cq.Edge.makeSplineApprox([cq.Vector(*pt) for pt in xyz],tol=.012,minDeg=2,maxDeg=6)
        cross=cq.Wire.makeCircle(w['width'],spine.startPoint(),spine.tangentAt(0))
        shape=cq.Solid.sweep(cross,[],cq.Wire.assembleEdges([spine]),makeSolid=True,isFrenet=False)
        assert shape.isValid() and len(shape.Solids())==1
        assembly.add(shape,name=w["name"],color=cq.Color(w["color"]))
    assembly.export(str(DEST/"Leads.step"))
