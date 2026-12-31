"""TB-N01. Local RAW sensing and a replaceable integrated current path."""

from design import ROOT, table
from pcb import pt, uid, libraries

DIR = ROOT / "electronics/monitor"
COPPER_UM = 70
BOARD_MM = 1.6
MASK_MM = .01
ROUTE = f"Two layers. {COPPER_UM} um finished copper on both sides. Verify hot J1 path <= 6.5 mOhm"


def stackup():
    cu = COPPER_UM / 1000
    core = round(BOARD_MM - 2 * (MASK_MM + cu), 6)
    return (
        '(stackup'
        '(layer "F.SilkS" (type "Top Silk Screen"))'
        '(layer "F.Paste" (type "Top Solder Paste"))'
        f'(layer "F.Mask" (type "Top Solder Mask")(thickness {MASK_MM}))'
        f'(layer "F.Cu" (type "copper")(thickness {cu}))'
        f'(layer dielectric 1 (type "core")(thickness {core})(material "FR4"))'
        f'(layer "B.Cu" (type "copper")(thickness {cu}))'
        f'(layer "B.Mask" (type "Bottom Solder Mask")(thickness {MASK_MM}))'
        '(layer "B.SilkS" (type "Bottom Silk Screen")))'
    )


MOUNTS = [(16, 9.5), (16, 16.5)]
PIN_NAMES = "IN+ IN+ IN+ A1 A0 GND ALERT SDA SCL VS GND VBUS NC IN- IN- IN-".split()
NETS = "SW SW SW V33 GND GND ALERT SDA SCL V33 GND RAW NC RAW RAW RAW".split()
DRILL = {"J1": 1.35, "J2": 0.60}
parts = {
    "U1": (
        "INA260AIPWR",
        [
            (net, round(4.725 + 0.65 * min(i, 15 - i), 3), 14.9 if i < 8 else 9.1)
            for i, net in enumerate(NETS)
        ],
    ),
    "J1": ("20 AWG", [("SW", 4, 17), ("RAW", 4, 7)]),
    "J2": (
        "I2C 3V3",
        [(net, 10 + 2.54 * i, 3) for i, net in enumerate(("V33", "GND", "SDA", "SCL"))],
    ),
    "C1": ("100 nF", [("GND", 7.5, 6.25), ("V33", 9.1, 6.25)]),
}


def panel():
    w, h = 20, 20
    nets = sorted({n for _, rows in parts.values() for n, x, y in rows})
    index = {n: i for i, n in enumerate(nets, 1)}
    a = [
        f'(kicad_pcb (version 20240108) (generator "pcbnew") (general (thickness {BOARD_MM}))',
        '(paper "A4")(layers (0 "F.Cu" signal)(31 "B.Cu" signal)(35 "F.Paste" user)(38 "B.Mask" user)(39 "F.Mask" user)(36 "B.SilkS" user "b.silkscreen")(37 "F.SilkS" user "f.silkscreen")(44 "Edge.Cuts" user))',
        f'(setup {stackup()} (pad_to_mask_clearance 0))(net 0 "")',
    ]
    a.extend(f'(net {idx} "{n}")' for n, idx in index.items())
    a.append(
        f'(gr_rect(start {pt((0, 0))})(end {pt((w, h))})(stroke(width 0.1)(type default))(fill none)(layer "Edge.Cuts"))'
    )
    for i, (x, y) in enumerate(MOUNTS):
        a.append(
            f'(footprint "TB:NPTH_M2" (layer "F.Cu")(at {pt((x, y))})(attr exclude_from_bom exclude_from_pos_files)(fp_text reference "H{i + 1}" (at 0 0)(layer "F.SilkS") hide (effects(font(size 1 1)(thickness 0.15))))(pad "" np_thru_hole circle(at 0 0)(size 2.4 2.4)(drill 2.4)(layers "*.Cu" "*.Mask")))'
        )
    for ref, (value, pads) in parts.items():
        _, ox, oy = pads[0]
        style = "smd" if ref in ("U1", "C1") else "through_hole"
        a.append(
            f'(footprint "TB:{ref}" (layer "F.Cu")(at {pt((ox, oy))})(attr {style})'
        )
        for field, val in [("reference", ref), ("value", value)]:
            a.append(
                f'(fp_text {field} "{val}" (at 0 0)(layer "F.SilkS") hide (effects(font(size 1 1)(thickness 0.15))))'
            )
        for i, (n, x, y) in enumerate(pads, 1):
            if ref in ("U1", "C1"):
                spec = "smd roundrect"
                dim = ".45 1.5" if ref == "U1" else ".9 .95"
                geo = f'(size {dim})(layers "F.Cu" "F.Paste" "F.Mask")(roundrect_rratio .11)'
            else:
                d = 3.2 if ref == "J1" else 1.75
                spec = "thru_hole " + (
                    "rect" if i == 1 and ref[0] in "JQ" else "circle"
                )
                geo = f'(size {d} {d})(drill {DRILL[ref]})(layers "*.Cu" "*.Mask")'
            a.append(
                f'(pad "{i}" {spec}(at {x - ox:.3f} {y - oy:.3f}){geo}(net {index[n]} "{n}"))'
            )
        a.append(")")

    def route(net, *path, b=False, w=0.24):
        side = "B.Cu" if b else "F.Cu"
        for p, q in zip(path, path[1:]):
            a.append(
                f'(segment(start {pt(p)})(end {pt(q)})(width {w})(layer "{side}")(net {index[net]}))'
            )

    def via(net, x, y):
        a.append(
            f'(via(at {pt((x, y))})(size .7)(drill .3)(layers "F.Cu" "B.Cu")(net {index[net]}))'
        )

    # Fan in all three feet on each end. The VBUS pick-off is at the output eyelet.
    for n, y, target in (("SW", 14.9, 17), ("RAW", 9.1, 7)):
        route(n, (4, target), (5.8, target), w=2.0)
        for x in (4.725, 5.375, 6.025):
            route(n, (x, y), (x, target), w=0.45)
    route("RAW", (7.325, 9.1), (7.325, 10.175), (7, 10.5))
    via("RAW", 7, 10.5)
    route("RAW", (7, 10.5), (4, 7.5), (4, 7), b=True)
    route("GND", (7.975, 14.9), (7.325, 14.9))
    route("GND", (7.975, 14.9), (7.975, 8), (7.5, 7.525), (7.5, 6.25), (6.5, 5.25))
    via("GND", 6.5, 5.25)
    route("GND", (6.5, 5.25), (7.1, 4.65), (10.89, 4.65), (12.54, 3), b=True, w=0.35)
    route(
        "V33",
        (10, 3),
        (10, 5.35),
        (9.1, 6.25),
        (9.1, 7.4),
        (8.625, 7.875),
        (8.625, 10.15),
        (8.95, 10.475),
        w=0.32,
    )
    via("V33", 8.95, 10.475)
    route("V33", (8.95, 10.475), (6.675, 12.75), (6.675, 13.25), b=True)
    via("V33", 6.675, 13.25)
    route("V33", (6.675, 13.25), (6.675, 14.9))
    route("SCL", (9.275, 9.1), (10.7, 9.1), (14.7, 5.1), (15.52, 5.1), (17.62, 3))
    route("SDA", (9.275, 14.9), (10.55, 14.9))
    via("SDA", 10.55, 14.9)
    route("SDA", (10.55, 14.9), (11.8, 13.65), (11.8, 6.28), (15.08, 3), b=True)
    for txt, x, y in [
        ("TB-N01", 3.7, 1.65),
        ("3V", 10, 1.15),
        ("G", 12.54, 1.15),
        ("D", 15.08, 1.15),
        ("C", 17.62, 1.15),
        ("OUT", 3, 4.25),
        ("IN", 1.2, 17),
        ("1", 3.85, 14.7),
        ("U1", 2, 11.95),
        ("C1", 11.35, 6.25),
        ("260", 11.75, 18.25),
    ]:
        a.append(
            f'(gr_text "{txt}" (at {pt((x, y))}) (layer "F.SilkS")(effects(font(size .85 .85)(thickness .14))))'
        )
    (DIR / "Monitor.kicad_pcb").write_text("\n".join(a) + ")\n", encoding="utf8")


def write_sheet(directory, project, parts, pin_names, coordinates, notes):
    """Shared 16-pin converter schematic with local TB libraries."""
    prefix = project.lower()
    doc = uid(prefix)
    a = [
        f'(kicad_sch (version 20231120)(generator "eeschema")(uuid "{doc}")(paper "A4")(lib_symbols'
    ]

    def prop(k, v, x, y, hide=False):
        return f'(property "{k}" "{v}" (at {x:.3f} {y:.3f} 0)(effects(font(size 1.27 1.27)){"(hide yes)" if hide else ""}))'

    def pin(ref, i):
        if ref.startswith("U"):
            return (30.48 if i > 8 else 0, 5.08 * (i - 1 if i <= 8 else 16 - i))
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
        width = 27.94 if ref.startswith("U") else 21.59 if ref.startswith("J") else 12.7
        a.append(
            f'(symbol "{ref}_0_1"(rectangle(start 2.54 1.27)(end {width} {-max(pin(ref, i)[1] for i in range(1, len(rows) + 1)) - 1.27:.3f})(stroke(width .254)(type default))(fill(type background))))'
        )
        a.append(f'(symbol "{ref}_1_1"')
        for i, (net, x, y) in enumerate(rows, 1):
            dx, dy = pin(ref, i)
            name = (
                pin_names[i - 1] if ref.startswith("U") else net if ref.startswith("J") else "~"
            )
            direction = (
                {"ALERT": "open_collector", "SDA": "bidirectional", "SCL": "input"}.get(
                    name, "passive"
                )
                if ref.startswith("U")
                else "passive"
            )
            a.append(
                f'(pin {direction} line(at {dx} {-dy:.3f} {180 if dx else 0})(length 2.54)(name "{name}"(effects(font(size 1 1))))(number "{i}"(effects(font(size .9 .9)))))'
            )
        a.append("))")
    a.append(")")
    for ref, (xx, yy) in coordinates.items():
        val, rows = parts[ref]
        a.append(
            f'(symbol(lib_id "TB:{ref}")(at {xx} {yy} 0)(unit 1)(in_bom yes)(on_board yes)(uuid "{uid(prefix + "_" + ref)}")'
        )
        a.extend(
            [
                prop("Reference", ref, xx + 7.62, yy - 7.62),
                prop("Value", val, xx + 7.62, yy - 5.08),
                prop("Footprint", "TB:" + ref, xx, yy, True),
            ]
        )
        for i in range(1, len(rows) + 1):
            a.append(f'(pin "{i}"(uuid "{uid(prefix + "_" + ref + str(i))}"))')
        a.append(
            f'(instances(project "{project}"(path "/{doc}"(reference "{ref}")(unit 1)))))'
        )
        for i, (net, _, _) in enumerate(rows, 1):
            dx, dy = pin(ref, i)
            if net in ("ALERT", "NC"):
                a.append(
                    f'(no_connect(at {xx + dx:.3f} {yy + dy:.3f})(uuid "{uid(prefix + "nc" + net)}"))'
                )
                continue
            a.append(
                f'(label "{net}"(at {xx + dx:.3f} {yy + dy:.3f} {0 if dx else 180})(effects(font(size 1.1 1.1))(justify {"left" if dx else "right"} bottom)))'
            )
    for y, msg in notes:
        a.append(
            f'(text "{msg}" (at 22.86 {y} 0)(effects(font(size 1.7 1.7))(justify left bottom)))'
        )
    a.append('(sheet_instances(path "/"(page "1"))))')
    (directory / f"{project}.kicad_sch").write_text("\n".join(a) + "\n", encoding="utf8")


def schematic():
    write_sheet(DIR, "Monitor", parts, PIN_NAMES, {
        "J1": (38.10, 48.26),
        "U1": (121.92, 48.26),
        "C1": (223.52, 48.26),
        "J2": (38.10, 93.98),
    }, [
        (
            20.32,
            "TITANBOT V2    /    N01     HIGH-SIDE MONITOR    /    UNPOWERED PROTOTYPE",
        ),
        (
            137.16,
            "J1    1 from master SW     2 to RAW distribution.    Pick off VBUS at J1.2.",
        ),
        (
            144.78,
            "J2    3V3 power, local ground, SDA and SCL.    Existing pull-ups on host.    A1 high, A0 low gives 0x44.",
        ),
        (
            152.40,
            "U1    Pin 1 at lower left on component face.    Fit C1 across pins 10 and 11.    Do not populate B19.",
        ),
        (
            160.02,
            f"PCB    {BOARD_MM} mm FR4.    {ROUTE}.",
        ),
    ])


def generate():
    DIR.mkdir(exist_ok=True)
    (DIR / "Monitor.kicad_pro").write_text(
        (DIR.parent / "Titan.kicad_pro")
        .read_text()
        .replace("Titan.kicad_pro", "Monitor.kicad_pro")
        .replace("0.35", "0.20")
        .replace("0.45", "0.20")
    )
    schematic()
    panel()
    libraries(DIR, "Monitor")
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
