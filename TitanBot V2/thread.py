"""Nominal 60 degree M1.6, M2, M3, M4 and 1/4-36 families, mm. Actual helices, not stacked rings."""

import math
from functools import lru_cache

import cadquery as cq

from design import DIA, PITCH


@lru_cache(None)
def thread(length, internal=False, diameter=DIA, p=PITCH):
    major = diameter / 2 + (0.065 if internal else -0.025)
    minor = major - 0.61343 * p
    crest = 0.125 * p
    flank = (major - minor) / math.sqrt(3)
    # Extend one pitch at each end before trimming the runout.
    a = minor - 0.045
    half = crest / 2 + flank + 0.045 / math.sqrt(3)
    # End on a full revolution before trimming. OCCT may discard the core
    # when a partial turn meets the seam of a cylinder of the same height.
    span = (math.ceil(length / p) + 2) * p
    path = cq.Wire.makeHelix(p, span, minor)
    ridge = (
        cq.Workplane("XZ")
        .polyline([(a, -half), (major, -crest / 2), (major, crest / 2), (a, half)])
        .close()
        .sweep(path, isFrenet=True)
        .translate((0, 0, -p))
    )
    core = cq.Workplane("XY").workplane(offset=-p).circle(minor).extrude(span)
    side = max(5, diameter + 1)
    body = core.union(ridge, clean=False).intersect(
        cq.Workplane("XY").box(side, side, length, centered=(True, True, False)), clean=False
    )
    assert body.val().isValid() and len(body.solids().vals()) == 1
    solid = body.solids().val()
    assert math.pi * minor**2 * length < solid.Volume() < math.pi * major**2 * length
    assert all(solid.isInside((0, 0, f * length)) for f in (0.025, 0.25, 0.5, 0.75, 0.975))
    return body


@lru_cache(None)
def screw(length, diameter=DIA):
    head, key, socket, pitch = {
        1.6: (3.0, 1.5, 0.70, 0.35),
        2: (3.8, 1.5, 1, 0.4),
        2.5: (4.5, 2, 1.1, 0.45),
        3: (5.5, 2.5, 1.45, PITCH),
    }[diameter]
    cap = (
        cq.Workplane("XY")
        .workplane(offset=length)
        .circle(head / 2)
        .extrude(diameter)
        .edges(">Z")
        .chamfer(0.12 if diameter == 1.6 else 0.22)
        .faces(">Z")
        .workplane()
        .polygon(6, key / math.cos(math.pi / 6))
        .cutBlind(-socket)
    )
    result = thread(length, False, diameter, pitch).union(cap, clean=False)
    assert result.val().isValid() and len(result.solids().vals()) == 1
    return result


@lru_cache(None)
def insert(length=5):
    b = cq.Workplane("XY").circle(2.3).extrude(length)
    # Fluted reference barrel. Final pilot diameter follows the chosen vendor.
    for i in range(18):
        a = i * math.pi / 9
        b = b.cut(
            cq.Workplane("XY")
            .center(2.35 * math.cos(a), 2.35 * math.sin(a))
            .circle(0.18)
            .extrude(length)
        )
    result = b.cut(thread(length, True), clean=False)
    assert result.val().isValid()
    return result


if __name__ == "__main__":
    for s in (screw(8), insert()):
        print(s.val().isValid(), len(s.solids().vals()), s.val().Volume())
