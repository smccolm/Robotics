"""Shared unwrapped tool poses. Positive screw displacement points outboard."""

from typing import NamedTuple
from wheel_register import LEAD
from mecanum_cad import hexagon, tube
from wheel_access import tooling
import cadquery as cq

ORDER = (0, 2, 4, 1, 3)
FPS = 30
END = 99
REPEAT = 46
INSERT = 78


def ramp(t, a, b):
    f = max(0.0, min(1.0, (t - a) / (b - a)))
    return f * f * (3 - 2 * f)


class Pose(NamedTuple):
    z: float
    degrees: float
    clearance: float
    turns: float
    driving: bool


def screw(t, i):
    # A separate approach, seat of bit, rotation at constant lead, then extraction.
    start = 7 + ORDER.index(i) * 5.8
    u = t - start
    turns = 13 * max(0.0, min(1.0, (u - 1.05) / 4.25))
    lift = 21 * (1 - ramp(u, 0, 0.72)) + 0.4 * (13 - turns)
    gap = 6 * (1 - ramp(u, 0.72, 1.05)) + 18 * ramp(u, 5.3, 5.78)
    return Pose(-lift, 360 * (turns - 13), gap, turns, 1.05 <= u <= 5.3)


def loader(i):
    return 36 if not i else REPEAT + 4 * (i - 1) + 0.38


def roller(t, i):
    start = loader(i)
    return 40 * (1 - ramp(t, start, start + (2.85 if not i else 0.65)))


def spindle(t, i):
    u = t - (39 if not i else loader(i) + 0.65)
    a, b, c, d = (2.65, 3.0, 6.1, 6.8) if not i else (0.75, 0.95, 2.62, 2.93)
    turns = 5 * max(0.0, min(1.0, (u - b) / (c - b)))
    z = 46 * (1 - ramp(u, 0, a)) + LEAD * (5 - turns)
    gap = 4 * (1 - ramp(u, a, b)) + 12 * ramp(u, c, d)
    return Pose(z, 360 * (5 - turns), gap, turns, b <= u <= c)


def driver(hexagonal, bit_tip=16.58):
    # Witness stripe sits on one side of the handle. Both parts rotate together.
    if hexagonal:
        bit = hexagon(1.30, bit_tip, 21).union(tube(1.12, 20.85, 41))
        lo, hi = 24, 42
    else:
        bit = tooling()
        lo, hi = -42, -18
    handle = tube(3.35, lo, hi).edges("%Circle").fillet(0.45)
    stripe = (
        cq.Workplane("XY")
        .box(0.74, 1.12, hi - lo - 2)
        .translate((3.17, 0, (lo + hi) / 2))
    )
    face = hi if hexagonal else lo
    end = cq.Workplane("XY").box(2.8, 0.88, 0.16).translate((1.30, 0, face))
    stripe = stripe.union(end)
    # Offset witness ribs keep rotation legible even when the main stripe is behind the grip.
    for angle in (112, 227):
        rib = (
            cq.Workplane("XY")
            .box(0.50, 0.46, hi - lo - 3)
            .translate((3.18, 0, (lo + hi) / 2))
        )
        stripe = stripe.union(rib.rotate((0, 0, 0), (0, 0, 1), angle))
    return bit.union(handle).cut(stripe), stripe
