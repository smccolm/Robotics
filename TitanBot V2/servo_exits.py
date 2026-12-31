"""Compact MG90D flexible leads, in the installed chassis axes (mm).

Adafruit 1143 solid 3 is a single unflexed ribbon. Keep the three centres
at the back of the 5 x 2 recess and dress each jacket to its own guide.
The 4 mm between those planes belongs to the supplied servo, not the loom.
"""
import cadquery as cq
import numpy as np

from ak_board import NAMES, SITES
from compact_ends import spans, swept, X, Y

PREFIX = "Base/MG90D_pigtail_"
PITCH = 1.10
DROP = .40  # Guide PWM under the edge of the bypass, clear of the solder mask.


def name(station, net):
    return f"{PREFIX}{3-NAMES.index(station)}_{net}"


def profile(w):
    station = w["group"]
    lane = {"GND": 1, "VOUT": 0}.get(w["net"], -1)
    root = np.array(SITES[station]) - 7.7*X + (lane*PITCH-1)*Y
    end = np.array(w["control"][-1])
    if lane == 0:
        return cq.Edge.makeLine(tuple(root), tuple(end))
    # Match the terminal tangent of the actual circular fillet, which can
    # be much closer to the cut than the penultimate routing waypoint.
    direction = X if lane > 0 else -np.array(spans(w)[2][-1].tangentAt(1).toTuple())
    poles = (root, root+1.45*X, end-1.45*direction, end)
    return cq.Edge.makeBezier([cq.Vector(*p) for p in poles])


def check_faces(a, b, center, radius):
    """Reject a lateral step even when two flat end caps touch."""
    def cap(shape):
        f = min((f for f in shape.Faces() if f.geomType()=="PLANE"),
                key=lambda f: np.linalg.norm(f.Center().toTuple()-center))
        assert abs(f.Area()-np.pi*radius**2) < 1e-5, f.Area()
        return f
    left, right = cap(a), cap(b)
    error = max(np.linalg.norm(f.Center().toTuple()-center) for f in (left,right))
    assert error < 1e-5 and left.normalAt().dot(right.normalAt()) < -.999999, (center,error)
    assert a.distance(b) < 1e-5
    return round(float(error),7)


def verify_exits(runs, rows, shapes):
    bounds = {k:s.BoundingBox() for k,s in shapes.items()}
    for w in runs:
        if w["group"] not in SITES:
            continue
        row = rows[w["name"]]
        mate, key = row["to_parts"][-2:]
        body = shapes[key]
        row["exit_error_mm"] = check_faces(body,shapes[mate],np.array(w["points"][-1]),w["r"])
        if w["net"].startswith("PWM"):
            check_faces(shapes[mate],shapes["Leads/"+w["name"]],np.array(w["insulation"][-1]),w["r"])
        shell = shapes["Base/MG90D_shell_"+str(3-NAMES.index(w["group"]))]
        assert body.distance(shell) < 1e-5, key
        # The broad phase includes the shell, adjacent jackets and supports.
        bb = bounds[key]
        for other,b in bounds.items():
            if key == other or any(getattr(bb,c+"max")+1e-5 < getattr(b,c+"min") or
                    getattr(b,c+"max")+1e-5 < getattr(bb,c+"min") for c in "xyz"):
                continue
            if body.distance(shapes[other]) < 1e-5:
                assert abs(body.intersect(shapes[other]).Volume()) < 1e-5, (key,other)


def parts(runs):
    for w in runs:
        if w["group"] in SITES:
            body = swept([profile(w)], w["r"])
            assert body.isValid() and len(body.Solids()) == 1, w["name"]
            yield name(w["group"], w["net"]), body, w["color"]
