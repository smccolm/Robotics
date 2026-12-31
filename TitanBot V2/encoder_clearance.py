"""Packaging screen only. Do not modify the installed Compact wheel or wiring."""
import json
from math import hypot, pi
from pathlib import Path

import cadquery as cq

from compact_audit import installed
from compact_wheel import HANDS

OUT = Path(__file__).resolve().parent / "results"
# Axial coordinates measured outboard from the chassis centre plane in mm.
# The proposed bond is within the ring envelope. The land is on the hub.
ID, OD, FACE, THICK, BOND = 13., 20.5, 51.2, 1.5, .1
GAP, TRACK = .65, (ID + OD) / 4
# tangential width, radial height, axial depth (nominal bounding boxes)
HEAD, CARD = (3.2, 3.2, 1.5), (6., 4., .8)


def screen():
    record, shapes = installed()
    bounds = {n: p.BoundingBox() for n, p in shapes.items()}
    result = {}
    for station, hand in HANDS.items():
        sign = 1 if station[1] == "L" else -1
        x, z = (60.4 if station[0] == "F" else -60.4), (15.1 if hand == -1 else 15.2)
        hub = f"{station}/Hub_{station}_1"
        # Compare bodies against the complete installed STEP in world coordinates.
        def annulus(ri, ro, start, depth):
            def cylinder(r):
                return cq.Solid.makeCylinder(r, depth, (x, sign*start, z), (0, sign, 0))
            return cylinder(ro).cut(cylinder(ri))

        floor = FACE-THICK-BOND
        ring = annulus(ID/2, OD/2, floor, THICK+BOND)
        probes = {"ring": (ring, ring)}
        front = floor-GAP
        for label, (w, h, d) in (("head", HEAD), ("board", CARD)):
            box = cq.Workplane("XY").box(w, d, h).val().translate((x, sign*(front-d/2), z+TRACK))
            # Sweeping this box through 360 degrees around the axle gives
            # exactly this annulus. Only rotating parts see the swept shape.
            sweep = annulus(TRACK-h/2, hypot(TRACK+h/2,w/2), front-d, d)
            probes[label] = box, sweep
            front -= d
        def near(b, c):
            return all(a <= b1+3 and a1 >= b0-3 for a, a1, b0, b1 in (
                (b.xmin,b.xmax,c.xmin,c.xmax), (b.ymin,b.ymax,c.ymin,c.ymax),
                (b.zmin,b.zmax,c.zmin,c.zmax)))

        detail = {}
        for name, (fixed, swept) in probes.items():
            boxes = [p.BoundingBox() for p in (fixed, swept)]
            distances = []
            overlaps = []
            for n, p in shapes.items():
                moving = n.startswith(station+"/")
                if not near(boxes[moving], bounds[n]):
                    continue
                shape = swept if moving else fixed
                gap = shape.distance(p)
                if gap < 1e-5:
                    volume = abs(shape.intersect(p).Volume())
                    if volume > 1e-5:
                        overlaps.append([n, round(volume,6)])
                if name=="ring" and n==hub:
                    assert gap < 1e-5
                    continue
                distances.append((round(gap,5),n))
            assert distances and min(distances)[0] < 3
            detail[name] = dict(checked=len(distances), nearest=sorted(distances)[:4],
                                overlap_mm3=overlaps)
        # Sample the bonded surface by intersecting a 0.01 mm witness slice
        # of the hub over the full proposed annulus, including screw positions.
        witness = annulus(ID/2,OD/2,FACE,.01)
        fraction = witness.intersect(shapes[hub]).Volume() / (pi*(OD**2-ID**2)*.01/4)
        detail["land_fraction"] = round(fraction,6)
        detail["ring_head_gap_mm"] = round(ring.distance(probes["head"][1]),5)
        print(station,detail,flush=True)
        result[station] = detail
    return dict(step_sha256=record["step"],dimensions_mm=dict(ID=ID,OD=OD,face=FACE,
                thickness=THICK,bond=BOND,head=HEAD,card=CARD,gap=GAP,track=TRACK),
                corners=result)


if __name__=="__main__":
    study = screen()
    (OUT/"encoder-clearance.json").write_text(json.dumps(study,indent=2)+"\n",encoding="utf8")
