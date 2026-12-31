"""JST XH on AF01. Published envelopes, estimated interiors. Millimetres.
Local +Z points out from the board, -Y faces the key, pin 1 at +X.
See fabrication/compact/Connectors.md for dimensions and assumptions.
"""
from functools import lru_cache
from math import atan2,degrees
import cadquery as cq
from deck import PADS

XH=["FL","FR","RL","RR","ENCF","ENCR","PING","CAM","BLE","FAN"]
TOP=("CAM","BLE","FAN")
PITCH=2.5
TRAVEL=5.5
FACE=9.8
UPPER=46.
LOWER=44.4
WIDTH=2.8
DEPTH=2.30


def box(w,d,h,x=0,y=0,z=0):
    return cq.Solid.makeBox(w,d,h,(x-w/2,y-d/2,z))


def tube(r,z,h,bore=0):
    a=cq.Solid.makeCylinder(r,h,(0,0,z))
    return a.cut(cq.Solid.makeCylinder(bore,h+.2,(0,0,z-.1))) if bore else a


def ports(ref):
    return [p[1:3] for k,p in sorted(PADS.items()) if k.split('.')[0]==ref]


def station(ref):
    points=ports(ref)
    (x,y),(x2,y2)=points[:2]
    angle=degrees(atan2(y-y2,x-x2))
    assert abs((x2-x)**2+(y2-y)**2-PITCH**2)<1.e-6
    u,v=points[-1]
    return ((x+u)/2,(y+v)/2,UPPER if ref in TOP else LOWER),angle


def place(ref,part):
    p,a=station(ref)
    if ref not in TOP:part=part.rotate((0,0,0),(1,0,0),180)
    return part.rotate((0,0,0),(0,0,1),a).translate(p)


def relief(tray):
    # Two blind obrounds from the lower face of AF07. Preserve the upper
    # bearing surface below the M1.6 bosses. No change to deck drill centres.
    for ref in ("RL","RR"):
        (x,y,_),_=station(ref)
        cutter=(cq.Workplane("XY").slot2D(PITCH+WIDTH,WIDTH,90).extrude(DEPTH+.1)
                .translate((x,y,UPPER-.1)).val())
        tray=tray.cut(cutter)
    return tray


@lru_cache(None)
def shells(n):
    span=(n-1)*PITCH
    positions=[span/2-i*PITCH for i in range(n)]
    # Footprint per JST and KiCad. Wafer underside relieved between feet.
    shroud=box(span+4.9,5.75,7,0,.525)
    keys=[-span/2,span/2] if n>2 else [0.]
    cuts=[box(span+3.54,4.43,5.5,0,.525,1.85)]
    for x in positions:
        cuts.extend([box(.68,.68,2.6,x,0,-.1),box(1.6,6,.4,x,.525,-.05)])
    for x in keys:cuts.append(box(1.25,1,5.3,x,-2.03,2.0))
    for sign in (-1,1):cuts.append(box(1,.97,2.65,sign*(span/2+2.15),-.89,4.6))
    shroud=shroud.cut(*cuts)
    # Plug is 7.75 high. At full insertion the foot stands 2.05 off the PCB.
    root=FACE-7.75
    plug=box(span+3.2,4.1,7.0,0,.525,root)
    top=box(span+4.8,5.7,.75,0,.525,9.05)
    ribs=[box(.9,.9,6.55,x,-1.87,2.65) for x in keys]
    plug=plug.fuse(top,*ribs).clean()
    holes=[]
    for x in positions:
        holes.extend([box(2.01,2.64,7.7,x,.035,2.30),
                      box(1.28,1.28,.5,x,0,1.93),
                      box(1.1,.7,1.12,x,1.65,4.42)])
    # Pin-one indexing mark in the top lip.
    mark=(cq.Workplane("XY").polyline([(-.53,0),(.53,0),(0,.65)])
          .close().extrude(.25).translate((span/2,2.15,9.62)).val())
    plug=plug.cut(mark,*holes)
    for p in (plug,shroud):
        assert p.isValid() and len(p.Solids())==1
    return shroud,plug


@lru_cache(None)
def pin():
    # 0.64 square, 3.4 tail, chamfered insertion tip.
    return (cq.Workplane("XY").rect(.64,.64).extrude(9.95)
            .edges(">Z").chamfer(.19).edges("<Z").chamfer(.08)
            .translate((0,0,-3.4)).val())


@lru_cache(None)
def termination(motor):
    """Contact zones only. Beam preload and the crimp profile need a sample."""
    r,bare=(.74,.37) if motor else (.55,.24)
    # Formed box with two opposed spring lands touching the square pin.
    shell=box(1.8,2.35,4.12,0,0,2.37).cut(box(1.5,2.05,4.5,0,0,2.25))
    def beam(s):
        return (cq.Workplane("XZ").polyline([(s*x,z) for x,z in [
            (.78,2.65),(.78,3.15),(.46,4.05),(.46,4.82),(.73,5.72),
            (.6,5.76),(.32,4.84),(.32,4.02)]]).close().extrude(.76)
            .translate((0,.38,0)).val())
    # Back strap connects the two crimp barrels to the spring box.
    strap=box(.88,.17,2.32,0,1.07,6.3)
    crimp=tube(bare+.18,6.79,1.21,bare)
    cuff=tube(r+.16,8.,.87,r)
    web=box(.40,1.05-bare,1.12,0,(1.05+bare)/2,6.82)
    ear=box(.40,1.05-r,.74,0,(1.05+r)/2,8.05)
    contact=shell.fuse(beam(-1),beam(1),strap,web,ear,crimp,cuff).clean()
    assert contact.isValid() and len(contact.Solids())==1
    return contact,tube(bare,6.79,1.21),tube(r,8.,1.80)


def parts():
    from compact_wires import PALETTE
    for ref in XH:
        pts=ports(ref)
        n=len(pts)
        header,plug=shells(n)
        yield "Header_"+ref,place(ref,header),"#d5d2be"
        yield "Plug_"+ref,place(ref,plug),"#f0eedf"
        motor=ref in ("FL","FR","RL","RR")
        contact,wire,jacket=termination(motor)
        for j in range(n):
            k=ref+"."+str(j+1)
            x=((n-1)*.5-j)*PITCH
            color=("#374855" if j else "#d38136") if motor else PALETTE.get(PADS[k][0],"#7198aa")
            for label,p,c in (("Pin_",pin(),"#acb4bb"),("Terminal_",contact,"#b4b9bc"),
                    ("Core_",wire,"#bc7641"),("Sleeve_",jacket,color)):
                yield label+k,place(ref,p.translate((x,0,0))),c
