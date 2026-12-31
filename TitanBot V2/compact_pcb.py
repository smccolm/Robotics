"""Build AF01 inspection meshes from the routed KiCad file and released CAM.

Run with the V2 environment, python compact_pcb.py. Coordinates are mm in
the installed chassis frame. No manufacturing data is written here.
"""
from collections import Counter, defaultdict
from hashlib import sha256
import json
from math import atan2, ceil, cos, sin, hypot, pi
import re

import numpy as np
from sexpdata import loads
import shapely as sh

from design import ROOT, OUT
from window_copper import field, fields

CAM = ROOT / "exports/cam/Deck"
PCB = ROOT / "electronics/deck/Deck.kicad_pcb"
BINARY = ROOT / "fabrication/compact/pcb.bin"
MANIFEST = OUT / "compact-pcb.json"
FOILS = ("F.Cu", "In1.Cu", "In2.Cu", "B.Cu")
TOL = .0001  # 0.1 micrometre overlay grid for coincident pad / pour edges


def xy(x, y):
    return round(x - 180, 6), round(115 - y, 6)


def disk(center, diameter):
    return sh.Point(center).buffer(diameter / 2, quad_segs=24)


def drills():
    """Read metric mixed-plating Excellon, including the tool classifications."""
    tools, holes = {}, {}
    for line in (CAM / "Deck.drl").read_text().splitlines():
        if line.startswith("; #@! TA.AperFunction,"):
            kind = "via" if "ViaDrill" in line else "mount" if "NonPlated" in line else "pad"
        elif line.startswith("T") and "C" in line:
            number, dia = line.split("C")
            tools[number] = (float(dia), kind)
        elif line.startswith("T"):
            tool = tools[line]
        elif line.startswith("X"):
            x, y = map(float, line[1:].split("Y"))
            center = xy(x, -y)
            assert center not in holes
            holes[center] = tool
        elif not line.startswith((";", "M48", "FMAT,2", "METRIC", "%", "G90", "G05", "M30")):
            raise ValueError(line)
    return holes


def artwork(path):
    """KiCad's metric 4.6 legend and mask plots only. Reject other operations."""
    text = path.read_text()
    assert "%FSLAX46Y46*%" in text and "%MOMM*%" in text
    apertures, pieces = {}, []
    region = None
    arc = False
    for line in text.splitlines():
        if line.startswith(("G04", "%FS", "%MO")) or line in ("%LPD*%", "M02*", "G75*"):
            continue
        if line.startswith("%ADD"):
            n, d = line[4:-2].split("C,")
            apertures[int(n)] = float(d)
        elif line.startswith("D"):
            width = apertures[int(line[1:-1])]
        elif line in ("G01*", "G02*"):
            arc = line == "G02*"
        elif line == "G36*":
            region = []
        elif line == "G37*":
            pieces.append(sh.Polygon(region))
            region = None
        else:
            m = re.fullmatch(r"X(-?\d+)Y(-?\d+)(?:I(-?\d+)J(-?\d+))?D0([123])\*", line)
            if not m:
                raise ValueError(line)
            p = xy(int(m[1])/1e6, -int(m[2])/1e6)
            if region is not None:
                assert not arc and m[5] in "12"
                region.append(p)
            elif m[5] == "3":
                pieces.append(disk(p, width))
            elif m[5] == "1":
                pts = [prev, p]
                if arc:
                    cx, cy = prev[0]+int(m[3])/1e6, prev[1]+int(m[4])/1e6
                    r = hypot(prev[0]-cx, prev[1]-cy)
                    a, b = [atan2(y-cy, x-cx) for x, y in pts]
                    sweep = (a-b) % (2*pi) or 2*pi
                    pts = [(cx+r*cos(t), cy+r*sin(t)) for t in np.linspace(a, a-sweep, 1+ceil(48*sweep))]
                pieces.append(sh.LineString(pts).buffer(width/2, quad_segs=10))
            prev = p
    assert region is None and pieces
    return sh.union_all(pieces, grid_size=TOL)


def mesh_writer(payload, meshes, holes):
    """Write the same indexed contours for every installed circuit board."""
    bores = sh.union_all([disk(c, d) for c,(d,_) in holes.items()], grid_size=TOL)
    plated = {c for c,(_,kind) in holes.items() if kind != "mount"}

    def mesh(shape, liner=False):
        # Boolean operations run before triangulation. Even at a terminating
        # track, every layer shares the Excellon bore, without an overlay disk.
        shape = sh.difference(shape, bores, grid_size=TOL)
        assert shape.is_valid and shape.area > 0
        assert not holes or not sh.intersects_xy(shape, *np.array(list(holes)).T).any()
        shape = sh.orient_polygons(shape)
        triangles = sh.constrained_delaunay_triangles(shape)
        assert abs(triangles.area-shape.area) < 1e-6
        faces = sh.get_coordinates(sh.orient_polygons(triangles)).reshape(-1,4,2)[:,:3]
        points, sizes = [], []
        for ring in sh.get_rings(sh.get_parts(shape)):
            pts = sh.get_coordinates(ring)[:-1]
            center = tuple(((pts.min(0)+pts.max(0))/2).round(5))
            sizes.append(-len(pts) if liner and center in plated else len(pts))
            points.append(pts)
        if liner:
            assert sum(i < 0 for i in sizes) == len(plated)
        vertices = np.vstack(points)
        index = {tuple(p):i for i,p in enumerate(vertices)}
        ids = np.fromiter((index[tuple(p)] for p in faces.reshape(-1,2)), dtype="<u4")
        meshes.append(dict(offset=len(payload), points=len(vertices), indices=len(ids),
                           rings=len(sizes), area=round(shape.area, 6)))
        payload.extend(vertices.astype("<f4").tobytes())
        payload.extend(ids.tobytes())
        payload.extend(np.array(sizes, dtype="<i4").tobytes())
        return len(meshes)-1

    return mesh


def build():
    board = loads(PCB.read_text())
    job = json.loads((CAM / "Deck-job.gbrjob").read_bytes())
    stack = job["MaterialStackup"]
    spec = fields(field(board, "setup")[0], "layer")
    assert len(spec) == len(stack) == 11
    assert [layer["Name"] for layer in stack if layer["Type"] == "Copper"] == list(FOILS)
    height = float(field(field(board, "general"), "thickness")[0])
    assert height == job["GeneralSpecs"]["BoardThickness"] == 1.60
    layers = []
    z = height/2
    for src, layer in zip(spec, stack):
        thickness = layer.get("Thickness", 0)
        assert thickness == (field(src, "thickness")[0] if fields(src, "thickness") else 0)
        name = src[1] if layer["Type"] != "Dielectric" else f"FR4.{src[2]}"
        layers.append(dict(name=name, type=layer["Type"], thickness=thickness,
                           z=round(z-thickness/2, 6), parts=[]))
        z -= thickness
    assert abs(z+height/2) < 1e-8
    by_name = {l["name"]:l for l in layers}
    rect, = fields(board, "gr_rect")
    assert field(rect, "layer") == ["Edge.Cuts"]
    outline = sh.box(*xy(*field(rect, "start")), *xy(*field(rect, "end")))
    assert outline.bounds == (-153, -43, 132, 43)
    nets = {n[1]:n[2].lstrip("/") for n in fields(board, "net")}
    holes = drills()
    seen, copper = {}, defaultdict(list)

    def hole(center, obj, kind):
        drill, = field(obj, "drill")
        assert holes[center] == (drill, kind) and center not in seen
        seen[center] = kind
        if kind != "mount":
            net = nets[field(obj, "net")[0]]
            d = field(obj, "size")[0]
            for layer in FOILS:
                copper[layer, net].append(disk(center, d))

    for fp in fields(board, "footprint"):
        ox, oy = field(fp, "at")
        for pad in fields(fp, "pad"):
            x, y = field(pad, "at")
            assert str(pad[3]) == "circle"
            hole(xy(ox+x, oy+y), pad, "mount" if str(pad[2]) == "np_thru_hole" else "pad")
    for via in fields(board, "via"):
        assert field(via, "layers") == ["F.Cu", "B.Cu"]
        hole(xy(*field(via, "at")), via, "via")
    assert holes.keys() == seen.keys()
    for seg in fields(board, "segment"):
        line = sh.LineString([xy(*field(seg, k)) for k in ("start", "end")])
        key = field(seg, "layer")[0], nets[field(seg, "net")[0]]
        copper[key].append(line.buffer(field(seg, "width")[0]/2, quad_segs=24))
    for zone in fields(board, "zone"):
        key = field(zone, "layer")[0], nets[field(zone, "net")[0]]
        fills = fields(zone, "filled_polygon")
        assert fills, key
        for fill in fills:
            # KiCad represents islands with doubled, zero-width links.
            points = [xy(x,y) for _,x,y in field(fill, "pts")]
            copper[key].append(sh.Polygon(points).buffer(0))

    payload, meshes = bytearray(), []
    mesh = mesh_writer(payload, meshes, holes)
    dielectric = mesh(outline, True)
    for layer in layers:
        if layer["type"] == "Dielectric":
            layer["parts"].append([dielectric, ""])
    for (name,net), shapes in sorted(copper.items()):
        shape = sh.union_all(shapes, grid_size=TOL)
        by_name[name]["parts"].append([mesh(shape),net])

    for face, ext in (("F","t"), ("B","b")):
        openings = artwork(CAM / f"Deck-{face}_Mask.g{ext}s")
        ink = artwork(CAM / f"Deck-{face}_Silkscreen.g{ext}o")
        for pt, kind in seen.items():
            assert openings.contains(sh.Point(pt)) == (kind != "via"), (pt,kind)
        # Via tenting is omitted only for inspection. The CAM is unchanged.
        by_name[face+".Mask"]["parts"].append([mesh(outline.difference(openings)), ""])
        by_name[face+".SilkS"]["parts"].append([mesh(ink), ""])
    assert all(layer["parts"] for layer in layers)
    files = [PCB, CAM/"Deck-job.gbrjob", CAM/"Deck.drl", *CAM.glob("*_Mask.g??"), *CAM.glob("*_Silkscreen.g??")]
    sources = {p.relative_to(ROOT).as_posix():sha256(p.read_bytes().replace(b"\r\n",b"\n")).hexdigest()
               for p in sorted(files)}
    result = dict(sources=sources, sha256=sha256(payload).hexdigest(), layers=layers,
                  outline=outline.bounds, holes=[[x,y,d,k] for (x,y),(d,k) in holes.items()],
                  counts=Counter(seen.values()), segments=len(fields(board, "segment")), meshes=meshes)
    BINARY.write_bytes(payload)
    MANIFEST.write_text(json.dumps(result, separators=(",",":"))+"\n", encoding="utf-8", newline="\n")
    print(result["counts"], len(meshes), "profiles,", len(payload), "bytes")


if __name__ == "__main__":
    build()
