"""Z01 and Z02 installed on Y. Coordinates are global, in mm."""
import hashlib
import json
import cadquery as cq
import numpy as np
from scipy.interpolate import CubicSpline
from scipy.spatial import cKDTree

from design import ROOT, OUT, table
import mechanics as m
from harness_check import measure, components
from registered_fit import surfaces, FILES
from series_fit import REMOVED, spacing, limits, gap, box
from series_leads import revision as series
from surface_check import index_mesh, collisions
from wire_grid import sample, meshes

DEST = ROOT/"fabrication/loop"
CHANGES = ("W087","W118")
REPLACE = ("Permit PCB ", "Permit loom ", "Permit lead ", "Permit R", "Permit C1 ", "AHCT00 ")
KNOTS = {
    "W087": [[-136,26,46.5],[-119,26,61],[-105,26,64.4],[-80,25.6,65],[-56,25.6,65],[-39,25.6,67],[-24,20,67],[-7,14.55,67],[14,14.55,67],[35,14.55,67],[44,16,67],[49,19,65.5]],
    "W118": [[-4.6,26.5,81.5],[3,25,86],[17,21,88],[33,14,86],[46,3,82],[56,-3,78],[63,-4,72.8],[68,-3,71.7],[73.4,-2.54,71.7],[76.45,-2.54,70.5]],
}


def revision():
    d,_ = series()
    t=d["terminals"]
    # Keep the legacy CUT.V33 terminal ID for the fixture interface only.
    # BUS6.4 now remains insulated and unused. No connection of J7 to V33.
    t["CUT.V33"]["net"]="LOOP"
    t["PCA.LOOP"]=dict(net="LOOP", point=[50.35,20.415,59.57], axis=[0,0,1], exit=2.,origin="Z01")
    t["PER.J1.7"]=dict(net="RUN_OK", point=[77.61,-2.54,65.55], axis=[0,0,1], exit=2.,origin="Z02")
    d["bonds"].append(["PER.J1.6","PER.J1.7"])
    for w in d["wires"]:
        n=w["name"]
        if n not in KNOTS:
            continue
        if n=="W087":
            w.update(net="LOOP",end="PCA.LOOP",group="control",color="#f1ae3e")
        else:
            w.update(end="PER.J1.7")
        start,end=[np.array(t[w[k]]["point"]) for k in ("start","end")]
        u,v=[np.array(t[w[k]]["axis"]) for k in ("start","end")]
        p=np.vstack((start+u*2,KNOTS[n],end+v*2))
        s=np.r_[0,np.linalg.norm(np.diff(p,axis=0),axis=1).cumsum()]
        spline=CubicSpline(s,p,bc_type=((1,u),(1,-v)))
        w["points"]=np.vstack((start,spline(np.linspace(0,s[-1],int(s[-1]/.18)+1)),end)).round(6).tolist()
    return d


def continuity(d):
    wires={w["name"]:w for w in d["wires"]}
    rows=[]
    for closed in (False, True):
        for skip in (None,"W087","W119","W120","W118"):
            c=components(d,wires,cut=closed,skip=skip)
            assert c["PCA.LOOP"]!=c["J2.1"]
            run=c["PCA.LOOP"]==c["PER.J1.6"]
            cpu=c["PCA.LOOP"]==c["J4.9"]
            assert cpu==(closed and not skip)
            assert run==(closed and skip in (None,"W118"))
            rows.append([int(closed),skip or "none",int(run),int(cpu)])
    return rows


def populated():
    a=m.Assembly()
    m.permit_board(a,feedback=True)
    # Keep the common pillars and screws in the base assembly.
    a.items=[row for row in a.items if row[0].startswith(REPLACE+("AHCT132 ", "Return "))]
    fixed=m.Assembly()
    fixed.items=[(name,s.moved(loc),cq.Location(),*other) for name,s,loc,*other in a.items]
    from window_install import inspect
    assert not inspect(fixed)
    product=cq.Assembly(name="TB_Z02")
    for name,s,loc,finish,*_ in a.items:
        product.add(s,loc=loc,name=name.replace(" ","_"),color=cq.Color(m.C[finish]))
    m.export(a,target=DEST/"return.bin")
    return product


def export(model,name):
    path=DEST/(name+".step")
    model.export(str(path))
    path.write_bytes(b"".join(line.rstrip()+b"\n" for line in path.read_bytes().splitlines()))
    shape=cq.importers.importStep(str(path)).val()
    assert shape.isValid()
    return len(shape.Solids())


def assembly():
    for n,p,k in surfaces([*FILES[:2],"fabrication/integrated/integration.bin"],True):
        if not n.startswith(REMOVED+REPLACE+("PCA","Driver bond ","TMP102 ")):
            yield n,p,k
    yield from meshes(ROOT/"fabrication/series/series.bin")
    yield from meshes(DEST/"loop.bin")
    yield from meshes(DEST/"return.bin")


def wire_step(new):
    model=cq.Assembly(name="Z_return")
    for w in new:
        p=np.array(w["points"])
        for j,(u,v) in enumerate((p[:2],p[-2:])):
            u,v=cq.Vector(*u),cq.Vector(*v)
            lead=cq.Solid.makeCylinder(w["core"],(v-u).Length,u,v-u)
            model.add(lead,name=w["name"]+"_tail_"+str(j),color=cq.Color("#b9c4cc"))
        body=sample(p[1:-1],.45)
        edge=cq.Edge.makeSplineApprox([cq.Vector(*v) for v in body],tol=.01,minDeg=2,maxDeg=6)
        circle=cq.Wire.makeCircle(w["width"],edge.startPoint(),edge.tangentAt(0))
        jacket=cq.Solid.sweep(circle,[],cq.Wire.assembleEdges([edge]),makeSolid=True,isFrenet=False)
        assert jacket.isValid()
        model.add(jacket,name=w["name"],color=cq.Color(w["color"]))
    assert export(model,"ReturnLeads")==6


def run():
    d=revision()
    kit=json.loads((OUT/"q-kit.json").read_bytes())
    cables=d["wires"]+kit["wires"]
    new=[w for w in cables if w["name"] in CHANGES]
    assert len(new)==2
    table(OUT/"z-loop.csv","closed open_wire permit_high gpio_high".split(),continuity(d))
    cuts=[[w["name"],w["start"],w["end"],w["awg"],*measure(w)] for w in new]
    table(DEST/"leads.csv","wire start end awg path_mm cut_mm hot_ohm radius_mm".split(),cuts)
    terminals={w[k]:d["terminals"][w[k]] for w in new for k in ("start","end")}
    data=dict(wires=new,terminals=terminals)
    (OUT/"z-leads.json").write_text(json.dumps(data,indent=2)+"\n",encoding="utf8",newline="\n")
    assert export(populated(),"Return")==42
    wire_step(new)
    paths={w["name"]:sample(w["points"],.025) for w in cables}
    gaps=[]
    for w in new:
        tree=cKDTree(paths[w["name"]])
        for v in cables:
            if w==v:
                continue
            dist=tree.query(paths[v["name"]],distance_upper_bound=5)[0].min()
            if np.isfinite(dist):
                gaps.append([w["name"],v["name"],float(dist)-.025-w["width"]-v["width"]])
    gaps.sort(key=lambda x:x[2])
    table(OUT/"z-wire.csv",["lead","other","lower_mm"],gaps)
    print("Minimum pair",gaps[0],flush=True)
    assert gaps[0][2]>.4 and min(c[-1] for c in cuts)>3
    # Intersections with the top-side sleeve absent from the old Permit.
    tail=next(limits(p) for n,p,k in meshes(DEST/"return.bin") if n=="Return sleeve 1")
    nearest=min((float(gap(paths[w["name"]],tail).min())-w["width"]-.01255,w["name"])
                for w in cables if w["name"]!="W118")
    assert nearest[0]>.4,nearest
    # Bound the Y22 removal passage including coupler and lead bundle.
    sweep=box((0,-58,20),(60,191,41))
    slide=min(float(gap(paths[w["name"]],sweep).min())-w["width"]-.01255 for w in new)
    assert slide>.4
    close=collisions({"wires":new,"parts":d["parts"]+kit["parts"]},index_mesh(source=assembly))
    print("Nearest surfaces under 1 mm",close,flush=True)
    assert all(r[4]>.413 for r in close)
    artifacts=[DEST/x for x in ("Return.step","ReturnLeads.step","return.bin")]
    artifacts.extend([OUT/"z-leads.json",ROOT/"electronics/return/Return.kicad_pcb"])
    info=dict(pair=gaps[0],sleeve=nearest,slide_mm=slide,
              mesh_lower_mm=min([float(r[4]) for r in close]+[1.])-.01255,
              sha256={p.relative_to(ROOT).as_posix():hashlib.sha256(p.read_bytes()).hexdigest() for p in artifacts})
    from design import save
    save("z-route.json",info)


if __name__=="__main__":
    run()
