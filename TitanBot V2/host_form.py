"""BD02 resin check fixture, from the same arcs used for the installed STEP."""
import cadquery as cq
import json
from deck import OUT,FAB,table
from design import finish_step
from compact_controls import inspect_stl
from compact_ends import spans,jacket
from host_leads import TAGS,ROOT_CUT,BARE,spec

FLOOR=2.2
HEIGHT=3.50
DEPTH=HEIGHT-FLOOR


def local(w,obj,lane,z):
    x=w["control"][0][0]
    return obj.rotate((0,0,0),(-1,-1,-1),120).translate((43+lane*20,-41,z-x))


def guide(w,lane):
    a,mid,b=spans(w)
    edges=[*a,*mid,*b]
    x,y,z=w["control"][0]
    start=cq.Vector(x,y,39)
    end=edges[-1].endPoint()
    width=round(2*w["r"]+.24,3)
    curve=cq.Wire.assembleEdges([cq.Edge.makeLine(start,(x,y,z)),*edges,
                                cq.Edge.makeLine(end,end+cq.Vector(0,7,0))])
    section=cq.Workplane("XY",origin=start).rect(4,width).val()
    track=cq.Solid.sweep(section,[],curve,makeSolid=True,isFrenet=False)
    return local(w,track,lane,FLOOR+2)


def notches(w,lane):
    a,mid,b=spans(w)
    x,y,z=w["control"][0]
    # Short lines are conductor ends, long lines are jacket boundaries.
    for v,axis,length in [
        (cq.Vector(x,y,z-2.02),cq.Vector(0,0,1),1.55),
        (a[-1].endPoint(),cq.Vector(0,0,1),2.75),
        (mid[-1].endPoint(),mid[-1].tangentAt(1),2.75),
        (b[-1].endPoint(),cq.Vector(0,1,0),1.55)]:
        normal=cq.Vector(0,-axis.z,axis.y)
        for sign in (1,-1):
            origin=v+normal*(sign*(1.05+length/2))
            plane=cq.Plane(origin,axis,cq.Vector(1,0,0))
            tick=cq.Workplane(plane).rect(.33,length).extrude(.6).val()
            yield local(w,tick,lane,HEIGHT-.4)


def form(rows):
    base=cq.Workplane("XY").box(40,23,HEIGHT,centered=(False,False,False)).edges("|Z").fillet(1.25).val()
    for i,w in enumerate(rows):
        base=base.cut(guide(w,i))
        for tick in notches(w,i):base=base.cut(tick)
        pt=min(w["points"],key=lambda v:v[1])
        base=base.cut(cq.Solid.makeCylinder(1.55,5,(pt[1]+43+i*20,pt[2]-41,-.1)))
        for n in range(i+1):
            base=base.cut(cq.Solid.makeCylinder(.76,1,(3+20*i,3+2.5*n,HEIGHT-.50)))
    for x in (11,21):
        base=base.cut(cq.Solid.makeBox(.32,2,1,(x-.16,2,HEIGHT-.40)))
    return base.cut(cq.Solid.makeBox(10,.32,1,(11,2.84,HEIGHT-.40))).clean()


def exercise(tool,rows):
    results=[]
    for i,w in enumerate(rows):
        wire=local(w,jacket(w),i,FLOOR+w["r"])
        for rise in (0,.1,.35,.65,1.,1.5,2.):
            overlap=abs(wire.translate((0,0,rise)).intersect(tool).Volume())
            assert overlap<1.e-6,(i,rise,overlap)
            results.append([w["name"],rise,0,round(overlap,7)])
        for shift in (-.25,.25):
            overlap=abs(wire.translate((shift,0,0)).intersect(tool).Volume())
            assert overlap>.01,(i,shift,overlap)
            results.append([w["name"],0,shift,round(overlap,7)])
    return results


def run():
    runs={w["name"]:w for w in json.loads((OUT/"af-wires.json").read_bytes())}
    rows=[runs[k] for k in TAGS[:2]]
    g=form(rows)
    assert g.isValid() and len(g.Solids())==1
    step=FAB/"BD02.step"
    stl=FAB/"BD02.stl"
    g.exportStep(str(step))
    finish_step(step)
    tool=cq.importers.importStep(str(step)).val()
    assert tool.isValid() and abs(tool.Volume()-g.Volume())<1.e-4
    g.exportStl(str(stl),tolerance=.006,angularTolerance=.08)
    inspect_stl(stl,g.Volume())
    table(OUT/"bd-form.csv","lane rise_mm shift_mm common_mm3".split(),exercise(tool,rows))
    parts=[]
    for tag in TAGS:
        w=runs[tag]
        awg,r,core,limit,code=spec(tag)
        a,mid,b=spans(w)
        jacket_mm=sum(q.Length() for q in mid)
        parts.append([tag,"J1."+tag[-1],w["net"],code,awg,round(r*2,2),core*2,round(w["bend"],3),
                      round(w["bend"]-r,3),limit,round(2.02+ROOT_CUT,3),round(jacket_mm,3),BARE,
                      round(jacket_mm+BARE+ROOT_CUT+2.02,3),35])
    table(FAB/"host-leads.csv",("deck servo_pad signal wire AWG max_jacket_mm core_mm bend_mm inner_mm "
          "min_inner_mm deck_bare_mm jacket_mm pad_bare_mm finished_mm blank_mm").split(),parts)
    print("BD02",round(tool.Volume(),3),parts[0],parts[1])


if __name__=="__main__":run()
