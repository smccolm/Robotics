"""AC01 · rear panel and two mobile isolation switches. X points forward."""
from hashlib import sha256
from itertools import combinations
import json
import cadquery as cq
import numpy as np
from design import finish_step, ROOT, OUT, save, table
from mechanics import Assembly, slab, screw, export, C
from rear_mount import PANEL as X, Z, ENDS, BOLT, GUARD, MASS
from wire_grid import meshes

DEST=ROOT/"fabrication"/"rear"
COLORS=C|dict(frame="#556578",cap="#f1eee2",tang="#344352",insulator="#9d3530",
              label="#eb5f36",signal="#efb44b",dark="#222934",ground="#333945")


def block(w,d,h,x,y,z,r=0,edges="|X"):
    p=cq.Workplane("XY").box(w,d,h)
    if r:
        p=p.edges(edges).fillet(r)
    return p.translate((x,y,z))


def panel():
    p=block(2,84,64,X+1,0,Z,4)
    for y in ENDS:
        s=y/20
        p=p.cut(block(4,21.08,36.83,X+1,y,Z,.35))
        # Side webs, bumper ears and flat pads at the existing rear pillars.
        p=p.union(block(17,4,54,X-8.5,40*s,Z,3,"|Y"))
        p=p.union(block(70,5,10,-168,36*s,51))
        pad=block(12,10,2,-127,36*s,47,1,"|Z")
        pad=pad.cut(cq.Workplane("XY").circle(1.7).extrude(4).translate((BOLT,36*s,45)))
        p=p.union(pad)
    return p


def cap():
    # Concave paddle. Overall span 48.56 by 25.91 with a 12.83 projection.
    p=(cq.Workplane("XZ").moveTo(-2.4,-19.0).lineTo(-5,-24.28)
       .lineTo(-12.83,-24.28).threePointArc((-9.5,0),(-12.83,24.28))
       .lineTo(-5,24.28).lineTo(-2.4,19).close().extrude(25.91/2,both=True))
    return p.edges("|Y").fillet(.75).edges("not |Y").fillet(.52)


def line(a,b,r):
    v=cq.Vector(*b)-cq.Vector(*a)
    return cq.Workplane("XY").add(cq.Solid.makeCylinder(r,v.Length,cq.Vector(*a),v.normalized()))


def assembly():
    a=Assembly()
    origin=(0,0,0)
    def item(name,body,color,pos=origin,layer="frame"):
        a.add(name,body,pos,color,layer)
    plate=panel()
    item("AC01 bracket",plate,"frame")
    for y in (-36,36):
        item("AC02 M3x10",screw(10),"screw",(BOLT,y,38))
    tags=[]
    for y,owner,wires in [(-20,"MASTER",["W004","W005",None,None]),(20,"CUT",["W007","W009","W087","W119"])]:
        pos=(X,y,Z)
        name="AC03 "+owner+" "
        case=block(24.38,20.83,36.52,12.19,0,0,1.25)
        case=case.union(block(2.4,25.3,42.0,-1.2,0,0,2))
        for s in (-1,1):
            # Installed spring clip profile, bearing against the inside face.
            wing=(cq.Workplane("XZ").polyline([(2,18.26*s),(2,20*s),(11,18.26*s)])
                  .close().extrude(6,both=True))
            case=case.union(wing)
        item(name+"case",case,"dark",pos)
        item(name+"paddle",cap(),"cap",pos)
        item(name+"mark",block(.12,26,6,-.06,0,27,.6),"label" if y>0 else "stud",pos)
        for i,(num,wire) in enumerate(zip((3,2,6,5),wires)):
            s=1 if i>=2 else -1
            cy=y+s*4.95
            cz=55 if i%2 else 45
            x=X+24.38
            key=name+str(num)
            tab=block(9.9,6.35,.78,x+4.95,cy,cz,.55,"|Z")
            tab=tab.cut(cq.Workplane("XY").circle(.85).extrude(2).translate((x+7,cy,cz-1)))
            item(key+" blade",tab,"post")
            if wire is None:
                continue
            # Paired blade and socket envelopes. The crimp tail ends in
            # the original harness plane, preserving the installed routes.
            start=x+.7
            p=block(12.0,8.35,5.7,6,0,0,1.2)
            p=p.union(line((12,0,0),(21.75,0,0),2.72))
            p=p.cut(block(9.3,6.45,.78,4.55,0,0))
            item("AC04 "+wire,p,"insulator",(start,cy,cz))
            stop=(-143,y+s*6,cz)
            color="signal" if i>=2 else "label" if i==0 else "ground"
            # Sweep a tangent S from the crimp at X=-158.17 to the fixture
            # exit. No wire is extended through the switch housing.
            u=start+21.75
            path=cq.Edge.makeSpline([cq.Vector(u,cy,cz),cq.Vector(*stop)],
                                      tangents=[cq.Vector(1,0,0),cq.Vector(1,0,0)])
            tail=cq.Workplane("YZ",origin=(u,cy,cz)).circle(.76).sweep(cq.Wire.assembleEdges([path]))
            item("AC05 "+wire,tail,color)
            tags.append([owner,num,wire,cy,cz,round(path.Length(),5),*stop])
    return a,plate,tags


def generate():
    DEST.mkdir(exist_ok=True)
    a,p,tags=assembly()
    assert p.val().isValid() and len(p.solids().vals())==1
    print("AC01",p.val().Volume()*.0027,"g",flush=True)
    cq.exporters.export(p,str(DEST/"AC01.step"))
    cq.exporters.export(p,str(DEST/"AC01.stl"),tolerance=.015,angularTolerance=.1)
    export(a,target=DEST/"rear.bin",palette=COLORS)
    top=cq.Assembly(name="Rear")
    bound={}
    for name,shape,loc,finish,layer,_ in a.items:
        assert shape.isValid() and len(shape.Solids())==1,name
        top.add(shape,name=name.replace(" ","_"),loc=loc,color=cq.Color(COLORS[finish]))
        bound[name]=shape.moved(loc)
    top.export(str(DEST/"Rear.step"))
    for path in (DEST/"Rear.step", DEST/"AC01.step"):
        finish_step(path)
    table(OUT/"ac-tails.csv","switch blade wire y_mm z_mm tail_mm exit_x exit_y exit_z".split(),tags)
    contacts=[]
    for (k,u),(n,v) in combinations(bound.items(),2):
        if k.startswith("AC01") or (u.Center()-v.Center()).Length<50:
            dist=u.distance(v)
            if dist<1e-5:
                vol=u.intersect(v).Volume()
                if vol>1e-6: print("overlap",k,n,vol,flush=True)
                contacts.append([k,n,vol])
    table(OUT/"ac-joints.csv","a b overlap_mm3".split(),contacts)
    joined={"AC01 bracket 1"}
    for _ in range(len(bound)):
        for u,v,_ in contacts:
            if u in joined or v in joined:
                joined.update((u,v))
    assert set(bound)==joined,set(bound)-joined
    assert max(x[2] for x in contacts)<1e-6
    print(len(bound),"solids attached",flush=True)
    save("ac-solid.json",dict(kg=MASS,bracket_g=p.val().Volume()*.0027,
        solids=len(bound),sha256={x.name:sha256(x.read_bytes()).hexdigest()
        for x in DEST.iterdir() if x.suffix in (".bin",".step",".stl")}))


if __name__=="__main__":
    generate()
