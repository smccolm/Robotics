"""B12 / Adafruit C933 RF pigtail, dimensions in mm."""

import math
import numpy as np
from scipy.optimize import brentq

RADIUS = 0.95  # max jacket radius of the RG178B/U proxy
BEND = 10.4
PITCH = 25.4 / 36


def mount(a, ring):
    import cadquery as cq
    from thread import thread

    # 11 from tip to shoulder, 13 overall. Smooth mating envelope inside B11.
    def hexagon(h):
        return (
            cq.Workplane("XY")
            .polygon(6, 8 / math.cos(math.pi / 6))
            .extrude(h)
            .edges("not |Z")
            .chamfer(0.16)
        )

    stem = thread(11, False, 6.35, PITCH).translate((0, 0, 2))
    bulkhead = hexagon(2).union(stem, clean=False)
    a.add("UFL mast", bulkhead, (-119, -6, 67), "stud", "cooling")
    a.add("RF washer", ring(4.6, 0.5, 3.3), (-119, -6, 72), "alloy", "cooling")
    cutter = thread(2, True, 6.35, PITCH).rotate((0, 0, 0), (0, 0, 1), -360 * 3.5 / PITCH)
    nut = hexagon(2).cut(cutter, clean=False)
    assert not nut.val().isInside((0, 0, 1))
    a.add("RF nut", nut, (-119, -6, 72.5), "stud", "cooling")
    # Coax termination and connector pin are internal to the purchased parts.
    dipole = (
        ring(4.8, 12)
        .cut(ring(3.35, 6.5).translate((0, 0, -1)))
        .union(ring(4.4, 11).translate((0, 0, 12)))
        .union(ring(3.6, 77).edges(">Z").fillet(1.6).translate((0, 0, 23)))
    )
    a.add("2G4 whip", dipole, (-119, -6, 75), "oem", "cooling")


def route(y):
    # True tangent arcs in each local plane, measured along cable axis.
    points = np.array(
        [
            (-26.24, 0, 79.3),
            (-33.5, 0, 79.3),
            (-43.5, 0, 65.9),
            (-59, 0, 65.9),
            (-83, y, 65.9),
            (-107, y, 65.9),
            (-119, y, 61),
            (-119, 10, 50.5),
            (-119, -6, 50.5),
            (-119, -6, 67),
        ]
    )
    length = np.linalg.norm(np.diff(points, axis=0), axis=1).sum()
    line = [points[0]]
    prev = 0
    spans = []
    for a, b, c in zip(points, points[1:], points[2:]):
        u, v = b - a, c - b
        d, e = np.linalg.norm(u), np.linalg.norm(v)
        u, v = u / d, v / e
        angle = math.acos(np.clip(u @ v, -1, 1))
        tangent = BEND * math.tan(angle / 2)
        spans.append(d - tangent - prev)
        # Rotate the curvature vector from the incoming tangent to the outgoing one.
        normal = (v - u * math.cos(angle)) / math.sin(angle)
        start = b - tangent * u
        for theta in np.linspace(0, angle, 41):
            line.append(start + BEND * (math.sin(theta) * u + (1 - math.cos(theta)) * normal))
        length += BEND * angle - 2 * tangent
        prev = tangent
    spans.append(e - prev)
    line.append(points[-1])
    return float(length), np.round(line, 5).tolist(), spans


def feed():
    # The 150 dimension terminates at the far side of the Ø2.69 plug.
    y = brentq(lambda v: route(v)[0] + 2.69 / 2 - 150, 19, 31)
    length, points, spans = route(y)
    assert min(spans) > 0 and spans[-1] >= 6 and abs(length + 1.345 - 150) < 0.001
    return length, points
