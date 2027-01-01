"""Compact wheel post, in the local roller frame (Z parallel to the screw).
All dimensions in mm. Hand +1 here, mirrored before the bore is tapped.
"""
from math import cos,sin,pi,sqrt,radians
import cadquery as cq
from OCP.Geom import Geom_BSplineSurface
from OCP.gp import gp_Pnt
from OCP.TColgp import TColgp_Array2OfPnt
from OCP.TColStd import TColStd_Array1OfReal,TColStd_Array1OfInteger
from OCP.BRepBuilderAPI import BRepBuilderAPI_MakeFace,BRepBuilderAPI_MakeEdge
from OCP.BRepPrimAPI import BRepPrimAPI_MakeRevol
from OCP.gp import gp_Ax1,gp_Dir
from mecanum_cad import O,Y,Z,tube,hexagon
from pathlib import Path

FAB=Path(__file__).resolve().parent/"cad"/"wheel"
LEAD=.25
LENGTH=5*LEAD
TIP=-15.84
BLIND=16.08
from rolling_cad import D
from thread import thread

START=14.28
SEAT=START+LENGTH
TOP=SEAT+.42
LIP=TOP+.22
HEAD=1.41
HOLE=1.51
BIT=SEAT-.22


def pin():
    shaft=tube(D/2,TIP,START-.13).faces("<Z").edges().chamfer(.10)
    neck=tube(.91,START-.19,START+.10)
    flank=thread(LENGTH,False,2.5,LEAD).translate((0,0,START))
    head=tube(HEAD,SEAT,TOP).faces(">Z").edges().fillet(.085)
    return (shaft.union(neck).union(flank,clean=False).union(head,clean=False)
            .cut(hexagon(1.36,BIT-.10,18),clean=False))


def array(cls,values):
    result=cls(1,len(values))
    for i,v in enumerate(values):result.SetValue(i+1,v)
    return result


def surface(blind):
    # One periodic control net wraps the entire post. The two sides of the
    # equator share a meridian. Keep the shoulder and nose flats for the
    # bearing abutment and the rounded socket mouth.
    common=[(0,14.10),(.76,14.10),(1.38,14.10),(1.78,14.11),(1.92,14.50)]
    profile=common+(
        [(1.90,14.88),(1.83,15.32),(1.72,15.88),(1.58,16.41),(1.30,16.62),
         (.82,16.70),(.39,16.70),(0,16.70)] if blind else
        [(1.92,14.91),(1.84,15.32),(1.79,15.64),(1.78,16.03),(1.76,LIP),
         (1.67,LIP),(1.52,LIP),(0,LIP)])
    profile+=[(-x,z) for x,z in profile[-2:0:-1]]
    n=len(profile)
    # Control rings under the head. Delay opening the throat until the
    # surface has passed the roller envelope. Carry the front face of the
    # screw surround below the full circular mouth.
    rings=[]
    for depth,flare in ((0,0),(.31,0),(1.02,-.12),(1.68,.12),(2.16,.55),(2.68,.88),(3.4,1.32),(4.72,1.61)):
        row=[]
        for j,(x,z) in enumerate(profile):
            k=min(j,n-j)
            a=j*2*pi/n
            dx=flare*sin(a)
            dz=0
            if depth>2.2:
                dz=(depth-2.16)*(.17*max(0,min(1,(k-4)/4))-.015)
                dx-=.24*(depth-2.16)
            if not blind and k>=7:
                if depth<4:dz=0
                else:dz+=.36
                if depth>2.2:dx+=.15*(depth-2.16)
            if depth>=1.02:
                dx+=x*min(.63,(depth-.6)*.35)
                if k>=7:dz+=min(1.64,(depth-.6)*.85)*min(1,(k-6)/3)
            if k<=6 and depth>=1:
                dz+=min(.36,(depth-.40)*.28)
                dz+={
                  1.02:(0,.0,.04,.34,.27,.15,.06),
                  1.68:(.04,.13,.48,.77,.65,.38,.16),
                  2.16:(.58,.69,.98,1.02,.84,.54,.235),
                  2.68:(1.04,1.05,1.06,1.06,.85,.50,.23),
                  3.4:(1.06,1.08,1.1,1.05,.89,.52,.21),
                  4.72:(1.39,1.36,1.34,1.26,1.02,.76,.39)
                }[depth][k]
            if depth>=3.4:
                # Widen on the unloaded side, clear of the roller and tool.
                rise= (.92 if depth==3.4 else 1.10)*min(1,max(0,(k-5)/4))
                dz+=rise
                dx+=rise*.62
            row.append((x+dx,-depth,z+dz))
        rings.append(row)
    # The post is inclined 45 degrees to the axle. Construct its foot
    # normal to the rim, then transform back into roller coordinates.
    c,s=cos(radians(24.38)),sin(radians(24.38))
    for r,width,height,centre in ((20.55,4.31,2.80,11.09),(19.05,4.52,2.71,10.99),(17.63,4.62,2.61,10.94)):
        row=[]
        for j in range(n):
            a=j*2*pi/n-radians(149)
            f=3/(2+cos(2*pi/n))
            x=width*f*cos(a)
            z=centre+height*f*sin(a)
            X=c*x+s*r
            row.append(((X-z)/sqrt(2),r*c-x*s-24.8,(X+z)/sqrt(2)))
        rings.append(row)
    m=len(rings)
    poles=TColgp_Array2OfPnt(1,n,1,m)
    for j,row in enumerate(rings):
        for i,p in enumerate(row):
            poles.SetValue(i+1,j+1,gp_Pnt(*p))
    knots=lambda v:array(TColStd_Array1OfReal,v)
    mult=lambda v:array(TColStd_Array1OfInteger,v)
    return Geom_BSplineSurface(poles,knots(range(n+1)),knots(range(m-2)),
        mult([1]*(n+1)),mult([4]+[1]*(m-4)+[4]),3,3,True,False)


def support(blind):
    patch=surface(blind)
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


def pocket():
    r=.09
    return (cq.Workplane("XZ").moveTo(0,SEAT).lineTo(HOLE,SEAT)
        .lineTo(HOLE,LIP-r).threePointArc((HOLE+r-r/sqrt(2),LIP-r+r/sqrt(2)),(HOLE+r,LIP))
        .lineTo(HOLE+r,19).lineTo(0,19).close().revolve(360,(0,0),(0,1)))

def tap():
    return thread(LENGTH+LEAD,True,2.5,LEAD).translate((0,0,START))


if __name__=="__main__":
    from compact_rims import make
    from concurrent.futures import ProcessPoolExecutor
    FAB.mkdir(exist_ok=True, parents=True)
    cq.exporters.export(pin().val(),str(FAB/"O03.step"))
    with ProcessPoolExecutor(4) as pool:
        tasks=[pool.submit(make,h,s,impact=True) for h in (-1,1) for s in (-1,1)]
        for task in tasks:task.result()
