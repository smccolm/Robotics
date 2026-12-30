"""Revision L. Paired replay plus a disjoint, fixed-seed validation cohort."""

import sys
from dataclasses import replace

import spring_trials as st
import fork_fit
import fork_lot
import pickup
from regulated import holdout

N = st.N
L = {"buffered": (st.NEW, st.NEW_STREAM), "validation": (810000, 3777831)}
M = {
    "matched": L["buffered"],
    "screened": L["validation"],
    "prospective": (920000, 4982753),
}
NEXT = {"rerun": M["prospective"], "independent": (1030000, 5357813)}
FIT = {
    "registered": NEXT["independent"],
    "reserve": (1140000, 6534827),
    "keyed": (1250000, 7743827),
}
# Freeze O at the previously studied settings before trying new specimens.
O_NEW = (1630000, 9264543)
ROLLING = {"o-match": FIT["keyed"], "o-trial": O_NEW, "o-drag": O_NEW}
COHORTS = {**L, **M, **NEXT, **FIT, **ROLLING}
METERED = {**NEXT, **FIT, **ROLLING}
BEAMS = {"broad": "bright", "narrow": "narrow_bright"}


def drive(seed, prefix="buffered"):
    if prefix in ROLLING:
        from wheel_drive import rolling_drive

        return rolling_drive(
            st.drive(seed), "thick" if prefix == "o-drag" else "bearing"
        )
    if prefix in METERED:
        return replace(
            st.drive(seed),
            transitions=9,
            buffered=True,
            metered=True,
            keyed=prefix == "keyed",
        )
    return replace(st.drive(seed), transitions=5 if prefix in M else 2, buffered=True)


def forks(prefix):
    start, stream = COHORTS[prefix]
    return (
        fork_lot.select(stream)
        if prefix in M or prefix in METERED
        else fork_fit.screen(stream)
    )


def mission(prefix):
    start, _ = COHORTS[prefix]
    drives = [drive(i, prefix) for i in range(start, start + N)]
    d = forks(prefix)
    fit = None
    if prefix in FIT or prefix in ROLLING:
        from fit_station import station

        fit = station(start, N, prefix)
    for beam, case in BEAMS.items():
        stem = prefix + "-" + beam
        sensors = pickup.channels(d, pickup.measure(d, pickup.FINAL, case))
        holdout(
            "wide",
            optical=(stem, start, sensors),
            drives=drives,
            pairs=3,
            registration=fit,
        )


if __name__ == "__main__":
    for tag in COHORTS:
        if tag in sys.argv:
            mission(tag)
