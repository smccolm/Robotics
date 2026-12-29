"""A3 manufacturing review drawing. Tray in robot coordinates, +Y up."""

from xml.sax.saxutils import escape
from design import ROOT
from acm import HOLES, SLIDE, DUCT, APERTURES


def plot():
    ink, teal, light = "#132f40", "#00655e", "#ecf5f4"
    a = [
        '<svg xmlns="http://www.w3.org/2000/svg" width="420mm" height="297mm" viewBox="0 0 420 297">',
        "<title>TitanBot V2 • ACM-01 manufacturing review</title>",
        '<rect width="420" height="297" fill="white"/>',
        '<g fill="none" stroke="#132f40" stroke-width=".3">',
    ]

    def box(x, y, w, h, fill="none", r=0, stroke=ink):
        a.append(
            f'<rect x="{x}" y="{y}" width="{w}" height="{h}" fill="{fill}" rx="{r}" stroke="{stroke}"/>'
        )

    def text(x, y, v, h=3.25, c=ink, align="start"):
        a.append(
            f'<text x="{x}" y="{y}" font-size="{h}" font-family="Arial,sans-serif" fill="{c}" stroke="none" text-anchor="{align}">{escape(str(v))}</text>'
        )

    def line(x, y, u, v, c=ink, dash="none"):
        a.append(f'<path d="M{x},{y} L{u},{v}" stroke="{c}" stroke-dasharray="{dash}"/>')

    def circle(x, y, r):
        a.append(f'<circle cx="{x}" cy="{y}" r="{r}"/>')

    box(7, 7, 406, 283)
    text(15, 19, "TITANBOT    /    V2      •      COOLING AND RADIO", 6)
    text(405, 18, "ACM-01     /     REVIEW D     •     01 OF 01", 4, teal, "end")
    line(7, 25, 413, 25)
    text(15, 35, "01    D027   /   TOP    •    2:1", 4, teal)
    text(191, 35, "+Y   PORT      /      +X   FORWARD", 3, teal, "end")

    # X -127 ... -50, Y -42.5 ... 57.75
    def pos(x, y):
        return (30 + 2 * (x + 127), 45 + 2 * (57.75 - y))

    x, y = pos(-127, 41)
    xp, yp = pos(DUCT[0] - 21.5, 57.75)
    box(x, y, 154, 167, light, 6)
    a.append(f'<path d="M{xp},{y} V{yp + 5} q0,-5 5,-5 h76 q5,0 5,5 V{y} Z" fill="white"/>')
    line(xp + 0.4, y, xp + 85.6, y, ink, "1.3,1")
    for side in [-1, 1]:
        xg, yg = pos(SLIDE[0] - 16.5, SLIDE[1] + side * 13.15 + 1.65)
        box(xg, yg, 66, 6.6, "#c4e0de")
        v = yg + (2.6 if side == -1 else 4)
        line(xg, v, xg + 66, v, teal, "2,1")
    line(30, 160.5, 184, 160.5, teal, "4,2,1,2")
    text(19, 161.5, "Y0", 3, teal)
    text(203, 35, "02    THROUGH BORES    /    ASSEMBLY DATUM    •    mm", 4, teal)
    headers = [206, 219, 258, 282, 305, 328, 347]

    def row(y, fields):
        for x, v in zip(headers, fields):
            text(x, y, v, 3.2)

    box(202, 40, 203, 9, light, 0, light)
    row(46, ["ID", "Feature", "X", "Y", "Dia", "Grip¹", "Mating part"])
    mate = dict(
        post="M3 post",
        inlet="Blower eye",
        ear="B60 / B61",
        mast="B12",
        lock="D032 + D050",
        flange="D029",
    )
    for i, (feature, xx, yy, d) in enumerate(HOLES):
        x0, y0 = pos(xx, yy)
        tag = chr(65 + i)
        circle(x0, y0, d)
        line(x0 - d - 1, y0, x0 + d + 1, y0, teal)
        line(x0, y0 - d - 1, x0, y0 + d + 1, teal)
        text(x0 + (d + 1 if feature != "inlet" else 4), y0 - 2.7, tag, 3.7, teal)
        row(
            55 + 7 * i,
            [
                tag,
                feature.title(),
                f"{xx:.2f}",
                f"{yy:.2f}",
                f"{d:.2f}",
                2 if feature == "flange" else 3,
                mate[feature],
            ],
        )
    text(
        203,
        142,
        "¹ Tray thickness only. Datum is lower deck centre. Deburr. Inspect after conditioning.",
        3.1,
    )
    line(202, 148, 405, 148)
    text(203, 157, "03    SLIDE    /    SECTION AT X −81    •    4:1", 4, teal)

    def sec(u, z, w, h, fill="white"):
        box(266 + 4 * u, 205 - 4 * (z + h), 4 * w, 4 * h, fill)

    sec(-15.5, 0, 34, 3, light)
    for s in [-1, 1]:
        sec(13.8 * s - 1, 3, 2, 2.5, light)
        sec(13.15 * s - 1.65, 5.5, 3.3, 1.5, light)
    sec(-12.5, 3, 25, 2, "#f6e2be")
    sec(-6.5, 5, 13, 2.2, "#a3cac6")
    for s in [-1, 1]:
        sec(s * 8.95 - 2.05, 5, 4.1, 2.55)
    sec(-11, 7.55, 22, 1.65)
    for s in [-1, 1]:
        u = s * 9.1
        sec(u - 1, -2.8, 2, 12, "#ebedef")
        sec(u - 1.9, 9.2, 3.8, 2, "#ebedef")
        sec(u - 2, -1.6, 4, 1.6, "#ebedef")
        line(266 + 4 * u, 157, 266 + 4 * u, 220, teal, "2,1")
    text(266, 182, "B13", 3, ink, "middle")
    text(266, 199, "D027", 3, ink, "middle")
    for i, t in enumerate(
        [
            "25.60 clear between guides",
            "2.50 under each return",
            "23.00 between lip edges",
            "D032   25.00 × 2.00 floor",
            "27.50 between end stops",
            "D050   22.00 wide",
            "Pocket   13.80 × 2.55",
            "B63   M2 × 12   /   2 places",
        ]
    ):
        text(334, 166 + i * 6.4, t)
    line(202, 222, 405, 222)
    text(203, 231, "04    D029    /    OUTLET LOFT    •    2:1", 4, teal)
    for (station, width, height, z), cx in zip(APERTURES, [228, 286]):
        box(cx - width - 3, 254 - height - 3, 2 * width + 6, 2 * height + 6, light)
        box(cx - width, 254 - height, 2 * width, 2 * height, "white")
        text(cx, 255, f"{width:.1f} × {height:.1f}", 3.2, ink, "middle")
        text(cx, 277, f"Y {DUCT[1] + station:.2f}  /  Z {DUCT[2] + z:.2f}", 3, teal, "middle")
    for i, t in enumerate(
        [
            "X −102.05 centreline",
            "16.00 between stations",
            "1.50 profile offset per side",
            "43 × 16 × 2.60 foot",
            "0.80 nominal collector gap",
            "Match K and L on tray",
        ]
    ):
        text(334, 239 + 7 * i, t)
    text(16, 254, "D027     77.00 × 100.25 overall    /    3.00 base    /    2.00 tongue", 3.3)
    text(16, 261, "Print integral rails. D030 and D031 are reference profiles only.", 3.3)
    text(
        16,
        269,
        "Target ±0.08 on bore centres per axis, diameters and mating dimensions in 03 and 04.",
        3.35,
        teal,
    )
    text(
        16,
        276,
        "Quote finish stock and machining. Reject warp or insufficient material. STEP governs contours.",
        3.2,
    )
    line(7, 280, 413, 280)
    line(17, 285, 67, 285)
    for k in range(6):
        line(17 + 10 * k, 283, 17 + 10 * k, 287)
    text(71, 286, "50 mm scale check", 3)
    text(
        405,
        286,
        "PA12     /     PROTOTYPE REVIEW     •     29 DEC 2026     /     CONFIRM PROCESS BEFORE FABRICATION",
        3,
        teal,
        "end",
    )
    a.append("</g></svg>")
    (ROOT / "fabrication/acm.svg").write_text("\n".join(a) + "\n", encoding="utf-8")


if __name__ == "__main__":
    plot()
