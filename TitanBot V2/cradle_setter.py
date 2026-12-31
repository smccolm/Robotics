"""AH05. Check a reversible nut starter with both cross screws left in place.

Tool coordinates in mm. X across handle, Y away from nut, Z up from bench.
The nut bears on Y=0. Flip the tool about Y for the second start.
"""
from itertools import product
import math

import cadquery as cq
from design import OUT, table
from motor_cradle import STATIONS, cap, export, seats, side
from mechanics import subassembly

PIN, DEPTH = 1.82, .80
BIAS = .065  # keep a horizontal nut from falling a full pocket clearance
ADVANCE = .45
STOCK = .15
TOP = BIAS + PIN/2  # measure to the top of the pin from the current sole


def datums(grade):
    above = [32.5-z+BIAS for z in seats(grade)]
    return above[1], sum(above)


def setter(grade):
    low, height = datums(grade)
    # Two parallel bearing faces and an open grip, with the pilot at the
    # short end. Two or six holes identify each grade without relying on color.
    frame = (cq.Workplane("YZ").center(15, height/2).rect(18, height)
             .extrude(5, both=True).edges("|X").fillet(2.5))
    window = (cq.Workplane("YZ").center(15, height/2).rect(11.5, height-6.5)
              .extrude(6, both=True).edges("|X").fillet(2.8))
    frame = frame.cut(window).edges("not |X").fillet(.6)
    for i in range(grade+4):
        z = height/2+3.6*(i-(grade+3)/2)
        holes = cq.Workplane('YZ').center(22.375,z).circle(.75).extrude(6,both=True)
        frame = frame.cut(holes)
    shaft = cq.Workplane("XZ").center(0, low).circle(2.15).extrude(-7)
    pin = cq.Workplane("XZ").center(0, low).circle(PIN/2).extrude(DEPTH).edges("<Y").chamfer(.12)
    tool = frame.union(shaft).union(pin)
    # Round the root of the neck, leaving the nut shoulder flat.
    root = cq.selectors.NearestToPointSelector((0,6,low+2.15))
    tool = tool.edges("%Circle").edges(root).fillet(1.1)
    assert len(tool.val().Solids()) == 1 and tool.val().isValid()
    return tool.val()


def blank(tool, grade):
    # Extra resin is entirely on the flats. The two pads are consumed
    # during finishing. The pilot, markings and grip remain unchanged.
    height = datums(grade)[1]
    for z in (-STOCK,height):
        tool = tool.fuse(cq.Solid.makeBox(8,12,STOCK,cq.Vector(-4,9,z)))
    assert len(tool.Solids())==1 and tool.isValid()
    return tool


def check():
    tools = {g:setter(g) for g in (-2,2)}
    for g,tool in tools.items():
        print(export(tool, f"AH05-G{g+4}", True), flush=True)
        print(export(blank(tool,g), f"AH05-G{g+4}-blank", True), flush=True)
    rows = []
    for tag, (sx, hand, grade) in STATIONS.items():
        tool = tools[grade]
        low, height = datums(grade)
        mount = cap(hand, grade)
        if sx < 0:
            mount = mount.mirror("YZ")
        case = (subassembly(3777, [0, 5, 2, 3, 4, 6, 7])
                .rotate((0, 0, 0), (0, 1, 0), -90*sx)
                .translate((60.4*sx, 0, 15.15+grade*.025)).val())
        heights = seats(grade)
        def axial(work, start, z):
            return side(work, hand, -start, z, sx*81).val()
        previous = []
        for j in (1, 0):
            h = low if j else height-low
            z = heights[j]
            dz = 32.5-h-z
            posed = tool if j else tool.rotate((0,0,0),(0,1,0),180).translate((0,0,height))
            if hand < 0:
                posed = posed.rotate((0,0,0),(0,0,1),180)
            posed = posed.rotate((0,0,0),(1,0,0),180).translate((81*sx,0,32.5))
            assert abs(posed.BoundingBox().zmax-32.5) < 1e-5
            # Continuous axial sweep, conservatively enclose the grip and
            # root fillet in boxes, the neck and pilot in cylinders. Start
            # at 11 mm withdrawal. Check both limits of the nut thickness.
            for thickness in (1.75, 2.):
                face = 12.35+thickness
                fixed = [mount, case]+previous
                swept = [
                    axial(cq.Workplane("XY").rect(10,height).extrude(29),face+35,32.5-height/2),
                    axial(cq.Workplane("XY").circle(3.25).extrude(12.1),face+17,z+dz),
                    axial(cq.Workplane("XY").circle(2.15).extrude(17),face+17,z+dz),
                    axial(cq.Workplane("XY").circle(PIN/2).extrude(11+DEPTH),face+11,z+dz)]
                clearance = min(a.distance(b) for a in swept for b in fixed)
                assert clearance > .1, (tag,j,clearance)
                # Inner major flank represented by the minimum 6H minor
                # diameter. The screw ends after ONE turn in this envelope.
                hole = cq.Workplane("XY").circle(2.013/2)
                ring = (cq.Workplane("XY").polygon(6, 5/math.cos(math.pi/6)).extrude(thickness)
                        .cut(hole.extrude(thickness)))
                nut = axial(ring, face, z)
                screw = axial(cq.Workplane("XY").circle(1.25).extrude(30),12.35+ADVANCE,z)
                at_start = posed.translate((0,-hand*face,0))
                gap = at_start.distance(screw)
                assert abs(gap - (thickness-DEPTH-ADVANCE)) < 1.e-5
                assert abs(at_start.intersect(nut).Volume()) < 1.e-5
                radial = swept[-1].distance(nut)
                assert abs(radial - ((2.013-PIN)/2-abs(dz))) < 1e-5
                rows.append([tag,j,thickness,round(h,5),round(dz,5),round(clearance,5),round(radial,5),
                             round(gap,5),round(gap-2*ADVANCE,5)])
            previous = [screw,nut]
        print(tag, rows[-1], flush=True)
    table(OUT/"ah-setter.csv", "station bolt nut_mm pilot_height_mm pilot_dz_mm sweep_gap_mm radial_gap_mm one_turn_mm three_turn_mm".split(), rows)


def sensitivity():
    # A horizontal nut with a flat uppermost, settled on the pilot.
    # The usable range must allow BOTH free entry and a centered thread.
    rows = []
    for grade, actual, bore, flat, height_err, diameter_err in product(
            (-2,2), (-2,2,None), (2.013,2.138), (4.82,5.), (-.05,0.,.05), (-.04,0.,.04)):
        travel = (5.24-flat)/2
        # The first shared tool had a 1.80 pilot centered between grades.
        pilot = (1.8 if actual is None else PIN)+diameter_err
        error = (8.55 if actual is None else datums(actual)[0]) + height_err - (32.5-seats(grade)[1])
        slack = (bore-pilot)/2
        sag = error-slack
        entry = travel-abs(sag)
        center = slack-abs(error)
        rows.append([grade+4, "shared" if actual is None else actual+4, bore, flat, height_err, diameter_err,
                     round(sag,5),round(entry,5),round(center,5),int(min(entry,center)>1.e-8)])
    table(OUT/"ah-setter-limits.csv","grade setter minor_mm flat_mm height_error_mm diameter_error_mm settled_mm entry_mm center_mm clear".split(),rows)


def finish_trials():
    """Repeat the matched grid with controlled stock removal on each sole.

    Worst sign of each measurement error is independent. The top surface
    controls both entry and centering when the pilot sits above the axis.
    """
    rows = []
    for grade,bore,flat,height_err,diameter_err,residual in product(
            (-2,2),(2.013,2.138),(4.82,5.),(-.05,0.,.05),(-.04,0.,.04),(-.02,.02)):
        pilot = PIN+diameter_err
        initial = BIAS + STOCK + height_err
        cut = initial + pilot/2 - (TOP+residual)
        final = initial-cut
        slack = (bore-pilot)/2
        entry = (5.24-flat)/2-abs(final-slack)
        center = slack-abs(final)
        assert min(cut,entry,center)>0 and cut<.25
        rows.append([grade+4,bore,flat,height_err,diameter_err,residual,
                     round(cut,6),round(entry,6),round(center,6)])
    table(OUT/"ah-setter-finish.csv","grade minor_mm flat_mm height_error_mm diameter_error_mm top_residual_mm lap_mm entry_mm center_mm".split(),rows)


if __name__ == "__main__":
    check()
    sensitivity()
    finish_trials()
