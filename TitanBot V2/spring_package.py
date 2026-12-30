"""Parts delta and drawing for the preloaded axle option."""

from html import escape
import csv
import json
import cadquery as cq
from design import ROOT, OUT, table
from spring_cad import SP, modules, SEAT, NUT, DEPTH, LENGTH


def purchase():
    SP.mkdir(parents=True, exist_ok=True)
    with (ROOT / "sourcing/buy.csv").open(encoding="utf-8-sig") as f:
        head, *items = list(csv.reader(f))
    for item in items:
        if item[0]=="B04":
            item[2]="12 max"
            item[7]="Fit first four passing depth and collector current in serial order. Keep unused stock. Verify installed clearances and counts per revision M."
    items.append(
        [
            "B71",
            "Axle seating spring",
            4,
            "D-111",
            "Gutekunst Federn",
            "https://www.federnshop.com/en/products/compression_springs/d-111.html",
            "data sheet",
            "EN 10270-1 wire 0.63 mean 3.20 OD 3.83 free 5.50 rate 13.993 N/mm. Closed ground. Measure two loads and reject any set. Trade supply.",
            "Axle spring",
        ]
    )
    table(SP / "buy.csv", head, items)


def schedules():
    purchase()
    with (ROOT / "fabrication/make.csv").open(encoding="utf-8-sig") as f:
        head, *base = list(csv.reader(f))
    items = [r for r in base if r[0] not in ("D055","D056")]
    for row in items:
        if row[0]=="D033":
            row[2]="2 fitted + 4 spare"
            row[4]+=". Gauge up to three matched pairs before motion"
    from spring_cad import cup
    short = cup(4.39).val()
    cq.exporters.export(short,str(SP/"D063_Short_cup.step"))
    items.append(["D063","Short guide cup","as fitted","6061-T6",
        "Use instead of D059 below 4.78 mm installed spring length. Finish depth 4.39 mm.",
        5.6,5.6,5.39,round(short.Volume(),4),"","D063_Short_cup.step",""])
    sizes = json.loads((OUT / "spring-cad.json").read_text())
    for code, name, mat, route, x, y, file in [
        ("D061","Axle sleeve","6061-T6","Turn and EDM per D055 with shoulder set back 1.80. Check loaded datum after gauging D062",10.2,10.2,"D061_Sleeve.step"),
        ("D062","Axle cushion","Solid silicone","Custom cut ring. Free 2.00. Lot screen 45 to 55 N/mm at service temperature and rate. See L report",9.9,9.9,"D062_Cushion.step"),
        (
            "D059",
            "Axle cup",
            "6061-T6",
            "CNC turn and finish pocket to 4.51 depth. Verify running clearance and seat squareness per DR-02",
            5.6,
            5.6,
            "D059_Cup.step",
        ),
        (
            "D060",
            "Axle long drawbar",
            "17-4 PH H1150",
            "Swiss turn. Under-head 78.00 and M1.6 x 0.35-6g. Supersedes D056 only with D059 and B71",
            6.3509,
            5.5,
            "D060_Drawbar.step",
        ),
    ]:
        items.append(
            [
                code,
                name,
                4,
                mat,
                route,
                x,
                y,
                round(sizes[file]["length_mm"], 4),
                round(sizes[file]["volume_mm3"], 4),
                "",
                file,
                "",
            ]
        )
    table(SP / "make.csv", head, items)


def drawing():
    ink = "#163147"
    accent = "#007365"
    svg = [
        '<svg xmlns="http://www.w3.org/2000/svg" width="420mm" height="297mm" viewBox="0 0 420 297"><rect width="420" height="297" fill="white"/><g font-family="Arial,sans-serif">'
    ]

    def line(x, y, u, v, c=ink, w=0.24):
        svg.append(f'<path d="M{x},{y} L{u},{v}" stroke="{c}" stroke-width="{w}"/>')

    def text(x, y, t, size=3.4, c=ink, b=400, a="start"):
        svg.append(
            f'<text x="{x}" y="{y}" text-anchor="{a}" fill="{c}" font-size="{size}" font-weight="{b}">{escape(t)}</text>'
        )

    def X(z):
        return round(26 + (z - 68) * 20, 4)

    def dim(x, z, y, reach, title):
        a, d = X(x), X(z)
        line(a, y, d, y, accent)
        for p in [a, d]:
            line(p, y - 2, p, reach, accent, 0.18)
            line(p - 0.95, y + 1, p + 0.95, y - 1, accent, 0.35)
        text((a + d) / 2, y - 1.65, title, 3.35, accent, 600, "middle")

    line(10, 9, 410, 9, accent, 1.1)
    text(12, 20, "TITANBOT V2    /    PRELOADED WHEEL", 6.5, ink, 700)
    text(407, 20, "L    /    DR-02    /    A3    /    30 DEC 2026", 4.3, accent, 700, "end")
    text(
        12,
        28,
        "4 PLACES    •    NOMINAL mm    •    AXIAL SECTION    •    20 : 1    •    INBOARD AT LEFT    •    DO NOT SCALE    •    USE WITH DR-01    •    ENGINEERING HOLD",
        3.4,
    )
    line(10, 32, 410, 32)
    colours = {
        "Axle long drawbar": "#ffc569",
        "Axle cap": "#9de0d5",
        "Axle spring": "#435873",
        "Axle cup": "#92c4e9",
        "Axle locknut": "#a6b5c8",
        "Axle lock ring": "#6684df",
    }
    svg.append(
        '<clipPath id="detail"><rect x="26" y="40" width="365" height="147"/></clipPath><g clip-path="url(#detail)">'
    )
    for name, p, _, pos in modules():
        if name not in colours:
            continue
        wires = cq.Workplane("YZ").add(p.val().translate((0, 0, pos))).section().wires().vals()
        assert wires, name
        path = []
        for wire in wires:
            pts = [(X(v.z), 113 - 20 * v.y) for v in wire.sample(0.001)[0]]
            path.append("M" + " L".join(f"{x:.4f},{y:.4f}" for x, y in pts) + " Z")
        svg.append(
            f'<path d="{" ".join(path)}" fill-rule="evenodd" fill="{colours[name]}" stroke="{ink}" stroke-width=".23"/>'
        )
    svg.append(
        '</g><path d="M14,113 H394" stroke="#3a5167" stroke-dasharray="6 1 1 1" stroke-width=".2"/>'
    )
    dim(75, SEAT, 48, 55, "1.60")
    dim(SEAT, NUT - 1, 42, 67, "4.80 SET")
    dim(NUT - 1, NUT, 49, 57, "1.00")
    dim(NUT, NUT + 1.70, 61, 83, "1.70")
    dim(79.6, 85.2, 180, 132, "5.60 FULL THREAD")
    dim(SEAT + LENGTH - DEPTH, NUT - 1, 189, 163, "4.51 ±0.02")
    for x, y, tx, ty, t in [
        (62, 64, 169, 70, "D057   /   CAP"),
        (217, 53, 216, 76, "B71"),
        (230, 176, 227, 164, "D059"),
        (335, 74, 320, 91, "B70"),
        (75, 160, 120, 126, "D060   /   M1.6 × 0.35"),
    ]:
        text(x, y, t, 3.9, ink, 700)
        line(x + 2, y + 1, tx, ty)
    text(24, 183, "0.29 NOMINAL STOP GAP", 3.6, accent, 700)
    line(86, 182, 201, 169, accent)
    line(201, 169, 201, 162, accent)
    line(10, 195, 410, 195)
    for x, head, body in [
        (
            12,
            "D059   /   SPRING CUP",
            [
                "6061-T6 • turn from solid • 4 pcs",
                "OD 5.60 ±0.03, length 5.51 ref",
                "Pocket Ø4.50 ±0.03, inside R0.06",
                "Through Ø1.86 ±0.02, base 1.00 ±0.025",
                "Outer edges 0.09 rear, 0.045 lip × 45°",
                "Keep seat square to bore within 0.02.",
                "Deburr without rounding the stop face.",
            ],
        ),
        (
            112,
            "D060   /   LONG ROD",
            [
                "17-4 PH H1150 • Swiss turn • 4 pcs",
                "78.00 ±0.06 under head, Ø1.52 ±0.015",
                "72.20 plain, relief Ø1.08 × 0.20",
                "5.60 M1.6 × 0.35-6g, gauge after finishing",
                "Head AF 5.50 × 1.60, break edge 0.14",
                "Check radial bow ≤0.04 over full length.",
                "Use D060 in place of D056.",
            ],
        ),
        (
            212,
            "B71   /   D-111",
            [
                "Gutekunst Federn • EN 10270-1 • 4 pcs",
                "Free 5.50 ±0.19, OD 3.83 ±0.15",
                "Wire Ø0.63, mean Ø3.20, ends ground",
                "Nominal rate 13.993 N/mm, 3.5 active",
                "Measure spring rate and installed force.",
                "Minimum dynamic length 3.94.",
                "Dynamic stroke limit 0.58.",
            ],
        ),
        (
            312,
            "INSTALLATION   /   4 SETS",
            [
                "Use D061 + D062, D057, D058 and B70.",
                "Set by measured length and load curve.",
                "Target 9.8 N, gauge stop gap individually.",
                "Verify ≥0.35 projection and ≥0.70 full",
                "thread before runout at nut entry.",
                "Check witness and preload after cycling.",
                "Reject lift or seat loads above 20 N.",
            ],
        ),
    ]:
        svg.append(f'<rect x="{x - 1}" y="200" width="97" height="10" fill="#e3f2f1"/>')
        text(x + 1, 206.5, head, 3.65, accent, 700)
        for index, row in enumerate(body):
            text(x + 1, 217 + index * 5.75, row, 3.1)
    line(10, 258, 410, 258)
    text(12, 267, "DO NOT APPLY THE DR-01 FREE PLAY SETTING TO THIS OPTION", 4.25, "#943f0b", 700)
    text(
        12,
        275,
        "Inspect incoming B01 rotor construction and wheel load paths first. Housing, wheel and inboard details omitted. Unspecified prototype tolerances ±0.05 mm, angles ±0.5°.",
        3.25,
    )
    text(
        12,
        283,
        "Engineering review only. Confirm shop capability, prevailing torque, remaining bearing capacity and thermal drift. Verify end geometry with STEP. See fabrication/preload/README.md.",
        3.25,
    )
    line(10, 288, 410, 288, accent, 0.65)
    svg.append("</g></svg>")
    (SP / "spring.svg").write_text("\n".join(svg) + "\n", encoding="utf-8")


if __name__ == "__main__":
    schedules()
    drawing()
