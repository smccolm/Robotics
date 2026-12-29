"""A3, dimensioned shop drawing from the assembled cassette datums."""

import csv

from design import ROOT


def plot():
    with (ROOT / "exports/converter-fasteners.csv").open() as f:
        axes = list(csv.DictReader(f))
    doc = [
        '<svg xmlns="http://www.w3.org/2000/svg" width="420mm" height="297mm" viewBox="0 0 420 297">',
        "<title>TitanBot V2 power cassette, D048 and D049, millimetres</title>",
        '<rect width="420" height="297" fill="white"/>',
        '<g stroke="#163140" stroke-width=".32" fill="none">',
    ]
    a = doc.append

    def label(x, y, text, h=3.3, c="#163140", align="start"):
        a(
            f'<text x="{x}" y="{y}" text-anchor="{align}" font-size="{h}" stroke="none" fill="{c}" font-family="Arial,sans-serif">{text}</text>'
        )

    def box(x, y, w, h, r=0, col="none"):
        a(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{r}" fill="{col}"/>')

    def line(x1, y1, x2, y2, dash="none"):
        a(f'<path d="M{x1},{y1} L{x2},{y2}" stroke-dasharray="{dash}"/>')

    def circle(x, y, r):
        a(f'<circle cx="{x}" cy="{y}" r="{r}"/>')

    teal = "#006b67"
    box(8, 8, 404, 281)
    label(16, 20, "TITANBOT    /    V2     •     CONVERTER CARRIER", 6)
    label(405, 20, "D048   +   D049      /      REVIEW D     •     1 OF 1", 4, teal, "end")
    line(8, 26, 412, 26)
    label(16, 35, "01     D048   /   TOP   •   2×", 4, teal)
    label(154, 35, "02     HOLE COORDINATES   /   mm", 4, teal)
    # Top view relative to the theoretical sharp lower left.
    X, Y = 39, 219
    box(X, 57, 72, 162, 4, "#f3f8f8")
    xa, xb, y = X, X + 72, 48
    line(xa, 45, xa, 57)
    line(xb, 45, xb, 57)
    line(xa, y, xb, y)
    label((xa + xb) / 2, 46, "36.00", 3.5, align="middle")
    line(26, 57, X, 57)
    line(26, 219, X, 219)
    line(28, 57, 28, 134)
    line(28, 142, 28, 219)
    label(28, 139, "81.00", 3.5, align="middle")
    line(39, 219, 39, 229)
    line(35, 219, 39, 219)
    label(39, 234, "0,0    /    THEORETICAL CORNER", 3.1, teal)
    entries = [("C1", 4, 3.5, "THRU"), ("C2", 4, 77.5, "THRU")]
    for i, row in enumerate(axes):
        entries.append(
            (
                f"T{i + 1}",
                float(row["D048_x_from_left"]),
                float(row["D048_y_from_bottom"]),
                row["station"].upper(),
            )
        )
    for name, x, y, ref in entries:
        u, v = X + x * 2, Y - y * 2
        circle(u, v, 3.8 if name.startswith("C") else 3.7)
        if name.startswith("T"):
            circle(u, v, 1.6)
        line(u - 5, v, u + 5, v, "2 1 .4 1")
        line(u, v - 5, u, v + 5, "2 1 .4 1")
        label(u + 6, v + 1, name, 3.4, teal)
    box(151, 42, 126, 99)
    box(151, 42, 126, 11, col="#e5f2f1")
    for i, rec in enumerate([("ID", "X", "Y", "LOCATION")] + entries):
        y = 49 + i * 11
        if i:
            line(151, y - 7, 277, y - 7)
        for x, v in zip((156, 178, 207, 237), rec):
            label(x, y, f"{v:.3f}" if isinstance(v, (float, int)) else v, 3.5)
    for x in [173, 202, 232]:
        line(x, 42, x, 141)
    label(151, 151, "C1–C2      Ø3.80 THROUGH", 3.6, teal)
    label(151, 159, "T1–T6      Ø3.70 BOSS   /   M1.6 × 0.35–6H", 3.6, teal)
    label(151, 169, "Hole axes from finished edges ±0.03 per coordinate.")
    label(151, 176, "General linear ±0.05. External corners R2.00.")
    label(151, 183, "Machine all six lands in one setup. Flat within 0.05.")
    label(151, 190, "No inserts. Thread mill 4.55 usable from boss face.")
    label(151, 197, "Blind pilot depth ≤5.40. Preserve ≥1.60 floor.")
    label(151, 204, "Remove burrs. Inspect lead-in and gauge threads.")
    label(151, 211, "Quote a PEEK threading coupon before production.")
    label(151, 224, "D048   /   1 pc    •    Natural unfilled PEEK", 3.6, teal)
    label(151, 232, "D049   /   2 pcs   •    Turned 6061-T6 aluminium", 3.6, teal)
    line(289, 26, 289, 245)
    label(297, 35, "03     TYPICAL BOSS   /   5×", 4, teal)
    a('<path d="M310,87 V72 H336 V52 H354.5 V72 H381 V87 Z" fill="#f3f8f8"/>')
    line(341.25, 52, 341.25, 74.75, "1 1")
    line(349.25, 52, 349.25, 74.75, "1 1")
    line(341.25, 74.75, 349.25, 74.75, "1 1")
    line(345.25, 46, 345.25, 92, "3 1 .5 1")
    label(345, 44, "Ø3.70", 3.3, align="middle")
    line(356, 52, 386, 52)
    line(384, 52, 384, 87)
    line(381, 72, 386, 72)
    line(381, 87, 386, 87)
    label(388, 64, "4.00")
    label(388, 81, "3.00")
    label(297, 102, "04     D049   /   REAR POST   •   3×", 4, teal)
    box(316, 119, 60, 18, col="#f3f8f8")
    for y in [123.5, 132.5]:
        line(316, y, 337, y, "1 1")
        line(355, y, 376, y, "1 1")
    line(310, 128, 381, 128, "3 1 .5 1")
    label(346, 115, "20.00 ±0.05", 3.4, align="middle")
    label(383, 130, "Ø6.00")
    label(297, 147, "Both ends M3 × 0.5–6H, 7.00 usable per end.")
    label(297, 154, "Machine square ends. Match pair within 0.03.")
    label(297, 170, "05     INSTALLATION   /   Z FROM KEEL", 4, teal)
    for i, note in enumerate(
        [
            "Carrier bottom Z46.00 on bridge. Boss tops Z53.",
            "C1/C2 under rear posts at X−116, Y±37.",
            "Rear bottom screws M3 × 10. Tops M3 × 8.",
            "Keep front D028 posts at 23.00. Tray at Z69.",
            "T1–T6 use M1.6 × 5 with 1.50 hex socket.",
            "Nominal engagement 3.41. Check creep and",
            "actual thread depth on coupon and first article.",
        ]
    ):
        label(297, 182 + i * 7, note)
    line(8, 245, 412, 245)
    label(16, 257, "PRINT AT 100%    /    A3", 3.3, teal)
    line(16, 267, 66, 267)
    line(16, 264, 16, 270)
    line(66, 264, 66, 270)
    label(41, 278, "50 mm check", 3.5, align="middle")
    label(90, 259, "PROTOTYPE   /   REQUEST FOR QUOTATION", 4, teal)
    label(
        90,
        268,
        "Use part STEP files for nominal body geometry. Thread callouts govern the helical representations.",
    )
    label(
        90,
        277,
        "Check all fits against actual modules. Hold for supplier review and inspection before powered testing.",
    )
    label(404, 278, "2026-12-29", 3.6, teal, "end")
    a("</g></svg>")
    (ROOT / "fabrication/power.svg").write_text("\n".join(doc) + "\n", encoding="utf-8")


if __name__ == "__main__":
    plot()
