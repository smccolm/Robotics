"""Form the existing B31 OE pull-up for W01 in the installed K harness datum (mm)."""

import hashlib
import json
import math

import cadquery as cq
import numpy as np
from scipy.spatial import cKDTree

from design import OUT, ROOT
from wire_grid import sample

STEP = ROOT / "fabrication/bleed/B31.step"
CENTER = [57.065, 26.5, 62.0]
# Yageo MFR-12 nominal and positive tolerances, datasheet p. 3.
LENGTH, DIAMETER, WIRE = 3.4, 1.9, 0.45
MAX_L, MAX_D, MAX_W = LENGTH + 0.3, DIAMETER + 0.2, WIRE + 0.05


def stripped(feed, end=3, radius=0.52):
    """Round the exposed W069 elbow, keeping the jacket start and lap fixed."""
    start, corner, stop = np.array(feed["points"])[[0, 1, end]]
    u, v = corner - start, stop - corner
    u, v = u / np.linalg.norm(u), v / np.linalg.norm(v)
    angle = math.acos(u @ v)
    setback = radius * math.tan(angle / 2)
    a, b = corner - setback * u, corner + setback * v
    normal = (v - (u @ v) * u) / math.sin(angle)
    mid = a + radius * (math.sin(angle/2) * u + (1 - math.cos(angle/2)) * normal)
    arc = cq.Edge.makeThreePointArc(*[cq.Vector(*p) for p in (a, mid, b)])
    curve = cq.Wire.assembleEdges([cq.Edge.makeLine(tuple(start), tuple(a)), arc,
                                  cq.Edge.makeLine(tuple(b), tuple(stop))])
    profile = cq.Wire.makeCircle(feed["core"], tuple(start), (0, 0, 1))
    metal = cq.Solid.sweep(profile, [], curve, True, False)
    assert metal.isValid()
    points = [start, *(arc.positionAt(i/32).toTuple() for i in range(33)), stop]
    return metal, dict(strip_index=end, strip_mm=round(curve.Length(), 5),
                       strip_path=np.round(points, 6).tolist(), core_bend_mm=radius)


def form(harness):
    feed = next(w for w in harness["wires"] if w["name"] == "W069")
    pins = harness["terminals"]
    assert feed["start"] == "R_OE.1"
    p, q = [pins[f"R_OE.{i}"]["point"] for i in (1, 2)]
    np.testing.assert_allclose(feed["points"][:2], [p, np.add(p, [0, 0, 2])])
    x, y, z = CENTER
    # Lay the first lead alongside the stripped core, the other flat on J2.1.
    # Both bends begin on straight bare lead, clear of the body termination.
    assert x == q[0]
    a = p[0] - feed["core"] - WIRE / 2
    b = p[1] - 1
    r = (x - a) / 2
    height = q[2] + WIRE / 2
    turn = (z - height) / 2
    toe = 30.14
    v5 = [
        [(x, y - LENGTH / 2, z), (x, 22.9, z)],
        [(x, 22.9, z), (x - r, 22.9 - r, z), (a, 22.9, z)],
        [(a, 22.9, z), (a, b, z)],
        [(a, b, z), (a, b + math.sqrt(0.5), z + 1 - math.sqrt(0.5)), (a, b + 1, z + 1)],
        [(a, b + 1, z + 1), (a, b + 1, p[2] + 1.3)],
    ]
    oe = [
        [(x, y + LENGTH / 2, z), (x, toe, z)],
        [(x, toe, z), (x, toe + turn, z - turn), (x, toe, height)],
        [(x, toe, height), (x, q[1], height)],
    ]
    body = cq.Solid.makeCylinder(
        DIAMETER / 2, LENGTH, v5[0][0], (0, 1, 0)
    )
    body = body.fillet(0.18, [e for e in body.Edges() if e.geomType() == "CIRCLE"])
    shapes = [body]
    paths = []
    lengths = []
    for lead in (v5, oe):
        edges = [(cq.Edge.makeLine if len(section) == 2 else cq.Edge.makeThreePointArc)(
            *(cq.Vector(*pt) for pt in section)
        ) for section in lead]
        path = cq.Wire.assembleEdges(edges)
        profile = cq.Wire.makeCircle(WIRE / 2, lead[0][0], (0, 1, 0))
        shape = cq.Solid.sweep(profile, [], path, True, False)
        assert shape.isValid() and abs(shape.Volume() - math.pi * (WIRE / 2)**2 * path.Length()) < 1e-6
        shapes.append(shape)
        lengths.append(round(path.Length(), 5))
        points = []
        for edge in edges:
            n = 1 if edge.geomType() == "LINE" else math.ceil(edge.Length() / 0.08)
            points.extend([list(edge.positionAt(i / n).toTuple()) for i in range(n)])
        paths.append(np.round([*points, lead[-1][-1]], 6).tolist())
    # Leave the first two short segments of the existing return unjacketed.
    core, trim = stripped(feed)
    assert core.distance(shapes[1]) < 1e-6
    assert core.intersect(shapes[1]).Volume() < 1e-7
    return shapes, dict(
        **trim,
        center=CENTER, length=LENGTH, diameter=DIAMETER, lead_mm=WIRE,
        paths=paths, cut_mm=lengths, bend_radii_mm=[round(r, 5), 1.0, round(turn, 5)],
        lap_mm=round(p[2] + 1.3 - (z + 1), 5), land_mm=round(toe - q[1], 5),
    )


def verify(harness, cables, rigid, board, tag="w"):
    shapes, art = form(harness)
    # Check body size extremes with a box and both lead centerlines with
    # maximum diameter. The OE toe is jigged against J2's top surface.
    half = np.array([MAX_D, MAX_L, MAX_D]) / 2
    body = np.array([CENTER - half, CENTER + half])
    rigid.pop("fixture OE 10k")
    v5, oe = [sample(path, 0.02) for path in art["paths"]]
    # 0.02 mm lead and 0.04 mm jacket pitches and <0.001 mm arc sagitta per lead.
    lead = np.vstack((v5, oe))
    tree = cKDTree(lead)
    wire_gaps = []
    for w in cables:
        feed = w["name"] == "W069"
        path = sample(w["points"], 0.04)
        dist = np.maximum(np.abs(path - CENTER) - half, 0)
        gap = np.linalg.norm(dist, axis=1).min() - w["width"] - 0.021
        # Only the stripped splice is mated. Include the whole jacket.
        if feed:
            path = sample(w["points"][art["strip_index"]:], 0.04)
        distance = tree.query(path)[0]
        gap = min(gap, distance.min() - MAX_W / 2 - w["width"] - 0.031)
        wire_gaps.append([round(float(gap), 5), w["name"]])
    # AABB separation from installed rigid parts. Board laminate and pad
    # are checked on the nominal STEP by the contact test.
    obstacles = []
    for name, (low, high) in (rigid | board).items():
        gap = float(np.linalg.norm(np.maximum(0, np.maximum(low - body[1], body[0] - high))))
        if gap > 7:
            continue
        pts = v5 if name.endswith(("01 laminate 1", "01 land J2.1 1")) else lead
        d = np.maximum(0, np.maximum(low - pts, pts - high))
        gap = min(gap, np.linalg.norm(d, axis=1).min() - MAX_W / 2 - 0.011)
        obstacles.append([round(float(gap), 5), name])
    art["wire_gap"] = min(g for g in wire_gaps if g[1] != "W069")
    art["splice_stop_mm"] = next(g[0] for g in wire_gaps if g[1] == "W069")
    art["other_rigid_gap"] = min(obstacles)
    print("B31", art["wire_gap"], art["splice_stop_mm"], min(obstacles))
    assert art["wire_gap"][0] >= 0.4 and art["splice_stop_mm"] >= 0.4
    assert art["other_rigid_gap"][0] > 0
    rigid["fixture OE 10k"] = body
    product = cq.Assembly(name="TB_W01_B31")
    for name, shape in zip(("MFR12", "V5", "PWM_OE"), shapes):
        product.add(shape, name=name, color=cq.Color("#38779d" if name == "MFR12" else "#b6bdc4"))
    if tag == "w":
        product.export(str(STEP))
        STEP.write_bytes(b"".join(line.rstrip() + b"\n" for line in STEP.read_bytes().splitlines()))
    else:
        # Reuse W's formed pull-up unchanged, including the W069 strip.
        source = json.loads((OUT / "w-bias.json").read_bytes())
        for key in ("paths", "strip_path", "lead_mm", "center", "length", "diameter"):
            assert source[key] == art[key]
    art["step_sha256"] = hashlib.sha256(STEP.read_bytes()).hexdigest()
    # The fit report hashes this file by bytes. Match Git's LF on all hosts.
    (OUT / (tag + "-bias.json")).write_bytes(
        (json.dumps(art, indent=2, allow_nan=False) + "\n").encode("utf-8")
    )
    return art
