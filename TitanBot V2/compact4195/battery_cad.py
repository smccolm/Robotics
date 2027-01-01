"""Y22. Sealed 3s1pmj1 supplier limit and fitted bay. Millimetres, installed axes."""
from .viewer_release import ROOT, HERE, read
import numpy as np
import cadquery as cq

REPLACE=("Bay/Y22_", "Bay/Y13_", "Bay/Y14_", "Bay/Y16_", "PackLeads/W001", "PackLeads/W002")
PAD="#303941"
PACK="Bay/Y22_Factory_pack_1"


def lead(i):
    # Assumed exit fixture. Two parallel planes, tangent R8 bends into XT30.
    x,y,end=((-23,-31,6),(-20,-34,11))[i]
    r=8
    h=r/2**.5
    u,v=x+r,end-r
    path=cq.Wire.assembleEdges([
        cq.Edge.makeLine((x,y,25.2),(x,y,28)),
        cq.Edge.makeThreePointArc((x,y,28),(u-h,y,28+h),(u,y,36)),
        cq.Edge.makeLine((u,y,36),(v,y,36)),
        cq.Edge.makeThreePointArc((v,y,36),(v+h,y+r-h,36),(end,y+r,36)),
        cq.Edge.makeLine((end,y+r,36),(end,-19.9,36))])
    return cq.Workplane("XY",origin=(x,y,25.2)).circle(.9).sweep(path).val(),path.Length()


def parts():
    def block(size,center,r):
        return cq.Workplane().box(*size).edges().fillet(r).val().translate(center)
    # Conservatively rectangular wrap with modest rolled corners. No invented internals.
    yield PACK,"#1874bf",block((58,72,21),(0,0,14.7),1.65)
    for i,s in enumerate((-1,1)):
        k=str(i+1)
        yield "Bay/Y13_Side_"+k,PAD,block((.5,54,20),(29.75*s,0,15),.12)
        yield "Bay/Y14_End_"+k,PAD,block((48,1.5,19),(0,(-37 if i==0 else 37.25),14.5),.35)
        yield "Bay/Y16_Crown_"+k,PAD,block((3,54,2.5),(27*s,0,26.75),.45)
        jacket,length=lead(i)
        assert length+6<80 and jacket.isValid()
        yield "PackLeads/W00"+k,("#bb3622","#252931")[i],jacket


def original():
    # Unchanged legacy hard parts, matched by all six boundaries.
    from functools import lru_cache
    @lru_cache(None)
    def load(name):
        return cq.importers.importStep(str(ROOT/"fabrication/series"/(name+".step"))).solids().vals()
    for n,g,c,nv,size,low,step,*_ in read("af-model")["parts"]:
        if n.startswith(REPLACE) or not n.startswith(("Bay/","Base/Quick_keeper","Base/End_stop",
                                                      "Base/Detent_pin","Base/Retaining_clip","PackLeads/")):
            continue
        if n.startswith("Base/Retaining"):
            from mechanics import ring
            clip=ring(2.50,.4,1.02)
            for side in (-1,1):
                clip=clip.cut(ring(.66,.6).translate((side*1.07,-.95,0)))
            slot=cq.Workplane().polyline([(-.85,0),(.85,0),(.85,1.1),(1.63,2.6),(-1.63,2.6),(-.85,1.1)]).close().extrude(.6)
            shape=clip.cut(slot).val().translate((-19 if n.endswith("1") else 19,-40.25,24.3))
        elif n.startswith("Base/"):
            key,z=("D017_Quick_keeper",3) if "Quick" in n else ("D016_End_stop",3) if "End" in n else ("D019_Detent_pin",0)
            shape=cq.importers.importStep(str(ROOT/"fabrication/parts"/(key+".step"))).val()
            shape=shape.translate((low[0]+step[0]*32767.5,low[1]+step[1]*32767.5,z))
        elif n.startswith("Bay/Y01"):
            shape=cq.importers.importStep(str(HERE/"cad/Y01.step")).val()
        else:
            candidates=load("Leads" if n.startswith("PackLeads/") else "Series")
            shape,=[v for v in candidates if np.allclose(bounds(v),np.r_[low,np.array(step)*65535],atol=.015)]
        yield n,c,shape


def bounds(shape):
    b=shape.BoundingBox()
    return np.array([b.xmin,b.ymin,b.zmin,b.xlen,b.ylen,b.zlen])


def export():
    kit=cq.Assembly(name="Y22_MJ1_bay")
    solids=[*original(),*parts()]
    for name,c,s in solids:
        kit.add(s,name=name.replace("/","_"),color=cq.Color(c))
    out=HERE/"Y22.step"
    kit.export(str(out))
    assert len(cq.importers.importStep(str(out)).solids().vals())==len(solids)
    print("Verified",len(solids),"solids in",out)


if __name__=="__main__":
    export()
