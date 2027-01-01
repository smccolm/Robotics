"""Landed wheel trial. Positive local z points away from the wheel mid-plane.
The guards thread into the two rim mouths AFTER all roller screws are seated.
"""
from functools import lru_cache
from pathlib import Path
import json
import cadquery as cq
from mecanum_cad import O,Y,Z,tube
from thread import thread
from . import post_checks as base
from .viewer_release import HERE
from wheel_process import HANDS

OUT = HERE/"landing"
CAD = OUT/"cad"
RADIUS = 29.80
PITCH = .5
DIAMETER = 35.5
START = 12.81
SEAT = 15.31
ID = 16.89
# Distinct cheek sections for encoder and projecting drawbar. The turned
# flanges have a full width contact band outside the roller-post envelope.
PROFILES = {
    "inside":[(ID,SEAT),(18.0,SEAT),(18.0,16.07),(25.2,16.07),
              (26.9,13.95),(RADIUS,13.95),(RADIUS,18.30),(23.,18.30),
              (19.6,17.35),(ID,17.35)],
    "outside":[(ID,SEAT),(18.0,SEAT),(18.0,16.07),(25.2,16.07),
               (26.9,13.95),(RADIUS,13.95),(RADIUS,19.25),
               (27.4,19.25),(26.4,23.95),(24.3,23.95),(24.3,19.25),
               (ID,19.25)]
}

def flip(s,side):
    return s.rotate(O,Y,180) if side=="inside" else s

@lru_cache(None)
def flange(side):
    blank=cq.Workplane("XZ").polyline(PROFILES[side]).close().revolve(360,(0,0),(0,1))
    # Round the exposed edges. Leave the seat and the bore datum sharp.
    for group,r in ((lambda x,z:x>28 or z>23,.57),
                      (lambda x,z:19<x<28 and z<23,.35)):
        blank=blank.edges("%Circle").filter(
            lambda e: group(e.BoundingBox().xmax,e.Center().z)).fillet(r)
    return blank.val()

@lru_cache(None)
def boss():
    return thread(SEAT-START,False,DIAMETER,PITCH).translate((0,0,START)).cut(
        tube(ID,START-.5,SEAT+.5),clean=False).val()

def guard(side):
    return flip(flange(side).fuse(boss()),side)

def rim(side,hand):
    name=("O01-" if side=="inside" else "O02-")+HANDS[hand]
    old=base.load(name)
    tool=thread(SEAT-START+PITCH,True,DIAMETER,PITCH).translate((0,0,START)).val()
    return old.cut(flip(tool,side))

def bush():
    # Steel-backed plain journal with finished liner. The small face
    # breaks preserve the retained mandrel and pusher engagement.
    return tube(2.50,-1.25,1.25,1.015).edges("%Circle").chamfer(.075).val()

def export(name,part):
    assert part.isValid() and len(part.Solids())==1,name
    target=CAD/(name+".step")
    part.exportStep(str(target))
    verify=cq.importers.importStep(str(target)).val()
    assert verify.isValid() and len(verify.Solids())==1 and abs(verify.Volume(1e-7)-part.Volume(1e-7))<.05,name
    print(name,round(verify.Volume(1e-7),3),flush=True)

@lru_cache(None)
def load(name):
    path=CAD/(name+".step")
    return cq.importers.importStep(str(path)).val() if path.is_file() else base.load(name)

def make():
    CAD.mkdir(parents=True,exist_ok=True)
    export("L01",bush())
    for side in PROFILES:
        export("L02" if side=="inside" else "L03",guard(side))
        for h in HANDS:
            export(("O01-" if side=="inside" else "O02-")+HANDS[h],rim(side,h))

if __name__=="__main__":
    make()
