"""Installed U board. Units mm, matching O deck coordinates and connector targets."""

import hashlib

import cadquery as cq
import numpy as np
from sexpdata import loads

import mechanics as m
from design import ROOT, save
from monitor_copper import field
from window_layout import Layout, SIZE, WORLD
from window_board import variant, option
from window_copper import fields

DEST = ROOT / "fabrication/window"
TOP = 59.57
TAPE = 0.132
BLOCK = 12 - 2 * TAPE
COLORS = dict(
    mask="#173d43",
    body="#23252b",
    ferrule="#b2b8be",
    metal="#bac2cb",
    edge="#d6a34a",
    screw="#748493",
    cap="#ab7f52",
    terminal="#19886d",
    header="#17202b",
    mount="#536579",
    bond="#cfb891",
)


def block(x, y, z, w, d, h):
    return cq.Solid.makeBox(w, d, h, (x - w / 2, y - d / 2, z))


def assembly(bleed=False):
    pcb = Layout(bleed)
    circuit = loads((pcb.dest / f"{pcb.name}.kicad_pcb").read_text())
    prefix = pcb.revision + " "
    a = m.Assembly()

    def put(name, obj, finish):
        assert obj.isValid() and obj.Volume() > 0, name
        a.add(prefix + name, cq.Workplane("XY").add(obj), (0, 0, 0), finish, "control")

    def xyz(x, y):
        return WORLD[0] + x, WORLD[1] - y

    core = block(61, 0, 58, *SIZE, 1.535)
    holes = []
    art = dict(tracks=[], holes=[], legend=[], packages=[])
    for v in fields(circuit, "via"):
        x, y = field(v, "at")
        holes.append((x - 120, y - 90, field(v, "drill")[0]))
    for t in fields(circuit, "segment"):
        u, v = field(t, "start")
        x, y = field(t, "end")
        art["tracks"].append(
            [
                round(u - 120, 4),
                round(v - 90, 4),
                round(x - 120, 4),
                round(y - 90, 4),
                field(t, "width")[0],
                field(t, "layer")[0],
            ]
        )
    for t in fields(circuit, "gr_text"):
        x, y = field(t, "at")[:2]
        art["legend"].append([t[1], x - 120, y - 90])
    for t in fields(circuit, "gr_circle"):
        x, y = field(t, "center")
        art["legend"].append(["•", x - 120, y - 90])
    pads = {}
    for p in pcb.pads.values():
        x, y = xyz(*p.pos)
        if p.drill:
            holes.append((p.x, p.y, p.drill))
            pad = (
                cq.Solid.makeCylinder(p.w / 2, 0.035, (x, y, TOP - 0.035))
                if p.index != 1
                else block(x, y, TOP - 0.035, p.w, p.h, 0.035)
            )
            pad = pad.cut(cq.Solid.makeCylinder(p.drill / 2, 0.2, (x, y, TOP - 0.1)))
        else:
            pad = block(x, y, TOP - 0.035, p.w, p.h, 0.035)
        pads[p.name] = pad
        put("land " + p.name, pad, "edge")
    art["holes"] = np.round(holes, 5).tolist()
    core = core.cut(
        *[cq.Solid.makeCylinder(d / 2, 2, (*xyz(u, v), 57.9)) for u, v, d in holes]
    )
    put("laminate", core, "mask")
    for ref, (u, v, angle, w, d, h) in pcb.parts.items():
        if ref in ("J1", "J2", "J7"):
            continue
        x, y = xyz(u, v)
        art["packages"].append([ref, u, v, w, d, h, angle])
        pins = [p for p in pcb.pads.values() if p.ref == ref]
        if ref == "J3":
            # 5442248 envelope. Screw wells and captive clamps are visual
            # approximations. Entry axes follow the W038 and W039 locations.
            body = block(x, y, TOP, w, d, h)
            for p in pins:
                px, py = xyz(*p.pos)
                bore = cq.Solid.makeCylinder(1.21, 4.4, (48.42, py, 64), (1, 0, 0))
                well = cq.Solid.makeCylinder(1.46, 3.5, (px, py, 65.24))
                body = body.cut(bore, well)
                screw = cq.Solid.makeCylinder(1.34, 2.37, (px, py, 65.24))
                screw = screw.cut(block(px, py, 67.08, 3, 0.48, 0.6))
                put("J3 screw " + str(p.index), screw, "screw")
                put(
                    "J3 post " + str(p.index),
                    block(px, py, TOP - 3.5, 0.9, 0.5, 3.5),
                    "ferrule",
                )
            put("J3", body, "terminal")
        elif ref.startswith("J"):
            body = block(x, y, TOP + 0.03, w, d, h)
            for p in pins:
                px, py = xyz(*p.pos)
                post = block(px, py, TOP + 0.03 - 2.54, 0.64, 0.64, 10.92)
                body = body.cut(post)
                put("contact " + p.name, post, "edge")
            put(ref, body, "header")
        elif ref.startswith(("C", "R")):
            # End metal is included within the maximum body dimensions.
            alongX = angle % 180 == 0
            band = 0.28 if max(w, d) < 2 else 0.42
            put(
                ref,
                block(
                    x,
                    y,
                    TOP + 0.025,
                    w - 2 * band * alongX,
                    d - 2 * band * (not alongX),
                    h - 0.05,
                ),
                "cap" if ref.startswith("C") else "body",
            )
            for k, s in enumerate((-1, 1)):
                put(
                    ref + " end " + str(k),
                    block(
                        x + s * (w - band) / 2 * alongX,
                        y + s * (d - band) / 2 * (not alongX),
                        TOP,
                        band if alongX else w,
                        d if alongX else band,
                        h,
                    ),
                    "ferrule",
                )
        elif ref in ("Y1", "U7"):
            put(ref, block(x, y, TOP, w, d, h), "body" if ref == "U7" else "screw")
        else:
            # Continuous gull-wing lead from each land into the case.
            case = block(x, y, TOP + 0.13, w, d, h - 0.13)
            put(ref, case, "body")
            for pin in pins:
                px, py = xyz(*pin.pos)
                # Work along the lead axis, including a quarter-turn package.
                vertical = angle % 180 != 0
                if vertical:
                    px,py = x+py-y,y+x-px
                pw,ph,span=(pin.h,pin.w,d) if vertical else (pin.w,pin.h,w)
                s = 1 if px > x else -1
                start = x + s * span / 2
                toe = px + s * (pw / 2 - 0.08)
                bend = toe - s * min(0.5, pw * 0.45)
                t = .4 if ref in ("U9", "U10", "U11") else min(0.29, ph * 0.68)
                profile = [
                    (start, 0.55),
                    (bend - s * 0.28, 0.55),
                    (bend, 0.12),
                    (toe, 0.12),
                    (toe, 0),
                    (bend - s * 0.07, 0),
                    (bend - s * 0.35, 0.43),
                    (start, 0.43),
                ]
                shape = (
                    cq.Workplane("XZ")
                    .polyline(profile)
                    .close()
                    .extrude(t)
                    .translate((0, py + t / 2, TOP))
                    .val()
                )
                if vertical:
                    shape=shape.rotate((x,y,0),(x,y,1),90)
                put("lead " + pin.name, shape, "metal")
    for i, s in enumerate((-1, 1)):
        put("U02 " + str(i), block(60, s * 28.65, 46 + TAPE, 9, 4, BLOCK), "mount")
        for j, z in enumerate((46, 58 - TAPE)):
            put(f"film {i} {j}", block(60, s * 28.65, z, 9, 4, TAPE), "bond")
    return a, art


def inspect(a):
    boxes = []
    violations = []
    for name, obj, *_ in a.items:
        b = obj.BoundingBox()
        boxes.append(([b.xmin, b.ymin, b.zmin], [b.xmax, b.ymax, b.zmax]))
    bounds = np.array(boxes)
    low, high = bounds[:, 0], bounds[:, 1]
    check = np.min(
        np.minimum(high[:, None], high[None, :])
        - np.maximum(low[:, None], low[None, :]),
        axis=2,
    )
    for i, j in np.argwhere(np.triu(check > 1e-5, 1)):
        p, s = a.items[i][:2]
        q, t = a.items[j][:2]
        volume = s.intersect(t).Volume()
        if volume > 1e-7:
            violations.append((p, q, volume))
    return violations


def export(bleed=False):
    directory, stem, revision = variant(bleed)
    dest = DEST.parent / directory.name
    dest.mkdir(exist_ok=True)
    tag = revision[:-2].lower()
    a, art = assembly(bleed)
    issues = inspect(a)
    print("Intersections", len(issues), issues[:8], flush=True)
    assert not issues
    product = cq.Assembly(name="TB_" + revision)
    for name, shape, loc, finish, *_ in a.items:
        product.add(
            shape, name=name.replace(" ", "_"), loc=loc, color=cq.Color(COLORS[finish])
        )
    target = dest / f"{stem}.step"
    product.export(str(target))
    steps = [target]
    if not bleed:
        block(0, 0, 0, 9, 4, BLOCK).exportStep(str(DEST / "U02.step"))
        cq.Workplane("XY").rect(9, 4).extrude(BLOCK).val().exportStl(str(DEST / "U02.stl"))
        steps.append(DEST / "U02.step")
    # Keep the indexed STEP byte-for-byte identical to the local review file.
    for path in steps:
        lines = path.read_bytes().splitlines()
        path.write_bytes(b"".join(line.rstrip() + b"\n" for line in lines))
    mesh = dest / (stem.lower() + ".bin")
    m.export(a, target=mesh, palette=COLORS)
    save(tag + "-art.json", art)
    shape = cq.importers.importStep(str(target)).val()
    assert shape.isValid()
    count = sum(len(obj.Solids()) for _, obj, *_ in a.items)
    assert len(shape.Solids()) == count
    print(len(a.items), "parts", count, "solids", flush=True)
    save(
        tag + "-cad.json",
        dict(
            parts=len(a.items),
            solids=count,
            overlaps=issues,
            hashes={
                f.relative_to(ROOT).as_posix(): hashlib.sha256(
                    f.read_bytes()
                ).hexdigest()
                for f in (target, mesh, DEST / "U02.step", DEST / "U02.stl")
            },
        ),
    )


if __name__ == "__main__":
    import sys
    export(option(sys.argv))
