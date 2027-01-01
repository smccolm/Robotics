"""Integral turbine face for the P60 keeper, in local wheel millimetres."""
from math import cos, sin, radians
import cadquery as cq
from mecanum_cad import tube
from .cap_datums import BADGE_R, FIELD_R, FIELD_Z, CROWN

# The left hand is mirrored with the rest of the retainer.
WEB = 14.98
VANES = 9


def point(r, offset=0.):
    # Sweep rapidly near the button, then ease out towards the pin stops.
    a = radians(68.6 - 41*((17.0-r)/12.8)**2.85 + offset)
    return r*cos(a), r*sin(a)


def vent():
    # Both boundary curves follow the vane. Rounded corners leave a
    # continuous bridge into the fastening ring.
    def side(r, sign):
        half = 8.2 + (r-5)*.42
        return point(r, 20 + sign*half)
    stations = [5.00 + k*.435 for k in range(11)]
    p = (cq.Workplane("XY", origin=(0, 0, WEB-.8))
         .spline([side(r, -1) for r in stations])
         .threePointArc(point(stations[-1],20), side(stations[-1],1))
         .spline([side(r, 1) for r in stations[-2::-1]], includeCurrent=True)
         .threePointArc(point(stations[0],20), side(stations[0],-1))
         .close().extrude(4))
    return p.edges("|Z").fillet(.47).val()


def blade(z):
    # Sectional loft with an asymmetric crest. Both flanks run down
    # to the web, with a wider light-catching face on the trailing edge.
    wires = []
    for r, width, height in [(3.85,.48,.60),(4.65,.54,.81),(5.9,.70,.97),
                             (7.4,.88,1.03),(9.,1.05,.98),(11.,1.14,.83),
                             (12.7,1.12,.68),(14.1,1.19,.55),(15.4,1.33,.37),
                             (16.25,1.37,.15),(16.83,1.36,-.09)]:
        x,y = point(r)
        wp = cq.Workplane(cq.Plane(origin=(x,y,z),xDir=(-y,x,0),normal=(x,y,0)))
        w = width
        h = height
        section = (wp.moveTo(-w,-.28).lineTo(-w,-.05)
                   .bezier([(-w,h*.54),(-.86*w,h),(-.53*w,h)],includeCurrent=True)
                   .bezier([(.08*w,h),(.51*w,h*.08),(w,-.05)],includeCurrent=True)
                   .lineTo(w,-.28).close().val())
        wires.append(section)
    return cq.Solid.makeLoft(wires,ruled=False)


def crown(z, ring):
    # All relief lives above the drive and inside the existing face radius.
    web = tube(10.45,WEB,z).val().cut(*ring(vent()))
    opening = [e for e in web.Edges() if e.BoundingBox().zlen<1.e-5 and e.Length()<15]
    web = web.fillet(.18,opening)
    button = (tube(BADGE_R,z-.20,CROWN).faces(">Z").edges().fillet(.34)
              .cut(tube(FIELD_R,FIELD_Z,CROWN+.4)).faces(">Z").edges().filter(lambda e:abs(e.radius()-FIELD_R)<1.e-5).fillet(.135))
    disk = web.fuse(button.val(),*ring(blade(z))).clean()
    assert disk.isValid() and len(disk.Solids())==1
    return disk
