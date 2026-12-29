"""Clearance audit of the twelve rear power tails against the neutral mechanical assembly."""

import cadquery as cq

from cassette import wires, JACKET, WIRE
from design import save
from mechanics import build


def audit():
    bodies = []
    for name, obj, loc, finish, layer, check in build().items:
        shape = obj.moved(loc)
        b = shape.BoundingBox()
        if b.zmax > 57 or b.zmax > 53 and b.xmax > -61:
            bodies.append((name, shape, b))
    hits = []
    worst = []
    for w in wires():
        origin = w["points"]
        runs = [(origin[:2], WIRE, "conductor"), (origin[1:], JACKET, "jacket")]
        for pts, r, kind in runs:
            path = cq.Wire.makePolygon(pts)
            b = path.BoundingBox()
            distances = []
            for name, solid, c in bodies:
                if kind == "conductor" and name.startswith("Power tails"):
                    # The conductor is tangent to the assigned post for soldering.
                    continue
                d = max(
                    max(
                        getattr(b, k + "min") - getattr(c, k + "max"),
                        getattr(c, k + "min") - getattr(b, k + "max"),
                    )
                    for k in "xyz"
                )
                if d > r + 1:
                    continue
                dist = path.distance(solid) - r
                row = [round(dist, 5), w["name"], kind, name]
                if dist < 0.02:
                    hits.append(row)
                distances.append(row)
            if distances:
                worst.append(min(distances))
    result = dict(clearance_below_0_02_mm=hits, worst_within_1_mm=sorted(worst), tails=len(wires()))
    print(result)
    if hits:
        raise SystemExit(1)
    save("wire-fit.json", result)


if __name__ == "__main__":
    audit()
