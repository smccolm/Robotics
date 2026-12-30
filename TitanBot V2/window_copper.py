"""Derive the switched and return impedance matrices from filled Window copper."""

from collections import defaultdict
from functools import lru_cache
import json
import hashlib

import numpy as np
import shapely as sh
from scipy.sparse import coo_matrix
from scipy.sparse.linalg import spsolve
from sexpdata import loads

from design import OUT, table, save
from monitor_copper import field
from window_board import DIR, option, variant

PCB = DIR / "Window.kicad_pcb"


def fields(item, name):
    return [x for x in item if isinstance(x, list) and str(x[0]) == name]


def artwork(pcb=PCB, *, narrow=False):
    data = loads(pcb.read_text(encoding="utf8"))
    nets = {p[1]: p[2].lstrip("/") for p in fields(data, "net")}
    copper = defaultdict(list)
    pins = {}
    holes = {}

    def at(obj, key="at"):
        a, b = field(obj, key)[:2]
        return round(a - 120, 5), round(b - 90, 5)

    removed = []
    for p in fields(data, "segment"):
        key = (nets[field(p, "net")[0]], field(p, "layer")[0])
        start, end = at(p, "start"), at(p, "end")
        width = field(p, "width")[0]
        if narrow and width == 2.6 and key[1] == "F.Cu":
            removed.append((key[0], start, end))
            continue
        copper[key].append(sh.LineString([start, end]).buffer(width / 2))
    if narrow:
        # Reconstruct the first thermal trial without a second CAM release.
        assert removed == [("VOUT", (19.55,25.5), (19.55,42.97)),
                           ("GND", (23.18,25.5), (23.18,36.45))]
        top = copper["VOUT","F.Cu"]
        top.append(sh.LineString([(18.7,25.5),(18.7,42.12)]).buffer(.325))
        for y in (25.5,29.15,32.8,36.45):
            top.append(sh.LineString([(18.7,y),(20.15,y)]).buffer(.2))
    for p in fields(data, "via"):
        point = sh.Point(at(p))
        n = nets[field(p, "net")[0]]
        for side in ("F.Cu", "In1.Cu", "In2.Cu", "B.Cu"):
            copper[n, side].append(point.buffer(field(p, "size")[0] / 2))
        holes[at(p)] = field(p, "drill")[0] / 2
    for fp in fields(data, "footprint"):
        ref = fp[1].split(":")[-1]
        ox, oy = at(fp)
        for p in fields(fp, "pad"):
            if p[1] == "":
                continue
            n = nets[field(p, "net")[0]]
            x, y = field(p, "at")[:2]
            x, y = round(x + ox, 5), round(y + oy, 5)
            w, h = field(p, "size")
            if str(p[3]) == "circle":
                region = sh.Point(x, y).buffer(w / 2)
            else:
                r = (
                    min(w, h) * field(p, "roundrect_rratio")[0]
                    if str(p[3]) == "roundrect"
                    else 0
                )
                region = sh.box(
                    x - w / 2 + r, y - h / 2 + r, x + w / 2 - r, y + h / 2 - r
                ).buffer(r)
            copper[n, "F.Cu"].append(region)
            if fields(p, "drill"):
                for side in ("In1.Cu", "In2.Cu", "B.Cu"):
                    copper[n, side].append(region)
                holes[x, y] = field(p, "drill")[0] / 2
            pins[f"{ref}.{p[1]}"] = (n, x, y, region)
    for zone in fields(data, "zone"):
        n = nets[field(zone, "net")[0]]
        side = field(zone, "layer")[0]
        polygons = fields(zone, "filled_polygon")
        assert polygons, "Run toolchain/window_pcb.sh to fill both planes"
        for poly in polygons:
            pts = [(a - 120, b - 90) for _, a, b in field(poly, "pts")]
            copper[n, side].append(sh.Polygon(pts).buffer(0))
    drill = sh.union_all([sh.Point(q).buffer(r) for q, r in holes.items()])
    return (
        pins,
        holes,
        {k: sh.union_all(p).difference(drill) for k, p in copper.items()},
    )


def sheet(art, net, side, step, contacts):
    # Positive and return solved independently as finite-volume conducting
    # sheets. Merge each terminal's cells before imposing unit-current loads.
    pins, holes, copper = art
    geometry = copper[net, side]
    _, x0, y0, _ = pins[contacts[0][0]]
    (region,) = [
        g for g in sh.get_parts(geometry) if g.buffer(0.7).covers(sh.Point(x0, y0))
    ]
    a, b, c, d = region.bounds
    y, x = np.mgrid[b + step / 2 : d : step, a + step / 2 : c : step]
    mask = sh.contains_xy(region, x, y)
    indices = np.full(x.shape, -1, dtype=int)
    for port, group in enumerate(contacts):
        hit = np.zeros_like(mask)
        for name in group:
            n, u, v, pad = pins[name]
            assert n == net
            if (u, v) in holes:
                nodes = np.hypot(x - u, y - v) < holes[u, v] + step
            elif name == "J1.1" or (name.startswith(("R", "U")) and net == "GND"):
                # Plated via into In1.Cu from J1.1 or a local bleed return.
                sites = [p for p, r in holes.items() if abs(r - 0.15) < 1e-7]
                cx, cy = min(sites, key=lambda p: np.hypot(p[0] - u, p[1] - v))
                assert np.hypot(cx - u, cy - v) < 2 and copper["GND", "F.Cu"].buffer(
                    0.16
                ).covers(sh.Point(cx, cy))
                nodes = np.hypot(x - cx, y - cy) < 0.15 + step
            else:
                # Contract the pin by the approximate plated toe clearance.
                nodes = sh.contains_xy(pad.buffer(-0.06), x, y)
            assert np.any(nodes & mask), name
            hit |= nodes
        assert not ((indices >= 0) & hit).any()
        indices[mask & hit] = port
    # A sub-cell sliver at a plane antipad can rasterize to a single
    # isolated sample on the coarse mesh. Drop only zero-degree cells
    # with no terminal. Other disconnected regions still fail the solve.
    from scipy.ndimage import convolve
    neighbours = convolve(mask.astype(np.uint8), [[0,1,0],[1,0,1],[0,1,0]],
                          mode="constant", cval=0)
    mask &= (neighbours > 0) | (indices >= 0)
    inner = mask & (indices < 0)
    n = int(inner.sum()) + len(contacts)
    indices[inner] = np.arange(len(contacts), n)
    u, v = np.concatenate(
        [
            np.column_stack((i.ravel(), j.ravel()))
            for i, j in ((indices[:-1], indices[1:]), (indices[:, :-1], indices[:, 1:]))
        ]
    ).T
    use = (u >= 0) & (v >= 0) & (u != v)
    u, v = u[use], v[use]
    w = np.ones(len(u))
    L = coo_matrix(
        (np.r_[w, w, -w, -w], (np.r_[u, v, u, v], np.r_[u, v, v, u])), shape=(n, n)
    ).tocsr()
    rhs = np.eye(n - 1, len(contacts) - 1)
    V = spsolve(L[1:, 1:], rhs).reshape(rhs.shape)
    assert np.max(abs(L[1:, 1:] @ V - rhs)) < 1e-7
    matrix = V[: len(contacts) - 1, :]
    assert np.allclose(matrix, matrix.T)
    return matrix, n


def network(art, step):
    # Ohms/square at 85 C, assuming minimum finished outer / inner Cu.
    rho = 1.724e-8 * (1 + 0.00393 * 65)
    results = {}
    cells = 0
    drain = "U11.3" in art[0]
    resistors = [f"R{i}" for i in range(3, 6 if drain else 7)] if "R3.1" in art[0] else []
    returns = ["U9.3", "U10.3", "U11.3"] if drain else [r + ".2" for r in resistors]
    for net, side, pitch, contacts in [
        ("VS", "F.Cu", step, [["J3.1"], ["U7.3", "U7.11"]]),
        (
            "VOUT",
            "F.Cu",
            step,
            [["U7.8", "U7.9", "U7.10"], ["J4.2"], ["J6.2"], ["J5.2"]] + [[r + ".1"] for r in resistors],
        ),
        (
            "GND",
            "In1.Cu",
            step * 2.5,
            [["J3.2"], ["J4.3"], ["J6.3"], ["J5.3"], ["J1.1"]] + [[r] for r in returns],
        ),
    ]:
        Z, n = sheet(art, net, side, pitch, contacts)
        cells += n
        results[net] = Z * rho / (30e-6 if side == "F.Cu" else 15e-6)
    # 6 mOhm switch and additional 0.5 mOhm per PTH. Include J1 lead
    # and via resistance in its own return path. Header order pan/R/L.
    output = results["VOUT"] + results["VS"][0, 0] + 0.006 + 0.0005 + np.eye(3 + len(resistors)) * 0.0005
    gnd = results["GND"] + 0.0005 + np.diag([0.0005] * 3 + [0.004] * (1 + len(resistors)))
    return output, gnd, cells, results


def equivalent(z, labels):
    # Convert the grounded port matrix into pairwise branches for the
    # original harness solver. No parallel perfect link may remain.
    y = np.linalg.inv(z)
    pairs = []
    for i, p in enumerate(labels[1:]):
        for j, q in enumerate(labels[: i + 1]):
            siemens = -y[i, j - 1] if j else y[i].sum()
            assert siemens >= -1e-6, (labels, siemens)
            if siemens > 1e-6:
                pairs.append((p, q, 1 / siemens, 0))
    return pairs


def generate(bleed=False):
    dest, stem, rev = variant(bleed)
    pcb = dest / f"{stem}.kicad_pcb"
    tag = rev[:-2].lower()
    art = artwork(pcb)
    rows = []
    last = None
    for pitch in [0.1, 0.06, 0.04]:
        out, gnd, n, base = network(art, pitch)
        test = out[:3, :3] + gnd[:3, :3]
        diff = 0 if last is None else float(np.max(abs(test - last))) * 1000
        last = test
        rows.append(
            [
                pitch,
                pitch * 2.5,
                n,
                base["VS"][0, 0] * 1000,
                diff,
                *list(test.ravel() * 1000),
            ]
        )
        print(rows[-1][:5], flush=True)
    table(
        OUT / (tag + "-refinement.csv"),
        "positive_mm return_mm cells input_mOhm delta_mOhm".split()
        + [f"{p}_{q}_mOhm" for p in "PRL" for q in "PRL"],
        rows,
    )
    pos = ["PCA.VS", "CH0.1", "CH2.1", "CH1.1"]
    ret = ["PCA.RET", "CH0.2", "CH2.2", "CH1.2", "PCA.GND"]
    if bleed in ("drain", "loop", "edge"):
        pos.extend(["R3.1", "R4.1", "R5.1"])
        ret.extend(["U9.3", "U10.3", "U11.3"])
    elif bleed:
        pos.extend(f"R{k}.1" for k in range(3, 7))
        ret.extend(f"R{k}.2" for k in range(3, 7))
    edges = equivalent(out, pos) + equivalent(gnd, ret)
    info = dict(
        positive=pos,
        negative=ret,
        positive_ohm=out.tolist(),
        negative_ohm=gnd.tolist(),
        edges=edges,
        board_hash=hashlib.sha256(pcb.read_bytes().replace(b"\r\n", b"\n")).hexdigest(),
        delta_mohm=diff,
    )
    save(tag + "-impedance.json", info)
    print(test * 1000)


@lru_cache(None)
def branches(bleed=False):
    tag = variant(bleed)[2][:-2].lower()
    return tuple(
        tuple(edge)
        for edge in json.loads((OUT / (tag + "-impedance.json")).read_text())["edges"]
    )


if __name__ == "__main__":
    import sys
    generate(option(sys.argv))
