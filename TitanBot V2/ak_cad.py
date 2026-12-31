"""AK01 cable taps. One printed circuit layout, three separate servo harnesses."""
from itertools import combinations
import json
import cadquery as cq
import numpy as np
from ak_board import WIDTH,DEPTH,LANDS,VIAS,SITES,NETS
from compact_source import ROOT,OUT,FAB,mesh
from mechanics import slab
from design import save,table,finish_step

CACHE=ROOT/".cache/ak-parts"
MASK="#086456"
TIN="#b7bfc6"
COPPER="#c6773e"
GOLD="#d4aa57"


def block(x,y,z,w,d,h,r=0.):
    return slab(w,d,h,r=r).val().translate((x,y,z))


def bar(x,length,y,r):
    return cq.Solid.makeCylinder(r,length,(x,y,0),(1,0,0))


def details():
    # Finished 0.8 mm board including 35 um on both outer faces.
    bores=[cq.Solid.makeCylinder(.175,1,(x,y,.56)) for x,y in VIAS]
    yield "PCB",block(0,0,.715,WIDTH,DEPTH,.730).cut(*bores),MASK
    for j,(x,y) in enumerate(VIAS):
        wall=cq.Solid.makeCylinder(.175,.73,(x,y,.715))
        yield f"barrel{j}",wall.cut(cq.Solid.makeCylinder(.15,1,(x,y,.56))),COPPER
    for ref,(w,d,dy) in LANDS.items():
        z=.68 if ref=="J1" else 1.445
        for net,sign in zip(NETS,(-1,1)):
            y=1.25*sign
            land=block(0,dy*sign,z,w,d,.035)
            band=block(0,y,z,3.9,.5,.035)
            for x in (-1.95,1.95):
                band=band.fuse(cq.Solid.makeCylinder(.30,.035,(x,y,z)))
                band=band.cut(cq.Solid.makeCylinder(.15,.12,(x,y,z-.02)))
            yield f"{ref}_{net}",land.fuse(band).clean(),GOLD
    # B3528 median footprint. The two termination shoes are separate metals.
    yield "C1",slab(2.8,3.4,1.78,r=.16).edges(">Z").fillet(.11).val().translate((0,0,1.69)),"#252830"
    yield "positive",block(0,-1.20,3.47,2.48,.39,.018),"#e3ddd0"
    for net,sign in zip(NETS,(-1,1)):
        shoe=block(0,sign*1.35,1.57,2.2,.80,.12)
        tab=block(0,sign*1.725,1.69,2.2,.05,.56)
        yield "tab_"+net,shoe.fuse(tab).clean(),TIN
        yield "joint_"+net,block(0,sign*1.47,1.48,2.2,1.04,.09),TIN
    # Clearance to PWM is independent of the adhesive. It never enters AK.
    boot=block(0,0,-.78,5.18,3.56,1.495,.34)
    for net,y,color in zip(NETS,(-1.,1.),("#c64023","#252b33")):
        # The dressed ribbon reaches the straight tap run at x -3.7.
        # Continuous conductor is exposed between -1.30 and +1.30 only.
        core=bar(-1.30,2.60,y,.205)
        # Approximate the solder meniscus with a round bead wetted up
        # to the underside of J1. Keep both insulation cut faces clear.
        bead=(cq.Workplane("YZ").moveTo(-.51,.68)
              .threePointArc((-.37,.42),(-.36,.02))
              .threePointArc((0,-.34),(.36,.02))
              .threePointArc((.37,.42),(.51,.68)).close().extrude(2.48)
              .edges("<X or >X").fillet(.095))
        joint=bead.val().translate((-1.24,y,0)).cut(core)
        yield "exit_"+net,bar(-3.7,2.4,y,.55),color
        yield "window_"+net,core,COPPER
        yield "fillet_"+net,joint,TIN
        yield "tail_"+net,bar(1.30,1.60,y,.55),color
        boot=boot.cut(bar(-3.8,2.5,y,.55),core,joint,bar(1.3,1.7,y,.55))
    # Wires lie on one side, the solder mask side is bonded around both joints.
    for net,sign in zip(NETS,(-1,1)):
        boot=boot.cut(block(0,sign,.68,2.50,1.1,.035),
                      block(0,sign*1.25,.68,3.9,.5,.035))
        for x in (-1.95,1.95):
            boot=boot.cut(cq.Solid.makeCylinder(.3,.035,(x,1.25*sign,.68)))
    yield "seal",boot.clean(),"#86a39b"


def check(parts):
    pairs=[]
    for (a,p),(b,q) in combinations(parts.items(),2):
        gap=p.distance(q)
        if gap>1e-6:continue
        vol=sum(s.Volume() for s in p.intersect(q).Solids())
        assert vol<1e-6,(a,b,vol)
        pairs.append((a,b,vol))
    table(OUT/"ak-contact.csv","a b interference_mm3".split(),pairs)
    print(len(parts),len(pairs),flush=True)


def build():
    CACHE.mkdir(exist_ok=True,parents=True)
    pieces=list(details())
    parts={n:p for n,p,c in pieces}
    for n,p in parts.items():
        assert p.isValid() and len(p.Solids())==1,n
    check(parts)
    assy=cq.Assembly(name="AK")
    data={}
    for station,loc in SITES.items():
        for n,part,c in pieces:
            key="AK_"+station+"_"+n
            placed=part.translate(loc)
            v,t=mesh(placed)
            np.savez(CACHE/(key+".npz"),v=v,t=t)
            assy.add(placed,name=key,color=cq.Color(c))
            data[key]=dict(color=c,volume=part.Volume(),low=v.min(axis=0).tolist(),high=v.max(axis=0).tolist())
    dest=FAB/"AK01.step"
    assy.export(str(dest))
    finish_step(dest)
    loaded=list(cq.Assembly.load(str(dest)))
    assert len(loaded)==len(data) and all(s.isValid() for s,n,l,c in loaded)
    save("ak-parts.json",data)
    print("Reimported",len(loaded),flush=True)


if __name__=="__main__":
    build()
