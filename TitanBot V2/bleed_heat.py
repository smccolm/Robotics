"""Steady thermal screen of W01 using the actual four filled copper layers.

Finite-volume, SI conductances. These are design sensitivities, not a
manufacturer junction or resistor-film temperature guarantee.
"""

from math import ceil
import csv
import numpy as np
import shapely as sh
from scipy.sparse import coo_matrix, diags
from scipy.sparse.linalg import spsolve

from design import ROOT, OUT, table, save
from window_copper import artwork
from window_layout import SIZE

PCB = ROOT / "electronics/bleed/Bleed.kicad_pcb"
PART_W = 5.08**2 / 235
NAMES = ["R3", "R4", "R5", "R6", "U7", "U1", "Y1"]


def model(art, pitch, h, k, barrels, sources=NAMES, transient=False):
    pins, holes, copper = art
    nx, ny = (ceil(size / pitch) for size in SIZE)
    dx, dy = SIZE[0] / nx, SIZE[1] / ny
    y, x = np.mgrid[:ny, :nx]
    x, y = (x + 0.5) * dx, (y + 0.5) * dy
    mask = []
    for layer in ("F.Cu", "In1.Cu", "In2.Cu", "B.Cu"):
        cu = sh.union_all([g for (_, side), g in copper.items() if side == layer])
        sh.prepare(cu)
        mask.append(sh.contains_xy(cu, x, y))
    mask = np.array(mask)
    # Plane spacings are provisional until a stackup is accepted. Split
    # the resin between neighboring sheets with a half-cell at each face.
    gap = np.array([0.20, 1.08, 0.20]) * 1e-3
    depth = (np.r_[gap, 0] + np.r_[0, gap]) / 2
    thickness = np.array([30, 15, 15, 30]) * 1e-6
    m, n = np.prod(mask.shape), nx * ny
    node = np.arange(m).reshape(mask.shape)
    # Ideal metallization across the projected barrel cell. The lower
    # conductance scenario removes this credit completely.
    vertical = np.zeros((ny, nx))
    if barrels:
        for (u, v), r in holes.items():
            i, j = int(v / dy), int(u / dx)
            vertical[i, j] += 2 * np.pi * r * 1e-3 * 18e-6
            mask[:, i, j] = True
    sheet = k * depth[:, None, None] + mask * 385 * thickness[:, None, None]
    links = []
    for a, b, ratio in (
        (np.s_[..., :-1], np.s_[..., 1:], dy / dx),
        (np.s_[:, :-1, :], np.s_[:, 1:, :], dx / dy),
    ):
        conductance = 2 * ratio / (1 / sheet[a] + 1 / sheet[b])
        links.append((node[a], node[b], conductance))
    links.append(
        (
            node[:-1],
            node[1:],
            (dx * dy * 1e-6 * k + 385 * vertical) / gap[:, None, None],
        )
    )
    a, b, w = [np.concatenate([t[i].ravel() for t in links]) for i in range(3)]
    film = np.zeros(m)
    film[:n] = film[-n:] = dx * dy * 1e-6 * h
    mat = coo_matrix(
        (np.r_[w, w, -w, -w], (np.r_[a, b, a, b], np.r_[a, b, b, a])), shape=(m, m)
    ).tocsr() + diags(film)
    # Columns of the solution are unit heat inputs. Distribute heat equally
    # to both resistor pads. Concentrate conductor losses at the U7 paddle.
    rhs = np.zeros((m, len(sources)))
    view = []
    for j, name in enumerate(sources):
        groups = [
            pad
            for ref, (_, _, _, pad) in pins.items()
            if ref.split(".")[0] == name and (name != "U7" or ref == "U7.11")
        ]
        region = []
        for pad in groups:
            cells = node[0][sh.contains_xy(pad, x, y)]
            if not len(cells):
                cells = np.array(
                    [node[0, int(pad.centroid.y / dy), int(pad.centroid.x / dx)]]
                )
            rhs[cells, j] += 1 / (len(groups) * len(cells))
            region.extend(cells)
        view.append(region)
    if transient:
        # Volumetric heat capacity assumptions in J/(m³ K). Ignore package
        # heat capacity. Each layer retains its own laminate and copper.
        cap = dx*dy*1e-6*(1.4e6*depth[:, None, None] +
                         3.4e6*mask*thickness[:, None, None])
        return mat, cap.ravel(), rhs, view
    temp = spsolve(mat, rhs)
    np.testing.assert_allclose(film @ temp, np.ones(len(sources)), rtol=1e-7)
    return temp, view, (ny, nx)


def previous():
    with (OUT / "w-heat-first.csv").open() as f:
        return next(
            float(r["board_max_K"])
            for r in csv.DictReader(f)
            if r["case"] == "bank" and float(r["step_mm"]) == 0.25
        )


def run(narrow=False):
    art = artwork(PCB, narrow=narrow)
    rows = []
    for pitch, h, k, barrels in [
        (0.5, 12, 0.4, True),
        (0.35, 12, 0.4, True),
        (0.25, 12, 0.4, True),
        (0.35, 6, 0.4, True),
        (0.35, 25, 0.4, True),
        (0.35, 12, 0.30, False),
        (0.35, 25, 0.30, False),
    ]:
        z, view, (ny, nx) = model(art, pitch, h, k, barrels)
        for case, heat in (("base", [0] * 4), ("bank", [PART_W] * 4)):
            power = heat + [0.09, 0.07, 0.062]
            rise = z @ power
            pads = [float(max(rise[g])) for g in view]
            rows.append(
                [
                    case,
                    pitch,
                    h,
                    k,
                    int(barrels),
                    ny * nx * 4,
                    sum(power),
                    max(rise),
                    70 - max(pads[:4]),
                    *pads,
                ]
            )
            if not narrow and pitch == 0.25 and case == "bank":
                top = rise[: ny * nx].reshape(ny, nx)
                save(
                    "w-field.json",
                    dict(
                        nx=nx,
                        ny=ny,
                        h=h,
                        W=sum(power),
                        layer="F.Cu",
                        original_K=round(previous(), 3),
                        pad_K=round(max(pads[:4]), 3),
                        rise_K=top.round(3).tolist(),
                    ),
                )
        print(pitch, h, k, barrels, rows[-1][7:9], flush=True)
    table(
        OUT / ("w-heat-first.csv" if narrow else "w-heat.csv"),
        "case step_mm h_W_m2K FR4_W_mK via_credit nodes power_W board_max_K limit_ambient_C".split()
        + [k + "_pad_K" for k in NAMES],
        rows,
    )


if __name__ == "__main__":
    run(True)
    run()
