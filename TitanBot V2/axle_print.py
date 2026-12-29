"""A3 axle drawing and screw engagement schedule. All dimensions in millimetres."""

from design import ROOT, table
import axle as g


def drawing():
    table(
        ROOT / "exports/axle-fasteners.csv",
        [
            "axle",
            "joint",
            "seat_x",
            "seat_y",
            "seat_z",
            "tip_x",
            "tip_y",
            "tip_z",
            "grip",
            "engagement",
            "thread_depth",
            "part",
            "thread",
        ],
        [
            [end, kind, *face, *tip, grip, round(8 - grip, 2), depth, "B65", "M2x0.4"]
            for end, u in [("F", 1), ("R", -1)]
            for s in [-1, 1]
            for kind, face, tip, grip, depth in [
                ("keel", (u * 36.8, s * 5.75, 0), (u * 36.8, s * 5.75, 8), 3, 6.6),
                ("board", (u * g.FACE, s * 10.5, 7.7), (u * 36.7, s * 10.5, 7.7), 1.6, 7.2),
            ]
        ],
    )
    svg = [
        '<svg xmlns="http://www.w3.org/2000/svg" width="420mm" height="297mm" viewBox="0 0 420 297"><rect width="420" height="297" fill="white"/><g font-family="Arial,sans-serif" fill="#172f42">'
    ]

    def label(x, y, t, size=3.4, weight=400):
        svg.append(f'<text x="{x}" y="{y}" font-size="{size}" font-weight="{weight}">{t}</text>')

    def block(x, y, w, h, c="#edf4f6", sw=0.22):
        svg.append(
            f'<rect x="{x}" y="{y}" width="{w}" height="{h}" fill="{c}" stroke="#193543" stroke-width="{sw}"/>'
        )

    def note(x, y, *lines):
        for i, t in enumerate(lines):
            label(x, y + 5.35 * i, t)

    label(13, 17, "TITANBOT     /     AXLE ENCODER", 7.8, 700)
    label(
        13,
        25,
        "F  •  29 DEC 2026      /      DESIGN REVIEW      /      NOMINAL mm      /      A3 LANDSCAPE      /      DO NOT SCALE",
        3.6,
    )
    label(288, 17, "D009    D010    D051    D052    D053", 5.5, 700)
    label(288, 25, "Front unit shown. Rotate complete unit 180° about Z for rear.")
    for x, y, w, h in [
        (13, 32, 196, 137),
        (214, 32, 193, 137),
        (13, 174, 196, 108),
        (214, 174, 193, 108),
    ]:
        block(x, y, w, h, "white")
    label(19, 41, "01    FORK AND SHUTTER    /    PLAN THROUGH Z 15.15    /    6×", 4, 700)
    # +Y is up in plan. Crop at the positive shaft. Disk is a swept solid.
    X = lambda x: 22 + 6 * (x - 42)
    Y = lambda y: 147 - 6 * y

    def plan(x, y, w, h, c):
        block(X(x), Y(y + h), w * 6, h * 6, c)

    plan(43.1, 0, 1.6, 13.9, "#89c8b2")
    plan(44.7, 0, 3.75, 13.4, "#ebdbba")
    plan(g.BASE, 0.70, 2, 13, "#90a3ae")
    for y in (0.70, 9.7):
        plan(g.BASE + 2, y, 4.8, 4, "#ccd9df")
    for y in (4.75, 9.6):
        for a, b in [(0, g.MASK_AT - g.WINDOW / 2), (g.MASK_AT + g.WINDOW / 2, g.MASK_LENGTH)]:
            plan(g.BASE + 2 + a, y, b - a, 0.10, "#174356")
    plan(60.4 - g.DISK, g.SHUTTER_Y, 2 * g.DISK, 1.2, "#336685")
    plan(56.4, 8.6, 8, 4.2, "#658ca3")
    plan(57.7, 7.2, 5.4, 6.6, "#edf3f6")
    for x, c in [(60.4, "#254457"), (60.4 - g.READ_RADIUS, "#bb5424")]:
        svg.append(
            f'<path d="M{X(x)} 47 V151" stroke="{c}" stroke-width=".4" stroke-dasharray="2 1"/>'
        )
    label(30, 156, "PCB", 3, 700)
    label(42, 156, "D051", 3, 700)
    label(66, 156, "B04", 3, 700)
    label(109, 156, "D010    R9.25", 3, 700)
    note(161, 56, "Shaft X 60.40", "Tip Y 7.20", "Hub end Y 12.80")
    note(
        147,
        114,
        "Shutter    1.20",
        "Floor gap    0.70",
        "Side gap    0.95 min",
        "after masking, nominal",
    )
    label(
        19,
        164,
        "Orange   R8.00 mask centre     /     B04 optical axis   R8.35     /     +X to right     /     +Y up",
    )
    label(221, 41, "02    SENSOR BOARD    /    COMPONENT FACE    /    3×", 4, 700)
    block(222, 49, 3 * g.WIDTH, 90, "#e2f3eb")
    for ref, (_, pins) in g.PARTS.items():
        for i, (_, x, y) in enumerate(pins):
            col = "#d77b28" if i == 0 else "#607d8b"
            svg.append(
                f'<circle cx="{263.7 + x * 3}" cy="{94 + y * 3}" r="{0.86 if ref == "U1" else 1.45}" fill="{col}"/>'
            )
    for x, y in g.MOUNTS:
        svg.append(
            f'<circle cx="{263.7 + 3 * x}" cy="{94 + 3 * y}" r="3.9" fill="white" stroke="#172f42" stroke-width=".25"/>'
        )
    for x in [-7.2, 7.2]:
        block(263.7 + 3 * x - 19.5, 95.95, 39, 18, "none")
    label(234, 120, "Q1", 3.4, 700)
    label(287, 120, "Q2", 3.4, 700)
    label(241, 135, "2 × Ø2.60 NPTH", 3.5, 700)
    note(
        311,
        52,
        "FR4   27.80 × 30.00 × 1.60",
        "Origin at board centre",
        "Right is +Y, down is −Z",
        "Centre Z 18.80, face X 44.70",
        "Mount centres ±10.50, 11.10",
        "Orange marks pin 1",
        "J1    A    GND    3V3    B",
    )
    note(
        311,
        97,
        "D051   PEEK spacer × 2",
        "26.80 × 6.00 × 3.75",
        "8 × Ø1.15 through",
        "Pitch 10.00 × 2.54 per fork",
        "Pair centres ±7.20, 3.65",
        "Verify lead emergence and",
        "solder profile before assembly.",
    )
    note(
        222,
        147,
        "D009   10.20 deep × 27.60 wide × 8.50 high. Bottom on Z 3.00. Front at X 43.10.",
        "M2 × 0.4   Two front taps 7.20 deep at Y ±10.50 and Z 7.70. Two base taps 6.60",
        "deep at X 36.80 and Y ±5.75. Depths specify useful thread. Thread mill blind ends.",
        "B65   M2 × 8   Front grip 1.60, base grip 3.00. Qualify torque and creep on a coupon.",
    )
    label(19, 183, "03    D010    /    BLACK ACETAL    /    4×    /    QTY 4", 4, 700)
    svg.append('<g transform="translate(64 232)"><circle r="37" fill="#476876"/>')
    for i in range(g.SLOTS):
        svg.append(
            f'<rect x="25.6" y="-2.4" width="13" height="4.8" rx="1.08" fill="white" transform="rotate({18 * i})"/>'
        )
    svg.append(
        '<circle r="16" fill="#94b2b8"/><path d="M -8.0941 -7.36 H8.0941 A10.94 10.94 0 0 1 8.0941 7.36 H-8.0941 A10.94 10.94 0 0 1 -8.0941 -7.36 Z" fill="white"/></g>'
    )
    note(
        111,
        195,
        "Turn from infrared-opaque stock.",
        "Blank Ø18.50, web 1.20, boss Ø8.00.",
        "Overall 5.40 along Y.",
        "20 × 1.20 radial slots every 18°.",
        "Slot root R6.40, corners R0.27.",
        "Deburr both edges. Keep vanes opaque.",
    )
    note(
        111,
        235,
        "Double D  Ø5.47, trial 3.68 across flats.",
        "STEP for manufacture shows free bore.",
        "Installed CAD shows 3.70 across flats.",
        "Fit to measured shaft using a coupon.",
        "Verify retention, runout and all pulses.",
        "DXF is the web section only.",
    )
    label(19, 277, "Control axial float and maximum radius through a complete revolution.")
    label(221, 183, "04    APERTURE PAIR    /    LOOKING AT FOIL    /    12×", 4, 700)
    block(226, 194, 12 * g.MASK_LENGTH, 66, "#ccd9df")
    block(226 + 12 * (g.MASK_AT - g.WINDOW / 2), 218.6, 12 * g.WINDOW, 16.8, "white")
    for h in [-1, 1]:
        block(
            226 + 12 * (g.SLOT_DEPTH - 0.20 - g.TAPE_LENGTH),
            227 - 9.3 + h * 21.6,
            12 * g.TAPE_LENGTH,
            18.6,
            "#e4bd83",
        )
    label(226, 266, "Trim left edge to slot floor", 3.15)
    note(
        295,
        196,
        "D052   301 stainless, blackened   × 8",
        "Stock 5.92 × 5.50 × 0.10. Etch.",
        "1.80 × 1.40 window ±0.03.",
        "Centre 3.17 ±0.08 from RIGHT, 2.75 up.",
        "Trim to slot depth + 0.32 (5.12 shown).",
        "Inner R0.12, outer R0.08. Test at 940 nm.",
    )
    note(
        295,
        235,
        "D053   3M 467MP   × 16",
        "3.80 × 1.55 × 0.05. Two strips per foil.",
        "End 0.52 from right at heights 0.175",
        "and 3.775. Keep adhesive out of slot.",
        "Centre foil pair on fork. Inspect through",
        "360° for drift and loss of clearance.",
    )
    label(
        221,
        277,
        "Use D054 on both fork tips. Aperture centre 2.85 ±0.09 behind tips. Inspect for lift.",
    )
    label(
        13,
        291,
        "T2  /  ENC 04     •     Quote and inspect first articles only. Confirm fits against received components. Use the current STEP and KiCad files for production review.",
        3.4,
    )
    svg.append("</g></svg>")
    (ROOT / "fabrication/axle.svg").write_text("\n".join(svg) + "\n", encoding="utf8")


if __name__ == "__main__":
    drawing()
