"""Single channel encoder. GPIO counts positive Schmitt transitions in both directions.
Fast path integrates threshold crossings between successive physical shaft angles.
See optical_study.py for the independent continuous-time and circuit checks.
"""

import math
import axle as g

PITCH = math.tau / g.SLOTS
VCC = 3.30
TRANSFER = g.WINDOW / 3.6 * 0.8  # illustrative throughput for a diffuse 3.6 mm beam
IC = 0.0005 * TRANSFER
R = 47000
RISE = 1.90
FALL = 1.10
APERTURE = 0.5


def limits(radius=g.READ_RADIUS, disk=g.DISK):
    # Approximate the detector by a uniform tangential strip at the optical axis.
    # A beam outside the disk (or inside unslotted material) never switches.
    if not g.ROOT_RADIUS < radius < disk:
        return None

    def level(v):
        overlap = (VCC - v) / (R * IC)
        return math.asin((g.SLOT / 2 + APERTURE * (0.5 - overlap)) / radius)

    return level(FALL), level(RISE)


class Encoder:
    def __init__(self, radius=g.READ_RADIUS, disk=g.DISK):
        self.limits = limits(radius, disk)
        self.angle = 0.0
        self.high = False
        self.count = 0

    def advance(self, angle, connected=True):
        old = self.angle
        self.angle = angle
        if not connected or self.limits is None:
            self.high = False
            return
        if angle == old:
            return
        # Starting at the centre of a slot. Progress in either direction
        # crosses an illuminated interval before each dark interval.
        lo, hi = self.limits
        if angle < old:
            angle, old = -angle, -old
        last = math.floor((angle - hi) / PITCH)
        first = math.floor((old - hi) / PITCH) + 1
        n = last - first + 1
        if n:
            # A reversal inside the hysteresis band need not re-arm a rise.
            if self.high and old > first * PITCH - lo:
                n -= 1
            self.count = (self.count + n) & 0xFFFFFFFF
            self.high = True
        if math.floor((angle + lo) / PITCH) > math.floor((old + lo) / PITCH) and (
            (math.floor((angle + lo) / PITCH) * PITCH - lo) > last * PITCH + hi
        ):
            self.high = False
