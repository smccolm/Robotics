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
from wheel_access import shaft
import wheel_register as joint
import wheel_motion as motion
import mecanum as g
import mecanum_cad as m
import retainer as h
import spring_cad as sc
from mecanum_cad import tube
from wheel_process import roll
from axle_cad import disk
from design import ROOT, MOTOR_Y

W, H, FPS, END = 1600, 900, motion.FPS, motion.END
ROLLING = "--rolling" in sys.argv
STEM = "rolling" if ROLLING else "wheel"
DEST = ROOT / "renders" / (STEM + "-assembly.mp4")
CUES = [
    (
        0,
        "Wheel assembly",
        "Front left   /   Rear right",
        "60 mm     •     Nine rollers     •     Left-hand example",
    ),
    (
        3,
        "Locate the rim halves",
        "Align the single key. Slide the lip into its recess.",
        "N01 + N02     •     1.10 mm lip     •     0.12 mm radial play",
    ),
    (
        7,
        "Drive the five rim screws",
        "Engage the cross bit and turn in star order.",
        "M2 × 0.40     •     13 turns     •     5.20 mm advance",
    ),
    (
        36,
        "Load the first roller",
        "Feed radially between the two ears.",
        "27.8 mm barrel     •     0.20 mm end gap per side",
    ),
    (
        39,
        "Insert the screw axle",
        "Guide the smooth journal into the blind seat.",
        "N03     •     Ø1.80 journal     •     Ø1.84 mm seat",
    ),
    (
        42,
        "Seat the recessed head",
        "Turn the hex driver until the shoulder seats.",
        "M2.5 × 0.45     •     5 turns     •     1.30 mm key",
    ),
    (
        46,
        "Index the wheel",
        "Withdraw the driver before moving to the next ear.",
        "Eight more rollers     •     40° per station",
    ),
    (
        78,
        "Fit the turbine insert",
        "Locate on the central land. Hold until captured.",
        "K01     •     White PA12     •     Ø29.60 mm",
    ),
    (
        81,
        "Start on the bench",
        "Fit the shutter, then pass the drawbar through.",
        "Removed rotor     •     Ø2.00 mm through bore",
    ),
    (
        85,
        "Key the drive sleeve",
        "Slide onto the flats. Fit the cushion over the key.",
        "D061     +     D062     •     Free thickness 2.00 mm",
    ),
    (
        88,
        "Mount the wheel",
        "Align the hex and slide up to the cushion.",
        "6.71 mm male     •     6.90 mm socket",
    ),
    (
        91,
        "Capture the face",
        "Fit the cap, spring and measured guide cup.",
        "D057     •     D-111     •     D059 or short D063",
    ),
    (
        94,
        "Set the spring load",
        "Hold the drawbar. Advance a fresh locknut.",
        "M1.6 × 0.35     •     Gauge load and remaining travel",
    ),
    (
        97,
        "Verify free rotation",
        "Check all nine rollers and measure runout.",
        "Prototype study     •     Bench validation required",
    ),
]


if ROLLING:
    import rolling_cad as ro

    CUES[0] = (0, "Seat both bearings", "Press on the outer rings with opposed tools.", "MR52ZZ   •   Section view   •   Nominal envelopes")
    CUES[1] = (*CUES[1][:3], "O01 + O02     •     1.10 mm lip     •     0.12 mm radial play")
    CUES[-3] = (*CUES[-3][:3], "D063     •     4.39 mm depth     •     4.80 mm spring length")
    CUES[3] = (*CUES[3][:3], "27.80 mm over bearings     •     0.08 mm per side")
    CUES[4] = (*CUES[4][:3], "O03     •     Ø1.992 journal     •     Ø2.04 mm seat")


def rgb(s):
    return tuple(int(s[i : i + 2], 16) / 255 for i in (0, 2, 4))


def ramp(t, a, b):
    f = max(0.0, min(1.0, (t - a) / (b - a)))
    return f * f * (3 - 2 * f)


def rot(angle):
    a = math.radians(angle)
    return np.array(
        [[math.cos(a), -math.sin(a), 0], [math.sin(a), math.cos(a), 0], [0, 0, 1.0]]
    )


def poly(shape):
    points, tri = shape.tessellate(0.014, 0.125)
    xyz = np.array([p.toTuple() for p in points], dtype="f")
    cells = vtk.vtkCellArray()
    cells.SetData(
        3, numpy_to_vtkIdTypeArray(np.array(tri, dtype=np.int64).ravel(), deep=True)
    )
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
    # Render the two fused STEP solids. The keyed lip belongs to the inner rim.
    import cadquery as cq

    for name, tag, tint in [("in", "N01", "3b5267"), ("out", "N02", "516479")]:
        folder = ro.DEST if ROLLING else joint.FOLDER
        if ROLLING:
            tag = "O" + tag[1:]
        shape = cq.importers.importStep(str(folder / (tag + "-FL-RR.step"))).val()
        add(name, shape, tint)
    add("face", m.insert().val(), "f2eee4", 0.18, 26)
    # The pocket floors are a finish, modelled as an independent colour on
    # the coplanar facets of the exact insert.
    face = actors["face"].GetMapper().GetInput()
    pts = vtk_to_numpy(face.GetPoints().GetData())
    tri = vtk_to_numpy(face.GetPolys().GetConnectivityArray()).reshape(-1, 3)
    color = np.full((len(tri), 3), [242, 238, 228], np.uint8)
    color[(abs(pts[tri, 2] - 10.4) < 0.0001).all(axis=1)] = [33, 40, 52]
    face.GetCellData().SetScalars(numpy_to_vtk(color, deep=True))

    def paint(key, selector, base, accent):
        # Face colours are tied to the tessellated part and rotate with it.
        data = actors[key].GetMapper().GetInput()
        pts = vtk_to_numpy(data.GetPoints().GetData())
        tri = vtk_to_numpy(data.GetPolys().GetConnectivityArray()).reshape(-1, 3)
        color = np.full((len(tri), 3), base, np.uint8)
        color[selector(*pts[tri].mean(axis=1).T)] = accent
        data.GetCellData().SetScalars(numpy_to_vtk(color, deep=True))

    paint(
        "in",
        lambda x, y, z: (z > 0.005) & (np.hypot(x, y) > 16),
        [59, 82, 103],
        [74, 189, 193],
    )
    barrel = roll(ro.boot() if ROLLING else m.barrel(), -1)
    journal = (ro.pin() if ROLLING else joint.axle()).val()
    if ROLLING:
        core = roll(ro.core(), -1)
        rings = roll(ro.bearing().translate((0,0,-ro.B)).union(ro.bearing().translate((0,0,ro.B))), -1)
        clip = cq.Solid.makeBox(7,12,42,(0,-6,-21))
        # Look into a true longitudinal half section. Tools touch only
        # the outside lands of the supplied envelopes.
        for key,part,tint in (("cutCore",ro.core(),"79a9c9"),("cutBoot",ro.boot(),"202e3b")):
            add(key,part.val().intersect(clip),tint)
        for side in (-1,1):
            add("race"+str(side),ro.bearing().val().intersect(clip),gold)
            pusher=ro.pusher()
            if side<0:pusher=pusher.rotate(m.O,m.Y,180)
            add("press"+str(side),pusher.val().intersect(clip),mtl)
    for i in range(9):
        if ROLLING:
            add("core"+str(i),core,"79a9c9")
            add("rings"+str(i),rings,gold)
        add("tread" + str(i), barrel, "151d28", 0.15)
        add("pin" + str(i), journal, mtl, 0.68)
    bolt = m.screw().val()
    for i in range(5):
        add("bolt" + str(i), bolt, mtl, 0.62)
    paint(
        "pin0",
        lambda x, y, z: (z > 16.8) & (x > 0) & (abs(y) < 0.38 * x),
        [182, 200, 217],
        [23, 43, 60],
    )
    paint(
        "bolt0",
        lambda x, y, z: (z < -10.81) & (x > 0) & (abs(y) < 0.33 * x),
        [182, 200, 217],
        [18, 44, 62],
    )
    for name, hexagonal in [("cross", False), ("hex", True)]:
        grip, mark = motion.driver(hexagonal)
        add(name, grip.val(), "e99132", 0.43)
        add(name + "line", mark.val(), "102338", 0.16)
    add("rotor", shaft(), mtl, 0.46)
    add("disk", disk().val(), "2f3a47")
    add("sleeve", h.sleeve(sc.RECESS).val(), mtl, 0.6)
    add("pad", sc.cushion(False).val(), gold)
    add("bar", h.tie(sc.EXTEND).val(), mtl, 0.57)
    add("cap", h.cap().val(), "b7c4ce", 0.53)
    add("coil", sc.coil(5.5).val(), "a9b9c9", 0.75)
    add("cup", (sc.cup(4.39) if ROLLING else sc.cup()).val(), "8da3b7", 0.59)
    add("nut", h.locknut()[0].val(), mtl, 0.6)
    add("nylon", h.locknut()[1].val(), "2961aa", 0.3)
    socket = tube(2.50, 0.05, 17, 1.1).cut(m.hexagon(2.78, 0, 2.5))
    hold = tube(4.3, -16, -0.1).cut(m.hexagon(5.60, -2.1, 0.1))
    add("socket", socket.val(), gold, 0.46)
    add("hold", hold.val(), gold, 0.46)
    paint(
        "socket",
        lambda x, y, z: (x > 0) & (abs(y) < 0.22 * x),
        [239, 172, 82],
        [16, 35, 56],
    )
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

        clock = t
        # Keep the original local times of the final shaft and spring sequence.
        t = t - 47 if clock >= 78 else t
        overview = clock < 3 or clock >= 97
        preload = ramp(t, 48.4, 49.75) if clock >= 81 else 0
        shift = 0.20 * (1 - preload)
        hubZ = 0 if clock < 81 else shift + 32 * (1 - ramp(t, 41, 43.6))
        index = sum(ramp(clock, 46 + j * 4, 46.35 + j * 4) for j in range(8))
        angle = -40 * index if clock < 81 else 0
        if clock < 3:
            angle = -24 + 8 * t
        reading = None
        if clock < 81 or clock >= 88:
            out = hubZ + (0 if overview else 20 * (1 - ramp(clock, 3.4, 6.7)))
            show("in", (0, 0, hubZ), angle)
            show("out", (0, 0, out), angle)
            for i, (x, y) in enumerate(g.positions()):
                x, y, _ = rot(angle) @ [x, y, 0]
                u = clock - (7 + motion.ORDER.index(i) * 5.8)
                if u < 0 and not overview:
                    continue
                p = motion.screw(100 if overview else clock, i)
                show("bolt" + str(i), (x, y, hubZ + p.z), angle + p.degrees)
                if 0 <= u < 5.8:
                    for k in ("cross", "crossline"):
                        show(k, (x, y, hubZ + p.z - p.clearance), angle + p.degrees)
                    reading = ("RIM", i + 1, 5, p, 13, 0.4)
            for i in range(9):
                a = angle + i * 40
                if clock < motion.loader(i) and not overview:
                    continue
                local = 100 if overview else clock
                for part in (("tread","core","rings") if ROLLING else ("tread",)):
                    show(part + str(i), rot(a) @ [0, motion.roller(local, i), hubZ], a)
                u = clock - (39 if not i else motion.loader(i) + 0.65)
                if u < 0 and not overview:
                    continue
                p = motion.spindle(local, i)
                # Apply phase about the pin's own axis BEFORE tilting to 45 degrees.
                c = math.sqrt(0.5)
                tilt = rot(a) @ np.array([[c, 0, -c], [0, 1, 0], [c, 0, c]])

                def on_axis(name, z):
                    transform = np.eye(4)
                    transform[:3, :3] = tilt @ rot(p.degrees)
                    transform[:3, 3] = rot(a) @ [0, 24.8, hubZ] + tilt @ [0, 0, z]
                    mat = vtk.vtkMatrix4x4()
                    mat.DeepCopy(transform.ravel())
                    actors[name].SetUserMatrix(mat)
                    actors[name].VisibilityOn()

                on_axis("pin" + str(i), p.z)
                if 0 <= u < (6.8 if not i else 2.93):
                    for k in ("hex", "hexline"):
                        on_axis(k, p.z + p.clearance)
                    reading = ("AXLE", i + 1, 9, p, 5, 0.45)
            if overview or clock >= 78:
                show(
                    "face",
                    (0, 0, hubZ + (0 if overview else 26 * (1 - ramp(t, 31, 33.55)))),
                    angle,
                )
        if clock >= 81:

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
                    "pad",
                    (0, 0, h.STOP - sc.RECESS - MOTOR_Y + rel),
                    0,
                    (1, 1, 1 - 0.10 * preload),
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
        if ROLLING and step==0:
            for actor in actors.values():actor.VisibilityOff()
            show("cutCore")
            show("cutBoot")
            for side in (-1,1):
                travel=7*(1-ramp(clock,.3,2.15))
                show("race"+str(side),(0,0,side*(ro.B+travel)))
                show("press"+str(side),(0,0,side*(13.9+travel+7*ramp(clock,2.23,2.95))))
            aim, view, radius=(0,-.6,0),(-1,.07,.12),14.5
        if step == 1:
            aim, view, radius = (-7, 9, 5), (-0.8, 0.62, 0.35), 27
        if step == 2 and reading:
            i = reading[1] - 1
            u_local = clock - 7 - motion.ORDER.index(i) * 5.8
            x, y = g.positions()[i]
            p = reading[3]
            # Look across the bit so the witness stripe and axial feed are visible.
            if i == 0 or 0.68 < u_local < 5.45:
                aim = (x, y - 1, -16 + p.z * 0.78)
                view = (0.72, -0.48, -0.73)
                radius = 15.5 if i == 0 else 23
            else:
                aim, view, radius = (0, 0, -9), (0.36, 0.3, -1), 37
        if step == 4:
            aim, view, radius = (-15, 24.8, 15), (0.36, 0.72, 0.75), 30
        if step == 5:
            aim, view, radius = (-14, 24.8, 14), (-0.15, 0.81, 1), 10.5
        if step == 6:
            aim, view, radius = (-4, 7, 5), (-0.38, 0.48, 1), 47
        t = clock
        camera.SetFocalPoint(*aim)
        camera.SetPosition(*(np.array(aim) + np.array(view) * 150))
        camera.SetViewUp(0, 1, 0)
        camera.SetParallelScale(radius)
        camera.SetClippingRange(1, 500)
        window.Render()
        read.Modified()
        read.Update()
        frame = vtk_to_numpy(read.GetOutput().GetPointData().GetScalars()).reshape(
            H, W, 3
        )
        img = Image.fromarray(frame[::-1].copy())
        canvas = ImageDraw.Draw(img, "RGBA")
        white = "#f4f7fb"
        orange = "#ffba65"
        canvas.rectangle((0, 0, W, 72), fill=(10, 19, 30, 230))
        canvas.text((44, 17), "TITANBOT   /   V2", font=label, fill=white)
        canvas.text(
            (275, 20),
            "MECHANICAL STUDIES     /     MECANUM WHEEL",
            font=small,
            fill="#aabed2",
        )
        canvas.text(
            (W - 43, 19),
            f"{'O' if ROLLING else 'N'}     /     {step + 1:02d}   OF   {len(CUES)}",
            font=small,
            anchor="ra",
            fill=orange,
        )
        if reading:
            label0, k, total, p, n, lead = reading
            status = (
                "DRIVING" if p.driving else ("SEATED" if p.turns >= n else "ALIGNING")
            )
            canvas.rounded_rectangle(
                (38, 103, 362, 256), radius=12, fill=(8, 17, 26, 222)
            )
            canvas.text(
                (58, 120),
                f"{label0}   {k} / {total}      {status}",
                font=small,
                fill=orange,
            )
            canvas.text(
                (58, 157), f"{p.turns:05.2f} / {n} turns", font=regular, fill=white
            )
            canvas.text((58, 197), f"{p.turns * lead:.2f} mm", font=regular, fill=white)
            # Viewed from the handle both right-handed drives turn clockwise.
            phi = math.tau * p.turns
            x, y = 307, 196
            canvas.ellipse((x - 31, y - 31, x + 31, y + 31), outline="#7b8a98", width=3)
            canvas.line(
                (x, y, x + 28 * math.sin(phi), y - 28 * math.cos(phi)),
                fill=orange,
                width=6,
            )
            canvas.ellipse((x - 4, y - 4, x + 4, y + 4), fill=white)
        canvas.rectangle((0, H - 133, W, H), fill=(10, 19, 30, 245))
        canvas.text((44, H - 128), CUES[step][1], font=title, fill=white)
        canvas.text((44, H - 65), CUES[step][2], font=regular, fill="#cfdae5")
        canvas.text(
            (W - 43, H - 74), CUES[step][3], font=label, anchor="rm", fill=orange
        )
        canvas.rectangle((0, H - 6, int(t / END * W), H), fill=orange)
        for tm, *_ in CUES:
            canvas.rectangle(
                (int(tm / END * W), H - 12, int(tm / END * W) + 3, H), fill="#8499ae"
            )
        return img

    if "--proof" in sys.argv:
        for t in (
            1,
            4.5,
            8.2,
            9.5,
            9.6,
            11.9,
            16.5,
            37,
            40.5,
            42.5,
            43.2,
            48.65,
            79,
            86,
            89,
            95.5,
            98,
        ):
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
    (ROOT / "web" / (STEM + "-chapters.json")).write_text(
        json.dumps(CUES, ensure_ascii=False, indent=2) + "\n", encoding="utf8", newline="\n"
    )
    print(DEST, hashlib.sha256(DEST.read_bytes()).hexdigest(), flush=True)


if __name__ == "__main__":
    film()
