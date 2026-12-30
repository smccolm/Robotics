"""Single sided actuator-permit board. Coordinates are KiCad top view, mm.
SLEEP and PWM_OE are logic outputs. The independent physical cutout is upstream.
"""

from design import CLEARANCE, PERMIT_MOUNTS, PERMIT_SIZE, ROOT, table
from pcb import libraries, pt, uid

DIR = ROOT / "electronics/permit"
DIP = [
    "ENABLE",
    "RUN_OK",
    "INHIBIT",
    "INHIBIT",
    "INHIBIT",
    "SLEEP",
    "GND",
    "PWM_OE",
    "SLEEP",
    "SERVO_ON",
    "SERVO_ON",
    "SERVO_OE",
    "SERVO_OE",
    "V5",
]
PIN_NAMES = ["1A", "1B", "1Y", "2A", "2B", "2Y", "GND", "3Y", "3A", "3B", "4Y", "4A", "4B", "VCC"]
GATES = [(1, 2, 3), (4, 5, 6), (9, 10, 8), (12, 13, 11)]
parts = {
    "J1": (
        "CONTROLLER",
        [
            (name, -8.89, round(-17.78 + i * 2.54, 2))
            for i, name in enumerate(["GND", "V33", "V5", "SERVO_OE", "ENABLE", "RUN_OK"])
        ],
    ),
    "U1": (
        "SN74AHCT00N",
        [
            (n, -3.81 if j < 7 else 3.81, round(2.54 * (j - 3 if j < 7 else 10 - j), 2))
            for j, n in enumerate(DIP)
        ],
    ),
    "J2": (
        "ACTUATORS",
        [
            (name, -8.89, round(5.08 + i * 2.54, 2))
            for i, name in enumerate(["SLEEP", "GND", "GND", "PWM_OE"])
        ],
    ),
    "R1": ("10k", [("ENABLE", -6.35, -7.62), ("GND", -6.35, -17.78)]),
    "R2": ("10k", [("RUN_OK", -6.35, -5.08), ("GND", -6.35, 7.62)]),
    "R3": ("10k", [("SERVO_OE", -1.27, -10.16), ("V33", -1.27, -15.24)]),
    "C1": ("100n", [("V5", 3.81, -11.43), ("GND", 6.35, -11.43)]),
}


def bore(ref):
    return 0.8 if ref[0] in "RC" else 1.0


def feedback_parts():
    # The return to GPIO39 must originate at the last hardware receiver.
    return {**parts, "J1": ("CONTROLLER", [*parts["J1"][1],("RUN_OK",-8.89,2.54)]),
            "U1": ("SN74AHCT132N", parts["U1"][1])}


def panel(parts=parts, dest=DIR, name="Permit"):
    w, h, _ = PERMIT_SIZE
    nets = sorted({n for _, rows in parts.values() for n, x, y in rows})
    index = {n: i for i, n in enumerate(nets, 1)}
    a = [
        '(kicad_pcb (version 20240108) (generator "pcbnew") (general (thickness 1.6))',
        '(paper "A4")(layers (0 "F.Cu" signal)(31 "B.Cu" signal)(36 "B.SilkS" user "b.silkscreen")(37 "F.SilkS" user "f.silkscreen")(44 "Edge.Cuts" user))',
        '(setup (pad_to_mask_clearance 0))(net 0 "")',
    ]
    a.extend(f'(net {idx} "{n}")' for n, idx in index.items())
    a.append(
        f'(gr_rect(start {pt((-w / 2, -h / 2))})(end {pt((w / 2, h / 2))})(stroke(width 0.1)(type default))(fill none)(layer "Edge.Cuts"))'
    )
    for i, (_, y) in enumerate(PERMIT_MOUNTS):
        a.append(
            f'(footprint "TB:NPTH_M3" (layer "F.Cu")(at {pt((0, y))})(attr exclude_from_bom exclude_from_pos_files)(fp_text reference "H{i + 1}" (at 0 0)(layer "F.SilkS") hide (effects(font(size 1 1)(thickness 0.15))))(pad "" np_thru_hole circle(at 0 0)(size {CLEARANCE} {CLEARANCE})(drill {CLEARANCE})(layers "*.Cu" "*.Mask")))'
        )
    for ref, (value, pads) in parts.items():
        _, ox, oy = pads[0]
        a.append(f'(footprint "TB:{ref}" (layer "F.Cu")(at {pt((ox, oy))})(attr through_hole)')
        for field, val in [("reference", ref), ("value", value)]:
            a.append(
                f'(fp_text {field} "{val}" (at 0 0)(layer "F.SilkS") hide (effects(font(size 1 1)(thickness 0.15))))'
            )
        for i, (n, x, y) in enumerate(pads, 1):
            d = 1.9 if ref[0] == "J" else 1.76 if ref == "U1" else 1.65
            form = "rect" if i == 1 and ref[0] in "UJ" else "circle"
            a.append(
                f'(pad "{i}" thru_hole {form}(at {x - ox:.3f} {y - oy:.3f})(size {d} {d})(drill {bore(ref)})(layers "*.Cu" "*.Mask")(net {index[n]} "{n}"))'
            )
        a.append(")")

    def route(n, *pts, width=0.55):
        for p, q in zip(pts, pts[1:]):
            a.append(
                f'(segment(start {pt(p)})(end {pt(q)})(width {width})(layer "B.Cu")(net {index[n]}))'
            )

    route("ENABLE", (-8.89, -7.62), (-6.35, -7.62), (-3.81, -7.62))
    route("RUN_OK", (-8.89, -5.08), (-6.35, -5.08), (-3.81, -5.08))
    if name=="Return":
        route("RUN_OK",(-8.89,-5.08),(-8.89,2.54))
    route("INHIBIT", (-3.81, -2.54), (-3.81, 0), (-3.81, 2.54))
    route("SLEEP", (-8.89, 5.08), (-3.81, 5.08), (3.81, 5.08))
    route("PWM_OE", (3.81, 7.62), (3.81, 12.7), (-8.89, 12.7))
    route("SERVO_ON", (3.81, 0), (3.81, 2.54))
    route("SERVO_OE", (-8.89, -10.16), (-1.27, -10.16), (-1.27, -2.54), (3.81, -2.54), (3.81, -5.08))
    route("V5", (-8.89, -12.7), (3.81, -12.7), (3.81, -11.43), (3.81, -7.62))
    route("V33", (-8.89, -15.24), (-1.27, -15.24))
    route(
        "GND",
        (-8.89, -17.78),
        (-6.35, -17.78),
        (9.2, -17.78),
        (9.2, -11.43),
        (9.2, 17.78),
    )
    # Clear J2.4 and leave room to sweep the outer edge. No power returns on this PCB.
    route("GND", (9.2, 17.78), (-10.71, 17.78), (-10.71, 10.16), (-8.89, 10.16), width=0.45)
    route(
        "GND",
        (-8.89, 10.16),
        (-8.89, 7.62),
        (-6.35, 7.62),
        (-3.81, 7.62),
    )
    route("GND", (9.2, -11.43), (6.35, -11.43))
    for label, xy in [
        ("Z02" if name=="Return" else "RUN 02", (0, -20)),
        ("J1.1", (-8.89, -20)),
        ("J2.1", (-8.89, .40 if name=="Return" else 3.1)),
        ("U1", (-1.5, -7.6)),
        ("R1", (-6.35, -12.7)),
        ("R2", (-6.35, 1.27)),
        ("R3", (-1.27, -12.7)),
        ("C1", (5, -13.5)),
        ("LOGIC ONLY", (0, 20)),
    ]:
        a.append(
            f'(gr_text "{label}" (at {pt(xy)}) (layer "F.SilkS")(effects(font(size .83 .83)(thickness .14))))'
        )
    board="\n".join(a)+")\n"
    if name=="Return":
        # Explicitly enable both solder mask layers for the plated holes.
        board=board.replace('(36 "B.SilkS"', '(38 "B.Mask" user)(39 "F.Mask" user)(36 "B.SilkS"')
        # Local sheet labels carry a slash. H1 and H2 are mechanical NPTH only.
        import re
        board=re.sub(r'\(net (\d+) "([A-Z0-9_]+)"\)', r'(net \1 "/\2")', board)
        board=board.replace("(attr exclude_from_bom", "(attr board_only exclude_from_bom")
    (dest / f"{name}.kicad_pcb").write_text(board,encoding="utf8",newline="\n")


def schematic(parts=parts, dest=DIR, project="Permit"):
    doc = uid(project.lower())
    a = [f'(kicad_sch (version 20231120)(generator "eeschema")(uuid "{doc}")(paper "A4")(lib_symbols']

    def prop(k, v, x, y, hide=False):
        return f'(property "{k}" "{v}" (at {x:.3f} {y:.3f} 0)(effects(font(size 1.27 1.27)){"(hide yes)" if hide else ""}))'

    def pin(ref, i):
        if ref == "U1":
            return (30.48 if i > 7 else 0, 5.08 * (i - 1 if i <= 7 else 14 - i))
        if ref in ["J1", "J2"]:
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
        width = {"U1": 27.94, "J1": 21.59, "J2": 21.59}.get(ref, 12.7)
        a.append(
            f'(symbol "{ref}_0_1"(rectangle(start 2.54 1.27)(end {width} {-max(pin(ref, i)[1] for i in range(1, len(rows) + 1)) - 1.27:.3f})(stroke(width .254)(type default))(fill(type background))))'
        )
        a.append(f'(symbol "{ref}_1_1"')
        for i, (net, x, y) in enumerate(rows, 1):
            dx, dy = pin(ref, i)
            name = PIN_NAMES[i - 1] if ref == "U1" else net if ref[0] == "J" else "~"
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
    for ref, (xx, yy) in zip(
        parts,
        [
            (38.1, 48.26),
            (121.92, 48.26),
            (236.22, 48.26),
            (38.1, 111.76),
            (101.6, 111.76),
            (165.1, 111.76),
            (228.6, 111.76),
        ],
    ):
        val, rows = parts[ref]
        a.append(
            f'(symbol(lib_id "TB:{ref}")(at {xx} {yy} 0)(unit 1)(in_bom yes)(on_board yes)(uuid "{uid("permit_" + ref)}")'
        )
        a.extend(
            [
                prop("Reference", ref, xx + 7.62, yy - 7.62),
                prop("Value", val, xx + 7.62, yy - 5.08),
                prop("Footprint", "TB:" + ref, xx, yy, True),
            ]
        )
        for i in range(1, len(rows) + 1):
            a.append(f'(pin "{i}"(uuid "{uid("permit_" + ref + str(i))}"))')
        a.append(f'(instances(project "{project}"(path "/{doc}"(reference "{ref}")(unit 1)))))')
        for i, (net, _, _) in enumerate(rows, 1):
            dx, dy = pin(ref, i)
            a.append(
                f'(label "{net}"(at {xx + dx:.3f} {yy + dy:.3f} {0 if dx else 180})(effects(font(size 1.1 1.1))(justify {"left" if dx else "right"} bottom)))'
            )
    for y, msg in [
        (20.32, "TITANBOT V2    /    02   HARDWARE PERMIT    /    SIGNAL LEVELS ONLY"),
        (
            134.62,
            "SLEEP = ENABLE AND RUN_OK. PWM_OE = SERVO_OE OR NOT SLEEP. 5 V logic supply required.",
        ),
        (
            142.24,
            "Install a 1.8 k pulldown at EACH driver sleep input. Bias PWM_OE high at the PCA9685.",
        ),
        (
            149.86,
            "Interrupt both actuator power branches independently. Verify contact feedback before motion.",
        ),
    ]:
        a.append(f'(text "{msg}" (at 22.86 {y} 0)(effects(font(size 1.7 1.7))(justify left bottom)))')
    a.append('(sheet_instances(path "/"(page "1"))))')
    if project=="Return":
        a=[s.replace("02   HARDWARE PERMIT", "Z02   RETURN PERMIT") for s in a]
        a.insert(-1,'(text "J1.6 from W120. J1.7 to W118 and GPIO39. Remove the W118 tee at BUS13."(at 22.86 158 0)(effects(font(size 1.7 1.7))(justify left bottom)))')
    (dest / f"{project}.kicad_sch").write_text("\n".join(a) + "\n", encoding="utf8")


def generate(feedback=False):
    dest=DIR.parent / "return" if feedback else DIR
    project="Return" if feedback else "Permit"
    fitted=feedback_parts() if feedback else parts
    dest.mkdir(exist_ok=True)
    (dest / f"{project}.kicad_pro").write_text(
        (DIR.parent / "Titan.kicad_pro").read_text().replace("Titan.kicad_pro", f"{project}.kicad_pro")
    )
    schematic(fitted,dest,project)
    panel(fitted,dest,project)
    libraries(dest, project)
    table(
        dest / "placement.csv",
        ["reference", "value", "pin", "net", "x_mm", "y_down_mm"],
        [
            (ref, v, i, n, x, y)
            for ref, (v, pads) in fitted.items()
            for i, (n, x, y) in enumerate(pads, 1)
        ],
    )


if __name__ == "__main__":
    import sys
    generate("--loop" in sys.argv)
