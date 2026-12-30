"""Y bay. Compare a continuous 3S withdrawal envelope to installed CAD and wires."""
from pathlib import Path
import hashlib
import json
import numpy as np
import cadquery as cq

from design import ROOT, OUT, table, save
from mechanics import Assembly, slab, export, C
from registered_fit import surfaces, FILES
from window_fit import box, limits
from wire_grid import meshes, sample
from thread import thread, screw

DEST = ROOT/"fabrication/series"
KEEL = ROOT/"fabrication/parts/D001_Keel.step"
HOLES = [(x,y) for x in (-36,36) for y in (-22,22)]
REMOVED = ("Pack 2S ", "Slide guide ", "End cushion ", "Foam ", "Sled ", "Keel ")
MOVE = ("Y11 ", "Y13 ", "Y14 ", "Y16 ", "Y22 ")
COLORS = dict(C, shell="#2e586e", wrap="#de673c", film="#3b4854", skid="#d4b776",
              pcm="#1b835d", rubber="#27313d")


def assembly():
    a=Assembly()
    def part(label,shape,point,finish,layer="battery"):
        assert shape.val().isValid() and len(shape.solids().vals())==1, label
        a.add(label,shape,point,finish,layer)

    keel = cq.importers.importStep(str(KEEL))
    for x,y in HOLES:
        keel=keel.cut(cq.Workplane("XY").circle(1.8).extrude(5).translate((x,y,-1)))
    part("Y01 Keel",keel,(0,0,0),"plate","frame")
    guide=slab(2.2,56,26.7).translate((31.1,0,3))
    guide=guide.union(slab(6.7,56,1.7).translate((28.85,0,28)))
    # The two ears clear the centre fork support. One reversible part,
    # through-tapped from below with a full extra turn at each end.
    for y in (-22,22):
        guide=guide.union(slab(8,10,6,r=1).translate((36,y,3)))
        tap=thread(7, True).rotate((0,0,0),(1,0,0),180).translate((36,y,9.5))
        guide=guide.cut(tap, clean=False)
    assert guide.val().isValid() and len(guide.solids().vals())==1
    # Keep the solid in its local unrotated manufacturing datum.
    for angle in (0,180):
        a.add("Y12 Guide",guide,(0,0,0),"alloy","battery",((0,0,1),angle))
    for x,y in HOLES:
        a.add("Y06 M3x8",screw(8),(x,y,8),"screw","fasteners",((1,0,0) if x>0 else (0,1,0),180))

    part("Y11 Skid",slab(59,75,1.2,r=1),(0,0,3),"skid")
    part("Y22 Factory pack",slab(58,70,22.5,r=1),(0,0,4.2),"shell")
    for sign in (-1,1):
        part("Y13 Side",slab(.5,64,20),(29.25*sign,0,5),"rubber")
        part("Y14 End",slab(50,2.5,20),(0,36.25*sign,5),"rubber")
        part("Y16 Crown",slab(3,54,1),(27*sign,0,26.7),"rubber")
    return a


def witness():
    # Bounding gauges for supplier discussions. No cell construction drawings.
    a=Assembly()
    for x in (-19,0,19):
        cell=cq.Workplane("XZ").circle(9.3).extrude(65.2)
        a.add("Y cell gauge",cell,(x,32.6,14.1),"wrap","battery")
    a.add("Y protection allowance",slab(53,42,2.6),(0,6,23.65),"pcm","battery")
    a.add("Y terminal allowance",slab(12,7,2.6),(8.5,-30,23.65),"skid","battery")
    return a


def shapes(a):
    return {name:s.moved(loc) for name,s,loc,*_ in a.items}


def exact(parts):
    from itertools import combinations
    pairs=0
    for (n,s),(m,t) in combinations(parts.items(),2):
        a,b=s.BoundingBox(),t.BoundingBox()
        if any(min(getattr(a,k+"max"),getattr(b,k+"max"))-
               max(getattr(a,k+"min"),getattr(b,k+"min"))<=1e-6 for k in "xyz"):
            continue
        pairs+=1
        v=s.intersect(t).Volume()
        assert abs(v)<1e-5, (n,m,v)
    return pairs


def files(a,stem):
    assy=cq.Assembly(name=stem)
    for name,s,loc,c,*_ in a.items:
        assy.add(s,name=name.replace(" ","_"),loc=loc,color=cq.Color(COLORS[c]))
    assy.export(str(DEST/(stem+".step")))
    export(a,target=DEST/(stem.lower()+".bin"),palette=COLORS)


def bounds():
    # Split concave guides into their constituent stock envelopes. The
    # through holes and ear fillets receive no credit in the clearance test.
    rigid={}
    run={}
    for i in (-1,1):
        rigid[f"web {i}"]=box((31.1*i,0,16.35),(2.2,56,26.7))
        rigid[f"lip {i}"]=box((28.85*i,0,28.85),(6.7,56,1.7))
        for j in (-1,1):
            rigid[f"ear {i} {j}"]=box((36*i,22*j,6),(8,10,6))
            rigid[f"bolt {i} {j}"]=box((36*i,22*j,2.5),(5.5,5.5,11))
    for n,p,_ in meshes(DEST/"series.bin"):
        if n.startswith(MOVE):
            run[n]=limits(p)
    assert len(run)==8
    return rigid,run


def spacing(a,b):
    return float(np.linalg.norm(np.maximum(0,np.maximum(a[0]-b[1], b[0]-a[1]))))


def gap(p,b):
    return np.linalg.norm(np.maximum(0,np.maximum(b[0]-p,p-b[1])),axis=1)


def screen():
    old={n:limits(p) for n,p,_ in surfaces([*FILES[:2],"fabrication/integrated/integration.bin"],True)
         if not n.startswith(REMOVED+("PCA","Driver bond ","TMP102 "))}
    # Keep the 8 mm head under the keel and 3 mm stem as separate
    # bounds. Check that each actually encloses its imported triangles.
    for n,p,_ in meshes(ROOT/"exports/assembly.bin"):
        if n.startswith("Detent pin "):
            x=round(float(limits(p)[:,0].mean()))
            stem=box((x,-40.25,13.5),(3,3,27))
            head=box((x,-40.25,-1.5),(8,8,3))
            assert max(np.minimum(gap(p,stem),gap(p,head)))<1e-4
            old[n],old[n+" head"]=stem,head
    for n,p,_ in meshes(ROOT/"fabrication/drain/drain.bin"):
        old[n]=limits(p)
    from series_leads import revision,qualify,X,fitted
    h,leads=revision()
    fitted(h)
    q=json.loads((OUT/"q-kit.json").read_bytes())
    for obj in h["parts"]+q["parts"]:
        old["fixture "+obj["name"]]=box(obj["at"],obj["size"])
    fixed,run=bounds()
    stationary={**fixed,**run}
    # Rigid extraction after releasing the latch and separating the plug.
    # The new floor has only material removed from the prior geometry.
    path={}
    for name,b in run.items():
        path[name]=b.copy()
        path[name][0,1]-=116
    keep={n:b for n,b in old.items() if not n.startswith(("Quick keeper ","Detent pin ","Retaining clip "))}
    pairs=[]
    for tag,group,against in (("installed",stationary,old),("withdrawal",path,{**fixed,**keep})):
        for n,b in group.items():
            closest,label=min((spacing(b,v),k) for k,v in against.items())
            pairs.append([tag,n,label,round(closest,5)])
    table(OUT/"y-rigid.csv","stage part nearest lower_mm".split(),pairs)
    closest=min(pairs,key=lambda p:p[-1])
    print("Rigid",closest,flush=True)
    assert closest[-1]>.19, [p for p in pairs if p[-1]<.2]
    # Check jacket radius along the complete polyline. Bound intervals
    # between samples by half the step plus mesh rounding.
    contacts=dict(zip(("W001","W002"),X))
    rows=[]
    for w in h["wires"]+q["wires"]:
        name=w["name"]
        cord=w["points"]
        if name in contacts:
            np.testing.assert_allclose(cord[:2],[[contacts[name],-32,26.7],[contacts[name],-32,28.7]])
        p=sample(cord,.025)
        away=sample(cord[1:],.025) if name in contacts else p
        def limit(objects, seat):
            found=[]
            for n,b in objects.items():
                v=away if seat and n.startswith("Y22 ") else p
                lo=spacing(limits(v),b)
                dist=lo if lo>4 else float(min(gap(v,b)))
                found.append((round(dist-w["width"]-.01255,5),n))
            return min(found)
        d,n=limit(stationary,True)
        sliding=None if name in contacts else limit(path,False)[0]
        rows.append([name,n,d,sliding])
    table(OUT/"y-jackets.csv","wire closest installed_lower_mm withdrawal_lower_mm".split(),rows)
    wired=min(rows,key=lambda p:p[2])
    retreat=min((r for r in rows if r[3] is not None),key=lambda p:p[3])
    print("Jackets",wired,retreat,flush=True)
    assert wired[2]>.4 and retreat[3]>.4
    return dict(coupling=qualify(h,leads,old),rigid=closest,wires=len(rows),installed=wired,withdrawal=retreat,
                travel_mm=116,obstacles=len(old))


def build():
    DEST.mkdir(parents=True,exist_ok=True)
    a,w=assembly(),witness()
    y=shapes(a)
    gauges=shapes(w)
    processes={
        "Y01":("6061-T6","D001 plus four clearance holes. Mill and deburr"),
        "Y12":("6061-T6","CNC finish, through tap M3 x 0.5. Rotate second guide 180 degrees"),
        "Y11":("G10","Cut 1.20 sheet. Radius and seal edges"),
        "Y13":("silicone","0.50 closed-cell installed thickness including backing"),
        "Y14":("silicone","2.50 closed-cell installed thickness including backing"),
        "Y16":("silicone","1.00 closed-cell installed thickness including backing")}
    rows=[]
    for key,(stock,process) in processes.items():
        items=[s for name,s,*_ in a.items if name.startswith(key+" ")]
        s=items[0]
        assert len(items) and abs(s.Volume())>1
        s.exportStep(str(DEST/(key+".step")))
        b=s.BoundingBox()
        rows.append([key,len(items),stock,process,*[round(x,4) for x in (b.xlen,b.ylen,b.zlen,s.Volume())]])
    table(DEST/"make.csv","id count stock process x_mm y_mm z_mm mm3".split(),rows)
    # Tessellation adds deflection to cached OCCT bounds. Evaluate exact
    # geometry first to keep the candidate pair list deterministic.
    pairs=exact(y)
    gauge_pairs=exact(gauges)
    files(a,"Series")
    files(w,"Space")
    check=screen()
    check.update(parts=len(y),common_tests=pairs,gauge_pairs=gauge_pairs)
    pack=y["Y22 Factory pack 1"]
    for s in gauges.values():
        assert abs(s.cut(pack).Volume())<1e-6
    clearance=min(s.distance(pack.Shells()[0]) for s in gauges.values())
    print("Gauge clearance",clearance)
    assert clearance>.35
    inputs=[KEEL,*(DEST/f for f in ("Series.step","series.bin","space.bin","Space.step","Leads.step","plug.bin")),
            *(DEST/(key+".step") for key in processes),
            *(ROOT/f for f in [*FILES[:2],"fabrication/integrated/integration.bin",
              "results/harness.json","results/q-kit.json","results/y-leads.json","fabrication/drain/drain.bin"])]
    # Match the repository's LF checkout on Windows before hashing. OCCT
    # pads some STEP records with spaces. Preserve each record boundary.
    for path in inputs:
        if (path.parent == DEST and path.suffix == ".step") or path == OUT/"y-leads.json":
            path.write_bytes(b"".join(line.rstrip() + b"\n" for line in path.read_bytes().splitlines()))
    check.update(wall_mm=round(clearance,5),sha256={p.relative_to(ROOT).as_posix():hashlib.sha256(p.read_bytes()).hexdigest() for p in inputs})
    save("y-fit.json",check)


if __name__=="__main__":
    build()
