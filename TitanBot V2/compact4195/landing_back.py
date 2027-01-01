"""Trial 4. Integral lateral load seat and wider backing at each post."""
from concurrent.futures import ProcessPoolExecutor
from .landing_cad import *
from . import landing_pad as cap

# No additional protrusion beyond the guard envelope.
SEAT_RAD=24.48
BEARING_FACE=16.07

def select():
    cap.select_thin()
    cap.WIDTH.update(inside=1.08,outside=1.60)
    cap.HEIGHT.update(inside=18.38,outside=25.40)

def build_one(job):
    side,hand=job
    n=("O01-" if side=="inside" else "O02-")+HANDS[hand]
    # A continuous support takes lateral compression without relying on a
    # pointed contact against one of the nine curved posts. Retain radial
    # clearance to the moving barrel and the sleeve on the opposite face.
    land=tube(SEAT_RAD,13.71,BEARING_FACE,18.13)
    land=land.faces("<Z").edges().filter(lambda e:e.BoundingBox().xmax>24).fillet(.44)
    part=load(n).fuse(flip(land.val(),side))
    export("B-"+n,part)

def build():
    with ProcessPoolExecutor(4) as pool:
        jobs=[pool.submit(build_one,(s,h)) for s in PROFILES for h in HANDS]
        select()
        for side in PROFILES:
            export("L21" if side=="inside" else "L22",flip(cap.flange(side).fuse(boss()),side))
            export("L23" if side=="inside" else "L24",flip(cap.pad(side),side))
        for job in jobs:job.result()

if __name__=="__main__":build()
