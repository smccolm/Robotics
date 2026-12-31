"""N monitor. Decode the manufactured (top view) KiCad copper in millimetres."""

from collections import defaultdict
from functools import lru_cache
import sexpdata
from shapely import Point, LineString, box, union_all
from monitor_board import DIR, COPPER_UM

ALPHA = .00393
CONDUCTIVITY = 58e6


def sheet_ohm(um, celsius):
    return (1 + ALPHA * (celsius - 20)) / (CONDUCTIVITY * um * 1e-6)


def field(entry, key):
    return next(v[1:] for v in entry if isinstance(v, list) and str(v[0]) == key)


@lru_cache(None)
def artwork(directory=DIR):
    pcb = sexpdata.loads((directory / "Monitor.kicad_pcb").read_text())
    nets = {p[1]: p[2].removeprefix("/") for p in pcb[1:] if str(p[0]) == "net"}
    traces = defaultdict(list)
    holes = {}
    pads = {}

    def xy(e, k="at"):
        x, y = field(e, k)
        return round(x - 120, 5), round(y - 90, 5)

    for entry in pcb[1:]:
        kind = str(entry[0])
        if kind == "segment":
            net = nets[field(entry, "net")[0]]
            side = field(entry, "layer")[0][0]
            traces[net, side].append(
                LineString([xy(entry, "start"), xy(entry, "end")]).buffer(
                    field(entry, "width")[0] / 2
                )
            )
        elif kind == "via":
            x, y = xy(entry)
            net = nets[field(entry, "net")[0]]
            holes[x, y] = (field(entry, "drill")[0] / 2, net)
            for side in "FB":
                traces[net, side].append(
                    Point(x, y).buffer(field(entry, "size")[0] / 2)
                )
        elif kind == "footprint":
            x0, y0 = xy(entry)
            ref = entry[1].split(":")[-1]
            for p in entry:
                if not isinstance(p, list) or str(p[0]) != "pad" or not p[1]:
                    continue
                net = field(p, "net")[1].removeprefix("/")
                w, h = field(p, "size")
                dx, dy = field(p, "at")
                x, y = round(x0 + dx, 6), round(y0 + dy, 6)
                if str(p[3]) == "circle":
                    shape = Point(x, y).buffer(w / 2)
                else:
                    r = (
                        field(p, "roundrect_rratio")[0] * min(w, h)
                        if str(p[3]) == "roundrect"
                        else 0
                    )
                    shape = box(
                        x - w / 2 + r, y - h / 2 + r, x + w / 2 - r, y + h / 2 - r
                    )
                    if r:
                        shape = shape.buffer(r)
                pads[ref, int(p[1])] = (net, x, y, shape)
                traces[net, "F"].append(shape)
                if str(p[2]) == "thru_hole":
                    holes[x, y] = (field(p, "drill")[0] / 2, net)
                    traces[net, "B"].append(shape)
    copper = {
        k: union_all(polys).simplify(0.0015, preserve_topology=True)
        for k, polys in traces.items()
    }
    assert len(pads) == 24 and len(holes) == 11, (len(pads), len(holes))
    return copper, holes, pads


def path(net, step, *, thermal=None, directory=DIR):
    """Sheet squares from J1 barrel to three equipotential U1 lead footprints."""
    import numpy as np
    from shapely import contains_xy
    from scipy.sparse import coo_matrix
    from scipy.sparse.linalg import spsolve

    copper, holes, pads = artwork(directory)
    _, x0, y0, _ = pads["J1", 1 if net == "SW" else 2]
    r = holes[x0, y0][0]
    region = copper[net, "F"]
    if region.geom_type == "MultiPolygon":
        # Pin 12 senses RAW via B.Cu. It carries no modeled load current.
        (region,) = [p for p in region.geoms if p.contains(Point(x0, y0))]
    a, b, c, d = region.bounds
    y, x = np.mgrid[b + step / 2 : d : step, a + step / 2 : c : step]
    distance = np.hypot(x - x0, y - y0)
    active = contains_xy(region, x, y) & (distance >= r)
    ix = np.full(x.shape, -1, dtype=int)
    n = active.sum()
    ix[active] = np.arange(n)
    u, v = np.concatenate(
        [
            np.column_stack([left.ravel(), right.ravel()])
            for left, right in [(ix[:-1], ix[1:]), (ix[:, :-1], ix[:, 1:])]
        ]
    ).T
    ok = (u >= 0) & (v >= 0)
    u, v = u[ok], v[ok]
    ones = np.ones_like(u, dtype=float)
    L = coo_matrix(
        (np.r_[ones, ones, -ones, -ones], (np.r_[u, v, u, v], np.r_[u, v, v, u])),
        shape=(n, n),
    ).tocsr()
    inlet = ix[active & (distance < r + step)]
    outlets = []
    for pin in [1, 2, 3] if net == "SW" else [14, 15, 16]:
        label, cx, cy, _ = pads["U1", pin]
        assert label == net
        # Foot underside from 2.57 to 3.18 from the package centre.
        feet = (
            active
            & (abs(x - cx) < 0.15)
            & (abs(y - 12) >= 2.57)
            & (abs(y - 12) <= 3.18)
            & (abs(y - cy) < 0.4)
        )
        outlets.append(ix[feet])
    fixed = np.concatenate([inlet, *outlets])
    free = np.ones(n, dtype=bool)
    free[fixed] = False
    volts = np.zeros(n)
    volts[inlet] = 1.0
    volts[free] = spsolve(L[free][:, free], -(L @ volts)[free])
    flow = L @ volts
    total = flow[inlet].sum()
    shares = [-flow[q].sum() / total for q in outlets]
    assert abs(sum(shares) - 1) < 1e-7 and min(shares) > 0
    if thermal is not None:
        # Deposit half of each edge's I²R into each neighbouring cell.
        # At one ampere, the energy weights sum to the path square count.
        heat = .5 * ((volts[u] - volts[v]) / total) ** 2
        weights = np.bincount(u, heat, minlength=n) + np.bincount(v, heat, minlength=n)
        assert abs(weights.sum() * total - 1) < 1e-7
        thermal(net, step, L, weights, outlets, shares)
    return 1 / total, shares


def screen(thermal=None):
    from design import OUT, table, save

    rows = []
    pairs = []
    for spacing in [0.05, 0.025, 0.0125]:
        pair = 0.0
        for net in ["SW", "RAW"]:
            squares, shares = path(net, spacing, thermal=thermal)
            # 58 MS/m at 20 C, temperature coefficient 0.00393 / K.
            hot = squares * 1000 * sheet_ohm(COPPER_UM, 60)
            pair += hot
            rows.append(
                [
                    net,
                    spacing,
                    round(squares, 6),
                    round(hot, 7),
                    *[round(v, 6) for v in shares],
                ]
            )
        pairs.append(pair)
    error = abs(pairs[-1] - pairs[-2]) / pairs[-1]
    table(
        OUT / "monitor-sheet.csv",
        "net spacing_mm squares mOhm_at_60C pin_low_fraction pin_middle_fraction pin_high_fraction".split(),
        rows,
    )
    report = dict(
        pair_mOhm=round(pair, 6),
        relative_change=round(error, 6),
        remaining_mOhm=round(2 - pair, 6),
        package_typ_mOhm=4.5,
        foil_um=COPPER_UM,
        temperature_C=60,
        physical_checks=0,
    )
    save("monitor-sheet.json", report)
    print(report)
    assert pair < 2 and error < 0.025
    return rows


if __name__ == "__main__":
    screen()
