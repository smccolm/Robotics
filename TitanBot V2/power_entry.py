"""Compact BA. Belden 83008 routes and Phoenix Contact 5442248 installed envelope.

Outer dimensions, pin pitch and strip length are catalogue data. Internal
features, driver and wire compression are engineering assumptions in mm.
"""
from functools import lru_cache
from math import cos,sin,tan,radians,pi
import cadquery as cq

MIN_INNER=6.1
STRIP=5.
FRONT=48.52
POST=FRONT+3.60
YS=(-1.8,1.7)
Z=64.
OPEN=.50
FEED=.20
PITCH=.40
CORE=.48
JAW=.45
BLOCK="Servo/AA01_J3_1"
GREEN="#258982"
METAL="#bbc4cc"
TIN="#d0c6ad"


def elbow(x,y,target,r=7.32,angle=30.5,flat=.33):
    """Two opposed circular arcs with a tangent straight between them."""
    a=radians(angle)
    t1=r*tan(a/2)
    t2=r*tan((pi/2+a)/2)
    enter=target[2]-r*(1+2*sin(a))-flat*cos(a)
    exit_x=x+r*(2*cos(a)-1)-flat*sin(a)
    return [(x,y,enter+t1),(exit_x-t2,y,target[2])],[t1,t2]


def battery(j,x,y,target):
    # Deliberately retain straight exits at both the PCB and XT30.
    h=9.65+3.3*j
    points=[(x,y,44.4),(x,y,36),(-32,y,36),(-8-1.75*j,h,36),(target[0],h,36),target]
    return points,[7.40,7.70,6. if j==0 else 10.25,7.5 if j==0 else 10.]


def box(x0,x1,y,half,z0,z1):
    return cq.Solid.makeBox(x1-x0,2*half,z1-z0,(x0,y-half,z0))


def axial(r,x0,x1,y,z):
    return cq.Solid.makeCylinder(r,x1-x0,(x0,y,z),(1,0,0))


def vertical(r,x,y,z0,z1):
    return cq.Solid.makeCylinder(r,z1-z0,(x,y,z0))


def strand(y,crush=1.):
    # Clip just the contact zone. No constitutive model of the strands.
    wire=axial(CORE,FRONT,FRONT+STRIP,y,Z)
    h=CORE-crush*(CORE-JAW)
    if crush>0:
        wire=wire.cut(box(50.0,54,y,.8,Z+h,Z+1),box(50.0,54,y,.8,Z-1,Z-h))
    return wire


def yoke(y):
    sleeve=box(50.96,53.28,y,1.225,63.13,66.08)
    gap=box(50.8,53.4,y,1.015,Z-JAW,65.5)
    return sleeve.cut(gap,vertical(.72,POST,y,65.45,66.18))


def busbar(y):
    # Rear return of the stamped bar leads to the existing 0.9 x 0.5 post.
    bar=box(50.02,54.50,y,.95,Z+JAW,64.90)
    return bar.fuse(box(54.,54.50,y,.95,60.5,64.90),
                    box(51.67,54.50,y,.63,60.3,60.8),
                    box(51.67,52.57,y,.25,59.57,60.62)).clean()


def joint(y):
    # Plated hole fill and wave-solder fillet up to the top copper.
    # The rectangular post is subtracted, never buried in a second solid.
    base=cq.Solid.makeCone(.61,1.10,.95,(POST,y,57.05))
    fill=vertical(.55,POST,y,57.99,59.57)
    return base.fuse(fill).cut(box(51.67,52.57,y,.25,56.98,59.7)).clean()


def screw(y):
    head=vertical(1.34,POST,y,66.30,67.61)
    head=head.cut(box(50.6,53.65,y,.24,67.08,67.75))
    return head.fuse(vertical(.72,POST,y,64.90,66.32)).clean()


def case():
    shell=box(FRONT,FRONT+7.3,-.05,3.75,59.57,68.07)
    for y in YS:
        shell=shell.cut(axial(1.21,FRONT-.1,50.1,y,Z-.2),
                        box(49.96,54.65,y,1.30,60.20,66.23),
                        vertical(1.46,POST,y,65.20,68.15),
                        box(51.67,52.57,y,.25,59.50,60.40))
    return shell.clean()


@lru_cache(None)
def replacements():
    p={BLOCK:(case(),GREEN)}
    for i,y in enumerate(YS,1):
        p[f"Servo/AA01_J3_screw_{i}_1"]=(screw(y),METAL)
        p[f"Servo/BA_joint_{i}"]=(joint(y),METAL)
        p[f"Servo/BA_bar_{i}"]=(busbar(y),TIN)
        p[f"Servo/BA_sleeve_{i}"]=(yoke(y),METAL)
    for name,(body,_) in p.items():
        assert body.isValid() and len(body.Solids())==1,name
    return p
