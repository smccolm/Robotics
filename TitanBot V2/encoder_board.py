"""Two-layer 1.6 mm FR-4 board, separate from the single-sided controller."""

from design import ROOT, table
from pcb import pt, uid, libraries
from axle import WIDTH, PARTS as parts, BORE, MOUNTS

DIR = ROOT / "electronics/encoder"
PIN_NAMES = ["1A", "GND", "2A", "2Y", "VCC", "1Y"]


def panel():
    w, h = WIDTH, 30
    nets = sorted({n for _, rows in parts.values() for n, x, y in rows})
    index = {n: i for i, n in enumerate(nets, 1)}
    a = [
        '(kicad_pcb (version 20240108) (generator "pcbnew") (general (thickness 1.6))',
        '(paper "A4")(layers (0 "F.Cu" signal)(31 "B.Cu" signal)(35 "F.Paste" user)(38 "B.Mask" user)(39 "F.Mask" user)(36 "B.SilkS" user "b.silkscreen")(37 "F.SilkS" user "f.silkscreen")(44 "Edge.Cuts" user))',
        '(setup (pad_to_mask_clearance 0))(net 0 "")',
    ]
    a.extend(f'(net {idx} "{n}")' for n, idx in index.items())
    a.append(
        f'(gr_rect(start {pt((-w / 2, -h / 2))})(end {pt((w / 2, h / 2))})(stroke(width 0.1)(type default))(fill none)(layer "Edge.Cuts"))'
    )
    for i, (x, y) in enumerate(MOUNTS):
        a.append(
            f'(footprint "TB:NPTH_M2" (layer "F.Cu")(at {pt((x, y))})(attr exclude_from_bom exclude_from_pos_files)(fp_text reference "H{i + 1}" (at 0 0)(layer "F.SilkS") hide (effects(font(size 1 1)(thickness 0.15))))(pad "" np_thru_hole circle(at 0 0)(size 2.6 2.6)(drill 2.6)(layers "*.Cu" "*.Mask")))'
        )
    for ref, (value, pads) in parts.items():
        _, ox, oy = pads[0]
        style = "smd" if ref == "U1" else "through_hole"
        a.append(f'(footprint "TB:{ref}" (layer "F.Cu")(at {pt((ox, oy))})(attr {style})')
        for field, val in [("reference", ref), ("value", value)]:
            a.append(
                f'(fp_text {field} "{val}" (at 0 0)(layer "F.SilkS") hide (effects(font(size 1 1)(thickness 0.15))))'
            )
        for i, (n, x, y) in enumerate(pads, 1):
            if ref == "U1":
                spec = "smd roundrect"
                geo = '(size 1.1 .6)(layers "F.Cu" "F.Paste" "F.Mask")(roundrect_rratio .18)'
            else:
                d = 1.9 if ref[0] in "JQ" else 1.6
                spec = "thru_hole " + ("rect" if i == 1 and ref[0] in "JQ" else "circle")
                geo = f'(size {d} {d})(drill {BORE[ref[0]]})(layers "*.Cu" "*.Mask")'
            a.append(f'(pad "{i}" {spec}(at {x - ox:.3f} {y - oy:.3f}){geo}(net {index[n]} "{n}"))')
        a.append(")")

    def route(net, *path, b=False, w=0.24):
        side = "B.Cu" if b else "F.Cu"
        for p, q in zip(path, path[1:]):
            a.append(
                f'(segment(start {pt(p)})(end {pt(q)})(width {w})(layer "{side}")(net {index[net]}))'
            )

    route("LA", (-12.2, -1.85), (-12.2, 2.38))
    route("LB", (2.2, -1.85), (2.2, 2.38))
    route(
        "QA",
        (-1.3, -7.45),
        (-2.55, -7.45),
        (-3.4, -6.6),
        (-3.4, -5.1),
        (-3.4, 0),
        (-3.7, 0.3),
        (-3.7, 3.42),
        (-2.2, 4.92),
    )
    route("QB", (-1.3, -5.55), (0, -4.25), (0, 6.3), (0.5, 6.8), (10.32, 6.8), (12.2, 4.92))
    route("QB", (12.2, -5.1), (12.2, 0.5), (10.7, 2), (10.7, 3.42), (12.2, 4.92))
    route("A", (1.3, -7.45), (2.65, -8.8), (2.65, -11.8), (0.65, -13.8), (-7.4, -13.8), (-9, -12.2))
    route("B", (1.3, -5.55), (2.4, -5.55), (4.95, -8.1), (7, -8.1), (9, -10.1), (9, -12.2))
    route("V33", (5, -12.2), (3.7, -10.9), (1.27, -10.9), b=True, w=0.4)
    route("V33", (1.27, -10.9), (4.58, -7.59), (4.58, -5.1), (4.58, -3.5), b=True, w=0.4)
    route(
        "V33",
        (-11.02, -5.1),
        (-9.42, -3.5),
        (-4.58, -3.5),
        (4.58, -3.5),
        (8.17, -3.5),
        (9.82, -1.85),
        b=True,
        w=0.4,
    )
    route("V33", (-4.58, -3.5), (-4.58, -1.85), b=True, w=0.4)
    route("GND", (-5, -12.2), (-3.7, -10.9), (-1.27, -10.9), b=True, w=0.4)
    route(
        "GND", (-5, -12.2), (-6.7, -10.5), (-8, -10.5), (-9, -9.5), (-9, 2), (-12.2, 4.92), w=0.35
    )
    route(
        "GND",
        (-12.2, 4.92),
        (-9.92, 7.2),
        (0.0, 7.2),
        (2.2, 7.2),
        (9.7, 7.2),
        (10.65, 6.25),
        (10.65, 3.93),
        (12.2, 2.38),
        b=True,
        w=0.26,
    )
    route("GND", (-2.2, 2.38), (0, 4.58), (0, 7.2), b=True, w=0.35)
    route("GND", (2.2, 4.92), (2.2, 7.2), b=True, w=0.35)
    # C1 to U1 supply pins pass between SMT pads.
    route("V33", (1.3, -6.5), (0.26, -6.5), (0.26, -9.89), (1.27, -10.9))
    route("GND", (-1.3, -6.5), (-0.26, -6.5), (-0.26, -9.89), (-1.27, -10.9))
    for txt, x, y in [
        ("A", -9, -10.25),
        ("G", -5, -10.25),
        ("3V3", 5, -10.25),
        ("B", 9, -10.25),
        ("U1", -4.6, -7.55),
        ("1", -2.48, -7.55),
        ("C1", 0, -13.15),
        ("Q1  +", -9, 2.4),
        ("Q2  +", 5.45, 2.4),
        ("R1", -8.4, -1.85),
        ("R2", -7.2, -5.1),
        ("R3", 6, -1.85),
        ("R4", 8.35, -5.1),
        ("T2  /  ENC 04", 0, 10.4),
        ("3V3   A B", 0, 12.4),
    ]:
        a.append(
            f'(gr_text "{txt}" (at {pt((x, y))}) (layer "F.SilkS")(effects(font(size .85 .85)(thickness .14))))'
        )
    (DIR / "Encoder.kicad_pcb").write_text("\n".join(a) + ")\n", encoding="utf8")


def schematic():
    doc = uid("encoder")
    a = [
        f'(kicad_sch (version 20231120)(generator "eeschema")(uuid "{doc}")(paper "A4")(lib_symbols'
    ]

    def prop(k, v, x, y, hide=False):
        return f'(property "{k}" "{v}" (at {x:.3f} {y:.3f} 0)(effects(font(size 1.27 1.27)){"(hide yes)" if hide else ""}))'

    def pin(ref, i):
        if ref == "U1":
            return (30.48 if i > 3 else 0, 5.08 * (i - 1 if i <= 3 else 6 - i))
        if ref[0] in "JQ":
            return 0, 5.08 * (i - 1)
        return (i - 1) * 15.24, 0

    for ref, (value, rows) in parts.items():
        a.append(f'(symbol "TB:{ref}"(pin_names(offset .8))(in_bom yes)(on_board yes)')
        a.extend(
            [
                prop("Reference", ref, 0, 5.08),
                prop("Value", value, 0, 2.54),
                prop("Footprint", "TB:" + ref, 0, 0, True),
            ]
        )
        width = {"U1": 27.94, "J1": 21.59, "Q1": 21.59, "Q2": 21.59}.get(ref, 12.7)
        a.append(
            f'(symbol "{ref}_0_1"(rectangle(start 2.54 1.27)(end {width} {-max(pin(ref, i)[1] for i in range(1, len(rows) + 1)) - 1.27:.3f})(stroke(width .254)(type default))(fill(type background))))'
        )
        a.append(f'(symbol "{ref}_1_1"')
        for i, (net, x, y) in enumerate(rows, 1):
            dx, dy = pin(ref, i)
            name = (
                PIN_NAMES[i - 1]
                if ref == "U1"
                else ["A", "K", "C", "E"][i - 1]
                if ref[0] == "Q"
                else net
                if ref[0] == "J"
                else "~"
            )
            direction = (
                ("output" if name.endswith("Y") else "input")
                if ref == "U1" and name not in ["GND", "VCC"]
                else "passive"
            )
            a.append(
                f'(pin {direction} line(at {dx} {-dy:.3f} {180 if dx else 0})(length 2.54)(name "{name}"(effects(font(size 1 1))))(number "{i}"(effects(font(size .9 .9)))))'
            )
        a.append("))")
    a.append(")")
    for ref, (xx, yy) in {
        "J1": (38.10, 48.26),
        "U1": (121.92, 48.26),
        "C1": (223.52, 48.26),
        "Q1": (38.10, 93.98),
        "Q2": (38.10, 134.62),
        "R1": (121.92, 93.98),
        "R2": (223.52, 93.98),
        "R3": (121.92, 134.62),
        "R4": (223.52, 134.62),
    }.items():
        val, rows = parts[ref]
        a.append(
            f'(symbol(lib_id "TB:{ref}")(at {xx} {yy} 0)(unit 1)(in_bom yes)(on_board yes)(uuid "{uid("encoder_" + ref)}")'
        )
        a.extend(
            [
                prop("Reference", ref, xx + 7.62, yy - 7.62),
                prop("Value", val, xx + 7.62, yy - 5.08),
                prop("Footprint", "TB:" + ref, xx, yy, True),
            ]
        )
        for i in range(1, len(rows) + 1):
            a.append(f'(pin "{i}"(uuid "{uid("encoder_" + ref + str(i))}"))')
        a.append(f'(instances(project "Encoder"(path "/{doc}"(reference "{ref}")(unit 1)))))')
        for i, (net, _, _) in enumerate(rows, 1):
            dx, dy = pin(ref, i)
            a.append(
                f'(label "{net}"(at {xx + dx:.3f} {yy + dy:.3f} {0 if dx else 180})(effects(font(size 1.1 1.1))(justify {"left" if dx else "right"} bottom)))'
            )
    for y, msg in [
        (20.32, "TITANBOT V2    /    04   AXLE ENCODER    /    BUILD TWO IDENTICAL BOARDS"),
        (
            167.64,
            "J1   FRONT to J2 pins 16, 22, 1, 15.   REAR to J2 pins 17, 22, 2, 18.   Pin 2 is the common logic return.",
        ),
        (
            175.26,
            "Q1 / Q2 pin 1 at the square pad. Fit D051 against component face. Check LED polarity before applying 3V3.",
        ),
        (
            182.88,
            "R2 and R4 = 20k. U1 pin 1 upper left. Use the tip gauge with D052. Count rising edges at each tooth.",
        ),
    ]:
        a.append(
            f'(text "{msg}" (at 22.86 {y} 0)(effects(font(size 1.7 1.7))(justify left bottom)))'
        )
    a.append('(sheet_instances(path "/"(page "1"))))')
    (DIR / "Encoder.kicad_sch").write_text("\n".join(a) + "\n", encoding="utf8")


def generate():
    DIR.mkdir(exist_ok=True)
    (DIR / "Encoder.kicad_pro").write_text(
        (DIR.parent / "Titan.kicad_pro")
        .read_text()
        .replace("Titan.kicad_pro", "Encoder.kicad_pro")
        .replace("0.35", "0.20")
        .replace("0.45", "0.20")
    )
    schematic()
    panel()
    libraries(DIR, "Encoder")
    table(
        DIR / "placement.csv",
        ["reference", "value", "pin", "net", "x_mm", "y_down_mm"],
        [
            (ref, v, i, n, round(x, 3), round(y, 3))
            for ref, (v, pads) in parts.items()
            for i, (n, x, y) in enumerate(pads, 1)
        ],
    )


if __name__ == "__main__":
    generate()
