"""Wheel and coupler study. Millimetres. No supplier drawing for the hidden features.

Local +Z is outboard, +Y is down, +X towards the nose on the left wheel.
The opposite side rotates the whole module 180 degrees about the vertical.
"""

import math
from design import WHEEL_RHO, ROLLER_HALF, ROLLERS

R = 30.0
HALF = ROLLER_HALF
ALPHA = math.pi / ROLLERS
AF = 6.71
BORE = 6.90
LENGTH = 27.28
SOCKET = 9.0
FACE = 36.05
SHOULDER = 9.6
LAND = 10.8
PIN = 0.9
BEARING = 1.02
POST = 13.60
SCREWS = 5
LABELS = ("FL", "FR", "RL", "RR")
HAND = (-1, 1, 1, -1)


def tangent(theta):
    """Axial station s and circular section radius a of a 45 degree barrel.
    Revolving its surface about the wheel shaft must touch a cylinder of radius R.
    """
    c = math.cos(theta)
    k = math.sin(theta) / math.sqrt(2)
    s = k * (R + WHEEL_RHO / c)
    return s, (R - WHEEL_RHO * c - k * s) / math.sqrt(1 - k * k)


def radius(s):
    a, b = 0.0, 0.5
    for _ in range(45):
        m = (a + b) / 2
        if tangent(m)[0] > abs(s):
            b = m
        else:
            a = m
    return tangent((a + b) / 2)[1]


def nodes(n):
    """Tangent sphere centres at equally spaced support angles."""
    for i in range(n):
        t = ALPHA * (2 * i / (n - 1) - 1)
        yield WHEEL_RHO * math.tan(t), R - WHEEL_RHO / math.cos(t)


def polygon(n, r):
    return [(r * math.sin(i * math.tau / n), r * math.cos(i * math.tau / n)) for i in range(n)]


def positions():
    return polygon(SCREWS, POST)


def flat_play(width=3.76):
    # End point of each 3.70 flat on the supplied 5.4 shaft.
    return math.asin(width / 5.4) - math.asin(3.70 / 5.4)


def hex_play(bore=BORE, key=AF):
    # Support of a rounded 6-flat plug in a flat-sided socket.
    r = 0.13
    return math.pi / 6 - math.acos((bore - 2 * r) * math.cos(math.pi / 6) / (key - 2 * r))


PLAY = flat_play() + hex_play()
STATIONS = 11
