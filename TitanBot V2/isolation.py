"""2D cutter accessibility check from actual KiCad copper. Never outputs machine commands."""

from collections import defaultdict
from itertools import combinations

from sexpdata import Symbol, loads
from shapely.geometry import LineString, Point, Polygon, box
from shapely.ops import unary_union

from design import OUT, ROOT, save, table


def entries(obj, key):
    return [a for a in obj if isinstance(a, list) and a[0] == Symbol(key)]


def attr(obj, key):
    return entries(obj, key)[0][1:]


def run(permit=False):
    prefix = "permit-" if permit else ""
    which = "permit/Permit" if permit else "Titan"
    board = loads((ROOT / f"electronics/{which}.kicad_pcb").read_text())
    names = {n: name for _, n, name in entries(board, "net")}
    groups = defaultdict(list)
    holes = []
    for obj in entries(board, "footprint"):
        x, y = attr(obj, "at")
        for pad in entries(obj, "pad"):
            u, v = attr(pad, "at")
            p = x + u, y + v
            dia = attr(pad, "drill")[0]
            holes.append([obj[1], pad[1], round(p[0] - 120, 3), round(90 - p[1], 3), dia])
            if str(pad[2]) == "np_thru_hole":
                continue
            w, h = attr(pad, "size")
            net = entries(pad, "net")
            name = net[0][2] if net else f"NC/{obj[1]}/{pad[1]}"
            if str(pad[3]) == "circle":
                assert w == h
                geom = Point(p).buffer(w / 2, quad_segs=32)
            else:
                assert str(pad[3]) == "rect"
                geom = box(p[0] - w / 2, p[1] - h / 2, p[0] + w / 2, p[1] + h / 2)
            groups[name].append(geom)
    for seg in entries(board, "segment"):
        assert attr(seg, "layer")[0] == "B.Cu"
        groups[names[attr(seg, "net")[0]]].append(
            LineString([attr(seg, "start"), attr(seg, "end")]).buffer(
                attr(seg, "width")[0] / 2, quad_segs=32
            )
        )
    nets = {name: unary_union(shapes) for name, shapes in groups.items()}
    assert all(isinstance(n, Polygon) for n in nets.values())
    clearance, one, two = min((a.distance(b), n, m) for (n, a), (m, b) in combinations(nets.items(), 2))
    # Tool width is a measured effective kerf assumption, including runout.
    # Register boards against two fiducials before attempting a physical job.
    width = 0.27
    uncertainty = 0.055
    required = width + 2 * uncertainty
    copper = unary_union(list(nets.values()))
    paths = copper.buffer(width / 2 + uncertainty, quad_segs=32).boundary
    outline = attr(board, "gr_rect")
    x, y = attr(outline, "start")
    right, bottom = attr(outline, "end")
    w, h = right - x, bottom - y
    area = box(x, y, right, bottom)
    swept = paths.buffer(width / 2, quad_segs=32)
    assert area.contains(swept) and clearance > required and swept.intersection(copper).area < 1e-6
    table(
        OUT / (prefix + "drill-centres.csv"),
        ["reference", "pin", "X_right_mm", "Y_up_mm", "dia_mm"],
        holes,
    )
    # Preview uses top-view coordinates and is not an underside machine file.
    plot = [
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="{x - 1} {y - 1} {w + 2} {h + 2}" width="{w * 10}" height="{h * 10}">',
        f'<rect x="{x}" y="{y}" width="{w}" height="{h}" fill="#182733"/>',
    ]
    for name, g in nets.items():
        plot.append(
            g.svg(fill_color="#fcb665", opacity=1).replace('stroke-width="2.0"', 'stroke-width="0"')
        )
    for line in paths.geoms:
        points = " ".join(f"{x:.3f},{y:.3f}" for x, y in line.coords)
        plot.append(
            f'<polyline points="{points}" stroke="#8fffea" stroke-width="{width}" fill="none"/>'
        )
    for ref, pin, x, y, d in holes:
        plot.append(f'<circle cx="{x + 120}" cy="{90 - y}" r="{d / 2}" fill="#0b151e"/>')
    plot.append("</svg>")
    (OUT / (prefix + "isolation.svg")).write_text("\n".join(plot), encoding="utf-8")
    report = dict(
        min_copper_gap_mm=round(clearance, 4),
        min_edge_mm=round(copper.distance(area.boundary), 4),
        adjacent=[one, two],
        holes=len(holes),
        path_length_mm=round(paths.length, 2),
        effective_width_mm=width,
        position_allowance_per_side_mm=uncertainty,
        residual_mm=round(clearance - required, 4),
    )
    save(prefix + "isolation.json", report)
    print(report)


if __name__ == "__main__":
    run()
    run(True)
