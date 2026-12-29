"""Convert the pinned FreeCAD lesson bodies into a compact browser mesh in mm."""

import argparse
import io
import json
import struct
import sys
import zipfile
from math import cos, radians, sin
from pathlib import Path
from xml.etree import ElementTree as ET

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "tools"))
from parts import FILES, find, pinned_file  # noqa: E402

OUTPUT = HERE / "assembly.bin"
MASTER = "Master Assembly - V2.4 Prototype.FCStd"
# Episode number (0 is master), object, label, signed permutation of XYZ, translation
# and optional pitch or yaw applied after the permutation. No rescaling.
LAYOUT = [
    (1, "Body", "Base", (1, 2, 3), (0, 0, 0)),
    (2, "Body", "Rear pedestal", (2, -1, 3), (-38, 0, 3)),
    (2, "Body", "Front pedestal", (-2, 1, 3), (38, 0, 3)),
    (3, "Body", "Rear rail", (-3, -1, 2), (-29, 0, 30.8)),
    (3, "Body", "Front rail", (3, 1, 2), (29, 0, 30.8)),
    (4, "Body", "Battery tray", (-2, 1, 3), (0, 5, 12)),
    (0, "Body002", "Pack", (1, 2, 3), (0, 0, 0)),
    (5, "Body", "Logic tray", (-2, 1, 3), (0, 0, 46.6)),
    (6, "Body", "Vetronics", (1, -2, -3), (-81.545, 0, 33)),
    (7, "Body", "Accessory", (1, -2, -3), (83.09, 0, 33)),
    (8, "Body", "Switch", (3, -1, -2), (-122.986, 41, -10.25)),
    (8, "Body001", "Spacer", (1, 2, 3), (-89, 48, 33)),
    (8, "Body003", "Connector", (1, 2, 3), (0, 65.75, 3)),
    (9, "Body", "Sonar", (2, -1, 3), (96, 46.2391, 3), 0, 30),
    (9, "Body001", "Current cradle", (-2, -1, -3), (11.1, -26.45, 12)),
    (10, "Body", "Rear left", (1, -3, 2), (-60.39, 50, 15.15)),
    (10, "Clone", "Rear right", (-1, 3, 2), (9.61, -50, 15.15)),
    (11, "Body", "Left door", (1, -3, 2), (0, 50, 42.3)),
    (11, "Clone", "Right door", (1, 3, -2), (0, -50, 43.3)),
    (12, "Body", "Front left", (1, -3, 2), (60.38, 50, 15.15)),
    (12, "Clone", "Front right", (1, 3, -2), (60.38, -50, -18.85)),
    (13, "Body", "Grille", (3, 1, 2), (114.983, 0, 42.5)),
    (13, "Body001", "Hood", (-2, 1, 3), (84.255, 0, 53.095), 7.59),
    (13, "Body002", "Windshield", (3, -1, -2), (47.324, 0, 73.996), -13.22),
    (0, "Body018", "Trunk", (1, 2, 3), (0, 0, 0)),
    (14, "Body", "Roof", (2, -1, 3), (6, 0, 88)),
    (14, "Body001", "Compass cap", (2, 1, -3), (0.25, 0, 98.5)),
]
for side in (-1, 1):
    for end in (-1, 1):
        LAYOUT.append(
            (8, "Body002", f"Shim {end} {side}", (1, -2, -3), (82.5 * end - 13, 25.5 * side - 20, 4))
        )


def source(ep):
    if not ep:
        return find("TitanBot", MASTER)
    (row,) = [
        r
        for r in FILES
        if r["repository"].endswith("/TitanBot")
        and Path(r["path"]).name.startswith(f"Ep {ep} - ")
        and r["path"].endswith(".FCStd")
    ]
    return row


def triangles(path, obj):
    from OCP.BRep import BRep_Builder, BRep_Tool
    from OCP.BRepMesh import BRepMesh_IncrementalMesh
    from OCP.BRepTools import BRepTools
    from OCP.TopAbs import TopAbs_FACE, TopAbs_REVERSED
    from OCP.TopExp import TopExp_Explorer
    from OCP.TopLoc import TopLoc_Location
    from OCP.TopoDS import TopoDS, TopoDS_Shape

    shape = TopoDS_Shape()
    with zipfile.ZipFile(path) as archive:
        xml = ET.fromstring(archive.read("Document.xml"))
        prop = xml.find(f"./ObjectData/Object[@name='{obj}']/Properties/Property[@name='Shape']")
        BRepTools.Read_s(shape, io.BytesIO(archive.read(prop[0].get("file"))), BRep_Builder())
    BRepMesh_IncrementalMesh(shape, 0.08, False, 0.22, True)
    faces = []
    it = TopExp_Explorer(shape, TopAbs_FACE)
    while it.More():
        face, loc = TopoDS.Face_s(it.Current()), TopLoc_Location()
        mesh = BRep_Tool.Triangulation_s(face, loc)
        transform = loc.Transformation()
        points = np.array(
            [mesh.Node(i + 1).Transformed(transform).Coord() for i in range(mesh.NbNodes())]
        )
        idx = np.array([mesh.Triangle(i + 1).Get() for i in range(mesh.NbTriangles())]) - 1
        if face.Orientation() == TopAbs_REVERSED:
            idx = idx[:, ::-1]
        faces.append(points[idx.ravel()])
        it.Next()
    return np.vstack(faces)


def transform(axes, pitch=0, yaw=0):
    u, v = radians(pitch), radians(yaw)
    ry = np.array([[cos(u), 0, sin(u)], [0, 1, 0], [-sin(u), 0, cos(u)]])
    rz = np.array([[cos(v), -sin(v), 0], [sin(v), cos(v), 0], [0, 0, 1]])
    a = np.array(axes)
    mat = rz @ ry @ (np.eye(3)[abs(a) - 1] * np.sign(a)[:, None])
    assert np.isclose(np.linalg.det(mat), 1)
    return mat


def build(fetch=False):
    paths = {i: pinned_file(source(i), fetch) for i in range(15)}
    parts, buffers, meshes = [], [], {}
    for ep, obj, name, axes, offset, *angles in LAYOUT:
        if (ep, obj) not in meshes:
            meshes[ep, obj] = triangles(paths[ep], obj)
        points = meshes[ep, obj] @ transform(axes, *angles).T + offset
        if not np.isfinite(points).all() or abs(points).max() > 130:
            raise ValueError(f"Unexpected placement of {name}")
        parts.append(dict(name=name, episode=ep, vertices=len(points)))
        buffers.append(np.round(points * 100).astype("<i2").tobytes())
    header = json.dumps(parts).encode()
    header += b" " * (-len(header) % 4)
    tmp = OUTPUT.with_suffix(".tmp")
    tmp.write_bytes(struct.pack("<I", len(header)) + header + b"".join(buffers))
    tmp.replace(OUTPUT)
    print(
        f"{len(parts)} instances, {len(meshes)} source shapes, "
        f"{sum(p['vertices'] for p in parts) // 3:,} triangles -> {OUTPUT.name}"
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--fetch", action="store_true", help="download missing pinned TitanBot CAD")
    build(parser.parse_args().fetch)
