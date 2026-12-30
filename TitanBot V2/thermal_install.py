"""P01 sensor kit, STEP overlay in installed coordinates and viewer geometry."""

import csv
import json
import hashlib
from itertools import combinations
import numpy as np
import cadquery as cq
from design import ROOT, OUT, save, table
from thermal_board import parts, geometry, LOCATIONS
from thermal_route import fitted, leads, POINTS, radius, sample, HARNESS

DEST = ROOT / "fabrication/thermal"
GOLD = "#c48d3e"
TIN = "#adbec9"


def layout():
    solids = []

    def add(name, x, y, h, w, d, t, color, kind="box", hole=0):
        solids.append(
            dict(
                name=name,
                at=[round(84 + x, 4), round(8 - y, 4), round(49 + h + t / 2, 4)],
                size=[w, d, t],
                color=color,
                kind=kind,
                hole=hole,
            )
        )

    add("P01", 8, 8, -1.6, 16, 16, 1.6, "#174e46")
    # Isolated epoxy stand-offs on the underside leave room for trimmed tails.
    for i, (x, y) in enumerate([(6.4, 2.3), (13.8, 12.5), (6.3, 9.3)]):
        add(f"Foot-{i}", x, y, -3, 2.8, 3.0, 1.4, "#abb2af")
    add("U1", 10.25, 6.475, 0.09, 4.5, 5.1, 1.11, "#212329")
    add("Dot", 8.51, 4.46, 1.2, 0.39, 0.39, 0.02, "#b6b4a4", "pad")
    for ref, (_, pins) in parts.items():
        w, h, drill = geometry(ref)
        for k, (_, x, y) in enumerate(pins, 1):
            if drill:
                add(f"{ref}-{k}", x, y, 0, w, h, 0.035, GOLD, "pad", drill)
            elif ref == "U1":
                add(f"FootU-{k}", x, y, 0, 1.5, 0.34, 0.09, TIN)
            else:
                add(f"{ref}-{k}", x, y, 0, w, h, 0.06, TIN)
        if ref[0] in "RC":
            x = sum(p[1] for p in pins) / 2
            y = sum(p[2] for p in pins) / 2
            dims = [0.55, 1.06] if pins[0][1] == pins[1][1] else [1.06, 0.55]
            add(
                ref,
                x,
                y,
                0.06,
                *dims,
                0.55,
                "#c59867" if ref.startswith("C") else "#24272b",
            )
    for i, center in enumerate(POINTS):
        x, y, z = center
        add(
            f"Bead-{i}",
            x - 84,
            8 - y,
            z - 49 - 0.25,
            2.30,
            0.50,
            0.50,
            "#d08c3c",
            "bead",
        )
        thick = 0.095 if i < 2 else 0.1
        add(
            f"Bond-{i}",
            x - 84,
            8 - y,
            z - 49 + (-0.25 - thick if i < 2 else 0.25),
            2.3,
            0.50,
            thick,
            "#c0c0bb",
        )
    return solids


def validate(parts3d, wires):
    def covers(q, d):
        return np.maximum(0, np.abs(q - d["at"]) - np.array(d["size"]) / 2)

    components = [
        p
        for p in parts3d
        if p["name"] == "U1" or p["name"][0] in "RC" and "-" not in p["name"]
    ]

    def separation(a, b):
        return np.linalg.norm(
            np.maximum(
                0,
                np.abs(np.array(a["at"]) - b["at"])
                - (np.array(a["size"]) + b["size"]) / 2,
            )
        )

    gap, a, b = min(
        (separation(a, b), a["name"], b["name"]) for a, b in combinations(components, 2)
    )
    print("body gap", gap, a, b)
    assert len(components) == 13 and gap > 0.2
    board = [p for p in parts3d if not p["name"].startswith(("Bead", "Bond"))]
    data = json.loads(HARNESS.read_bytes())
    for net, x, y in parts["J1"][1]:
        np.testing.assert_allclose(
            data["terminals"]["TEMP." + net]["point"], [84 + x, 8 - y, 49]
        )
    # Include the exposed ends except at the four intended J1 holes.
    clear = []
    for w in data["wires"] + wires:
        local = w.get("group") == "local"
        route = sample(w["points"], 0.025)
        if np.linalg.norm(
            np.maximum(
                np.all(route < [76, -12, 41], axis=0),
                np.all(route > [108, 12, 56], axis=0),
            )
        ):
            continue
        for obj in board:
            name = obj["name"]
            if w["start"].startswith("TEMP.") and (
                name == "P01" or name.startswith("J1-")
            ):
                continue
            if local and (name == "P01" or name == w["end"].replace(".", "-")):
                continue
            # A round solder eyelet uses its actual outer radius.
            delta = covers(route, obj)
            d = np.linalg.norm(delta, axis=1)
            if obj["kind"] == "pad":
                d = np.hypot(
                    np.maximum(
                        0,
                        np.linalg.norm(route[:, :2] - obj["at"][:2], axis=1)
                        - obj["size"][0] / 2,
                    ),
                    delta[:, 2],
                )
            g = float(d.min() - w["width"])
            if g < 1:
                clear.append([w["name"], name, round(g, 5)])
    print("board routes", sorted(clear, key=lambda q: q[-1])[:5])
    assert min(r[2] for r in clear) > 0.15
    return round(float(gap), 5), min(r[2] for r in clear)


def kit():
    paths = fitted()
    solids = layout()
    circuits = []
    cuts = []
    for i, path in enumerate(paths):
        for k, p in enumerate(leads(path)):
            net = f"T{i}" if k == 0 else "GND"
            name = f"P{i}{'A' if not k else 'B'}"
            target = f"J{i + 2}.{k + 1}"
            length = np.linalg.norm(np.diff(p, axis=0), axis=1).sum()
            bend = radius(p).min()
            circuits.append(
                dict(
                    name=name,
                    net=net,
                    group="local",
                    start=LOCATIONS[i],
                    end=target,
                    awg=38,
                    width=0.080,
                    points=p.round(5).tolist(),
                    color="#e27b31" if not k else "#653723",
                )
            )
            cuts.append(
                [
                    name,
                    net,
                    LOCATIONS[i],
                    target,
                    round(length, 3),
                    round(bend, 4),
                    *POINTS[i],
                    *p[-1].round(4),
                ]
            )
    body, board = validate(solids, circuits)
    DEST.mkdir(exist_ok=True)
    table(
        DEST / "leads.csv",
        "wire net probe terminal routed_mm min_bend_mm probe_x probe_y probe_z x_mm y_mm z_mm".split(),
        cuts,
    )
    (OUT / "p-kit.json").write_text(
        json.dumps(dict(parts=solids, wires=circuits), separators=(",", ":")) + "\n",
        encoding="utf-8",
        newline="\n",
    )
    return solids, circuits, body, board


def jacket(points, r):
    """Transport an exact rational circle along each sampled conductor.

    Avoid a Frenet frame flip where the long straight runs change curvature.
    A single tensor-product face passes through every section centre.
    """
    from scipy.interpolate import make_interp_spline
    from OCP.TColStd import (
        TColStd_Array1OfReal,
        TColStd_Array1OfInteger,
        TColStd_Array2OfReal,
    )
    from OCP.TColgp import TColgp_Array2OfPnt
    from OCP.gp import gp_Pnt
    from OCP.Geom import Geom_BSplineSurface
    from OCP.BRepBuilderAPI import BRepBuilderAPI_MakeFace

    p = np.array(points)
    s = np.r_[0.0, np.cumsum(np.linalg.norm(np.diff(p, axis=0), axis=1))]
    tangent = make_interp_spline(s, p)(s, 1)
    tangent /= np.linalg.norm(tangent, axis=1)[:, None]
    u = np.empty_like(tangent)
    axis = np.array([0, 1, 0])
    for i, t in enumerate(tangent):
        v = axis - axis.dot(t) * t
        axis = v / np.linalg.norm(v)
        u[i] = axis
    v = np.cross(tangent, u)
    octants = np.array(
        [[1, 0], [1, 1], [0, 1], [-1, 1], [-1, 0], [-1, -1], [0, -1], [1, -1], [1, 0]]
    )
    sections = p[:, None, :] + r * (
        octants[:, 0, None] * u[:, None, :] + octants[:, 1, None] * v[:, None, :]
    )
    spline = make_interp_spline(s, sections)

    def array(data, typ):
        out = typ(1, len(data))
        for i, value in enumerate(data, 1):
            out.SetValue(i, value.item())
        return out

    def knots(vector):
        val, cnt = np.unique(vector, return_counts=True)
        return array(val, TColStd_Array1OfReal), array(cnt, TColStd_Array1OfInteger)

    x, m = knots(spline.t)
    y, n = knots(np.array([0.0, 0, 0, 1, 1, 2, 2, 3, 3, 4, 4, 4]))
    poles = TColgp_Array2OfPnt(1, len(p), 1, 9)
    weights = TColStd_Array2OfReal(1, len(p), 1, 9)
    for i, ring in enumerate(spline.c, 1):
        for j, pt in enumerate(ring, 1):
            poles.SetValue(i, j, gp_Pnt(*pt))
            weights.SetValue(i, j, 1.0 if j % 2 else 2**-0.5)
    surface = Geom_BSplineSurface(poles, weights, x, y, m, n, 3, 2, False, False)
    side = cq.Face(BRepBuilderAPI_MakeFace(surface, 1e-7).Face())
    ends = [
        cq.Face.makeFromWires(cq.Wire.assembleEdges([e]))
        for e in side.Edges()
        if e.IsClosed()
    ]
    assert len(ends) == 2
    solid = cq.Solid.makeSolid(cq.Shell.makeShell([side, *ends]))
    assert (
        solid.isValid()
        and abs(solid.Volume(1e-5) / (s[-1] * np.pi * r * r) - 1) < 0.005
    ), solid.Volume(1e-5)
    return solid


def export():
    solids, circuits, body, board = kit()
    top = cq.Assembly(name="Thermal_kit")
    for p in solids:
        x, y, z = p["at"]
        a, b, h = p["size"]
        if p["kind"] == "bead":
            shape = cq.Solid.makeCylinder(b / 2, a, (x - a / 2, y, z), (1, 0, 0))
        elif p["kind"] == "pad":
            work = cq.Workplane("XY").circle(a / 2)
            if p["hole"]:
                work = work.circle(p["hole"] / 2)
            shape = work.extrude(h).translate((x, y, z - h / 2)).val()
        else:
            piece = cq.Workplane("XY").box(a, b, h).translate((x, y, z))
            if p["name"] == "P01":
                for q in solids:
                    if q["hole"]:
                        piece = piece.cut(
                            cq.Solid.makeCylinder(q["hole"] / 2, 3, (*q["at"][:2], 47))
                        )
            shape = piece.val()
        top.add(shape, name=p["name"], color=cq.Color(p["color"]))
    for wire in circuits:
        print(wire["name"], flush=True)
        solid = jacket(wire["points"], wire["width"])
        top.add(solid, name=wire["name"], color=cq.Color(wire["color"]))
    target = DEST / "P01-sensors.step"
    top.export(str(target))
    # Keep the hashed STEP stable across Git's LF checkout policy.
    target.write_bytes(
        b"\n".join(line.rstrip() for line in target.read_bytes().splitlines()) + b"\n"
    )
    check = cq.importers.importStep(str(target)).val()
    assert check.isValid() and len(check.Solids()) == len(solids) + 10
    with (OUT / "p-gaps.csv").open() as f:
        nearest = min(
            (r for r in csv.DictReader(f) if r["bonded"] == "0"),
            key=lambda r: float(r["gap_mm"]),
        )
    meta = dict(
        solids=len(check.Solids()),
        min_body_mm=body,
        min_board_wire_mm=board,
        closest=nearest,
        sha256={
            str(f.relative_to(ROOT).as_posix()): hashlib.sha256(
                f.read_bytes()
            ).hexdigest()
            for f in [
                target,
                OUT / "p-kit.json",
                OUT / "p-gaps.csv",
                OUT / "p-knots.json",
                HARNESS,
                DEST / "leads.csv",
            ]
        },
    )
    save("p-fit.json", meta)
    print(meta["solids"], nearest)


if __name__ == "__main__":
    export()
