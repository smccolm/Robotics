"""1:1 A3 drilling templates from reimported manufacturing DXFs, all units mm."""

import csv
from collections import Counter
import ezdxf
from ezdxf import bbox
from design import ROOT, table


def drawings():
    from axle_print import drawing

    drawing()
    fab = ROOT / "fabrication"
    with (fab / "make.csv").open() as file:
        parts = list(csv.DictReader(file))
    graphic = [
        '<svg xmlns="http://www.w3.org/2000/svg" width="420mm" height="297mm" viewBox="0 0 420 297">',
        '<rect width="420" height="297" fill="white"/>',
        '<g fill="#152a39" font-family="Arial,sans-serif">',
        '<text x="16" y="16" font-size="7" font-weight="bold">TITANBOT     /     V2     +     F</text>',
        '<text x="16" y="24" font-size="3.4">Deck inspection template   ·   A3 landscape   ·   Millimetres   ·   Print at 100%   ·   Check scale before use</text>',
        '<path stroke="#183344" stroke-width=".18" d="M350 14 v5 m0 -2.5 h50 m0 -2.5 v5"/>',
        '<text x="375" y="13" font-size="3.2" text-anchor="middle">50.00</text>',
    ]
    holes = []
    checks = []
    for row in parts:
        name = row["additional"]
        if not name.endswith(".dxf"):
            continue
        doc = ezdxf.readfile(fab / "parts" / name)
        space = doc.modelspace()
        spans = bbox.extents(space).size
        dims = sorted(float(row[k + "_mm"]) for k in "xyz")
        assert doc.units == 4 and abs(spans.z) < 1e-4
        assert (
            abs(max(spans.x, spans.y) - dims[2]) < 0.025
            and abs(min(spans.x, spans.y) - dims[1]) < 0.025
        ), name
        checks.append(
            [name, round(spans.x, 5), round(spans.y, 5), 1.2 if row["id"] == "D010" else dims[0]]
        )
        if row["id"] not in ("D001", "D002"):
            continue
        plate = row["item"]
        base = 85 if plate == "Keel" else 212
        graphic.append(
            f'<text x="16" y="{base - 49}" font-size="4.1" font-weight="bold">{row["id"]}    {plate.upper()}    /    264 × 86 × 3    /    6061-T6</text>'
        )
        graphic.append(
            f'<g transform="translate(148 {base}) scale(1 -1)" stroke="#142435" stroke-width=".18" fill="none">'
        )
        graphic.append(
            '<path stroke="#6997ad" stroke-dasharray="2 1" d="M-135 0 H135 M0 -45 V45"/>'
        )
        centres = []
        for ent in space:
            d = ent.dxf
            if ent.dxftype() == "CIRCLE":
                x, y, _ = d.center
                centres.append((round(x, 3), round(y, 3), round(2 * d.radius, 3)))
                graphic.append(
                    f'<circle cx="{x}" cy="{y}" r="{d.radius}"/><path stroke-width=".095" d="M{x - 2.7} {y}h5.4 M{x} {y - 2.7}v5.4"/>'
                )
            elif ent.dxftype() == "LINE":
                graphic.append(
                    f'<line x1="{d.start.x}" y1="{d.start.y}" x2="{d.end.x}" y2="{d.end.y}"/>'
                )
            elif ent.dxftype() == "ARC":
                a, b = ent.start_point, ent.end_point
                graphic.append(f'<path d="M{a.x} {a.y} A{d.radius} {d.radius} 0 0 1 {b.x} {b.y}"/>')
            else:
                raise ValueError(ent.dxftype())
        graphic.append("</g>")
        assert Counter(d for x, y, d in centres) == (
            {3.8: 24, 3.6: 2, 2.6: 4} if plate == "Keel" else {3.8: 22}
        )
        graphic.append(
            f'<text x="294" y="{base - 49}" font-size="3.6">HOLE     X               Y               Ø        THROUGH</text>'
        )
        for i, (x, y, d) in enumerate(sorted(centres)):
            holes.append([row["id"], plate, i + 1, x, y, d])
            yy = base - 44 + i * 3.32
            for xx, t in zip((295, 309, 331, 353), (i + 1, f"{x:.2f}", f"{y:.2f}", f"{d:.2f}")):
                graphic.append(f'<text x="{xx}" y="{yy:.2f}" font-size="2.92">{t}</text>')
        graphic.append(
            f'<text x="16" y="{base + 51}" font-size="3.2">Origin at crosshairs   ·   +X forward →   ·   +Y up   ·   Dimensions after finishing   ·   Deburr and inspect both faces</text>'
        )
    graphic.append(
        '<text x="16" y="285" font-size="3.2">Engineering sample    /    Check STEP and hole schedule against a witness piece. No cutter compensation or machine instructions included.</text></g></svg>'
    )
    (fab / "decks.svg").write_text("\n".join(graphic) + "\n", encoding="utf-8")
    table(fab / "deck-holes.csv", ["id", "plate", "hole", "x_mm", "y_mm", "diameter_mm"], holes)
    table(fab / "dxf-check.csv", ["file", "width_mm", "height_mm", "sheet_mm"], checks)
    print(len(checks), "profiles", len(holes), "deck holes")


if __name__ == "__main__":
    drawings()
