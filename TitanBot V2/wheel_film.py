"""Render the CAD assembly at 30 fps. Use --proof for six representative frames."""

import sys
import math
from pathlib import Path
import subprocess
import json
import hashlib
import numpy as np
import vtk
from vtk.util.numpy_support import numpy_to_vtk, numpy_to_vtkIdTypeArray, vtk_to_numpy
from PIL import Image, ImageDraw, ImageFont
from wheel_access import shaft, tooling
import mecanum as g
import mecanum_cad as m
import retainer as h
import spring_cad as sc
from mecanum_cad import tube
from wheel_process import access, roll, slug
from axle_cad import disk
from design import ROOT, MOTOR_Y

W, H, FPS, END = 1600, 900, 30, 52
DEST = ROOT / "renders" / "wheel-assembly.mp4"
CUES = [
    (
        0,
        "Wheel assembly",
        "Front left   /   Rear right",
        "60 mm     •     Nine rollers     •     Left-hand example",
    ),
    (
        3,
        "Join the rim halves",
        "Seat the two faces on the split plane.",
        "K03 inner     +     L04 drilled outer",
    ),
    (
        6,
        "Engage the five screws",
        "Start by hand. Tighten in a star pattern.",
        "M2 × 0.4     •     13 turns     •     Cross driver",
    ),
    (
        13,
        "Load the first roller",
        "Feed radially between the two ears.",
        "27.8 mm barrel     •     0.20 mm end gap per side",
    ),
    (
        16,
        "Insert the axle pin",
        "Push along the 45° bore. Centre the pin.",
        "Ø1.80 mm pin     •     Ø1.84 mm finished seat",
    ),
    (
        19,
        "Close the access hole",
        "Bond the plug flush. Keep the bearing dry.",
        "Ø1.78 × 0.80 mm     •     Retention needs testing",
    ),
    (
        22,
        "Index the wheel",
        "Repeat the same three moves at each station.",
        "Eight more rollers     •     40° per station",
    ),
    (
        31,
        "Fit the turbine insert",
        "Locate on the central land. Hold until captured.",
        "K01     •     White PA12     •     Ø29.60 mm",
    ),
    (
        34,
        "Start on the bench",
        "Fit the shutter, then pass the drawbar through.",
        "Removed rotor     •     Ø2.00 mm through bore",
    ),
    (
        38,
        "Key the drive sleeve",
        "Slide onto the flats. Fit the cushion over the key.",
        "D061     +     D062     •     Free thickness 2.00 mm",
    ),
    (
        41,
        "Mount the wheel",
        "Align the hex and slide up to the cushion.",
        "6.71 mm male     •     6.90 mm socket",
    ),
    (
        44,
        "Capture the face",
        "Fit the cap, spring and measured guide cup.",
        "D057     •     D-111     •     D059 or short D063",
    ),
    (
        47,
        "Set the spring load",
        "Hold the drawbar. Advance a fresh locknut.",
        "M1.6 × 0.35     •     Gauge load and remaining travel",
    ),
    (
        50,
        "Verify free rotation",
        "Check all nine rollers and measure runout.",
        "Prototype study     •     Bench validation required",
    ),
]


def rgb(s):
    return tuple(int(s[i : i + 2], 16) / 255 for i in (0, 2, 4))


def ramp(t, a, b):
    f = max(0.0, min(1.0, (t - a) / (b - a)))
    return f * f * (3 - 2 * f)


def rot(angle):
    a = math.radians(angle)
    return np.array([[math.cos(a), -math.sin(a), 0], [math.sin(a), math.cos(a), 0], [0, 0, 1.0]])


def poly(shape):
    points, tri = shape.tessellate(0.014, 0.125)
    xyz = np.array([p.toTuple() for p in points], dtype="f")
    cells = vtk.vtkCellArray()
    cells.SetData(3, numpy_to_vtkIdTypeArray(np.array(tri, dtype=np.int64).ravel(), deep=True))
    p = vtk.vtkPoints()
    p.SetData(numpy_to_vtk(xyz, deep=True))
    raw = vtk.vtkPolyData()
    raw.SetPoints(p)
    raw.SetPolys(cells)
    normals = vtk.vtkPolyDataNormals()
    normals.SetInputData(raw)
    normals.SetFeatureAngle(32)
    normals.ConsistencyOff()
    normals.Update()
    mapper = vtk.vtkPolyDataMapper()
    mapper.SetInputData(normals.GetOutput())
    return mapper


def font(size, bold=False):
    for path in (
        [
            Path("C:/Windows/Fonts/segoeuib.ttf"),
            Path("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"),
        ]
        if bold
        else [
            Path("C:/Windows/Fonts/segoeui.ttf"),
            Path("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"),
        ]
    ):
        if path.exists():
            return ImageFont.truetype(str(path), size)
    raise RuntimeError("Install Segoe UI or DejaVu Sans for film titles")


def film():
    ren = vtk.vtkRenderer()
    window = vtk.vtkRenderWindow()
    window.SetOffScreenRendering(1)
    window.SetMultiSamples(4)
    window.SetSize(W, H)
    window.AddRenderer(ren)
    ren.GradientBackgroundOn()
    ren.SetBackground(*rgb("101925"))
    ren.SetBackground2(*rgb("394e64"))
    camera = ren.GetActiveCamera()
    camera.ParallelProjectionOn()
    for point, tint, k in [
        ((-0.5, 0.8, 1), "fff2de", 1.03),
        ((0.9, 0.3, 0.6), "c2ddff", 0.74),
        ((-0.4, 0.4, -1), "aacffd", 1.55),
        ((0.3, -1, -0.2), "acc4e5", 0.45),
    ]:
        light = vtk.vtkLight()
        light.SetLightTypeToCameraLight()
        light.SetPosition(*point)
        light.SetFocalPoint(0, 0, 0)
        light.SetColor(*rgb(tint))
        light.SetIntensity(k)
        ren.AddLight(light)
    cache = {}
    actors = {}

    def add(name, shape, color, shine=0.3, gloss=45):
        if shape not in cache:
            cache[shape] = poly(shape)
        actor = vtk.vtkActor()
        actor.SetMapper(cache[shape])
        p = actor.GetProperty()
        p.SetColor(*rgb(color))
        p.SetAmbient(0.19)
        p.SetDiffuse(0.72)
        p.SetSpecular(shine)
        p.SetSpecularPower(gloss)
        p.SetInterpolationToPhong()
        ren.AddActor(actor)
        actors[name] = actor

    mtl = "b6c8d9"
    gold = "efac52"
    graphite = "354252"
    add("in", m.socket().val(), graphite)
    add("out", m.body().val(), graphite)
    add("face", m.insert().val(), "f2eee4", 0.18, 26)
    # The pocket floors are a finish, modelled as an independent colour on
    # the coplanar facets of the exact insert.
    face = actors["face"].GetMapper().GetInput()
    pts = vtk_to_numpy(face.GetPoints().GetData())
    tri = vtk_to_numpy(face.GetPolys().GetConnectivityArray()).reshape(-1, 3)
    color = np.full((len(tri), 3), [242, 238, 228], np.uint8)
    color[(abs(pts[tri, 2] - 10.4) < 0.0001).all(axis=1)] = [33, 40, 52]
    face.GetCellData().SetScalars(numpy_to_vtk(color, deep=True))
    shapes = [m.seat(-1, -1).val(), access(-1), roll(m.barrel(), -1), roll(m.pin(), -1), slug(-1)]
    for i in range(9):
        for tag, s, c, k in zip(
            ["ear", "lug", "tread", "pin", "plug"],
            shapes,
            [graphite, graphite, "151d28", mtl, gold],
            [0.23, 0.23, 0.15, 0.73, 0.32],
        ):
            add(tag + str(i), s, c, k)
    for i in range(5):
        add("boss" + str(i), m.receiver().val(), graphite)
        add("bolt" + str(i), m.screw().val(), mtl, 0.62)
    add("bit", tooling().val(), gold, 0.47)
    add("rotor", shaft(), mtl, 0.46)
    add("disk", disk().val(), "2f3a47")
    add("sleeve", h.sleeve(sc.RECESS).val(), mtl, 0.6)
    add("pad", sc.cushion(False).val(), gold)
    add("bar", h.tie(sc.EXTEND).val(), mtl, 0.57)
    add("cap", h.cap().val(), "b7c4ce", 0.53)
    add("coil", sc.coil(5.5).val(), "a9b9c9", 0.75)
    add("cup", sc.cup().val(), "8da3b7", 0.59)
    add("nut", h.locknut()[0].val(), mtl, 0.6)
    add("nylon", h.locknut()[1].val(), "2961aa", 0.3)
    socket = tube(2.50, 0.05, 17, 1.1).cut(m.hexagon(2.78, 0, 2.5))
    hold = tube(4.3, -16, -0.1).cut(m.hexagon(5.60, -2.1, 0.1))
    add("socket", socket.val(), gold, 0.46)
    add("hold", hold.val(), gold, 0.46)
    read = vtk.vtkWindowToImageFilter()
    read.SetInput(window)
    read.ReadFrontBufferOff()
    read.ShouldRerenderOff()
    small = font(19, True)
    regular = font(26)
    title = font(44, True)
    label = font(22, True)

    def draw(t):
        step = max(i for i, q in enumerate(CUES) if q[0] <= t)
        for p in actors.values():
            p.VisibilityOff()

        def show(key, pos=(0, 0, 0), angle=0, scale=(1, 1, 1)):
            a = actors[key]
            a.VisibilityOn()
            a.SetPosition(*pos)
            a.SetOrientation(0, 0, angle)
            a.SetScale(*scale)

        overview = t < 3 or t >= 50
        preload = ramp(t, 48.4, 49.75)
        shift = 0.20 * (1 - preload)
        hubZ = 0 if t < 34 else (shift + 32 * (1 - ramp(t, 41, 43.6)))
        index = sum(ramp(t, 22 + j * 1.1, 22.24 + j * 1.1) for j in range(8))
        angle = -40 * index if 22 <= t < 31 else 40 if 31 <= t < 34 else 0
        if t < 3:
            angle = -24 + 8 * t
        if t < 34 or t >= 41:
            out = hubZ + (0 if overview else 26 * (1 - ramp(t, 3.18, 5.72)))
            show("in", (0, 0, hubZ), angle)
            show("out", (0, 0, out), angle)
            for i, (x, y) in enumerate(g.positions()):
                x, y, _ = rot(angle) @ [x, y, 0]
                show("boss" + str(i), (x, y, out), angle)
                start = [6.0, 10.9, 8.9, 11.9, 9.9][i]
                if not overview and t < start:
                    continue
                duration = 2.85 if i == 0 else 0.97
                u = (t - start) / duration
                advance = 1 if overview else ramp(u, 0, 0.38)
                turn = 1 if overview else ramp(u, 0.38, 0.88)
                height = hubZ - 21 * (1 - advance) - 5.2 * (1 - turn)
                phase = angle - 13 * 360 * (1 - turn)
                show("bolt" + str(i), (x, y, height), phase)
                if not overview and 0 <= u < 1:
                    show("bit", (x, y, height - 16 * ramp(u, 0.88, 1)), phase)
            for i in range(9):
                a = angle + i * 40
                show("ear" + str(i), (0, 0, hubZ), a)
                show("lug" + str(i), (0, 0, out), a)
                start = 13 if not i else 22.24 + (i - 1) * 1.1
                if not overview and t < start:
                    continue
                feed = 1 if overview else ramp(t, start, 15.7 if i == 0 else start + 0.34)
                show("tread" + str(i), rot(a) @ [0, 40 * (1 - feed), hubZ], a)
                pin = 16 if not i else start + 0.34
                if overview or t >= pin:
                    s = (
                        0
                        if overview
                        else 46 * (1 - ramp(t, pin, 18.8 if i == 0 else pin + 0.31)) / math.sqrt(2)
                    )
                    show("pin" + str(i), rot(a) @ [-s, 0, hubZ + s], a)
                plug = 19 if not i else start + 0.65
                if overview or t >= plug:
                    s = (
                        0
                        if overview
                        else 11
                        * (1 - ramp(t, plug, 21.4 if i == 0 else plug + 0.18))
                        / math.sqrt(2)
                    )
                    show("plug" + str(i), rot(a) @ [-s, 0, hubZ + s], a)
            if overview or t >= 31:
                show(
                    "face", (0, 0, hubZ + (0 if overview else 26 * (1 - ramp(t, 31, 33.55)))), angle
                )
        if t >= 34:

            def at(name, z, d=0, spin=0):
                show(name, (0, 0, z - MOTOR_Y + d), spin)

            at("rotor", 0)
            at("disk", 7.4, -10 * (1 - ramp(t, 34.15, 35.1)))
            if t >= 35.15:
                at("bar", 7.2, -83 * (1 - ramp(t, 35.15, 37.7)))
            if t >= 38:
                at("sleeve", g.FACE, 20 * (1 - ramp(t, 38, 39.45)))
            if t >= 39.45:
                rel = 20 * (1 - ramp(t, 39.45, 40.9))
                # Axial compression. Installed radial growth lives in the CAD check.
                show(
                    "pad", (0, 0, h.STOP - sc.RECESS - MOTOR_Y + rel), 0, (1, 1, 1 - 0.10 * preload)
                )
            if t >= 44:
                at("cap", h.CAP_FACE, shift + 19 * (1 - ramp(t, 44, 44.95)))
            if t >= 45:
                show(
                    "coil",
                    (0, 0, sc.SEAT - MOTOR_Y + shift + 15 * (1 - ramp(t, 45, 45.9))),
                    0,
                    (1, 1, 1 - preload * 0.7 / 5.5),
                )
            if t >= 46:
                at("cup", sc.NUT, 0.90 * (1 - preload) + 12 * (1 - ramp(t, 46, 46.9)))
            if t >= 47:
                lift = (
                    10 * (1 - ramp(t, 47, 47.72))
                    + 1.9 * (1 - ramp(t, 47.72, 48.4))
                    + 0.9 * (1 - preload)
                )
                phi = 360 * min(2.8, lift) / h.PITCH
                for part in ("nut", "nylon"):
                    at(part, sc.NUT, lift, phi)
                if t < 50:
                    at("socket", sc.NUT, lift + 19 * ramp(t, 49.75, 50), phi)
                    at("hold", h.SHAFT_IN, -14 * ramp(t, 49.75, 50))
        # Orthographic inspection cuts, with each camera referenced to an actual part datum.
        aim, view, radius = [
            ((0, -2.5, 0), (0.47 - 0.11 * t, 0.3, 1), 44),
            ((0, 0, 11), (1, 0.45, 0.55), 47),
            ((0, 0, -5), (0.56, 0.3, -1), 45),
            ((0, 19, 0), (0.5, 0.7, 1), 42),
            ((-8, 24, 5), (0.45, 0.85, 1), 31),
            ((-11, 24.8, 12), (-0.36, 0.44, 1), 11),
            ((0, 1, 0), (-0.48, 0.54, 1), 51),
            ((0, 0, 8), (0.75, 0.38, 1), 44),
            ((0, 0, -48), (1, 0.4, 0.18), 48),
            ((0, 0, -19), (1, 0.3, 0.55), 28),
            ((0, 0, 2), (1, 0.36, 0.20), 58),
            ((0, 0, 18), (1, 0.34, 0.25), 23),
            ((0, 0, 20), (1, 0.22, 0.45), 13),
            ((0, -2.5, 0), (0.55 - 0.18 * (t - 50), 0.3, 1), 44),
        ][step]
        camera.SetFocalPoint(*aim)
        camera.SetPosition(*(np.array(aim) + np.array(view) * 150))
        camera.SetViewUp(0, 1, 0)
        camera.SetParallelScale(radius)
        camera.SetClippingRange(1, 500)
        window.Render()
        read.Modified()
        read.Update()
        frame = vtk_to_numpy(read.GetOutput().GetPointData().GetScalars()).reshape(H, W, 3)
        img = Image.fromarray(frame[::-1].copy())
        canvas = ImageDraw.Draw(img, "RGBA")
        white = "#f4f7fb"
        orange = "#ffba65"
        canvas.rectangle((0, 0, W, 72), fill=(10, 19, 30, 230))
        canvas.text((44, 17), "TITANBOT   /   V2", font=label, fill=white)
        canvas.text(
            (275, 20), "MECHANICAL STUDIES     /     MECANUM WHEEL", font=small, fill="#aabed2"
        )
        canvas.text(
            (W - 43, 19),
            f"L     /     {step + 1:02d}   OF   {len(CUES)}",
            font=small,
            anchor="ra",
            fill=orange,
        )
        canvas.rectangle((0, H - 133, W, H), fill=(10, 19, 30, 245))
        canvas.text((44, H - 128), CUES[step][1], font=title, fill=white)
        canvas.text((44, H - 65), CUES[step][2], font=regular, fill="#cfdae5")
        canvas.text((W - 43, H - 74), CUES[step][3], font=label, anchor="rm", fill=orange)
        canvas.rectangle((0, H - 6, int(t / END * W), H), fill=orange)
        for tm, *_ in CUES:
            canvas.rectangle((int(tm / END * W), H - 12, int(tm / END * W) + 3, H), fill="#8499ae")
        return img

    if "--proof" in sys.argv:
        for t in (1, 4.5, 7.7, 14.8, 17.65, 20.4, 28.55, 32.6, 36.9, 40, 42, 45.8, 48.45, 51):
            thumb = draw(t)
            thumb.thumbnail((640, 360))
            thumb.save(ROOT / ".cache" / f"film{t}.png")
        return
    p = subprocess.Popen(
        [
            "ffmpeg",
            "-y",
            "-loglevel",
            "error",
            "-f",
            "rawvideo",
            "-pix_fmt",
            "rgb24",
            "-s",
            f"{W}x{H}",
            "-r",
            str(FPS),
            "-i",
            "-",
            "-c:v",
            "libx264",
            "-threads",
            "5",
            "-preset",
            "fast",
            "-crf",
            "17",
            "-pix_fmt",
            "yuv420p",
            "-movflags",
            "+faststart",
            "-an",
            str(DEST),
        ],
        stdin=subprocess.PIPE,
    )
    for n in range(END * FPS):
        if n % 90 == 0:
            print("render", n, flush=True)
        p.stdin.write(draw(n / FPS).tobytes())
    p.stdin.close()
    assert p.wait() == 0
    (ROOT / "web" / "wheel-chapters.json").write_text(
        json.dumps(CUES, ensure_ascii=False, indent=2) + "\n", encoding="utf8"
    )
    print(DEST, hashlib.sha256(DEST.read_bytes()).hexdigest(), flush=True)


if __name__ == "__main__":
    film()
