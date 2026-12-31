"""BD. Five preformed AF01 to AA01 wires. Dimensions in mm."""
import math

TAGS=tuple(f"AA1.{i}" for i in range(1,6))
RADIUS=6.55
TIP=.78
PAD_Z=59.57
BED=.11
BARE=3.50
ROOT_CUT=.70


def spec(name):
    # AWG, jacket radius incl allowance, strand envelope radius,
    # conservative inside bend, Belden order code.
    assert name in TAGS
    if name==TAGS[0]:return 22,.72,.40,5.588,"39122 010100"
    color=("009","005","013","004")[TAGS.index(name)-1]
    return 26,.59,.25,4.572,"39126 "+color+"100"


def route(tag,x,y,target):
    awg,r,core,limit,pn=spec(tag)
    tx,ty,tz=target
    assert abs(x-tx)<1e-6 and abs(tz-PAD_Z)<1e-6 and y==-36
    top=tz+core+BED
    # Tilt away from the card to make room for a horizontal lap on
    # each surface land. Both tangent arcs lie in one plane.
    knee=48.85
    out=5.25
    theta=math.atan2(out,top-knee)
    cuts=[RADIUS*math.tan(a/2) for a in (theta,theta+math.pi/2)]
    assert RADIUS-r>limit and knee-cuts[0]>46+ROOT_CUT+.3
    assert math.hypot(out,top-knee)>sum(cuts)
    assert y-out+cuts[1]<ty-1.25
    return [(x,y,46),(x,y,knee),(x,y-out,top),(tx,ty+TIP,top)],r,awg,cuts


def lap(body,point,r):
    import cadquery as cq
    x,y,_=point
    # Cross section of the solder envelope along a 1.81 mm wetting
    # length. The bare core lies over a thin solder bed on the land.
    half=r+.22
    t=BED+r*.85
    profile=[(-half,0),(half,0),(half-.08,.08),(.8*r,t),
             (-.8*r,t),(-half+.08,.08)]
    joint=(cq.Workplane("XZ",origin=(x,y+.11,PAD_Z))
           .polyline(profile).close().extrude(1.81).val())
    return body.fuse(joint).clean()
