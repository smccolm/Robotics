"""AE four-point rear guard. Dimensions in the installed keel reference, mm."""
from xml.etree.ElementTree import SubElement as add
from rear_mount import AXLE
MASS=.190
COM=(-186.,0.,49.)
SLIDE=15.

def envelopes():
    yield "AE_panel",(-204,0,55),(2,84,64)
    for i,s in enumerate((-1,1)):
        yield f"AE_guard_side{i}",(-213.5,40*s,55),(17,4,54)
        yield f"AE_guard_edge{i}",(-213.5,0,55+s*29.5),(17,72,5)
        yield f"AE_column{i}",(-127.5,36*s,23),(13,9,40)
        yield f"AE_case{i}",(-180,20*s,55),(46,26,40)
        yield f"AE_paddle{i}",(-212.5,20*s,55),(15,26,50)
        # Staircase encloses each sloping cheek between the post and face.
        for j in range(8):
            x=-203+69*j/8
            low=max(3.,26.-(x+203+69/8)*.39)
            high=min(85.,44.+(-134-x)*.69)
            yield f"AE_web{i}_{j}",(x+69/16,38*s,(high+low)/2),(69/8,3.5,high-low)

def attach(chassis,vec):
    body=add(chassis,"body",name="AE_mount",pos=vec(0,0,-AXLE*.001))
    size=(.101,.084,.084)
    inertia=[MASS*sum(d*d for j,d in enumerate(size) if i!=j)/12 for i in range(3)]
    add(body,"inertial",mass=str(MASS),pos=vec(*(v*.001 for v in COM)),diaginertia=vec(*inertia))
    for key,point,span in envelopes():
        add(body,"geom",type="box",name=key,pos=vec(*(v*.001 for v in point)),
            size=vec(*(v*.0005 for v in span)))
