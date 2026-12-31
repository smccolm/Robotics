"""AQ · Compact B12. All coordinates are installed mm."""
import math
import numpy as np
from scipy.optimize import brentq

# DevKitC-1 v1.1 DXF pad 1 center at (4,61.65), J1/J3 origin at 34.63.
# Fig 10-2. Module top is 19.2 - 16.51 - 1.50 above the first pad.
TOP=round(34.63-61.65-(19.2-16.51-1.50),4)
BOARD=58.65
SOCKET=(round(TOP+2.46,4),6.,61.30)
MAST=(-119.,-6.,67.)
RADIUS=.95
PLUG=2.69
NOMINAL=150.
SLEEVE=6.2
CRIMP=5.5


def tangents(points,radii):
    legs=np.diff(points,axis=0)
    length=np.linalg.norm(legs,axis=1)
    v=legs/length[:,None]
    angle=np.arccos(np.clip((v[1:]*v[:-1]).sum(axis=1),-1,1))
    cuts=radii*np.tan(angle/2)
    spans=length-np.r_[0.,cuts]-np.r_[cuts,0.]
    return float(spans.sum()+angle@radii),cuts.tolist(),spans


def layout(swing):
    return [SOCKET,(-41.,6.,61.30),(-61.,-swing,64.4),(-100.,20.,65.8),
            (-129.,20.,49.55),(-119.,-6.,49.55),MAST]


RADII=[14.,14.,14.,11.2,11.2]
def route(mm=NOMINAL):
    def error(swing):
        return tangents(layout(swing),RADII)[0]+PLUG/2-mm
    swing=brentq(error,0.,32.)
    path=layout(swing)
    length,cuts,spans=tangents(path,RADII)
    if min(spans)<=0 or spans[0]<=CRIMP or spans[-1]<=SLEEVE:
        raise ValueError("The cable would bend inside a termination")
    return path,cuts,spans,length

def jacket(path,points):
    """Outside insulation begins at the cable exit on each metal fitting."""
    first=np.add(path[0],[-CRIMP,0.,0.])
    last=np.add(path[-1],[0.,0.,-SLEEVE])
    axial=np.r_[0.,np.cumsum(np.linalg.norm(np.diff(points,axis=0),axis=1))]
    return np.vstack((first,np.asarray(points)[(axial>CRIMP+1e-6)&(axial<axial[-1]-SLEEVE-1e-6)],last))


def parts():
    """External envelopes in installed coordinates. No hidden RF dielectric model."""
    import cadquery as cq
    from mechanics import slab,ring
    gold,steel="#d7ac55","#b5bfca"
    substrate=slab(19.2,18.,.8,r=.14).val().translate((TOP+9.6,0,BOARD))
    # Both 14-position edges and the 12 pads toward USB, pitch 1.27.
    lands=[]
    edges=[(TOP+1.19+i*1.27,sign*9) for sign in (-1,1) for i in range(14)]
    edges.extend((TOP+19.2,(i-5.5)*1.27) for i in range(12))
    for x,y in edges:
        hole=cq.Solid.makeCylinder(.275,.8,(x,y,BOARD))
        land=ring(.275,.8,.225).val().translate((x,y,BOARD))
        lands.append(land.intersect(substrate))
        substrate=substrate.cut(hole)
    yield "AQ_PCB",substrate,"#183b36"
    yield "AQ_lands",cq.Compound.makeCompound(lands),gold
    # Exposed solder toes only. Pad width follows the DevKit DXF. The
    # concave profile and fill height are illustrative process assumptions.
    toe=(cq.Workplane("XZ").moveTo(0,0).lineTo(.44,0).lineTo(.44,.04)
         .threePointArc((.14,.18),(0,.48)).close().extrude(.37,both=True).val())
    solder=[]
    for i,(a,b) in enumerate(edges):
        normal=0 if i>=28 else (-90 if i<14 else 90)
        solder.append(toe.rotate((0,0,0),(0,0,1),normal).translate((a,b,BOARD)))
    yield "AQ_toes",cq.Compound.makeCompound(solder),steel
    from interfaces import PINS,SQ
    collar=cq.Solid.makeCone(.68,.48,.35).cut(slab(SQ,SQ,.4).val())
    joints=[collar.translate((u,v,BOARD)) for u in PINS for v in (-11.43,11.43)]
    yield "AQ_headers",cq.Compound.makeCompound(joints),steel
    # Espressif 1.8 Fig 10-2. The cutout clears the antenna socket.
    can=cq.Workplane("XY").polyline([(0,0),(17.5,0),(17.5,15.65),
        (4.4,15.65),(4.4,10.75),(0,10.75)]).close().extrude(2.4)
    can=can.edges("|Z").fillet(.26).edges(">Z").fillet(.18)
    yield "AQ_shield",can.val().translate((TOP+.6,-7.9,BOARD+.8)),steel
    x,y,z=SOCKET
    h=BOARD+.8
    yield "AQ_insulator",slab(2.6,2.6,.35,r=.3).val().translate((x,y,h)),"#f5eee1"
    yield "AQ_socket",ring(1.,.90,.74).val().translate((x,y,h+.35)),gold
    yield "AQ_pin",ring(.23,.85).val().translate((x,y,h+.35)),gold
    # 2.10 high C933 plug with a relieved mating recess. Mated height,
    # crimp dimensions and sleeve diameter remain inspection assumptions.
    plug=ring(PLUG/2,2.10).edges(">Z").fillet(.12)
    plug=plug.cut(ring(1.045,.55)).translate((x,y,z-1.15))
    def barrel(r,start,end):
        return cq.Solid.makeCylinder(r,end-start,(x-start,y,z),(-1,0,0))
    neck=barrel(.98,.84,CRIMP)
    # Keep the mating bore clear through the underside of the neck.
    cap=plug.val().fuse(neck).cut(cq.Solid.makeCylinder(1.045,.55,(x,y,z-1.15)))
    yield "AQ_plug",cap.clean(),gold
    bands=[barrel(1.12,a,b).cut(barrel(.98,a,b)) for a,b in ((2.,2.85),(3.12,4.16),(4.5,5.5))]
    yield "AQ_crimp",cq.Compound.makeCompound(bands),steel
    tail=ring(1.35,SLEEVE).edges("<Z").chamfer(.15).translate((MAST[0],MAST[1],MAST[2]-SLEEVE))
    yield "AQ_ferrule",tail.val(),steel
