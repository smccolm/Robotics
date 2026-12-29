"""Verify the temporary tool and the inward slide of each axle before bridge fit."""

import cadquery as cq
from design import ROOT, save
import axle as g
import axle_cad
from mechanics import oem


def check():
    fixture = cq.importers.importStep(str(ROOT / "fabrication/parts/D054_Axle_gauge.step"))
    solid = fixture.solids().val()
    seat = (g.TIP, 0, g.SHAFT)
    gauge = solid.translate(seat)
    assert gauge.isValid()
    base = fixture.faces("<Z").val()
    travel = 24.0

    def prism(h):
        return cq.Solid.extrudeLinear(base.outerWire(), base.innerWires(), (0, 0, h))

    assert abs(prism(9).intersect(solid).Volume() - solid.Volume()) < 1e-6
    assert abs(prism(9).Volume() - solid.Volume()) < 1e-6
    lift = prism(9 + travel).translate(seat)
    head = [
        (name, p.val().translate((g.FACE + x, y, g.HEIGHT + z)))
        for name, p, _, (x, y, z) in axle_cad.pcba()
    ]
    head.append(("D009", axle_cad.bracket().val().translate((43.1, 0, 3))))
    motors = []
    # Positive axle station. Rear repeats under a half-turn about Z.
    for side in [-1, 1]:
        for i, part in enumerate(oem(3777)):
            p = part.rotate((0, 0, 0), (0, 1, 0), -90).translate((g.MOTOR_X, side * 25.5, g.SHAFT))
            motors.append(("shaft" if i == 1 else "motor", p))
    touch = {}
    for name, p in head + motors:
        if name in ("shaft", "Optical fork", "Aperture foil"):
            touch.setdefault(name, []).append(round(gauge.distance(p), 6))
        if p.BoundingBox().xmax >= g.TIP - 1e-6:
            assert lift.intersect(p).Volume() < 1e-6, name
    assert touch == {"shaft": [0.0] * 2, "Optical fork": [0.0] * 2, "Aperture foil": [0.0] * 4}, (
        touch
    )
    # Translate components from outside the station along -X. The web/boss
    # boxes overbound all clock angles and every intermediate position.
    # For TT solids, bound only their inboard X extremity, for each solid.
    min_clear = {}

    def box(label, x0, x1, y0, y1, z0, z1):
        sweep = cq.Solid.makeBox(x1 - x0 + 24, y1 - y0, z1 - z0, (x0, y0, z0))
        distances = [sweep.distance(p) for _, p in head if p.BoundingBox().xmax > x0 - 4]
        gap = min(distances, default=4.0)
        assert gap > 0.1, (label, gap)
        min_clear[label] = round(min(gap, min_clear.get(label, 4.0)), 4)

    for s in (-1, 1):
        for label, y0, y1, r in [
            ("web", g.SHUTTER_Y, g.SHUTTER_Y + 1.2, g.DISK),
            ("boss", g.SHUTTER_Y + 1.2, g.SHUTTER_Y + 5.4, 4.0),
        ]:
            box(
                label,
                g.MOTOR_X - r,
                g.MOTOR_X + r,
                *sorted((s * y0, s * y1)),
                g.SHAFT - r,
                g.SHAFT + r,
            )
    for name, p in motors:
        b = p.BoundingBox()
        box(name, b.xmin, b.xmax, b.ymin, b.ymax, b.zmin, b.zmax)
    points, triangles = gauge.tessellate(0.005)
    return dict(
        mesh=dict(
            vertices=[[round(v, 6) for v in p.toTuple()] for p in points],
            triangles=[list(t) for t in triangles],
        ),
        contact_gap_mm=touch,
        lift_mm=travel,
        lift_intersections=0,
        slide_mm=24,
        slide_min_mm_capped_at_4=min_clear,
        scope="Nominal local head, D009 and two 3777 motors. No deck posts, cabling, clamps or bridge. Rear by symmetry.",
    )


def drawing():
    svg = [
        '<svg xmlns="http://www.w3.org/2000/svg" width="420mm" height="297mm" viewBox="0 0 420 297"><rect width="420" height="297" fill="white"/><g font-family="Arial,sans-serif" fill="#102f43">'
    ]

    def text(x, y, t, size=3.5, bold=False):
        svg.append(
            f'<text x="{x}" y="{y}" font-size="{size}" font-weight="{700 if bold else 400}">{t}</text>'
        )

    def line(x, y, u, v, c="#325469", w=0.22):
        svg.append(f'<path d="M{x} {y} L{u} {v}" stroke="{c}" stroke-width="{w}"/>')

    def rect(x, y, w, h, c):
        svg.append(
            f'<rect x="{x}" y="{y}" width="{w}" height="{h}" fill="{c}" stroke="#173d52" stroke-width=".30"/>'
        )

    def dim(x, u, y, t):
        line(x, y, u, y)
        for a in (x, u):
            line(a, y - 2, a, y + 2)
            line(a - 1, y + 1, a + 1, y - 1)
        text((x + u) / 2 - 1.05 * len(t), y - 2, t, 3.25)

    def notes(x, y, *rows):
        for i, t in enumerate(rows):
            text(x, y + 5.8 * i, t)

    text(14, 17, "TITANBOT    /    AXLE SETTING TOOL", 7.5, True)
    text(
        14,
        25,
        "D054     /     REV F     /     29 DEC 2026     /     DIMENSIONS IN mm     /     A3     /     DESIGN REVIEW     /     DO NOT SCALE",
    )
    line(14, 31, 406, 31)
    text(14, 42, "01    Section through both slots", 4.5, True)
    # +Y points right, +X up. Z extrusion is 9.
    dim(18, 282, 56, "26.40 ±0.05")
    rect(18, 62, 264, 24.5, "#dfeaf0")
    for x in [78, 222]:
        rect(x - 32, 83.3, 64, 3.2, "white")
        line(x - 32, 86.5, x + 32, 86.5, "white", 0.55)
        dim(x - 32, x + 32, 95, "6.40 ±0.05")
        line(x, 79, x, 114, "#01816c")
        dim(18, x, 104 if x == 78 else 113, "6.00" if x == 78 else "20.40")
    line(18, 87, 18, 116)
    text(124, 73, "303   /   GROUND", 3.8, True)
    text(116, 80, "Both recesses through Z")
    text(123, 92, "Fork tip lands")
    text(298, 54, "Shop controls", 4, True)
    notes(
        298,
        64,
        "Thickness 2.450 ±0.010 across lands.",
        "Recess depth 0.320 ±0.010, both sides.",
        "Recess centres ±0.05 from left edge.",
        "Height 9.00 ±0.05 along Z.",
        "Parallel faces within 0.005 over length.",
        "Inside radius 0.12, max 0.15.",
        "Deburr without rounding contact lands.",
        "Check with a calibrated comparator.",
        "Laser mark D054 on top face only.",
    )
    line(14, 123, 406, 123)
    text(14, 135, "02    D052 trim and bond", 4.5, True)
    # 20:1 flat pattern, aperture referenced to the untrimmed nose.
    x, y = 18, 151
    w = 20 * g.MASK_STOCK
    rect(x, y, w, 110, "#e7edf0")
    rect(x, y, w - 20 * g.MASK_LENGTH, 110, "#f9e1c9")
    for sign in [-1, 1]:
        rect(
            x + w - 20 * (g.PROJECTION + 0.2 + g.TAPE_LENGTH),
            206 + 36 * sign - 15.5,
            20 * g.TAPE_LENGTH,
            31,
            "#abe4d8",
        )
    mid = x + w - 20 * (g.TIP_SETBACK + g.PROJECTION)
    rect(mid - 10 * g.WINDOW, 192, 20 * g.WINDOW, 28, "white")
    dim(mid, x + w, 147, "3.17 ±0.08")
    dim(mid - 18, mid + 18, 211, "1.80 ±0.03")
    text(54, 171, "D053", 4, True)
    text(54, 244, "D053", 4, True)
    text(17, 269, "TRIM", 3.3, True)
    text(113, 269, "KEEP EDGE", 3.3, True)
    notes(15, 278, "D052    /    Inner R0.12, outer R0.08 after trim. Film faces fork.")
    text(154, 135, "03    Dry assembly and inspection", 4.5, True)
    notes(
        154,
        147,
        "Measure each slot depth from its fork tip. Trim the floor edge of the foil to depth + 0.32.",
        "Reject any blank too short or any bond over an optical opening. Height 5.50, centred on Z.",
        "Window height 1.40 ±0.03. Fit film centres ±1.80 vertically. Stop 0.52 short of the keep edge.",
        "Set the keep edges in both tool recesses. Seat all fork tips on the adjacent ground lands.",
        "Check projection after bonding. Verify aperture centres 2.85 ±0.09 back from each fork tip.",
        "Black finish and adhesive must be qualified on actual mouldings before use.",
    )
    text(154, 190, "04    Locate shafts, remove tool, install shutters", 4.5, True)
    notes(
        154,
        202,
        "Remove power. Leave rotors, bridge, adjacent posts, clamps and wiring off the station.",
        "Set shaft flats horizontal. Bring the round sides against the back of the gauge without force.",
        "Record both axis positions against deck datums. Lift D054 vertically 24. Slide motors out 24.",
        "Fit D010 with boss toward the motor. Slide back along the deck and restore measured positions.",
        "Fit clamps. Recheck axes and turn through 360° by hand. Confirm over 0.10 clearance at all angles.",
        "Repeat at the rear rotated 180°. Inspect clamp shift, runout and the full optical swing on each wheel.",
        "Hold if any material moves, any tip is loaded, the shaft cannot turn freely or a pulse is lost.",
    )
    line(154, 249, 406, 249)
    text(154, 259, "Nominal STEP sweep    /    local station only", 4.1, True)
    notes(
        154,
        269,
        "The gauge must be removed before rotor installation. See results/gauge.json for calculated gaps.",
        "Check actual slots, shaft diameters and placement on a sample before releasing fixtures or boards.",
    )
    svg.append("</g></svg>")
    (ROOT / "fabrication/gauge.svg").write_text("\n".join(svg) + "\n", encoding="utf-8")


if __name__ == "__main__":
    drawing()
    result = check()
    print({k: v for k, v in result.items() if k != "mesh"})
    save("gauge.json", result)
