"""BA04 removable check gauge and full-size profile, derived from the installed AA2."""
import cadquery as cq
from design import finish_step
from compact_controls import inspect_stl
from compact_ends import spans, jacket
from deck import FAB
import power_entry as pe

WIDTH=1.82
Z0=2.5
HEIGHT=3.80
OX=34
OZ=41
GO=1.10
PITCH=pe.YS[1]-pe.YS[0]
CUT={"deck_end":43.98,"jacket":46.70}


def channel(w):
    # Exact 2D profile in the wire plane. Open at both ends and at the top.
    _,pieces,_=spans(w)
    v=pieces[0].startPoint()
    a=cq.Vector(v.x,v.y,40)
    b=cq.Vector(59,v.y,64)
    path=cq.Wire.assembleEdges([cq.Edge.makeLine(a,v),*pieces,
                                cq.Edge.makeLine(pieces[-1].endPoint(),b)])
    rectangle=cq.Workplane("XY",origin=(a.x,a.y,40)).rect(WIDTH,3.3).val()
    tool=cq.Solid.sweep(rectangle,[],path,makeSolid=True,isFrenet=False)
    return local(w,tool,Z0+3.3/2)


def local(w,shape,z):
    # Rotate xz into the plane of the printed base.
    return shape.rotate((0,0,0),(1,0,0),-90).translate((-OX,-OZ,z+w["control"][0][1]))


def gauge(w):
    base=cq.Workplane("XY").box(24,29,HEIGHT,centered=(False,False,False)).edges("|Z").fillet(1.4).val()
    base=base.cut(channel(w))
    # A push-out hole beneath the return bend releases the wire.
    p=min(w["insulation"],key=lambda a:a[0])
    base=base.cut(cq.Solid.makeCylinder(1.5,5,(p[0]-OX,p[2]-OZ,-.1)))
    # Short ticks mark conductor ends. Longer ticks locate jacket ends.
    for z,l in ((CUT["deck_end"],1.55),(CUT["jacket"],2.85)):
        for s in (-1,1):
            base=base.cut(pe.box(8.25+s*(1+l/2)-l/2,8.25+s*(1+l/2)+l/2,z-OZ,.16,3.42,4))
    for x,l in ((pe.FRONT,2.85),(pe.FRONT+pe.STRIP,1.55)):
        for s in (-1,1):
            base=base.cut(pe.box(x-OX-.16,x-OX+.16,23+s*(1+l/2),l/2,3.42,4))
    # A ten mm verification span on the unused corner.
    base=base.cut(pe.box(12,22,10,.16,3.42,4))
    for x in (12,22):base=base.cut(pe.box(x-.16,x+.16,10,1.,3.42,4))
    for y in (14.,14.+PITCH):
        base=base.cut(pe.vertical(GO/2,17.,y,-.1,HEIGHT+.1))
    return base.clean()


def export(w):
    g=gauge(w)
    assert g.isValid() and len(g.Solids())==1
    step=FAB/"BA04.step"
    stl=FAB/"BA04.stl"
    g.exportStep(str(step))
    finish_step(step)
    fitted=cq.importers.importStep(str(step)).val()
    assert abs(fitted.Volume()-g.Volume())<1.e-4
    g.exportStl(str(stl),tolerance=.008,angularTolerance=.09)
    inspect_stl(stl,g.Volume())
    wire=local(w,jacket(w),Z0+w["r"])
    # Straight-sided slot, no undercut. Check the printed body at each lift.
    for rise in (0,.15,.5,1.,1.35,3.):
        assert wire.translate((0,0,rise)).intersect(fitted).Volume()<1.e-6
    # Both bare legs must drop in at the same time. Confirm a shifted pair binds.
    for y in (14.,14.+PITCH):
        tail=pe.vertical(pe.CORE,17.,y,HEIGHT-(CUT["jacket"]-CUT["deck_end"]),HEIGHT)
        assert abs(fitted.distance(tail)-(GO/2-pe.CORE))<1.e-6
        assert tail.translate((0,.15,0)).intersect(fitted).Volume()>1.e-4
    return dict(go_mm=GO,pitch_mm=PITCH,channel_mm=WIDTH,depth_mm=HEIGHT-Z0,volume_mm3=round(g.Volume(),4),
                centered_side_gap_mm=round(WIDTH/2-w["r"],3))
