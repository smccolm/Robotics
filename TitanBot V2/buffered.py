"""Revision L. Paired replay plus a disjoint, fixed-seed validation cohort."""

import sys
from dataclasses import replace

import spring_trials as st
import fork_fit
import pickup
from regulated import holdout

N = st.N
COHORTS = {"buffered": (st.NEW, st.NEW_STREAM), "validation": (810000, 3777831)}
BEAMS = {"broad": "bright", "narrow": "narrow_bright"}


def drive(seed):
    return replace(st.drive(seed), transitions=2, buffered=True)


def mission(prefix):
    start, stream = COHORTS[prefix]
    drives = [drive(i) for i in range(start, start + N)]
    d = fork_fit.screen(stream)
    for beam, case in BEAMS.items():
        stem = prefix + "-" + beam
        sensors = pickup.channels(d, pickup.measure(d, pickup.FINAL, case))
        holdout("wide", optical=(stem, start, sensors), drives=drives, pairs=3)


if __name__ == "__main__":
    for tag in COHORTS:
        if tag in sys.argv:
            mission(tag)
