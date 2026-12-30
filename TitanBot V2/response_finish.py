"""Direct diffuse view to the room through the installed O chassis with Q kit."""

import json
import numpy as np
from scipy.stats import qmc
import vtk
from vtk.util.numpy_support import numpy_to_vtk, numpy_to_vtkIdTypeArray
from design import OUT, save, table
from registered_fit import surfaces, FILES


def scene():
    boxes, mesh, detail = [], [], []
    deck = None
    for name, p, _ in surfaces(
        FILES[:2] + ["fabrication/integrated/integration.bin"], True
    ):
        if name == "Bridge 1":
            deck = p.reshape((-1, 3, 3))
        elif not name.startswith(("TMP102 ", "Driver bond ")):
            boxes.append(np.array([[p.min(axis=0), p.max(axis=0)]]))
            # The optimistic visibility calculation omits the harness,
            # sensor assembly and complex parts except the perforated keel.
            if len(p) <= 15000 or name == "Keel 1":
                mesh.append(p.astype(np.float32))
            else:
                detail.append(p.astype(np.float32))
    first_kit = len(boxes)
    kit = json.loads((OUT / "q-kit.json").read_bytes())
    for part in kit["parts"]:
        c = np.array(part["at"])
        d = np.array(part["size"]) * 0.5
        boxes.append(np.array([[c - d, c + d]]))
    for w in kit["wires"] + json.loads((OUT / "harness.json").read_bytes())["wires"]:
        p = np.array(w["points"])
        r = w["width"] / 2
        boxes.append(
            np.stack(
                (np.minimum(p[1:], p[:-1]) - r, np.maximum(p[1:], p[:-1]) + r), axis=1
            )
        )
    assert deck is not None
    return deck, np.concatenate(boxes), np.concatenate(mesh), first_kit, detail


def locator(data, boxes):
    if boxes:
        # An enclosing voxel per part and per cable segment. Every
        # ray from inside a voxel must meet that voxel on its way out.
        lo, hi = data[:, 0, :], data[:, 1, :]
        bits = np.arange(8)[:, None] >> np.arange(3) & 1
        vertices = (lo[:, None, :] + bits * (hi - lo)[:, None, :]).reshape((-1, 3))
        grid = vtk.vtkUnstructuredGrid()
        width = 8
    else:
        vertices = data
        grid = vtk.vtkPolyData()
        width = 3
    points = vtk.vtkPoints()
    points.SetData(numpy_to_vtk(vertices, deep=True))
    grid.SetPoints(points)
    cells = vtk.vtkCellArray()
    cells.SetData(
        width,
        numpy_to_vtkIdTypeArray(np.arange(len(vertices), dtype=np.int64), deep=True),
    )
    if boxes:
        grid.SetCells(vtk.VTK_VOXEL, cells)
    else:
        grid.SetPolys(cells)
    index = vtk.vtkStaticCellLocator()
    index.SetDataSet(grid)
    index.BuildLocator()
    return index


def cast(index, origins, ends):
    cell = vtk.vtkGenericCell()
    t, sub, cid = vtk.mutable(0.0), vtk.mutable(0), vtk.mutable(0)
    pos, u = [0.0] * 3, [0.0] * 3
    return np.array(
        [
            not index.IntersectWithLine(a, b, 1e-7, t, pos, u, sub, cid, cell)
            for a, b in zip(origins, ends)
        ]
    )


def rays(deck, top, seed, power):
    z = 46 if top else 43
    tri = deck[np.isclose(deck[:, :, 2], z, rtol=0, atol=1e-4).all(axis=1)]
    area = (
        np.linalg.norm(np.cross(tri[:, 1] - tri[:, 0], tri[:, 2] - tri[:, 0]), axis=1)
        * 0.5
    )
    assert abs(area.sum() - 21794.2381) < 2, area.sum()
    u = qmc.Sobol(5, seed=seed).random_base2(power)
    pick = np.searchsorted(area.cumsum(), u[:, 0] * area.sum())
    a, b, c = tri[pick].transpose(1, 0, 2)
    origins = a + np.sqrt(u[:, 1:2]) * ((b - a) * (1 - u[:, 2:3]) + (c - a) * u[:, 2:3])
    r = np.sqrt(u[:, 3])
    angle = 2 * np.pi * u[:, 4]
    sign = 1 if top else -1
    origins[:, 2] = z + 0.0001 * sign
    direction = np.column_stack(
        (r * np.cos(angle), r * np.sin(angle), sign * np.sqrt(1 - u[:, 3]))
    )
    return area.sum(), origins, origins + 500 * direction


def check(power=13, repeats=4):
    deck, boxes, mesh, first_kit, detail = scene()
    print("Occluders", len(boxes), len(mesh) // 3, flush=True)
    solid = locator(boxes, True)
    simple = locator(mesh, False)
    rows, sources, ends, masks = [], [], [], []
    for top in (True, False):
        for seed in range(1450, 1450 + repeats):
            area, a, b = rays(deck, top, seed, power)
            low = cast(solid, a, b)
            high = cast(simple, a, b)
            assert not (low & ~high).any()
            sources.append(a[high])
            ends.append(b[high])
            masks.append(low[high])
            rows.append(
                [
                    "top" if top else "bottom",
                    seed,
                    len(a),
                    int(low.sum()),
                    int(high.sum()),
                ]
            )
    # Trace the subset's surviving rays through all remaining installed
    # O triangles. Keep Q kit and cable envelopes conservative in this pass.
    # Partition the meshes to bound memory when indexing fine thread faces.
    del solid, simple
    start, end = np.concatenate(sources), np.concatenate(ends)
    clear = cast(locator(boxes[first_kit:], True), start, end)
    triangles = sum(map(len, detail)) // 3 + len(mesh) // 3
    while detail:
        pieces, size = [], 0
        while detail and size < 1800000:
            pieces.append(detail.pop())
            size += len(pieces[-1])
        idx = locator(np.concatenate(pieces), False)
        clear[clear] = cast(idx, start[clear], end[clear])
        del idx
    assert not (np.concatenate(masks) & ~clear).any()
    offset = 0
    for row in rows:
        last = offset + row[4]
        row.append(int(clear[offset:last].sum()))
        offset = last
    assert offset == len(clear)
    table(
        OUT / "r-view.csv",
        ["face", "scramble", "rays", "box_clear", "subset_clear", "installed_clear"],
        rows,
    )
    stats = {}
    for side in ("top", "bottom"):
        sample = np.array([r[3:] for r in rows if r[0] == side]) / (2**power)
        stats[side] = dict(
            mean=sample.mean(axis=0).round(6).tolist(),
            sd=sample.std(axis=0, ddof=1).round(6).tolist(),
        )
    effective = area * sum(np.array(v["mean"]) for v in stats.values()) * 1e-6
    # Linearized exchange to an isothermal room. No chassis or wall reflections.
    sigma = 5.670374419e-8
    air = 273.15 + 31
    plate = air + 10
    hr = sigma * (plate + air) * (plate**2 + air**2)
    increment = hr * (0.89 - 0.03) * effective
    report = dict(
        faces=stats,
        rays=sum(r[2] for r in rows),
        one_face_mm2=round(float(area), 4),
        boxes=len(boxes),
        simple_triangles=len(mesh) // 3,
        installed_triangles=triangles,
        columns=["box", "subset", "installed"],
        area_m2=effective.round(7).tolist(),
        extra_W_K=increment.round(6).tolist(),
        black_W_m2K=round(hr, 5),
    )
    print(report)
    save("r-view.json", report)


if __name__ == "__main__":
    check()
