"""P60 resin prototype, mm. Wheel +Z points outward, roller +s follows the pin.
The left and right hands use the very same core, pin, bush and drive carrier.
"""
from pathlib import Path
from functools import lru_cache
from math import pi,cos,sin,sqrt
import json
import cadquery as cq
from compact_roller import groove
from mecanum_cad import tube,hexagon,barrel,inclined,O,Y,Z
from .post import (surface,gp_Pnt,gp_Ax1,gp_Dir,BRepBuilderAPI_MakeFace,
                   BRepBuilderAPI_MakeEdge,BRepPrimAPI_MakeRevol)
from wheel_process import spin, HANDS

OUT=Path(__file__).parent/"print-wheel"
CAD=OUT/"parts"
CAD.mkdir(exist_ok=True,parents=True)
PITCH=13.55
REAR=-10.8
JOIN=-6.6
FACE=14.05
TOP=16.70
ROOT=18.70
TIP=15.18
THRUST=13.20
L=12.0
END=12.85
BUSH_END=13.05
# Final dimensions after cure. Tune fit using the coupon first.
FOOT_SHIFT=.88
CUTBACK=1.14
RISE=1.45
BORE=1.065
SEAT=2.0
SOCKET=2.76
AF=3.82

def ring(a,n=9):
    return [a.rotate(O,Z,i*360/n) for i in range(n)]

def bolts(p):
    return ring(p.translate((0,PITCH,0)),3)

def stock():
    # Purchased interface envelopes, with the thread represented at major OD.
    bolt=tube(1.,-10.8,14.25).union(tube(2.0,14.2,15.7).faces(">Z").edges().fillet(.75))
    bolt=bolt.cut(hexagon(1.5,14.90,16.6))
    nut=hexagon(4,-10.55,-8.95).cut(tube(1.,-11,-8))
    return dict(magnet=tube(.5,-12.05,-11.05).val(),rod=tube(1.,-15,15).val(),bush=tube(2.,-1.5,1.5,1.).val(),
                screw=bolt.val(),nut=nut.val())

def socket_tool(r=SOCKET,af=AF,lo=-26.1,hi=-18.1):
    return tube(r,lo,hi).intersect(cq.Workplane("XY").box(9,af,hi-lo+1).translate((0,0,(hi+lo)/2)))

def target():
    # Blind holes close against the rear drive flange, leaving a continuous
    # resin skin on the pickup side. Sixteen N/S pairs. Inboard at -12.4.
    body=tube(10.15,-12.4,-10.90,6.6).edges("%Circle").fillet(.12)
    holes=ring(tube(.565,-12.05,-10.6).val().translate((8.375,0,0)),32)
    return body.val().cut(*holes)

def carrier():
    # Replace the original steel stud, spring, cap, nut and puck. Hollow
    # centre vents through the double-flat socket during bonding and cure.
    p=tube(16.45,REAR,JOIN).faces("<Z").edges().fillet(.48)
    p=p.union(tube(5.04,-25.95,-10.6).faces("<Z").edges().chamfer(.35))
    p=p.edges("%Circle").filter(lambda e:abs(e.Center().z-REAR)<.01 and e.BoundingBox().xmax<6).fillet(1.02)
    p=p.union(hexagon(18,JOIN-.3,-3.5).edges("|Z").fillet(.6).faces(">Z").edges().chamfer(.28))
    p=p.cut(socket_tool()).cut(tube(1.1,-19,-2))
    for part in bolts(hexagon(4.18,-11.4,-8.95).val())+bolts(tube(1.18,-11.4,-6).val()):
        p=p.cut(part)
    return p.val()

def roller():
    # Continuous drain bore, thick blind shoulders. The bushes stand 0.20
    # proud of the end faces, so the thrust face sees bronze only.
    p=tube(3.04,-END,END,1.25).edges("%Circle").filter(lambda e:e.BoundingBox().xmax>3).fillet(.16)
    seat=tube(SEAT,BUSH_END-3,14)
    p=p.cut(seat).cut(seat.rotate(O,Y,180))
    key=groove()
    core=p.val().cut(*[key.rotate(O,Z,30+i*60) for i in range(6)])
    blank=barrel().intersect(tube(6,-L,L,2.15))
    tread=blank.val().cut(core)
    return core,tread

def ramp(s,tool=False):
    # Flat axially removable tooth. Its lower face is normal to the pin.
    # Net x,z are wheel coordinates for hand +1. All nine enter together.
    a,b,y,r=(8.93,12.65,22.64,2.15) if tool else (9.14,12.44,22.90,1.88)
    face=cq.Workplane("XZ",origin=(0,y+2*r,0)).polyline(
        [(a,s*sqrt(2)-a),(b,s*sqrt(2)-b),(b,18 if tool else 15.05),(a,18 if tool else 15.05)]
        ).close().extrude(2*r)
    if not tool:
        # Rounded tooth fits inside the window including its angled end.
        pad=tube(1.61,8,16).translate((10.74,24.8,0))
        face=face.intersect(pad).edges("<Z").fillet(.16)
    return face.val()

def printed_post():
    """Refit the closed control net to a shorter pin and thicker throat."""
    patch=surface(True)
    for i in range(1,patch.NbUPoles()+1):
        for j in range(1,patch.NbVPoles()+1):
            p=patch.Pole(i,j)
            x,y,z=p.Coord()
            if j<=8:
                # Keep the entire root of the eye behind the retaining ramp.
                lower=13.37+max(0.,-y-.45)*.026
                z=lower+(z-14.1)*(.98 if j<3 else .58)
                if j>=3:
                    k=min(i-1,patch.NbUPoles()-i+1)
                    if k<3:z=lower
                    elif k<6:z=lower+(z-lower)*(k-2)/4
                if j>=7:
                    z+=max(0,1-k/8)*RISE*(.56 if j==7 else 1.)
                x*=1.06
            else:
                shift=FOOT_SHIFT/sqrt(2)
                z-=shift
                x+=shift
            k=min(i-1,patch.NbUPoles()-i+1)
            if 7<=j<=9:
                y-=(.30,1.,.32)[j-7]*CUTBACK*max(0,1-k/8)
            patch.SetPole(i,j,gp_Pnt(x,y,z))
    u,U,v,V=patch.Bounds()
    flank=cq.Face(BRepBuilderAPI_MakeFace(patch,1.e-7).Face())
    edge=cq.Edge(BRepBuilderAPI_MakeEdge(patch.VIso(V)).Edge())
    foot=cq.Face.makeFromWires(cq.Wire.assembleEdges([edge]))
    # Revolve the very same equatorial curve that ends the web.
    meridian=BRepBuilderAPI_MakeEdge(patch.VIso(v),u-1,(U+u)/2-1).Edge()
    top=cq.Shape.cast(BRepPrimAPI_MakeRevol(meridian,gp_Ax1(gp_Pnt(*O),gp_Dir(*Z)),pi).Shape())
    shell=cq.Shell.makeShell([flank,foot,*top.Faces()])
    body=cq.Solid.makeSolid(shell)
    if body.Volume()<0:body=cq.Solid(body.wrapped.Reversed())
    from OCP.BRep import BRep_Tool
    assert body.isValid() and BRep_Tool.IsClosed_s(shell.wrapped)
    return cq.Workplane("XY").add(body)


@lru_cache(None)
def post(outside):
    # Both eyes start with the same smooth closed B-spline web. The
    # outer eye is drilled through, then relieved for its removable stop.
    p=printed_post()
    p=p.union(tube(1.62,THRUST,13.80).faces("<Z").edges().fillet(.15),clean=False)
    p=p.cut(tube(BORE,12.6,20 if outside else TIP),clean=False)
    obj=inclined(p.val(),1)
    if outside:
        obj=obj.cut(ramp(14.97,True))
        obj=obj.cut(cq.Solid.makeBox(40,40,6,(-20,0,FACE-.16)))

    else:
        obj=obj.rotate(O,Y,180)
    assert obj.isValid() and len(obj.Solids())==1
    return obj

def base():
    # Tubular front and back with an internal web for the hex register.
    rim=tube(ROOT,-14.05,FACE,16.68).edges("%Circle").fillet(.24)
    rim=rim.union(tube(17.3,JOIN,12.65,10.62))
    rim=rim.union(tube(12.8,JOIN,-3.28)).cut(hexagon(18.28,-7,-3.15))
    rim=rim.cut(tube(9.,-4.,14.))
    for part in bolts(tube(1.18,-7,14).val()):
        rim=rim.cut(part)
    # Pass-through lightening windows. Keep generous bearing columns
    # behind the three screw heads and leave no resin traps.
    for p in ring(tube(2.24,-7,14).val().translate((0,-13.65,0)),3):
        rim=rim.cut(p)
    # Ease the waist back into the bearing lands with zero slope.
    cutter=(cq.Workplane("XZ").moveTo(18.24,-.2).lineTo(18.24,1.5)
        .bezier([(18.24,2.4),(18.24,3.3),(18.70,4.2),(18.70,5.1),(18.70,6.)],includeCurrent=True)
        .lineTo(19.,6.).lineTo(19.,-.2).close().revolve(360,(0,0),(0,1))).val()
    return rim.val().cut(cutter).cut(cutter.mirror("XY")).clean()

def body():
    eyes=ring(post(False))+ring(post(True))
    s=base().fuse(*eyes)
    assert s.isValid() and len(s.Solids())==1
    edges=[]
    for e in s.Edges():
        if e.geomType()!="BSPLINE" or e.Length()>32:continue
        pts=[e.positionAt(t/10) for t in range(11)]
        if all(abs((p.x*p.x+p.y*p.y)**.5-ROOT)<1e-4 and abs(p.z)>6.5 for p in pts):
            edges.append(e)
    print("Root lengths",sum(e.Length() for e in edges),flush=True)
    assert 18*21<sum(e.Length() for e in edges)<18*26
    return s.Solids()[0].fillet(.50,edges)

def keeper():
    from .print_cap import crown
    ringplate=tube(17.9,FACE,TOP,9.65).edges("%Circle").fillet(.34)
    ringplate=ringplate.union(tube(16.48,12.65,14.8,10.0))
    # Rounded-ended ribs aligned with each stop, tied to the ring.
    x,y=10.79,24.78
    r=(x*x+y*y)**.5
    from math import atan2,degrees
    reach=26.28
    arm=(cq.Workplane("XY",origin=(0,0,FACE)).center(x*(reach+15)/(2*r),y*(reach+15)/(2*r))
        .slot2D(reach-15+4.8,4.8,degrees(atan2(y,x))).extrude(TOP-FACE))
    arm=arm.edges("%Circle or %Line").fillet(.55)
    arm=arm.union(ramp(TIP))
    plate=ringplate.val().fuse(*ring(arm.val())).clean()
    cut=tube(2.27,14.2,20).union(tube(1.18,12,14.3))
    plate=plate.cut(*bolts(cut.val()))
    mouths=[e for e in plate.Edges() if e.geomType()=="CIRCLE" and
            abs(e.Center().z-TOP)<1.e-6 and abs(e.radius()-2.27)<1.e-6]
    assert len(mouths)==3
    plate=plate.fillet(.20,mouths)
    # A turned bead frames the turbine and ties the nine arms together.
    lip=tube(17.61,TOP-.21,TOP+.35,16.88).faces(">Z").edges().fillet(.31)
    return plate.fuse(lip.val(),crown(TOP,ring)).clean()

def coupon():
    # Print with the same tilt as the core. Four seats and three shaft
    # sockets from tight to loose. Counterbores match the roller seat depth.
    strip=cq.Workplane("XY").box(42,32,2).edges("|Z").fillet(2).translate((0,4,1))
    for x,d in zip((-15,-5,5,15),(3.94,3.98,4.02,4.06)):
        strip=strip.union(tube(3.04,1.8,5).translate((x,6,0)))
        strip=strip.cut(tube(d/2,2.2,6).translate((x,6,0))).cut(tube(1.25,-1,3).translate((x,6,0)))
    for x,extra in zip((-13,0,13),(.04,.12,.20)):
        strip=strip.union(tube(5.04,1.8,8).translate((x,-5,0)))
        strip=strip.cut(socket_tool(2.7+extra/2,3.7+extra,-1,9).translate((x,-5,0)))
    # Three pin gauges, three blind magnet wells, and the actual nut
    # and button-head profiles. Check fittings before using a full build.
    for x,r in zip((-16,-12,-8),(BORE-.02,BORE,BORE+.02)):
        strip=strip.cut(tube(r,-1,3).translate((x,16,0)))
    for x,r in zip((-4,-1,2),(.545,.565,.585)):
        strip=strip.cut(tube(r,.85,3).translate((x,16,0)))
    for x,shape in ((8.,hexagon(4.18,1.15,4.0)),(16.,tube(2.27,.5,4.0))):
        strip=strip.union(tube(3.14,1.8,3.).translate((x,16,0)))
        strip=strip.cut(shape.translate((x,16,0))).cut(tube(1.18,-1,4).translate((x,16,0)))
    return strip.val().cut(tube(1.15,-1,3).translate((-19,10,0)).val())

def drop_collapsed(path):
    # OCCT may generate a zero-area facet at the pole of a revolved
    # B-spline. Remove only triangles with identical IEEE float vertices.
    import numpy as np
    raw=path.read_bytes()
    cells=np.frombuffer(raw,dtype=[("v","<f4",(4,3)),("tag","<u2")],offset=84)
    v=cells["v"][:,1:,:]
    keep=~np.any((np.roll(v,-1,axis=1)==v).all(axis=2),axis=1)
    if not keep.all():
        path.write_bytes(raw[:80]+int(keep.sum()).to_bytes(4,"little")+cells[keep].tobytes())

def triangulate_face(path):
    # Mesh shared CAD edges once. Per-face tessellation can leave seams
    # along the rolling-ball fillet on the oblique tooth end.
    import gmsh
    gmsh.initialize()
    try:
        gmsh.option.setNumber("General.Terminal",0)
        gmsh.option.setNumber("General.NumThreads",1)
        gmsh.model.add(path.stem)
        tree=gmsh.model.occ.importShapes(str(path))
        gmsh.model.occ.synchronize()
        assert len(tree)==1
        for k,v in dict(MeshSizeFromCurvature=42,MeshSizeMin=.060,MeshSizeMax=.35,Binary=1).items():
            gmsh.option.setNumber("Mesh."+k,v)
        gmsh.model.mesh.generate(2)
        gmsh.write(str(path.with_suffix(".stl")))
    finally:
        gmsh.finalize()

def save(name,part,printable=True):
    assert part.isValid() and len(part.Solids())==1,(name,len(part.Solids()))
    step=CAD/(name+".step")
    part.exportStep(str(step))
    p=cq.importers.importStep(str(step)).val()
    assert p.isValid() and len(p.Solids())==1 and abs(part.Volume(1.e-7)-p.Volume(1.e-7))<.02,name
    if printable and name.startswith("face-"):
        triangulate_face(step)
    elif printable:
        p.exportStl(str(CAD/(name+".stl")),tolerance=.008,angularTolerance=.09,relative=False)
        drop_collapsed(CAD/(name+".stl"))
    print(name,round(p.Volume(),2),flush=True)

def build(which):
    if which=="rim" or which=="face":
        part=(body if which=="rim" else keeper)()
        for h in (1,-1):
            save(which+"-"+HANDS[h],part if h==1 else part.mirror("YZ"))
    if which=="small":
        core,tread=roller()
        save("core",core)
        save("silicone",tread,False)
        save("drive",carrier())
        save("target",target())
        save("coupon",coupon())
        for tag,p in stock().items():save(tag,p,False)

if __name__=="__main__":
    import sys
    for job in sys.argv[1:] or ["small","face","rim"]:build(job)
