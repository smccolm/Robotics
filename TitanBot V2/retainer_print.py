"""A3 shop reference with exact CAD sections viewed across the axle."""

from html import escape
import cadquery as cq
from design import ROOT
from retainer import prove


def drawing(parts):
    svg = [
        '<svg xmlns="http://www.w3.org/2000/svg" width="420mm" height="297mm" viewBox="0 0 420 297"><rect width="420" height="297" fill="#fff"/><g font-family="Arial,sans-serif">'
    ]
    ink = "#183248"
    teal = "#006961"

    def text(x, y, t, size=3.25, c=ink, weight=400, a="start"):
        svg.append(
            f'<text x="{x}" y="{y}" text-anchor="{a}" fill="{c}" font-size="{size}" font-weight="{weight}">{escape(t)}</text>'
        )

    def line(x, y, a, b, c=ink, w=0.24):
        svg.append(f'<path d="M{x},{y} L{a},{b}" fill="none" stroke="{c}" stroke-width="{w}"/>')

    def rect(x, y, w, h, col):
        svg.append(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" fill="{col}"/>')

    def dim(x1, x2, y, t):
        line(x1, y, x2, y, teal)
        for x in (x1, x2):
            line(x - 0.9, y + 1.15, x + 0.9, y - 1.15, teal, 0.36)
            line(x, y - 2, x, y + 2, teal)
        text((x1 + x2) / 2, y - 1.6, t, 3.3, teal, 600, "middle")

    def notes(x, y, lines):
        for i, t in enumerate(lines):
            text(x, y + i * 5.1, t, 3.10)

    colours = {
        "Axle sleeve": "#86cfc2",
        "Axle cap": "#86cfc2",
        "Axle drawbar": "#f2af52",
        "Axle locknut": "#9caec3",
        "Axle lock ring": "#7b9adc",
        "Shaft": "#f0e2bc",
        "Shutter": "#697c8c",
        "Hub": "#b4c3cd",
        "Face": "#d9e2e7",
        "Rim": "#b4c3cd",
    }
    paths = {}
    for name, obj in parts.items():
        # Plane x=0, local z is installed outward along the shaft.
        wires = cq.Workplane("YZ").add(obj).section().wires().vals()
        assert wires, name
        p = []
        for wire in wires:
            pts = [(v.z, -v.y) for v in wire.sample(0.003)[0]]
            p.append("M" + " L".join(f"{a:.5f},{b:.5f}" for a, b in pts) + " Z")
        paths[name] = " ".join(p)

    def section(origin, center, scale, show):
        svg.append(f'<g transform="translate({origin},{center}) scale({scale})">')
        for name in show:
            svg.append(
                f'<path d="{paths[name]}" fill-rule="evenodd" fill="{colours[name]}" stroke="{ink}" stroke-width="{0.2 / scale}"/>'
            )
        svg.append("</g>")

    rect(10, 9, 400, 1, teal)
    text(12, 21, "TITANBOT V2    /    AXIAL WHEEL RETENTION", 6.6, ink, 700)
    text(409, 20, "H    /    A3    /    29 DEC 2026", 4.4, teal, 700, "end")
    text(
        12,
        28,
        "FRONT LEFT    •    4 PLACES    •    NOMINAL mm    •    DO NOT SCALE    •    PROTOTYPE HOLD    •    VERIFY INCOMING PARTS BEFORE MACHINING",
        3.4,
    )
    line(10, 32, 410, 32)
    text(12, 39, "01    AXIAL SECTION    /    3 : 1", 3.85, teal, 700)
    text(
        12,
        45,
        "Housing, internal gears, roller cage and fasteners omitted. Inner end at left.",
        3.15,
    )
    section(3, 109, 3, parts)
    svg.append(
        '<path d="M12,109 H257" stroke="#526d81" fill="none" stroke-dasharray="5 1 1 1" stroke-width=".19"/>'
    )
    for pos, top, low in [
        (7.2, 50, 96),
        (43.8, 67, 91),
        (79.6, 50, 101),
        (36.05, 130, 167),
        (63.33, 153, 167),
    ]:
        line(3 + pos * 3, top, 3 + pos * 3, low, teal, 0.17)
    dim(24.6, 241.8, 51, "D056    72.40 ±0.06    UNDER HEAD")
    dim(24.6, 134.4, 68, "D058    36.60 REF")
    dim(111.15, 192.99, 167, "")
    line(92, 167, 111.15, 167, teal)
    text(90, 168, "D055    27.28", 3.3, teal, 600, "end")
    text(46, 85, "D010", 3.4, ink, 600)
    line(45, 84, 30, 89)
    text(58, 92, "Ø2.00 THROUGH", 3.3, ink, 600)
    line(72, 94, 68, 105)
    text(13, 146, "5.50 AF", 3.4, ink, 600)
    line(22, 141, 22, 119)
    text(40, 141, "1.60 head", 3.3)
    line(39, 139, 20, 116)
    text(129, 82, "Ø10.20", 3.4, ink, 600)
    line(138, 83, 138, 93)
    text(213, 44, "OUTBOARD", 3.4, teal, 700)
    text(255, 39, "02    END FIT    /    10 : 1", 3.85, teal, 700)
    svg.append(
        '<clipPath id="inset"><rect x="257" y="54" width="148" height="87"/></clipPath><g clip-path="url(#inset)">'
    )
    section(
        404 - 80 * 10,
        95,
        10,
        ["Axle cap", "Axle drawbar", "Axle locknut", "Axle lock ring", "Face"],
    )
    svg.append("</g>")
    dim(344, 400, 51, "5.60 THREAD")
    dim(354, 370, 137, "1.60")
    text(264, 78, "D057", 3.4, ink, 700)
    line(277, 77, 303, 82)
    text(381, 65, "B70", 3.5, ink, 700)
    line(385, 67, 382, 81)
    text(260, 148, "M1.6 × 0.35    /    1.10 exposed nominal    /    2.70 AF", 3.25, ink, 600)
    text(260, 155, "Hold the head, turn the nut. Set 0.20 mm measured end play.", 3.1)
    text(260, 161, "Keep 0.10–0.30 after cycling. Use a fresh locking nut.", 3.1)
    line(10, 171, 410, 171)
    specs = [
        (
            "D055   /   DRIVE SLEEVE",
            [
                "6061-T6   •   turn, mill and sinker EDM",
                "Socket Ø5.46 ±0.01, flats 3.76 ±0.02",
                "Depth 7.75 ±0.03, corner R0.03",
                "Bore Ø2.30 through, OD 10.20 ±0.05",
                "Shoulder 15.15, seat span 7.40 ±0.035",
                "Hex 6.71 AF ±0.04, projection 12.13 ±0.04",
                "Root relief Ø6.20 × 0.35, corners R0.13",
                "Trial fit actual key and shaft first.",
            ],
        ),
        (
            "D056   /   DRAWBAR",
            [
                "17-4 PH H1150   •   Swiss turn",
                "Smooth Ø1.52 ±0.015, 66.60 long",
                "Relief Ø1.08 × 0.20, blend ≤ R0.05",
                "Finish 5.60 of M1.6 × 0.35-6g",
                "5.50 AF hex head, break edge 0.14",
                "Verify by thread gauge and B70 sample.",
                "Check ≤0.04 radial bow over full span.",
                "Measure locking torque. Do not preload.",
            ],
        ),
        (
            "D057   /   THRUST CAP",
            [
                "6061-T6   •   turn and deburr",
                "Pilot Ø3.02 ±0.02 × 9.60 ±0.05",
                "Flange Ø6.00 ±0.03 × 1.60 ±0.03",
                "Bore Ø2.12 ±0.03 through",
                "Concentric within 0.03 radial.",
                "Check mating recess and axial load path.",
                "Check continuous contact on hub annulus.",
                "No pressure on an unsecured trim piece.",
            ],
        ),
        (
            "D058   /   ROTOR OPERATION",
            [
                "B01   •   removed output rotor only",
                "Confirm one-piece hub and no steel core.",
                "Indicate both ends. Use supported fixture.",
                "Ø2.00 ±0.02 through, error ≤0.06 radial",
                "Gauge through both ends. Remove chips.",
                "Keep ≥0.75 wall at both flats. Reject cracks.",
                "Check gear mesh, free rotation and runout.",
                "Original gear and bearing geometry govern.",
            ],
        ),
    ]
    for j, (name, body) in enumerate(specs):
        x = 10 + j * 100
        rect(x, 174, 98, 10, "#e2f0ef")
        text(x + 3, 180.6, name, 3.65, teal, 700)
        notes(x + 3, 191, body)
    rect(10, 235, 400, 31, "#f0f4f6")
    text(13, 243, "INSPECTION    /    before energizing", 3.65, teal, 700)
    notes(
        13,
        250,
        [
            "Final dimensions follow matched shaft and wheel measurements. Unspecified prototype tolerances ±0.05, angles ±0.5°. Validate stock, runout and handling with the shop.",
            "Retain 0.35 minimum thread beyond the insert. Keep 0.70 of full thread inside the nut entry plane before the runout. Verify axial travel at hot and cold limits.",
            "Read fabrication/retainer.md before release. Replace B70 after removal. Check lock witness, sleeve engagement, pull, push, pulse alignment and free wheel rotation.",
        ],
    )
    text(12, 277, "T2   /   DR-01    •    D055 – D058    +    B70", 4.7, ink, 700)
    text(408, 277, "ENGINEERING REVIEW    /    NOT RELEASED", 4.05, "#9f4b11", 700, "end")
    text(
        12,
        284,
        "Sources     Adafruit 3777 STEP    /    DFRobot FIT0765, FIT0766    /    Accu HNN-M1.6-A2    •    Mating wheel geometry is reconstructed.",
        3.3,
    )
    line(10, 288, 410, 288, teal, 0.6)
    svg.append("</g></svg>")
    (ROOT / "fabrication/retainer.svg").write_text("\n".join(svg) + "\n", encoding="utf8")


if __name__ == "__main__":
    drawing(prove())
