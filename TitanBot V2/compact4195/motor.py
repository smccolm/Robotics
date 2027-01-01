"""Vented TT drive reconstruction. See Motor.md for datums and evidence.

Local X is the longitudinal chassis station, Y points toward the wheel
and Z is measured from the shaft. Rotate the *whole* part to each corner.
"""
from functools import lru_cache

import cadquery as cq

AXIS = 25.5
END, SHOULDER, NOSE = 124.4, 117.6, 95.4
RADIUS, FLAT = 12.5, 9.75
PH_X = END - 8.5
MOUTH = FLAT - 26
EXIT = MOUTH - 2
PULL = 5.3
BLUE, EDGE, WHITE, TIN = "#64afe4", "#559ed8", "#f2efdf", "#b7b9b7"


def signs(k):
    return (1 if k[0]=="F" else -1), (1 if k[1]=="L" else -1)


def axis(k):
    s,t=signs(k)
    return 15.1 if s==t else 15.2


def place(part,k):
    s,t=signs(k)
    if k!="FL":
        part=part.rotate((0,0,0),dict(FR=(1,0,0),RL=(0,1,0),RR=(0,0,1))[k],180)
    return part.translate((0,t*AXIS,axis(k)))


def terminal(k,i):
    s,t=signs(k)
    return s*PH_X,t*(AXIS+EXIT),axis(k)+s*t*(2*i-5)


def block(x,y,z,w,d,h,r=0):
    p=cq.Workplane().box(w,d,h)
    if r:p=p.edges().fillet(r)
    return p.val().translate((x,y,z))


def sleeve(r,flat,a,b):
    """Double-flat cover, coaxial with the input motor."""
    cyl=cq.Solid.makeCylinder(r,b-a,(a,0,0),(1,0,0))
    return cyl.intersect(block((a+b)/2,0,0,b-a+2,flat*2,r*2+1))


def relief(k):
    return place(sleeve(RADIUS+.65,FLAT+.65,NOSE-.65,SHOULDER+.65),k)


def neck(stock):
    # Preserve the two gearbox mouldings, output shaft and through-bolt
    # datums. The encoder cover starts earlier than the bare TT can.
    result=[]
    for half in stock.Solids():
        half=half.cut(block(NOSE+5,AXIS,15,10,30,30))
        half=half.fillet(.22,[e for e in half.Edges() if e.Center().x>NOSE-.01])
        result.append(half)
    return cq.Compound.makeCompound(result)


def gearbox(stock,k):
    # The retained asymmetric mounting boss is indexed to the original
    # cradle in the chassis, independently of PH pin order.
    s,t=signs(k)
    if s<0:stock=stock.rotate((0,0,0),(0,0,1),180)
    return stock.translate((0,(t-s)*AXIS,axis(k)-15.1))


def keel(stock):
    # Shallow, radiused, open-top mill pockets. Keep both faces of the G10
    # web continuous under the motor. No change to the pillar drill pattern.
    for k in ("FL","FR","RL","RR"):
        s,t=signs(k)
        pocket=cq.Workplane().box(26,12,3).edges("|Z").fillet(2).val()
        stock=stock.cut(pocket.translate((s*106.5,t*AXIS,3.4)))
    return stock


@lru_cache(None)
def cover():
    # Real slots through both flats. The drawn steel can sits behind them.
    outer=cq.Workplane(obj=sleeve(RADIUS,FLAT,NOSE,SHOULDER))
    outer=outer.edges("|X").fillet(.92).faces("<X").edges().chamfer(.85)
    outer=outer.edges("not |X").fillet(.22)
    shell=outer.val().cut(sleeve(11.28,8.45,NOSE-1,SHOULDER-.85))
    for z in (-3.5,3.5):
        slot=cq.Workplane("XZ",origin=(102.25,15,z)).slot2D(8.3,1.96).extrude(30).val()
        shell=shell.cut(slot)
    # Break the outside edges of the vents. The slot and its return wall
    # produce the dark contour at oblique angles.
    edges=[e for e in shell.Edges() if 97.9<e.Center().x<106.6
           and abs(e.Center().y)>9.74 and abs(e.Center().z)<5]
    shell=shell.fillet(.18,edges)
    can=cq.Workplane(obj=sleeve(11.16,8.35,NOSE,SHOULDER-.85)).edges("|X").fillet(.5).val()
    # A shadow gap at the mould split leaves the bearing land in contact.
    cap=cq.Workplane(obj=cq.Solid.makeCylinder(9.6,6.8,(SHOULDER,0,0),(1,0,0)))
    cap=cap.faces(">X").edges().fillet(4.35).faces("<X").edges().fillet(.28).val()
    # The socket boss wraps down the inboard side of the cap.
    boss=cq.Workplane().box(13.3,16.25,16.6).edges("|Y").fillet(1.18).edges().fillet(.64)
    boss=boss.val().translate((END-6.65,MOUTH/2,0))
    cap=cap.fuse(boss).clean()
    recess=block(PH_X,MOUTH+2.8,0,4.92,6.4,14.38,.16)
    # The exterior over the motor and the tail are separate mouldings.
    cap=cap.cut(recess).cut(outer.val()).clean()
    shell=shell.cut(recess)
    can=can.cut(recess)
    return [("TT_4195",BLUE,shell),("TT_motor_can","#80878f",can),("TT_end_cap",EDGE,cap)]


@lru_cache(None)
def connector():
    """PHR-6 and a recessed PH shroud. Positive Y is insertion."""
    def box(x,y,z,w,d,h,r=0):
        return block(PH_X+x,MOUTH+y,z,w,d,h,r)
    # Nominal six-position top-entry PH envelope, mounted on edge in the
    # motor. The pin spacing and housing width are independent of clocking.
    header=box(0,3,0,4.5,6,13.9,.12)
    header=header.cut(box(0,2.4,0,3.64,5.4,12.96,.08))
    plug=box(0,1.97,0,3.4,5.76,12.68,.10)
    plug=plug.fuse(box(0,-1.44,0,4.5,1.12,13.8,.11)).clean()
    # Open inspection windows over each crimp and a moulded retention rib.
    parts=[]
    for i in range(6):
        z=2*i-5
        plug=plug.cut(box(0,1.43,z,1.68,7.2,1.56,.07))
        plug=plug.cut(box(1.25,1.125,z,1.8,1.95,1.10,.07))
        header=header.cut(box(2,.92,z,1,2.05,1.2,.04))
        blade=box(0,3.4,z,.5,3.4,.5,.042)
        parts.append(("PH blade"+str(i),TIN,blade))
        # Rolled barrel and folded contact box, open on the pin axis.
        r=.61 if i>=4 else .42
        def tube(radius):
            return cq.Solid.makeCylinder(radius,1.55,(PH_X,EXIT,z),(0,1,0))
        ferrule=tube(r+.11).cut(tube(r))
        contact=box(0,1.82,z,1.27,4.54,1.28,.08).cut(box(0,1.82,z,.82,4.8,.86,.06))
        parts.append(("PH crimp"+str(i),TIN,contact.fuse(ferrule)))
    parts.extend([("PH header",WHITE,header),("PH plug","#e9e6d8",plug)])
    return parts


def solids(k):
    for tag,color,shape in cover()+connector():
        yield tag,color,place(shape,k)
