"""TB-P01. Drop-in 16 mm ADC carrier for five insulated 223Fµ5183 probes."""

from design import ROOT, table
from monitor_board import write_sheet
from pcb import libraries, pt

DIR = ROOT / "electronics/thermal"
TITLE = "Thermal"
NAMES = "CH0 CH1 CH2 CH3 CH4 CH5 CH6 CH7 GND REF COM A0 A1 SCL SDA VDD".split()
NETS = "T0 T1 T2 T3 T4 GND V33 GND GND V33 GND GND GND SCL SDA V33".split()
LOCATIONS = (
    "Right driver",
    "Left driver",
    "Logic regulator",
    "Servo regulator",
    "Motor regulator",
)
X1, X2 = 7.35, 13.15


def row(i):
    return round(1.08 + 2.24 * i, 3)


def pin(i):
    return round(4.20 + 0.65 * i, 3)


parts = {
    "U1": (
        "ADS7828E/250",
        [(n, X1 if i < 8 else X2, pin(min(i, 15 - i))) for i, n in enumerate(NETS)],
    ),
    "J1": (
        "TEMP",
        [
            (n, round(3 + 2.54 * i, 2), 13.0)
            for i, n in enumerate(["V33", "GND", "SCL", "SDA"])
        ],
    ),
    "C6": ("100n", [("V33", 13.15, 2.85), ("GND", 14.2, 2.85)]),
    "C7": ("100n", [("V33", 14.5, 8.1), ("GND", 14.5, 9.15)]),
}
for i, label in enumerate(LOCATIONS):
    y = row(i)
    n = f"T{i}"
    parts[f"J{i + 2}"] = (label, [(n, 1.08, y), ("GND", 1.08, y + 1.10)])
    parts[f"C{i + 1}"] = ("100n", [(n, 2.64, y), ("GND", 2.64, y + 1.05)])
    parts[f"R{i + 1}"] = ("22k 0.1%", [(n, 3.69, y), ("V33", 3.69, y + 1.05)])


def geometry(ref):
    # land width, height and finished hole
    if ref == "J1":
        return 1.45, 1.45, 0.6
    if ref.startswith("J"):
        return 0.86, 0.86, 0.40
    if ref == "U1":
        return 1.50, 0.45, 0.0
    return 0.57, 0.60, 0.0


def panel():
    index = {n: i for i, n in enumerate(sorted(set(NETS)), 1)}
    a = [
        '(kicad_pcb (version 20241229) (generator "pcbnew") (general (thickness 1.6))',
        '(paper "A4")(layers (0 "F.Cu" signal)(31 "B.Cu" signal)(35 "F.Paste" user)(38 "B.Mask" user)(39 "F.Mask" user)(36 "B.SilkS" user "b.silkscreen")(37 "F.SilkS" user "f.silkscreen")(44 "Edge.Cuts" user))',
        '(setup (pad_to_mask_clearance 0))(net 0 "")',
    ]
    a.extend(f'(net {i} "{n}")' for n, i in index.items())
    a.append(
        f'(gr_rect(start {pt((0, 0))})(end {pt((16, 16))})(stroke(width 0.1)(type default))(fill none)(layer "Edge.Cuts"))'
    )
    for ref, (value, pads) in parts.items():
        _, x0, y0 = pads[0]
        w, h, drill = geometry(ref)
        style = "through_hole" if drill else "smd"
        a.append(
            f'(footprint "TB:{ref}" (layer "F.Cu")(at {pt((x0, y0))})(attr {style})'
        )
        for field, v in [("reference", ref), ("value", value)]:
            a.append(
                f'(fp_text {field} "{v}" (at 0 0)(layer "F.SilkS") hide (effects(font(size 1 1)(thickness 0.15))))'
            )
        for i, (n, x, y) in enumerate(pads, 1):
            pad = "thru_hole circle" if drill else "smd roundrect"
            extra = (
                f'(drill {drill})(layers "*.Cu" "*.Mask")'
                if drill
                else '(layers "F.Cu" "F.Paste" "F.Mask")(roundrect_rratio .11)'
            )
            a.append(
                f'(pad "{i}" {pad}(at {x - x0:.3f} {y - y0:.3f})(size {w} {h}){extra}(net {index[n]} "{n}"))'
            )
        a.append(")")

    def trace(n, *path, b=False, w=0.21):
        for p, q in zip(path, path[1:]):
            if p == q:
                continue
            a.append(
                f'(segment(start {pt(p)})(end {pt(q)})(width {w})(layer "{"B" if b else "F"}.Cu")(net {index[n]}))'
            )

    def via(n, x, y):
        a.append(
            f'(via(at {pt((x, y))})(size .60)(drill .30)(layers "F.Cu" "B.Cu")(net {index[n]}))'
        )

    paths = [
        [(4.96, row(0)), (5.95, 2.07), (5.95, 3.60), (6.55, pin(0))],
        [(4.85, row(1)), (5.35, 3.82), (5.35, 4.35), (5.85, pin(1))],
        [],
        [(4.8, row(3)), (5.4, 7.2), (5.4, 6.6), (5.85, pin(3))],
        [(5.0, row(4)), (5.95, 9.09), (5.95, 7.2), (6.35, pin(4))],
    ]
    for i, turns in enumerate(paths):
        y = row(i)
        trace(f"T{i}", (1.08, y), (2.64, y), (3.69, y), *turns, (X1, pin(i)))
        trace("GND", (1.08, y + 1.1), (2.64, y + 1.05))
        trace("V33", (3.69, y + 1.05), (4.44, y + 1.05))
        via("V33", 4.44, y + 1.05)
    trace(
        "V33",
        (3.0, 13.0),
        (3.0, 12.53),
        *[(4.44, row(i) + 1.05) for i in reversed(range(5))],
        (11.63, 2.13),
        (12.35, 2.85),
        b=True,
        w=0.3,
    )
    via("V33", 12.35, 2.85)
    trace("V33", (12.35, 2.85), (13.15, 2.85), (X2, 4.2), w=0.3)
    trace("GND", (14.2, 2.85), (14.98, 2.85), w=0.28)
    via("GND", 14.98, 2.85)
    for y in [pin(5), pin(7)]:
        trace("GND", (X1, y), (8.63, y))
        via("GND", 8.63, y)
    trace("GND", (X2, 6.15), (X2, 6.8), (X2, 7.45))
    trace("GND", (X2, 6.15), (11.72, 6.15))
    via("GND", 11.72, 6.15)
    trace("GND", (X2, 8.75), (14.1, 8.75), (14.5, 9.15), (14.5, 9.92))
    via("GND", 14.5, 9.92)
    trace("V33", (X1, 8.1), (10.18, 8.1), (X2, 8.1), (14.5, 8.1), w=0.26)
    via("V33", 10.18, 8.1)
    trace("V33", (10.18, 8.1), (10.18, 2.13), b=True, w=0.28)
    trace("SCL", (X2, 5.5), (11.02, 5.5), (11.02, 6.93))
    via("SCL", 11.02, 6.93)
    trace("SCL", (11.02, 6.93), (11.02, 10.06), (8.08, 13.0), b=True)
    trace(
        "SDA",
        (X2, 4.85),
        (14.4, 4.85),
        (15.33, 5.78),
        (15.33, 10.15),
        (12.48, 13.0),
        (10.62, 13.0),
    )
    # Ground return across the backside of each divider and digital terminal.
    g = index["GND"]
    a.append(
        f'(zone(net {g})(net_name "GND")(layer "B.Cu")(hatch edge .5)(connect_pads yes (clearance .25))(min_thickness .2)(filled_areas_thickness no)(fill yes(thermal_gap .3)(thermal_bridge_width .3))(polygon(pts(xy 120.55 90.55)(xy 135.45 90.55)(xy 135.45 105.45)(xy 120.55 105.45))))'
    )
    for msg, x, y in [
        ("TB-P01", 8.2, 1.08),
        ("1", 7.38, 3.27),
        ("3V", 3, 14.83),
        ("G", 5.54, 14.83),
        ("C", 8.08, 14.83),
        ("D", 10.62, 14.83),
        ("T4", 4.97, 11.47),
        ("22K", 13.73, 14.6),
    ]:
        a.append(
            f'(gr_text "{msg}"(at {pt((x, y))})(layer "F.SilkS")(effects(font(size .8 .8)(thickness .12))))'
        )
    (DIR / "Thermal.kicad_pcb").write_text("\n".join(a) + " )\n")


def generate():
    DIR.mkdir(exist_ok=True)
    (DIR / "Thermal.kicad_pro").write_text(
        (DIR.parent / "monitor/Monitor.kicad_pro")
        .read_text()
        .replace("Monitor.kicad_pro", "Thermal.kicad_pro")
    )
    loc = {
        "U1": (55.88, 45.72),
        "J1": (55.88, 109.22),
        "C6": (55.88, 142.24),
        "C7": (55.88, 157.48),
    }
    for i in range(5):
        for name, x in [("J", 139.7), ("R", 190.5), ("C", 236.22)]:
            loc[name + str(i + (2 if name == "J" else 1))] = (x, 45.72 + i * 25.4)
    write_sheet(
        DIR,
        TITLE,
        parts,
        NAMES,
        loc,
        [
            (
                20.32,
                "TITANBOT V2    /    P01     LOCAL TEMPERATURE INPUTS    /    UNPOWERED PROTOTYPE",
            ),
            (
                175.26,
                "J1 uses the TEMP cable. Address 0x48. CH5 and CH7 read low, CH6 reads high. External VDD reference only.",
            ),
            (
                182.88,
                "J2 to J6 use insulated 223F micro 5183 probes. Pin 1 signal, pin 2 return. Keep leads paired. No motor returns.",
            ),
        ],
    )
    panel()
    libraries(DIR, TITLE)
    table(
        DIR / "placement.csv",
        "reference value pin net x_mm y_down_mm".split(),
        [
            [ref, v, i, n, x, round(y, 4)]
            for ref, (v, pads) in parts.items()
            for i, (n, x, y) in enumerate(pads, 1)
        ],
    )


if __name__ == "__main__":
    generate()
