"""AC rear bracket. World units in the drawing are mm from keel bottom."""
from xml.etree.ElementTree import SubElement as add

PANEL=-205.
Z=55.
ENDS=(-20.,20.)
GUARD=-222.
BOLT=-126.
MASS=.120     # bracket, two switches, contacts, tails and fastener allowance
AXLE=15.15
COM=(-184.,0.,53.)


def boxes():
    # Conservative contact envelopes, each follows the rigid chassis.
    yield "AC_panel",(-204,0,Z),(2,84,64)
    for i,s in enumerate((-1,1)):
        yield f"AC_rail{i}",(-162,36*s,51),(82,5,10)
        yield f"AC_guard{i}",(-213.5,40*s,Z),(17,4,54)
        yield f"AC_case{i}",(-180,20*s,Z),(46,26,40)
        yield f"AC_rocker{i}",(-212.5,20*s,Z),(15,26,50)


def attach(chassis,vec,mass=MASS):
    # Lump all the pieces into one rigid subassembly. Use a separate
    # inertial so the nominal electronics/deck inertia stays unchanged.
    body=add(chassis,"body",name="AC_mount",pos=vec(0,0,-AXLE*.001))
    size=(.101,.084,.064)
    diag=[mass*sum(t*t for j,t in enumerate(size) if i!=j)/12 for i in range(3)]
    add(body,"inertial",mass=str(mass),pos=vec(*(v*.001 for v in COM)),diaginertia=vec(*diag))
    for key,point,span in boxes():
        add(body,"geom",type="box",name=key,pos=vec(*(v*.001 for v in point)),
            size=vec(*(v*.0005 for v in span)))
