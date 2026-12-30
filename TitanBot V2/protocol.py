"""Wire encoder shared by simulator and explicitly selected bench client."""

import struct

TRIPS = [
    "idle",
    "armed",
    "timeout",
    "supply",
    "overcurrent",
    "interlock",
    "bridge",
    "bus",
    "stall",
    "overheat",
    "range",
    "blower tach",
    "temperature probe",
    "temperature rise",
    "energy limit",
    "thermal response",
]


# S jaw interlock. Values follow src/control.h on both USB and UDP.
LEGACY, CHECK, NORMAL, HELD, WAIT, READY, OPENING = range(7)
INSPECTED, OPEN_JAWS = 4, 5
JAW_LABELS = ("legacy", "inspect jaws", "normal", "check load", "neutral dwell", "ready to release", "opening")


def frame(session, seq, mode, axes=(0, 0, 0, 0, 0)):
    return struct.pack("<II5hBB", session, seq, *(round(v * 1000) for v in axes), mode, 2)
