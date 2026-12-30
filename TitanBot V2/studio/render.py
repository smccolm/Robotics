"""Blender 5.x in background mode. Millimetres in, dimensioned camera rig out.
blender -b --factory-startup --python-exit-code 1 -P studio/render.py -- hero board
Use 'draft' as last argument for proofing. No web assets or image generation.
"""

import bpy
import math
import numpy as np
import json
import struct
import sys
import hashlib
from pathlib import Path
from mathutils import Vector, Euler
from functools import lru_cache

ROOT = Path(__file__).resolve().parents[1]
args = sys.argv[sys.argv.index("--") + 1 :] if "--" in sys.argv else []
draft = "draft" in args
out = ROOT / (".cache" if draft else "renders")
out.mkdir(exist_ok=True)
bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
scene.render.engine = "CYCLES"
prefs = bpy.context.preferences.addons["cycles"].preferences
for backend in ("OPTIX", "CUDA", "METAL", "HIP"):
    try:
        prefs.compute_device_type = backend
        prefs.refresh_devices()
        if any(d.type == backend for d in prefs.devices):
            for d in prefs.devices:
                d.use = d.type == backend
            scene.cycles.device = "GPU"
            break
    except (TypeError, RuntimeError):
        pass
scene.cycles.samples = 10 if draft else 96
scene.cycles.use_denoising = True
scene.cycles.max_bounces = 7
scene.cycles.sample_clamp_indirect = 3
scene.cycles.adaptive_threshold = 0.045 if draft else 0.012
scene.render.resolution_x = 1152 if draft else 2880
scene.render.resolution_y = 768 if draft else 1920
scene.render.resolution_percentage = 100
scene.render.image_settings.file_format = "PNG"
scene.view_settings.view_transform = "AgX"
scene.view_settings.look = "AgX - Medium High Contrast"
scene.unit_settings.system = "METRIC"
scene.unit_settings.scale_length = 0.01
scene.world = bpy.data.worlds.new("Dusk")
scene.world.color = (0.16, 0.195, 0.24)
S = 0.1


def mm(v):
    return Vector(v) * S


def rgb(hex):
    return tuple((int(hex[j : j + 2], 16) / 255) ** 2.2 for j in (1, 3, 5)) + (1.0,)


@lru_cache(None)
def mat(color, metall=0.0, rough=0.46, grain=""):
    m = bpy.data.materials.new(color + grain)
    if not m.use_nodes:
        m.use_nodes = True
    nt = m.node_tree
    p = nt.nodes.get("Principled BSDF")
    p.inputs["Base Color"].default_value = rgb(color)
    p.inputs["Metallic"].default_value = metall
    p.inputs["Roughness"].default_value = rough
    if grain:
        coord = nt.nodes.new("ShaderNodeTexCoord")
        noise = nt.nodes.new("ShaderNodeTexNoise")
        nt.links.new(coord.outputs["Object"], noise.inputs["Vector"])
        noise.inputs["Scale"].default_value = {
            "rubber": 48,
            "floor": 3,
            "polymer": 50,
            "anodized": 80,
            "mould": 150,
            "silicone": 105,
        }.get(grain, 38)
        noise.inputs["Detail"].default_value = 2.4
        bump = nt.nodes.new("ShaderNodeBump")
        bump.inputs["Strength"].default_value = {"mould": 0.045, "silicone": 0.16}.get(grain, 0.32)
        bump.inputs["Distance"].default_value = 0.006 if grain in ("polymer", "floor") else 0.0027
        nt.links.new(noise.outputs["Fac"], bump.inputs["Height"])
        nt.links.new(bump.outputs["Normal"], p.inputs["Normal"])
        if grain != "floor":
            edge = nt.nodes.new("ShaderNodeBevel")
            edge.inputs["Radius"].default_value = (
                0.012 if grain in ("polymer", "anodized") else 0.005
            )
            edge.samples = 3
            nt.links.new(edge.outputs["Normal"], bump.inputs["Normal"])
    return m


steel = mat("#cfd5dd", 0.91, 0.26, "metal")
gold = mat("#e7ad4e", 0.83, 0.29, "metal")
pcb = mat("#075549", 0.23, 0.31, "epoxy")
black = mat("#121417", 0.06, 0.4, "polymer")
ink = mat("#f1eee1", 0.03, 0.49)
graphite = mat("#50535a", 0.57, 0.47, "anodized")
tire = mat("#202125", 0.01, 0.67, "rubber")
amber = mat("#e86715", 0.03, 0.57, "polymer")
blue = mat("#145281", 0.16, 0.35, "epoxy")
brass = mat("#bd7e2b", 0.84, 0.32, "metal")
board_omit = []


def setup(name, mesh, material, position, rotation=(0, 0, 0), omit=False):
    obj = bpy.data.objects.new(name, mesh)
    scene.collection.objects.link(obj)
    obj.location = mm(position)
    obj.rotation_euler = Euler(tuple(math.radians(a) for a in rotation), "XYZ")
    if not mesh.materials:
        mesh.materials.append(material)
    if guarded and name.startswith(("AE02 ","AC05 ")):
        obj.material_slots[0].link="OBJECT"
        obj.material_slots[0].material=material
    if omit:
        board_omit.append(obj)
    return obj


def surface(name, color):
    if name.startswith("AE01 "):
        return mat("#405463",.62,.35,"metal")
    if name.startswith("AE06 "):
        return mat("#acb9c3",.84,.28,"metal")
    if name.startswith("AC03 ") and "paddle" in name and guarded:
        return mat("#f2efe9",.04,.28,"mould")
    if name.startswith(
        (
            "MG90D shell",
            "22 way",
            "BLE module",
            "ESP32 S3",
            "Camera ESP",
            "Blower",
            "PCA insulator",
            "AHCT",
            "Lens",
        )
    ):
        return black
    if name.startswith(("M1.6x5", "M3x10", "M4x25", "M4 nut")):
        return mat("#b2b9bf", 0.84, 0.29, "metal")
    if name.startswith(("Optical fork", "Encoder buffer")):
        return mat("#17191e", 0.02, 0.31, "polymer")
    if name.startswith(("Encoder 3", "Encoder 4")):
        return mat("#202128", 0.02, 0.395, "polymer")
    if name.startswith("Aperture foil"):
        return mat("#424244", 0.75, 0.36, "metal")
    if name.startswith("Encoder bypass"):
        return mat("#c07a32", 0, 0.28, "epoxy")
    if name.startswith("Spider"):
        return mat("#f5f4ef", 0.08, 0.21, "mould")
    if name.startswith(("Hub ", "Rim ", "Outboard web ", "Inboard web ", "Wheel boss ")):
        return mat("#1c1b20", 0.035, 0.23, "mould")
    if name.startswith("Roller "):
        return mat("#242427", 0.01, 0.52, "silicone")
    if name.startswith("Axle spring"):
        return mat("#545e71",.88,.22,"metal")
    if name.startswith(("Axle locknut","Axle cup","Axle long drawbar", "Axle drawbar")):
        return mat("#b6bbc4", .85, .25, "metal")
    if name.startswith("Wheel screw "):
        return mat("#38373a", 0.72, 0.30, "metal")
    return {
        "#17603b": mat("#0e542d", 0.16, 0.27, "epoxy"),
        "#bdac8e": mat("#b6a082", 0.02, 0.43, "polymer"),
        "#b1976c": mat("#a08759", 0.08, 0.32, "polymer"),
        "#475568": graphite,
        "#748493": mat("#515962", 0.82, 0.32, "metal"),
        "#bac2cb": steel,
        "#b2b8be": steel,
        "#c18a33": gold,
        "#d6a34a": brass,
        "#097a72": pcb,
        "#1664a7": blue,
        "#19232e": tire,
        "#242729": black,
        "#ee962a": amber,
        "#2b323f": black,
        "#e9ad1f": mat("#f6bd17", 0.04, 0.39, "polymer"),
    }.get(color, mat(color, 0.05, 0.4, "polymer"))


binary = (ROOT / "exports/assembly.bin").read_bytes()
(n,) = struct.unpack("<I", binary[:4])
parts = json.loads(binary[4 : 4 + n])
base_digest = hashlib.sha256(binary).hexdigest()
addon_meta = {}
n_shots = {"registered","monitor","wheelN","boardN","powerN","driveN","registerN","journalN","bearingO"}
guarded=bool({"guardAE","sideAE","robotAE"}.intersection(args))
mounted=guarded or bool({"mountedO","rearO"}.intersection(args))
o_shots = {"rearO","mountedO","integrated","wheelO","driveO","boardO","powerO","monitorO"}
rolling = guarded or bool(o_shots.intersection(args))
if rolling:
    n_shots = {"guardAE","sideAE","robotAE"} if guarded else o_shots
registered = guarded or bool(n_shots.intersection(args))
if "seated" in args or registered:
    assert set(args) <= (n_shots if registered else {"seated"}) | {"draft"}, "Render one revision per process"
    addon = (ROOT/"fabrication/preload/spring.bin").read_bytes()
    m = struct.unpack("<I",addon[:4])[0]
    extra = json.loads(addon[4:4+m])
    parts = [p for p in parts if not p["name"].startswith(("Axle drawbar ", "Axle lock", "Axle sleeve "))]
    for p in extra:
        p["span"][0] += len(binary)-4-n
    parts += extra
    binary += addon[4+m:]
    addon_meta["supplement_sha256"] = hashlib.sha256(addon).hexdigest()
    assert len(parts) == json.loads((ROOT/"results/spring-clearance.json").read_text())["parts"]
if registered:
    folder="integrated" if rolling else "registered"
    addon = (ROOT/"fabrication"/folder/"integration.bin").read_bytes()
    if rolling:
        parts = [p for p in parts if not p["name"].startswith(("Roller ","Axle cup "))]
    m = struct.unpack("<I",addon[:4])[0]
    extra = json.loads(addon[4:4+m])
    parts = [p for p in parts if not p["name"].startswith(("Hub ", "Rim ", "Wheel pin ", "Wheel screw ", "Inboard web ", "Outboard web ", "Wheel boss ", "INA226 "))]
    for p in extra:
        p["span"][0] += len(binary)-4-n
    parts += extra
    binary += addon[4+m:]
    addon_meta["registered_sha256"] = hashlib.sha256(addon).hexdigest()
    assert len(parts) == json.loads((ROOT/"results"/("o-clearance.json" if rolling else "keyed-clearance.json")).read_text())["parts"]
if mounted:
    addon=(ROOT/("fabrication/guard/guard.bin" if guarded else "fabrication/rear/rear.bin")).read_bytes()
    m=struct.unpack("<I",addon[:4])[0]
    extra=json.loads(addon[4:4+m])
    remove={"M3x8 4","M3x8 8"}
    if guarded: remove.update(("M3x8 3","M3x8 7","Pillar40 2","Pillar40 4"))
    parts=[p for p in parts if p["name"] not in remove]
    for p in extra:
        p["span"][0]+=len(binary)-4-n
    parts+=extra
    binary+=addon[4+m:]
    addon_meta["panel_sha256"]=hashlib.sha256(addon).hexdigest()
cache = {}
axle_objects = set()
dry_motors = set()
wheel_parts = {}
for row in parts:
    name = row["name"]
    pos = row["pos"]
    offset, nv = row["span"]
    if offset not in cache:
        raw = np.frombuffer(binary, dtype="<f4", count=nv * 3, offset=4 + n + offset).reshape(
            (-1, 3)
        )
        points, t = np.unique(raw.round(5), axis=0, return_inverse=True)
        mesh = bpy.data.meshes.new(name)
        mesh.from_pydata((points * S).tolist(), [], t.reshape((-1, 3)).tolist())
        mesh.validate()
        mesh.update()
        mesh.shade_smooth()
        mesh.set_sharp_from_angle(angle=math.radians(33))
        cache[offset] = mesh
    omit = row["layer"] in ("tools", "camera", "left", "right", "cooling", "fan") or (
        row["layer"] == "fasteners" and pos[0] in (79, 113, -116, -55)
    )
    # The metal-film axial parts have rounded epoxy shoulders inside the CAD envelope.
    if pos[0] > 0 and name.startswith(("Encoder 100R ", "Encoder 20k ")) and "lead" not in name:
        continue
    obj = setup(name, cache[offset], surface(name, row["color"]), pos, row["rot"], omit)
    if name.startswith("Spider ") and len(obj.data.materials)==1:
        # Mask the flat pocket floors only. No dark overlay hiding the web.
        obj.data.materials.append(mat("#323843",.24,.31,"mould"))
        for polygon in obj.data.polygons:
            if abs(polygon.center.z/S-10.4)<.0001 and polygon.normal.z>.999:
                polygon.material_index=1
    if row["layer"] in ("FL", "FR") and not name.startswith(("TT shaft", "Encoder ")):
        wheel_parts[obj] = row["layer"]
    if pos[0] > 0 and name.startswith(
        ("Encoder", "M2x8", "Fork ", "Optical fork", "Aperture foil", "Foil bond")
    ):
        axle_objects.add(obj)
    if pos[0] > 0 and name.startswith(
        ("TT housing", "TT shaft", "TT motor can", "TT terminal", "TT end cap")
    ):
        dry_motors.add(obj)


# Render-only finishes, solder lands, markings, glass and screens. No mating
# features are derived from these cosmetic objects.
@lru_cache(None)
def cube(size, material):
    w, d, h = size
    mesh = bpy.data.meshes.new("detail")
    mesh.from_pydata(
        [mm((a * w / 2, b * d / 2, c * h / 2)) for a in (-1, 1) for b in (-1, 1) for c in (-1, 1)],
        [],
        [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)],
    )
    return mesh


def box(pos, size, m, omit=False, rot=(0, 0, 0)):
    return setup("Detail", cube(size, m), m, pos, rot, omit)


@lru_cache(None)
def cylinder(r, h, m):
    mesh = bpy.data.meshes.new("face")
    angles = np.arange(64) * math.tau / 64
    mesh.from_pydata(
        [mm((r * math.cos(t), r * math.sin(t), z)) for z in (-h / 2, h / 2) for t in angles],
        [],
        [tuple(reversed(range(64))), tuple(range(64, 128))]
        + [(i, (i + 1) % 64, (i + 1) % 64 + 64, i + 64) for i in range(64)],
    )
    mesh.update()
    mesh.shade_smooth()
    mesh.set_sharp_from_angle(angle=0.6)
    return mesh


def circle(pos, r, h, m, omit=False, front=False):
    return setup("Face", cylinder(r, h, m), m, pos, (0, 90, 0) if front else (0, 0, 0), omit)


def label(text, pos, sz, material=ink, rot=(0, 0, 0), omit=False):
    crv = bpy.data.curves.new("print", "FONT")
    crv.body = text
    crv.size = sz * S
    crv.align_x = "CENTER"
    crv.align_y = "CENTER"
    crv.space_character = 1.12
    setup(text, crv, material, pos, rot, omit)


for side in (-1, 1):
    for i in range(22):
        x = (i - 10.5) * 2.54
        y = 11.43 * side
        circle((x, y, 74.28), 0.83, 0.06, steel)
        for ys in (y, 27 * side):
            circle((x, ys, 75.32), 0.49, 0.28, steel)
        label(str(i + 1), (x, side * 29.35, 61.64), 0.97)
    for i in range(14):
        box((-25.95 + i * 1.22, side * 9, 74.45), (0.71, 1.54, 0.42), steel)
    for i in range(8):
        for v in (-1, 1):
            circle((65 + (i - 3.5) * 2.54, 14 * side + 5.08 * v, 48.63), 0.82, 0.08, gold)
    for i in range(9):
        x = -7 + i * 3.52
        box((x, side * 7, 74.54), (1.6, 0.87, 0.6), steel)
        box((x, side * 7, 74.58), (1.1, 0.88, 0.63), black if i % 2 else brass)
    box((35.48, side * 6.7, 75.74), (0.09, 5.97, 2.14), black)
    box((35.54, side * 6.7, 75.74), (0.12, 4.9, 0.56), steel)
    circle((143.76, side * 13, 25), 6.87, 0.10, black, front=True)
    for t in np.arange(-6.25, 6.3, 0.48):
        length = 2 * math.sqrt(44 - t * t)
        box((143.83, side * 13 + t, 25), (0.06, 0.08, length), steel)
        box((143.87, side * 13, 25 + t), (0.06, length, 0.08), graphite)
    for i in range(8):
        circle((25 + 1.7 * i, -21.3 if side < 0 else -10.7, 83.44), 0.57, 0.09, steel)
    for i in range(16):
        z = 112.1 + i * 2.5
        box((108.42, side * 11.6, z), (0.35, 1.54, 1.68), steel, True)
        box((108.68, side * 11.6, z), (0.25, 0.62, 0.62), gold, True)
    for i in range(12):
        box((-96 + i * 1.65, -27 + side * 6.5, 75.18), (0.75, 0.76, 2.1), gold, True)
for x in [-4, 4, 14]:
    box((x, 0, 74.76), (5.1, 5.1, 1), black)
    for side in (-1, 1):
        for k in range(8):
            box((x - 2.17 + 0.62 * k, side * 2.8, 74.53), (0.29, 1, 0.39), steel)
label("ESP32-S3", (-18, 1.8, 77.68), 2.2, black)
label("1U   N16R8", (-18, -2, 77.68), 1.36, black)
label("T I T A N    /    V 2", (-9, -32, 61.66), 3)
label("CONTROL    D", (-9, 32, 61.66), 2.1)
label("T I T A N     /     0 2", (96, -32, 76.05), 2.8, omit=True)
label("P E R M I T", (86.5, -18, 62.68), 1.72)
label("74AHCT00", (86.5, 0, 67.52), 1.78, ink, (0, 0, 90))
# Proposed laser-printed identification. Do not imply supplier certification marks.
foil = mat("#d4d4c8", 0.27, 0.38, "polymer")
circle((-84, 15.75, 86.875), 10.48, 0.10, foil, True)
circle((-84, 15.75, 86.93), 9.95, 0.02, graphite, True)
for line, dy, size in [
    ("DC BRUSHLESS", 4.96, 1.13),
    ("CBM-5015BF", 1.88, 1.86),
    ("045-348-20", -0.42, 1.67),
    ("5 V   0.21 A   FG", -3.4, 1.05),
    ("BALL BEARING", -5.73, 0.85),
]:
    label(line, (-84, 15.75 - dy, 86.97), size, foil, (0, 0, 180), True)
for y in (-3.9, 2.1):
    box((-84, 15.75 + y, 86.953), (13.7, 0.11, 0.014), foil, True)
label("HM-10", (-91, -27, 76.26), 1.8, omit=True)
label("GY-271", (31, -18, 83.46), 1.35)
box((31, -14.6, 83.8), (3.1, 3.1, 0.8), black)
box((108.5, 0, 118), (0.54, 16, 10), steel, True)
box((108.6, 0, 136.7), (0.72, 13, 13), black, True)
circle((118.95, 0, 136.7), 5.84, 0.75, black, True, True)
circle((119.38, 0, 136.7), 4.8, 0.19, graphite, True, True)
circle((119.53, 0, 136.7), 4.3, 0.21, black, True, True)
glass = circle((119.73, 0, 136.7), 3.62, 0.40, mat("#0a192f", 0.63, 0.095), True, True)
label("OV2640", (108.35, 0, 146), 1.8, ink, (90, 0, 90), True)
# Representative package markings, solder joints, terminal shrouds, and plated lands.
# Opening the cassette exposes wired modules and the power star.
for cy in (-22.5, 0, 22.5):
    motor = cy == 0
    edge = -98 + (8.89 if motor else 10.16)
    x = edge - 1.27
    for i, legend in enumerate(("EN", "IN", "–", "–", "OUT")):
        y = cy - 3.175 + i * 2.54
        if not i:
            circle((x, y, 54.596), 0.91, 0.015, gold)
            circle((x, y, 54.607), 0.51, 0.010, black)
        label(legend, (x - 1.94, y, 54.608), 0.61, ink, (0, 0, 90))
    for u, v in [(5.209 if motor else 4.191, 8.382 if motor else 8.763), (13.716, 7.112)]:
        a, b = edge - v, cy + u - 8.89
        circle((a, b, 60.692), 3.11, 0.03, mat("#bec0be", 0.75, 0.34, "metal"))
        # Generic stamped vents and polarity band. No inferred component values.
        for ang in (-42, 42):
            box((a, b, 60.72), (4.25, 0.085, 0.016), graphite, rot=(0, 0, ang))
        box((a + 2.29, b, 60.726), (0.49, 3.4, 0.023), graphite)
    label(
        "VM   3V3" if motor else ("LOGIC   5V" if cy < 0 else "SERVO   5V"),
        (-85.8, cy, 49.022),
        1.78,
        graphite,
        (0, 0, 90),
    )
    for k in range(4):
        y = cy - 0.635 + k * 2.54
        box((x, y, 57.156), (0.88, 0.88, 0.07), steel)
for x in (() if registered else (-65,)):
    box((x, 22, 56.58), (5, 4, 1.16), black)
    box((x - 6, 22, 56.5), (3.3, 5, 1), steel)
    label("R010", (x - 6, 22, 57.06), 0.89, black, (0, 0, 90))
    label("INA226", (x, 17.4, 56.09), 1.72)
    for j in range(6):
        circle((x - 7.5 + j * 2.54, 27.8, 56.09), 0.86, 0.18, steel)
for k in range(7):
    for side in (-1, 1):
        box((86.5 + 3.68 * side, (k - 3) * 2.54, 64.3), (0.86, 0.6, 0.27), steel)
for x, y in ((-19, 27), (25, -27), (0, -27), (19, -27), (16, 27), (25, 27), (21, 27), (-12, 27)):
    box((x, y, 73), (2.5, 2.49, 5.8), black)
    box((x, y, 75.7), (1.16, 1.16, 1.3), graphite)
for s in (-1, 1):
    x = 83
    y = 14 * s
    circle((x, y, 58.98), 3.69, 0.06, graphite)
    circle((x, y, 59.01), 3.32, 0.05, steel)
    for turn in (-45, 45):
        box((x, y, 59.04), (5.6, 0.11, 0.015), graphite, rot=(0, 0, turn))
    box((21.7, 5.35 * s, 75.12), (4.0, 3.4, 1.74), steel)
    circle((21.7, 5.35 * s, 76.2), 1.12, 0.55, black)
    label("BOOT" if s < 0 else "RST", (17.9, 5.35 * s, 74.34), 1.02)
circle((-26.24, 0, 77.91), 1.16, 0.52, gold)
circle((-26.24, 0, 78.19), 0.65, 0.07, black)
circle((-26.24, 0, 78.25), 0.24, 0.13, gold)
circle((-26.24, 0, 79.04), 1.345, 1.97, gold, True)
box((-28.4, 0, 79.3), (2.65, 1.95, 2.05), steel, True)
circle((-119, -6, 64.18), 1.65, 5.6, steel, True)
for x in (-119,):
    for i in range(9):
        circle((x, -6, 76 + i), 4.92, 0.24, graphite, True)
for x, y, z in ((65, 0, 70), (65, 22, 70), (65, -22, 70)):
    box((x, y, z), (6.6, 2.2, 4.2), black, True)
for i in range(2):
    circle((-69.5 + i * 7, -20, 50), 1.64, 1.44, steel, front=True)
for i in range(8):
    box((108.85, -6 + 1.6 * i, 126), (0.79, 0.87, 1.8), steel, True)
    box((108.94, -6 + 1.6 * i, 126), (0.77, 0.87, 1.12), black, True)
box((108.8, 0, 130.5), (0.95, 12, 1.86), black, True)
box((108.99, -7.72, 145.2), (1.46, 3.23, 3.23), ink, True)
box((109.81, -7.72, 145.2), (0.22, 2.2, 2.2), mat("#ffdd9b"), True)
box((108.91, 0, 119.2), (0.61, 10.62, 6.46), graphite, True)
label("microSD", (109.25, 0, 119.2), 1.87, ink, (90, 0, 90), True)
label("ESP32-CAM", (108.31, 0, 113.4), 1.62, ink, (90, 0, 90), True)
# Use the same ordered, terminal-resolved conductors as the interactive lab.
harness_source = (ROOT / "results/harness.json").read_bytes()
harness = json.loads(harness_source)
addon_meta['harness_sha256'] = hashlib.sha256(harness_source).hexdigest()
for block in harness['parts']:
    if mounted and block["name"].startswith(("MASTER ","CUT ")):
        continue
    trace = block['name'].startswith("Strip ")
    finish = mat(block["color"], .78 if trace else .06, .32, "metal" if trace else "epoxy")
    obj = box(block['at'], tuple(block['size']), finish)
    obj.name = block['name']
    bevel = obj.modifiers.new(name="Edge breaks", type="BEVEL")
    bevel.width = (.01 if trace else .25) * S
    bevel.segments = 3
for name,y in (("MASTER",-20),("ACT",20)):
    if guarded:
        label("CUT" if y>0 else "MAIN",(-222.11,y,84.4),2.35,ink,(90,0,-90))
    elif mounted:
        label("CUT" if y>0 else "MAIN",(-205.14,y,82),3.7,ink,(90,0,-90))
    else:
        label(name, (-156,y,68.52), 2.5, ink)
for name,p in harness["terminals"].items():
    x,y,z = p['point']
    if p['origin'] == 'bus':
        circle((x,y,z+.025),1.19,.05,gold)
        circle((x,y,z+.19),.79,.31,steel)
    if p['origin'] in ('Pololu','permit','carrier','2130','815'):
        circle((x,y,z+.02),.54,.36,steel)
for sign in [-1,1]:
    for x in [71.35,73.89]:
        circle((x,14*sign-5.08,49.7),.36,2.28,steel)
    for i in (-1,1):
        circle((83,14*sign+i*1.75,59.35),.29,.70,steel)
    for i in (-1,1):
        x=66.27+i*2.22
        box((x,14*sign+5.08,53),(.35,1.52,1.52),steel)
    label("182",(66.27,14*sign+5.08,53.84),.82,black)
for a,b,z in [(-66,22,56),(-6,1,50),(91,1,49)]:
    if registered and a==-66: continue
    box((a,b,z+.35),(4.4,4.4,.7),black)
    for side in (-1,1):
        for i in range(5):
            box((a+side*2.42,b+(i-2)*.78,z+.19),(.8,.39,.38),steel)
if registered:
    label("INA260",(-68,20,55.183),.74)
else:
    box((-60,21,56.7),(4.4,2.6,1.4),graphite)
    label("R010",(-60,21,57.42),.96,ink)
    label("INA226",(-65,15.6,56.06),1.2)
label("74AHCT125",(2,19,53.23),1.6)
for x,y,t in [(-105,-20,'5V   LOG'),(-105,2,'3V3   VM'),(-105,24,'5V   AUX')]:
    box((-113,y,53.1),(5.6,14,.14),graphite)
    label(t,(-113,y,53.19),1.65,ink,(0,0,90))
def cable(name,points,radius,finish,omit):
    crv=bpy.data.curves.new(name, "CURVE")
    crv.dimensions="3D"
    crv.bevel_depth=radius*S
    crv.bevel_resolution=4
    crv.use_fill_caps=True
    line=crv.splines.new("POLY")
    line.points.add(len(points)-1)
    for v,p in zip(line.points,points):
        v.co=(*mm(p),1)
    setup(name,crv,finish,(0,0,0),omit=omit)


for w in harness["wires"]:
    p=w["points"]
    hide=w["group"] in ("tools","camera","cooling","radio") or w["start"].startswith("BLE.")
    if w['start'].startswith(('MASTER.','CUT.')) or w['end'].startswith('MASTER.'):
        plug = p[:2] if w['start'].startswith(('MASTER.','CUT.')) else p[-2:]
        cable('Spade boot',plug,1.72,graphite,hide)
    if w["name"]!="RF":
        if w["awg"]==20:
            for i,k in [(0,'start'),(-1,'end')]:
                x,y,z=p[i]
                if w[k].startswith(('MASTER.','CUT.')): continue
                if registered and w[k].startswith("INA."): continue
                # Solder meniscus around the stripped tail, ferrule colour at the exit.
                circle((x,y,z+.1),.64,.28,steel)
                if w[k][:2] in ('S.','M.','L.'):
                    colour={'M':'#bb8722','L':'#4479a5','S':'#923234'}[w[k][0]]
                    a,b,c=p[1]
                    cable('Sleeve marker',[(a+.15,b,c),(a+.88,b,c)],.81,mat(colour,.01,.5,'rubber'),hide)
        for end in (p[:2],p[-2:]):
            cable(w['name']+" bare",end,w['core'],steel,hide)
        p=p[1:-1]
    if w['start'].startswith(('CR.','CL.')):
        cable(w['name'],p,.25,steel,hide)
    else:
        cable(w['name'],p,w['width'],mat(w['color'],.018,.46,'rubber'),hide)
for side,sign in (("R",-1),("L",1)):
    for suffix,x in [("SLP",64.22),("SG",68.32)]:
        a,b,z=harness["terminals"]["DRV"+side+"."+suffix]["point"]
        cable("Bias lead",[(a,b,z),(a,b,52.4),(a+(x-a)*.16,b,53),(x,b,53)],.19,steel,False)
cable("OE bias lead",[(55,26,63),(55,26.2,62),(57.065,29.21,62),(57.065,29.21,59.57)],.19,steel,False)


def turned(name, center, rotation, profile, materials):
    # Turn the surface of revolution, retaining material breaks between bands.
    angles = np.arange(64) * math.tau / 64
    mesh = bpy.data.meshes.new(name)
    vertices = [mm((r * math.cos(t), r * math.sin(t), z)) for z, r in profile for t in angles]
    faces = [
        (k * 64 + j, k * 64 + (j + 1) % 64, (k + 1) * 64 + (j + 1) % 64, (k + 1) * 64 + j)
        for k in range(len(profile) - 1)
        for j in range(64)
    ]
    mesh.from_pydata(vertices, [], faces)
    palette = list(dict.fromkeys(materials))
    for m in palette:
        mesh.materials.append(m)
    for face in mesh.polygons:
        face.material_index = palette.index(materials[face.index // 64])
        face.use_smooth = True
    mesh.update()
    return setup(name, mesh, palette[0], center, rotation)


before = set(scene.objects)
# Populate the macro directly from the KiCad placement and silkscreen.
import csv, re

with (ROOT / "electronics/encoder/placement.csv").open() as src:
    pads = list(csv.DictReader(src))
for row in pads:
    ref = row["reference"]
    y, z = float(row["x_mm"]), 18.8 - float(row["y_down_mm"])
    if ref == "U1":
        continue
    r = 0.96 if ref.startswith(("Q", "J")) else 0.79
    circle((44.71, y, z), r, 0.025, gold, front=True)
    # Indicative concave solder wetting. The drill and land are from the board.
    lead = 0.30 if ref.startswith(("J", "Q")) else 0.225
    joint = [
        (0.018, 0.85 * r),
        (0.062, 0.83 * r),
        (0.081, 0.65 * r),
        (0.134, lead + 0.102),
        (0.22, lead + 0.027),
        (0.32, lead - 0.008),
    ]
    turned("Fillet", (44.70, y, z), (0, 90, 0), joint, [mat("#b9b8b3", 0.90, 0.235, "metal")] * 5)
    if ref[0] == "J":
        circle((44.85, y, z), 0.32, 0.22, steel, front=True)
    if ref[0] == "R" and row["pin"] == "1":
        colours = (
            ("#d8402b", "#19181d", "#19181d", "#d8402b", "#683521")
            if row["value"] == "20k"
            else ("#653424", "#171618", "#19181d", "#19181d", "#683521")
        )
        other = next(p for p in pads if p["reference"] == ref and p["pin"] == "2")
        mid = (y + float(other["x_mm"])) / 2
        coating = mat("#327594", 0.03, 0.31, "epoxy")
        profile = [
            (-1.7, 0.218),
            (-1.695, 0.54),
            (-1.65, 0.79),
            (-1.57, 0.912),
            (-1.45, 0.95),
            (-1.31, 0.95),
            (-1.07, 0.945),
            (-0.915, 0.919),
            (-0.82, 0.90),
            (-0.58, 0.887),
            (-0.33, 0.881),
            (-0.09, 0.881),
            (0.16, 0.881),
            (0.40, 0.884),
            (0.82, 0.9),
            (1.02, 0.942),
            (1.26, 0.95),
            (1.45, 0.95),
            (1.57, 0.912),
            (1.65, 0.79),
            (1.695, 0.54),
            (1.7, 0.218),
        ]
        materials = [coating] * (len(profile) - 1)
        for i, color in zip((5, 8, 10, 12, 15), colours):
            materials[i] = mat(color, 0.03, 0.34, "epoxy")
        turned(row["value"], (46.15, mid, z), (-90, 0, 0), profile, materials)
mask = mat("#116657", 0.17, 0.33, "epoxy")
tracks = (ROOT / "electronics/encoder/Encoder.kicad_pcb").read_text()
for ya, za, yb, zb, w in re.findall(
    r'\(segment\(start ([\d.]+) ([\d.]+)\)\(end ([\d.]+) ([\d.]+)\)\(width ([\d.]+)\)\(layer "F.Cu"',
    tracks,
):
    ya, za, yb, zb = float(ya) - 120, 108.8 - float(za), float(yb) - 120, 108.8 - float(zb)
    box(
        (44.704, (ya + yb) / 2, (za + zb) / 2),
        (0.013, math.hypot(yb - ya, zb - za) + 0.05, float(w)),
        mask,
        rot=(math.degrees(math.atan2(zb - za, yb - ya)), 0, 0),
    )
label("104K", (52.08, 0, 29.7), 0.95, mat("#573915"), (90, 0, 90))
for txt, y, d in re.findall(
    r'\(gr_text "([^"]+)" \(at ([\d.]+) ([\d.]+)\)',
    (ROOT / "electronics/encoder/Encoder.kicad_pcb").read_text(),
):
    label(txt, (44.74, float(y) - 120, 108.8 - float(d)), 1.08, ink, (90, 0, 90))
circle((45.96, -0.49, 26.29), 0.105, 0.014, mat("#848481"), front=True)
for y in (-7.2, 7.2):
    for d in (-1, 1):
        box(
            (52.1, y + d * 2.65, 15.15),
            (4.4, 0.05, 0.47 if d > 0 else 0.76),
            mat("#241c34", 0.21, 0.15),
        )
axle_objects.update(set(scene.objects) - before)
box((0, 0, -19.85), (12000, 12000, 10), mat("#30363e", 0.12, 0.57, "floor"))


def point(o, dest):
    o.rotation_euler = (mm(dest) - o.location).to_track_quat("-Z", "Y").to_euler()


def softbox(pos, target, width, height, power, color):
    lamp = bpy.data.lights.new("Softbox", "AREA")
    lamp.shape = "RECTANGLE"
    lamp.size = width * S
    lamp.size_y = height * S
    lamp.energy = power
    lamp.color = color
    o = bpy.data.objects.new("Softbox", lamp)
    scene.collection.objects.link(o)
    o.location = mm(pos)
    point(o, target)
    return o


softbox((120, -330, 440), (35, 0, 0), 520, 240, 34500, (1, 0.91, 0.82))
softbox((-170, 250, 260), (-65, 0, 50), 450, 65, 22800, (0.8, 0.89, 1))
softbox((450, 120, 116), (98, 0, 80), 190, 290, 14200, (1, 0.87, 0.71))
softbox((-380, -120, 160), (-65, 0, 50), 120, 250, 15000, (0.66, 0.79, 1))
cam = bpy.data.cameras.new("Studio")
scene.camera = bpy.data.objects.new("Studio", cam)
scene.collection.objects.link(scene.camera)
cam.clip_end = 3000
shots = {
    "hero": ((425, -709, 347), (14, 0, 68), 70),
    "seated": ((425, -709, 347), (14, 0, 68), 70),
    "board": ((44, -229, 605), (-12, 0, 55), 64),
    "power": ((-12, -75, 302), (-87, 0, 55), 71),
    "cooling": ((-151, 168, 268), (-85, 16, 77), 56),
    "hub": ((89, -204, 45), (60.4, -73, 15.15), 109),
    "drive": ((156, -296, 100), (61, -55, 19), 91),
    "encoder": ((138, -57, 53), (50.5, 0, 17.8), 56),
    "gauge": ((85, -3, 128), (55.5, 0, 19), 85),
    "interface": ((124, -321, 141), (0, 0, 12), 78),
    "retainer": ((92, -202, 66), (46, 0, 0), 87),
    "spring": ((91, -42, 14), (78, 0, 0), 94),
}
if registered:
    shots = {"registered":shots["hero"],"monitor":((-50,-25,121),(-65,22,54),82),
             "wheelN":((146,-194,59),(60.4,-64,15.15),79),
             "boardN":shots["board"],"powerN":shots["power"],"driveN":shots["drive"],
             "registerN":((2,-73,8),(0,1,-.6),76),
             "journalN":((9,-87,6),(0,1,0),75),
             "bearingO":((6,-86,7),(0,1,0),75)}
    if rolling:
        shots = {new:shots[old] for new,old in (("integrated","registered"),("wheelO","wheelN"),("driveO","driveN"),
                  ("monitorO","monitor"),("boardO","boardN"),("powerO","powerN"))}
if mounted:
    shots={"rearO":((-422,-270,198),(-166,0,60),72),
           "mountedO":((-598,-746,453),(-24,0,65),77)}
if guarded:
    shots={"guardAE":((-422,-270,198),(-166,0,60),72),
           "sideAE":((-296,-367,141),(-164,0,49),82),
           "robotAE":((-598,-746,453),(-24,0,65),77)}
axle_light = False
extra_box = None
for key, (position, target, lens) in shots.items():
    if key=="seated" and "seated" not in args: continue
    if args and key not in args:
        continue
    for obj in board_omit:
        obj.hide_render = key in ("board", "power","monitor","boardN","powerN","boardO","powerO","monitorO") and not obj.name.startswith("ACM column")
    for obj in scene.objects:
        if obj.type == "CURVE" and obj not in board_omit:
            obj.hide_render = False
    if key in ("encoder", "gauge"):
        if not axle_light:
            axle_box = softbox((145, -15, 45), (50, 0, 16), 55, 82, 850, (0.85, 0.94, 1))
            axle_light = True
        for obj in scene.objects:
            if obj.type in ("MESH", "FONT", "CURVE"):
                obj.hide_render = (
                    obj not in axle_objects and abs(obj.location.z + 19.85 * S) > 0.001
                )
    meta = {}
    if key == "gauge":
        for obj in dry_motors:
            obj.hide_render = False
        for obj in axle_objects:
            if obj.name.startswith(("Encoder 3", "Encoder 4")):
                obj.hide_render = True
        tool = json.loads((ROOT / "results/gauge.json").read_text())["mesh"]
        meta["tool_sha256"] = hashlib.sha256(json.dumps(tool, sort_keys=True).encode()).hexdigest()
        mesh = bpy.data.meshes.new("D054")
        mesh.from_pydata([mm(v) for v in tool["vertices"]], [], tool["triangles"])
        mesh.update()
        setup("Gauge", mesh, mat("#bcc3c7", 0.85, 0.32, "metal"), (0, 0, 0))
        label("D054", (56.60, 0, 19.654), 1.08, mat("#40444a", 0.68, 0.39), (0, 0, 90))
    if key == "interface":
        if axle_light:
            axle_box.hide_render = True
        extra_box = softbox((-42, -197, 46), (-36, 0, 15), 95, 52, 4700, (0.9, 0.94, 1))
        # Outboard FR and inboard FL. The disengaged keyed adapter is shown
        # on the shaft centreline, 36 mm back from the seated position.
        for obj in scene.objects:
            if obj.type in ("MESH", "FONT", "CURVE"):
                obj.hide_render = obj not in wheel_parts and abs(obj.location.z + 19.85 * S) > 0.001
        for obj, station in wheel_parts.items():
            front = station == "FR"
            delta = 36 if front else -36
            obj.location += mm((delta - 60.4, 62 if front else -62, 0))
            if not front and obj.name.startswith(("Axle cap","Axle drawbar","Axle lock")):
                obj.hide_render=True
            if obj.name.startswith("Axle sleeve") and not front:
                obj.location += mm((0, -36, 0))
    if key in ("retainer","spring"):
        for box_light in [extra_box, axle_box if axle_light else None]:
            if box_light: box_light.hide_render=True
        for obj in scene.objects:
            if obj.type in ("MESH","FONT","CURVE"):
                obj.hide_render = abs(obj.location.z+19.85*S)>.001
        section=(ROOT/(".cache/spring-section.json" if key=="spring" else ".cache/section.json")).read_bytes()
        check="spring-cad" if key=="spring" else "axle-stops"
        meta["section_sha256"]=hashlib.sha256(section).hexdigest()
        assert meta["section_sha256"]==json.loads((ROOT/f"results/{check}.json").read_text())["section_sha256"]
        if key=="spring":
            softbox((79,-20,10),(79,0,0),15,3,70,(.92,.95,1))
        else:
            softbox((62,-128,26),(43,0,0),110,24,2750,(.9,.93,1))
        for part,solid in json.loads(section).items():
            mesh=bpy.data.meshes.new(part)
            mesh.from_pydata([mm(v) for v in solid["v"]],[],solid["f"])
            mesh.update()
            mesh.shade_smooth()
            mesh.set_sharp_from_angle(angle=math.radians(29))
            finish={
              "Axle spring":mat("#545e71",.88,.22,"metal"),
              "Axle cup":mat("#b2bccc",.8,.30,"metal"),
              "Axle long drawbar":mat("#c2ccda",.93,.23,"metal"),
              "Axle drawbar":mat("#c2ccda",.93,.23,"metal"),
              "Axle cushion":mat("#d68629",.04,.49,"polymer"), "Axle cap":steel, "Axle sleeve":mat("#959fab",.73,.35,"metal"),
              "Axle locknut":steel, "Axle lock ring":mat("#245b83",.13,.45,"polymer"),
              "Shaft":mat("#f4f0da",.02,.34,"polymer"),
              "Shutter":mat("#2b3035",.16,.39,"polymer"),
              "Wheel screws":steel, "Receivers":mat("#303238",.03,.27,"mould"),
              "Face":mat("#f5f4ef",.08,.21,"mould"),
              "Rim":mat("#28282d",.035,.29,"mould"),
              "Hub":mat("#303238",.03,.27,"mould"),
            }[part]
            setup(part,mesh,finish,(0,0,0))
    if key in ("registerN","journalN","bearingO"):
        for obj in scene.objects:
            if obj.type in ("MESH","FONT","CURVE"):
                obj.hide_render = abs(obj.location.z+19.85*S)>.001
        if extra_box: extra_box.hide_render=True
        extra_box = softbox((4,-42,18),(0,0,0),24,7,215,(.87,.95,1))
        section=(ROOT/".cache"/(key+".json")).read_bytes()
        meta["section_sha256"]=hashlib.sha256(section).hexdigest()
        assert meta["section_sha256"]==json.loads((ROOT/("results/rolling-sections.json" if key=="bearingO" else "results/keyed-sections.json")).read_text())["sections"][key]
        for part,solid in json.loads(section).items():
            mesh=bpy.data.meshes.new(part)
            mesh.from_pydata([mm(v) for v in solid["v"]],[],solid["f"])
            mesh.update()
            mesh.shade_smooth()
            mesh.set_sharp_from_angle(angle=math.radians(29))
            finish={"N01":mat("#1f8a94",.05,.33,"mould"),
                    "N02":mat("#38455a",.05,.33,"mould"),
                    "L08":steel,"N03":steel,"L07":tire,
                    "O01":mat("#1f8a94",.05,.33,"mould"),"O02":mat("#38455a",.05,.33,"mould"),
                    "O03":steel,"O04":mat("#81b7da",.62,.32),"O05":tire,
                    "B74":mat("#e4a350",.57,.3)}[part[:3]]
            setup(part,mesh,finish,(0,0,0))
    scene.camera.location = mm(position)
    cam.lens = lens
    point(scene.camera, target)
    scene.render.filepath = str(out / (key + ".png"))
    bpy.ops.render.render(write_still=True)
    (out / (key + ".json")).write_text(
        json.dumps(
            dict(
                assembly_sha256=base_digest,
                **addon_meta,
                parts=len(parts),
                **meta,
                lens=lens,
                position=position,
                target=target,
                blender=bpy.app.version_string,
                samples=scene.cycles.samples,
            ),
            indent=2,
        )
        + "\n"
    )
