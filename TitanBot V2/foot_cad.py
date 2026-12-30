"""AB · drop-in jaw pair. Local Z datum at the horn face, dimensions mm."""
from hashlib import sha256
from itertools import combinations
from math import radians
import cadquery as cq
import numpy as np

from design import finish_step, ROOT, OUT, SHOE_SECTIONS, LEDGE_LEN, save, table
from mechanics import Assembly, export, horn, ring, slab, servo, screw, C
from support_foot import AB

DIR=ROOT/"fabrication"/"jaw"
PINS=(-4.35,4.35)
PILOT=1.6
STEP=2.30
LAND=2.24
FLANGE=2.50
HOLE=1.62


def drive():
    # Both integral posts are cut from the horn blank, no glue or press fit.
    p=horn().translate((0,0,-3))
    for x in PINS:
        p=p.union(ring(.9,4.50).edges(">Z").chamfer(.12).translate((x,0,0)))
    return p


def bush():
    return ring(PILOT,STEP,1.10).union(ring(FLANGE,3-STEP,1.1).translate((0,0,STEP)))


def body(side):
    # Closed boss enlarged behind the original strip. All three bores
    # accessible in the same setup. Keep the last 14 mm of the pad face flat.
    p=slab(57.5,7,6).translate((28.75,0,0)).union(ring(7,6))
    p=p.cut(ring(HOLE,6.2).translate((0,0,-.1))).cut(ring(2.65,6).translate((0,0,LAND)))
    for x in PINS:
        p=p.cut(ring(.91,6.2).translate((x,0,-.1)))
        p=p.cut(cq.Solid.makeCone(1.10,.91,.19,(x,0,0)))
    for outer,inner,z0,z1 in SHOE_SECTIONS[:-1]:
        p=p.union(slab(LEDGE_LEN,inner-outer,z1-z0).translate((50,-side*(outer+inner)/2,3+z0)))
    _,_,bottom,top=SHOE_SECTIONS[-1]
    foot=cq.Workplane("XY").polyline(AB.outline(side)).close().extrude(top-bottom)
    return p.union(foot.translate((50,0,3+bottom)))


def assembly():
    a=Assembly()
    h,b=drive(),bush()
    bolt=screw(8,2)
    parts={"AB03":h,"AB04":b}
    hand={}
    for s,k,side in [(1,"AB01","left"),(-1,"AB02","right")]:
        parts[k]=f=body(s)
        loc=(116,22*s,79)
        a.add(k+" finger",f,loc,"jaw",side)
        a.add("AB03 horn",h,loc,"post",side)
        a.add("AB04 bush",b,loc,"stud",side)
        a.add("AB05 M2x8",bolt,(116,22*s,74),"screw",side)
        hand[side]=[f,h,b,bolt.translate((0,0,-5)),slab(14,3,6).translate((50,-5*s,0))]
    return a,parts,hand


def overlap(u,v):
    return sum(s.Volume() for s in u.intersect(v,clean=False).solids().vals())


def checks(hand):
    # Insertion is axial. A full-diameter cylinder bounds the rotating
    # threads at every angle and the swept cap bounds the hex recess.
    samples=[]
    for side,pieces in hand.items():
        finger,h,b,bolt,pad=pieces
        for i,j in combinations(range(5),2):
            a,c=pieces[i],pieces[j]
            dist=a.val().distance(c.val())
            vol=overlap(a,c) if dist<1e-5 else 0.
            assert vol<1e-6,(side,i,j,vol)
            samples.append([side,"seated",i,j,dist,vol])
        for a,c in [(finger,h),(b,h),(bolt,b),(finger,pad)]:
            assert a.val().distance(c.val())<1e-5
        for n,u,obstacles in [(0,finger,[h]),(2,b,[finger,h])]:
            for offset in (6.,4.,2.,1.,.2,.05):
                for j,v in enumerate(obstacles):
                    gap=u.translate((0,0,offset)).val().distance(v.val())
                    samples.append([side,"slide",n,f"{j} at {offset}",gap,0])
                    assert gap>1e-4,(side,n,j,offset,gap)
        for desc,obj,obstacles in [
            ("shaft",ring(1,12).translate((0,0,-5)),[finger,h,b]),
            ("head",ring(1.9,12).translate((0,0,3)),[finger,h]),
            ("driver",ring(1,30).translate((0,0,5)),[finger,h,b])]:
            for j,v in enumerate(obstacles):
                gap=obj.val().distance(v.val())
                assert gap>.05,(side,desc,gap)
                samples.append([side,desc,3,j,gap,0])
        # Wrong clocking must collide, even with the central bore coaxial.
        bad=overlap(finger.rotate((0,0,0),(0,0,1),2),h)
        assert bad>.1
        samples.append([side,"wrong clock",0,1,0,bad])
    return samples


def generate():
    DIR.mkdir(exist_ok=True)
    a,parts,hand=assembly()
    info={}
    for k,x in sorted(parts.items()):
        assert len(x.solids().vals())==1 and x.val().isValid(),k
        path=DIR/(k+".step")
        cq.exporters.export(x,str(path))
        cq.exporters.export(x,str(path.with_suffix(".stl")),tolerance=.012,angularTolerance=.12)
        finish_step(path)
        read=cq.importers.importStep(str(path))
        assert read.val().isValid() and abs(read.val().Volume()-x.val().Volume())<1e-4
        density=1.01 if k in ("AB01","AB02") else 2.81
        info[k]=dict(mm3=x.val().Volume(),g=x.val().Volume()*.001*density)
    export(a,target=DIR/"jaw.bin",palette=C|{"jaw":"#485864"})
    both=cq.Assembly(name="AB")
    for name,shape,loc,finish,layer,_ in a.items:
        both.add(shape,name=name.replace(" ","_"),loc=loc)
    for s,k,side in [(1,"D043","left"),(-1,"D039","right")]:
        both.add(hand[side][-1],loc=cq.Location((116,22*s,79)),name=k)
    both.export(str(DIR/"Jaws.step"))
    finish_step(DIR/"Jaws.step")
    table(OUT/"ab-fit.csv","side check part against clearance_mm interference_mm3".split(),checks(hand))
    files={p.relative_to(ROOT).as_posix():sha256(p.read_bytes()).hexdigest() for p in DIR.iterdir()
           if p.suffix in (".step",".bin",".stl")}
    save("ab-solid.json",dict(parts=info,sha256=files))
    print(info,flush=True)


if __name__=="__main__":
    generate()
