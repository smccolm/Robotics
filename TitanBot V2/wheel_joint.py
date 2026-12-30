"""Continuity of the tapped boss and joint in the actual wheel STEP files."""

import cadquery as cq
import numpy as np

from design import OUT, table
from wheel_process import FOLDER, HANDS
from mecanum import SCREWS, positions
from mecanum_cad import O, Z


def measure(keyed=False):
    rows = []
    for hand in HANDS.values():

        def load(tag):
            part = cq.importers.importStep(str(FOLDER / (tag + ".step"))).val()
            assert part.isValid() and len(part.Solids()) == 1
            return part

        if keyed:
            inner, outer = load(f"N01-{hand}"), load(f"N02-{hand}")
        else:
            inner, outer = load(f"K03-{hand}-in"), load(f"L04-{hand}-out")
        for station in range(SCREWS):

            def prism(y, z, dy, dz):
                p = cq.Workplane("XY").box(1.0, dy, dz).val().translate((0, y, z))
                return p.rotate(O, Z, -station * 360 / SCREWS)

            # These volumes cross the old display boundaries on the shaft cut.
            # Include the root on both sides of the post / back plate corner.
            side = prism(16.05, 3.80, 2.4, 7.4)
            heel = prism(12.0, 7.60, 0.80, 1.2)
            flange = prism(15.30, 0, 1.0, 0.30)
            for label, p in (("side", side), ("end", heel), ("split", flange)):
                filled = outer.intersect(p).Volume()
                if label == "split":
                    inside = inner.intersect(p).Volume()
                    assert abs(inside - p.Volume() / 2) < 1e-7
                    filled += inside
                missing = p.Volume() - filled
                assert abs(missing) < 1e-7, (hand, station, label, missing)
                rows.append([hand, station + 1, label, round(p.Volume(), 8), round(missing, 8), 0])
            # Known 50 micron gap. Shift the witness instead of rebuilding the wheel.
            outside = outer.intersect(flange.translate((0, 0, -0.05))).Volume()
            missing = flange.Volume() - inside - outside
            assert abs(missing - 0.05) < 1e-7
            rows.append([hand, station + 1, "open control", 0.30, round(missing, 8), 1])
    table(
        OUT / ("keyed-joint-probes.csv" if keyed else "wheel-joint.csv"),
        "hand station probe probe_mm3 missing_mm3 negative_control".split(),
        rows,
    )
    print(len(rows), "joint probes including controls")


def joint_load():
    """Rigid faces before first opening. Returns demands, never a torque value."""
    # A.T @ reactions balances force and both first moments. Scale the same
    # diagonal stiffness on all pads except one to probe load redistribution.
    A = np.column_stack((np.ones(SCREWS), np.array(list(positions()))))
    rows = []
    for relative in (0.5, 1.0, 2.0):
        k = np.ones(SCREWS)
        k[0] = relative
        KA = k[:, None] * A
        B = KA @ np.linalg.inv(A.T @ KA)
        assert np.allclose(A.T @ B, np.eye(3), atol=1e-12)
        for radius in (0.0, 15.0, 30.0):
            # Max over all directions in the wheel plane, separately at each screw.
            peak = B[:, 0] + radius * np.linalg.norm(B[:, 1:], axis=1)
            for load in (5.0, 10.0, 15.0, 20.0):
                station = int(np.argmax(peak))
                force = load * peak[station]
                for retained in (5.0, 10.0, 15.0, 20.0, 25.0, 30.0):
                    rows.append(
                        [
                            relative,
                            radius,
                            load,
                            station + 1,
                            round(force, 6),
                            retained,
                            round(retained - force, 6),
                            int(round(retained - force, 6) > 0),
                        ]
                    )
    table(
        OUT / "wheel-opening.csv",
        "pad_1_relative_stiffness eccentricity_mm separating_N critical_station demand_N assumed_retained_N residual_N closed".split(),
        rows,
    )


if __name__ == "__main__":
    measure()
    measure(keyed=True)
    joint_load()
