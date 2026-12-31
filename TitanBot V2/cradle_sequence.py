"""AH01. Verify the two-screw dry fit and the later nut insertions in assembly order."""
import math
import cadquery as cq

from design import OUT, table
from mechanics import subassembly
from motor_cradle import BOLTS, STATIONS, cap, seats, side

PARK = 4.0  # head gap after a full dry pass, before offering a nut


def paired_gauges(case, sx, hand, grade, tag):
    """Gauge the actual gearbox with two independent screw axes.

    Errors are cradle minus motor, positive toward the feet. The gauge
    pivots about the center of its outer seat, tilting away from the bore.
    The offset stations are hypothetical print errors. Only the purchased
    part is tested here. The printed part retains its nominal dimensions.
    """
    for shift, spacing, tilt in ((0., 0., 0.), (.2, 0., .2), (.1, .15, .1),
                                 (-.1, -.15, .1), (.1, -.15, .1), (-.2, .15, .2)):
        for j, name in ((1, "roof"), (0, "foot")):
            error = shift if j else shift + spacing
            start = (sx*81, hand*14.65, seats(grade)[j] - error)
            angle = math.radians(math.copysign(tilt, error))
            axis = (0, -hand*math.cos(angle), -math.sin(angle))
            probe = cq.Solid.makeCylinder(1.25, 30., start, axis)
            gap = probe.distance(case)
            clash = sum(s.Volume() for s in probe.intersect(case).Solids()) if gap < 1.e-6 else 0.
            yield [tag, shift, spacing, tilt, name, round(gap, 6), round(clash, 7)]


def hand_gauges(case, mount, sx, hand, grade, tag):
    """Independent adverse tilt directions for the motor and printed walls.

    The sideways error is at the screw entry. The vertical errors in
    paired_gauges describe the hole pattern, so only apply those to
    motor probes. For each limiting solid, lean away from its own axis.
    """
    for shift, spacing, tilt, slip in ((.10, .10, .1, 0.), (.10, .10, .1, .08),
                                      (-.10, -.10, .1, -.08), (0., 0., .2, .08),
                                      (0., 0., .2, -.08), (0., 0., .2, .04)):
        a = math.radians(tilt)
        for j, name in ((1, "roof"), (0, "foot")):
            for target, fixed in (("motor", case), ("wall", mount)):
                offset = (shift if j else shift + spacing) if target == "motor" else 0.
                start = (sx*81 + slip, hand*14.65, seats(grade)[j] - offset)
                radius = math.hypot(slip, offset)
                u, v = (slip/radius, -offset/radius) if radius else (1., 0.)
                axis = (u*math.sin(a), -hand*math.cos(a), v*math.sin(a))
                probe = cq.Solid.makeCylinder(1.25, 30., start, axis)
                gap = probe.distance(fixed)
                clash = sum(s.Volume() for s in probe.intersect(fixed).Solids()) if gap < 1.e-6 else 0.
                yield [tag, shift, spacing, tilt, slip, name, target, round(gap, 7), round(clash, 8)]


def check():
    rows, gauges, lateral = [], [], []
    for tag, (sx, hand, grade) in STATIONS.items():
        # Keep the purchased housing a rigid body, including at rear stations.
        # Work at the local motor centre. Only the custom print is mirrored.
        case = (subassembly(3777, [0, 5, 2, 3, 4, 6, 7])
                .rotate((0, 0, 0), (0, 1, 0), -90*sx)
                .translate((60.4*sx, 0, 15.15+grade*.025)).val())
        mount = cap(hand, grade)
        if sx < 0:
            mount = mount.mirror("YZ")
        gauges.extend(paired_gauges(case, sx, hand, grade, tag))
        lateral.extend(hand_gauges(case, mount, sx, hand, grade, tag))
        zpair = seats(grade)
        def record(check, moving, fixed, target=0.):
            d = min(moving.distance(p) for p in fixed)
            if d < 1.e-6:
                assert all(sum(s.Volume() for s in moving.intersect(p).Solids()) < 1.e-5
                           for p in fixed), (tag, check, "overlap")
            assert d >= target-1.e-5, (tag, check, d)
            rows.append((tag, check, round(d, 5)))
        for lift in (26, 18, 9, 2, .25, 0):
            record(f"lower_{lift}", case.translate((0, 0, -lift)), [mount])
        def cylinder(z, r, start, end):
            return side(cq.Workplane("XY").circle(r).extrude(end-start),
                        hand, start, z, sx*81).val()

        # Each envelope spans the entire axial motion. The head never enters
        # a cheek. Check the second pass with the first screw left in place.
        bolts, nuts = [], []
        for j in (1, 0):
            z = zpair[j]
            stem = cylinder(z, 1.25, -15.35, 47.65)
            head = cylinder(z, 2.25, 14.65, 50.15)
            record(f"pass_{j}_motor", stem, [case], .25)
            record(f"pass_{j}_cradle", stem, [mount], .15)
            record(f"pass_{j}_head", head, [case, mount])
            if bolts:
                record("pass_with_first_in", head, bolts, 13.1)
            bolts.extend([stem, head])
            # A 5 AF nut slides to the inner flat with the screw tip
            # backed off one millimetre from the start of its thread.
            raw = cq.Workplane("XY").polygon(6, 5/math.cos(math.pi/6)).extrude(13)
            sweep = side(raw, hand, -25.35, z, sx*81).val()
            record(f"nut_{j}_path", sweep, [mount, case] + nuts)
            parked = cylinder(z, 1.25, -15.35+PARK, 14.65+PARK)
            record(f"nut_{j}_tip", sweep, [parked], 1.)
            nuts.append(side(cq.Workplane("XY").polygon(6, 5/math.cos(math.pi/6)).extrude(2),
                              hand, -14.35, z, sx*81).val())
        for j, (x, y) in enumerate(BOLTS):
            # The vertical hex prism swept sideways is a hexagon elongated
            # between start and finish. Use its circumscribing box against
            # installed cross hardware, and the hex prism against the slot.
            sign = math.copysign(1., y)
            r = 5.5/math.sqrt(3)
            low, high = sorted((y, y+sign*11))
            vertices = [(0, low-r), (2.75, low-r/2), (2.75, high+r/2),
                        (0, high+r), (-2.75, high+r/2), (-2.75, low-r/2)]
            hexagon = (cq.Workplane("XY").polyline(vertices).close().extrude(2.4)
                       .translate((sx*x, 0, 5.35)).val())
            path = (cq.Workplane("XY").box(5.5, 11+5.5/math.cos(math.pi/6), 2.4)
                    .translate((sx*x, y+sign*5.5, 6.55)).val())
            record(f"foot_{j}_after_bolts", path, bolts+nuts, 2.)
            record(f"foot_{j}_slot", hexagon, [mount, case])
        print(tag, len(rows), flush=True)
    table(OUT/"ah-hand.csv", "station roof_offset_mm spacing_error_mm tilt_deg slip_mm screw target gap_mm clash_mm3".split(), lateral)
    table(OUT/"ah-pair.csv", "station roof_offset_mm spacing_error_mm tilt_deg screw gap_mm clash_mm3".split(), gauges)
    table(OUT/"ah-sequence.csv", ["station", "check", "gap_mm"], rows)


if __name__ == "__main__":
    check()
