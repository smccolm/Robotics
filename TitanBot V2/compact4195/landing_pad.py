"""Second trial. Rounded annular polyurethane contact bands on both cheeks."""
import cadquery as cq
from .landing_cad import ID,SEAT,RADIUS,PROFILES,boss,export,flip
from functools import lru_cache

HEIGHT={"inside":18.42,"outside":25.65}
WIDTH={"inside":1.12,"outside":1.85}

def select_rib():
    select_thin()
    WIDTH.update(inside=.72,outside=1.10)
    HEIGHT.update(inside=18.48,outside=24.90)

def select_wide():
    from . import landing_back
    select_rib()
    landing_back.SEAT_RAD=26.45

def select_thin():
    global RADIUS
    RADIUS=29.86
    WIDTH.update(inside=.53,outside=.72)
    HEIGHT.update(inside=17.83,outside=24.52)
    flange.cache_clear()
    pad.cache_clear()
WALL=13.95
FILLET=.48
TOE=24.7

def corner(w,r,z,rho):
    return (w.lineTo(r,z-rho).radiusArc((r-rho,z),-rho))

@lru_cache(None)
def flange(side):
    top=HEIGHT[side]-WIDTH[side]
    rad=RADIUS-WIDTH[side]
    rib=(HEIGHT["inside"]==18.48 and side=="inside")
    relief=[(24.86,16.07),(25.93,14.45),(26.9,WALL)] if rib else [(25.2,16.07),(26.9,WALL)]
    if rib:
        from .landing_back import SEAT_RAD
        if SEAT_RAD>26.:
            relief=[(26.8,16.07),(27.4,14.45),(28.,WALL)]
    w=cq.Workplane("XZ").polyline([(ID,SEAT),(18,SEAT),(18,16.07),*relief,(rad,WALL)])
    w=corner(w,rad,top,FILLET)
    if side=="outside":
        w=w.lineTo(TOE,top).lineTo(TOE,19.55).lineTo(ID,19.55)
    elif rib:
        w=w.lineTo(23.8,top).lineTo(21.2,17.30).lineTo(ID,17.30)
    else:
        w=w.lineTo(ID,top)
    blank=w.close().revolve(360,(0,0),(0,1))
    return (blank.edges("%Circle").filter(lambda e: 24<e.BoundingBox().xmax<(28.2 if rib and SEAT_RAD>26. else 27.1))
            .fillet(.24).val())

@lru_cache(None)
def pad(side):
    # Overmould over the turned edge. Trim the inner lip at the outer face.
    z=HEIGHT[side]
    w=cq.Workplane("XZ").moveTo(RADIUS-WIDTH[side]-.12,WALL).lineTo(RADIUS,WALL)
    w=corner(w,RADIUS,z,FILLET+WIDTH[side])
    w=w.lineTo(TOE,z).lineTo(TOE,z-WIDTH[side]-.25).lineTo(RADIUS-WIDTH[side]-.12,z-WIDTH[side]-.25)
    mould=(w.close().revolve(360,(0,0),(0,1)).edges("%Circle")
           .filter(lambda e: abs(e.Center().z-WALL)<.01 and e.BoundingBox().xmax>29)
           .fillet(.30))
    return mould.val().cut(flange(side))

if __name__=="__main__":
    import sys
    if "--rib" in sys.argv:
        select_rib()
        for side in PROFILES:
            export("L31" if side=="inside" else "L32",flip(flange(side).fuse(boss()),side))
            export("L33" if side=="inside" else "L34",flip(pad(side),side))
        sys.exit()
    if "--thin" in sys.argv:
        select_thin()
        for side in PROFILES:
            export("L11" if side=="inside" else "L12",flip(flange(side).fuse(boss()),side))
            export("L13" if side=="inside" else "L14",flip(pad(side),side))
        sys.exit()
    for side in PROFILES:
        export("L04" if side=="inside" else "L05",flip(flange(side).fuse(boss()),side))
        export("L06" if side=="inside" else "L07",flip(pad(side),side))
