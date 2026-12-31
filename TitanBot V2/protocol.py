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


# Compact V2 only. The extra word copies the robot's last broadcast time.
BEACON=struct.Struct("<4sII")


def timed_frame(session, seq, mode, echo, axes=(0, 0, 0, 0, 0)):
    if mode not in (1,2,INSPECTED,OPEN_JAWS):
        raise ValueError("Only actuator and inspection commands carry an echo")
    return struct.pack("<II5hBBI", session, seq, *(round(v * 1000) for v in axes), mode, 3, echo)
