"""Clearance audit of the twelve rear power tails against the neutral mechanical assembly."""

import json
import cadquery as cq

from cassette import wires, JACKET, WIRE
from design import OUT, save
from mechanics import build
from antenna import RADIUS, BEND, feed
from loom import fan_leads, FAN_RADIUS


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
    leads = []
    bundles = json.loads((OUT / "loom.json").read_text())
    reference = [
        (w["name"], cq.Wire.makePolygon(w["points"]), w["width"])
        for w in bundles
        if not w.get("lead")
    ]
    for name, _, _, _, points in fan_leads():
        path = cq.Wire.makePolygon(points)
        # Lead exit touches its own enclosure. All other contacts are errors.
        candidates = [
            (n, solid, 0)
            for n, solid, b in bodies
            if b.zmax > 75 and not n.startswith("Blower5015")
        ]
        candidates.extend(reference)
        candidates.extend((n, p, FAN_RADIUS) for n, p in leads)
        leads.append((name, path))
        nearest = []
        a = path.BoundingBox()
        for other, solid, radius in candidates:
            b = solid.BoundingBox()
            if any(
                getattr(i, k + "min") - getattr(j, k + "max") > 1 + FAN_RADIUS + radius
                for k in "xyz"
                for i, j in [(a, b), (b, a)]
            ):
                continue
            d = path.distance(solid) - FAN_RADIUS - radius
            row = [round(d, 5), name, "factory jacket", other]
            if d < 0.02:
                hits.append(row)
            nearest.append(row)
        worst.append(min(nearest))
    length, coax = feed()
    # Check local pieces of the centreline. Bounding boxes discard
    # distant pairs before the CAD kernel computes the edge distance.
    candidates = [(n, s, b, 0) for n, s, b in bodies if not n.startswith("UFL mast")]
    candidates += [(n, s, s.BoundingBox(), r) for n, s, r in reference if n != "RF"]
    nearest = {}
    for i in range(0, len(coax) - 1, 10):
        segment = cq.Wire.makePolygon(coax[i : i + 11])
        a = segment.BoundingBox()
        for other, solid, b, radius in candidates:
            if any(
                getattr(one, k + "min") - getattr(two, k + "max") > 1 + RADIUS + radius
                for k in "xyz"
                for one, two in [(a, b), (b, a)]
            ):
                continue
            d = segment.distance(solid) - RADIUS - radius
            nearest[other] = min(nearest.get(other, 1e3), d)
    for name, d in nearest.items():
        row = [round(d, 5), "RF", "RG178", name]
        if d < 0.02:
            hits.append(row)
        if d < 1:
            worst.append(row)
    result = dict(
        rf=dict(radius_mm=BEND, length_mm=length, minimum_mm=round(min(nearest.values()), 5)),
        blower_leads=len(leads),
        clearance_below_0_02_mm=hits,
        worst_within_1_mm=sorted(worst),
        tails=len(wires()),
    )
    print(result)
    if hits:
        raise SystemExit(1)
    save("wire-fit.json", result)


if __name__ == "__main__":
    audit()
