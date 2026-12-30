"""TB-U01. Coordinates in mm viewed from component side, y down from +Y."""

from dataclasses import dataclass
import json
import math

from design import table
from pcb import pt, libraries
from window_board import PARTS, ITEMS, DIR, circuit, variant

SIZE = (25.4, 62.23)
THICK = 1.57
WORLD = (48.30, 31.115, 58.0)
LAYERS = ("F.Cu", "B.Cu", "In1.Cu", "In2.Cu")
PLANE = {"GND": "In1.Cu", "V33": "In2.Cu"}


@dataclass(frozen=True)
class Pad:
    ref: str
    index: int
    net: str
    x: float
    y: float
    w: float
    h: float
    drill: float = 0

    @property
    def pos(self):
        return self.x, self.y

    @property
    def name(self):
        return f"{self.ref}.{self.index}"


class Layout:
    def __init__(self, bleed=False):
        self.bleed = bleed
        self.dest, self.name, self.revision = variant(bleed)
        circuit(bleed)
        self.pads = {}
        self.parts = {}
        self.tracks = []
        self.vias = []
        self.place()

    def part(self, ref, x, y, angle, body, pads):
        # Rotation in degrees clockwise in this drawing.
        assert angle in (0, 90, 180, 270)
        if angle % 180:
            body = (body[1], body[0], body[2])
        self.parts[ref] = (x, y, angle, *body)
        for i, (row, pin) in enumerate(zip(pads, PARTS[ref][2], strict=True), 1):
            u, v, w, h, *drill = row
            for _ in range(angle // 90):
                u, v, w, h = -v, u, h, w
            p = Pad(ref, i, pin[0], round(x + u, 4), round(y + v, 4), w, h, *drill)
            self.pads[p.name] = p

    def place(self):
        def pair(n, r, pitch, w, h):
            return [
                (s * r, s * ((n - 1) / 2 - i) * pitch, w, h)
                for s in (-1, 1)
                for i in range(n)
            ]

        # SOT361-1. Outer pins have wider lands and a 0.75 mm last pitch.
        pw = [
            (
                x,
                math.copysign(4.325, y) if abs(y) > 4 else y,
                w,
                0.6 if abs(y) > 4 else h,
            )
            for x, y, w, h in pair(14, 2.925, 0.65, 1.35, 0.4)
        ]
        self.part("U1", 5.65, 46.1, 180, (4.5, 9.8, 1.2), pw)
        for ref, x, y in (("U2", 7, 13), ("U3", 17, 19), ("U6", 10, 24)):
            dbv = pair(3, 1.30, 0.95, 1.1, 0.60)
            del dbv[4]
            self.part(ref, x, y, 0, (1.75, 3.05, 1.45), dbv)
        self.part("U4", 6.1, 37.9, 0, (2.1, 3.1, 1.3), pair(4, 1.9, 0.65, 1.10, 0.4))
        self.part("U5", 13.7, 48.3, 0, (4.5, 5.1, 1.2), pair(7, 2.9, 0.65, 1.5, 0.45))
        # DML0010A with asymmetric output pads. Pin 11 is the VIN paddle.
        self.part(
            "U7",
            12.5,
            32.9,
            90,
            (2.1, 3.1, 0.8),
            [(-0.975, i * 0.5, 0.45, 0.24) for i in range(-2, 3)]
            + [(0.975, i * 0.5, 0.45, 0.24) for i in (2, 1)]
            + [(0.975, -0.02 - i * 0.56, 0.49, 0.32) for i in range(3)]
            + [(0, 0, 1.16, 2.66)],
        )
        self.part(
            "Y1",
            4.55,
            54.45,
            0,
            (5.2, 3.4, 1.3),
            [
                (x, y, 1.7, 1.50)
                for x, y in ((-2.12, 1.1), (2.12, 1.1), (2.12, -1.1), (-2.12, -1.1))
            ],
        )
        self.part(
            "J1",
            11.305,
            60.325,
            0,
            (11.86, 2.2, 0),
            [(i * 2.54, 0, 1.7, 2.2) for i in range(-2, 3)],
        )
        self.part("J2", 8.765, 1.905, 0, (1.7, 2.2, 0), [(0, 0, 1.7, 2.2)])
        # Horizontal terminal. Face at x=0.22. The pilot draw assumes the
        # same 3.60 mm front-to-post dimension as the 815 STEP.
        self.part(
            "J3",
            3.87,
            31.165,
            0,
            (7.3, 7.5, 8.5),
            [(-0.05, y, 2.55, 2.55, 1.1) for y in (1.75, -1.75)],
        )
        for i in range(3):
            self.part(
                "J" + str(4 + i),
                21.45,
                55.235 - 2.54 * i,
                0,
                (7.62, 2.54, 2.54),
                [(u, 0, 1.75, 1.75, 1.02) for u in (-2.54, 0, 2.54)],
            )
        for ref, x, y, angle in (
            ("R1", 11.3, 15, 0),
            ("R2", 9, 28.2, 180),
            ("C1", 12.9, 17.4, 180),
            ("C2", 9.05, 34.25, 90),
            ("C3", 16.25, 35.5, 270),
            ("C4", 15.67 if self.bleed in ("drain", "loop", "edge") else 15.95, 31.925, 0),
            ("C5", 1.05, 50.2, 270),
            ("C6", 8.3, 10.55, 0),
            ("C7", 18.3, 16.6, 0),
            ("C8", 6.7, 35.85, 180),
            ("C9", 14.6, 44.9, 180) if self.bleed in ("drain", "loop", "edge") else ("C9", 16, 44.9, 0),
            ("C10", 11.3, 21.55, 0),
            ("C11", 3.23, 57.55, 0),
            ("C12", 10.8, 30.25, 180),
        ):
            if ref in ("C1", "C2", "C3"):
                body = (3.4, 1.8, 1.8)
                dims = (1.45, 1.15, 1.8)
            elif ref == "C4":
                body = (2.2, 1.45, 0.89 if self.bleed else 1.45)
                dims = (1.0, 1.0, 1.45)
            else:
                body = (1.7, 0.95, 0.6 if ref[0] == "R" else 0.95)
                dims = (0.8, 0.90, 0.95)
            gap, w, h = dims
            self.part(ref, x, y, angle, body, [(-gap, 0, w, h), (gap, 0, w, h)])
        if self.bleed in ("drain", "loop", "edge"):
            self.part("U12", 21.6, 12.1, 0, (2.1, 2.1, .9), pair(4, 1.55, .5, .85, .3))
            self.part("U13", 14.55, 6.0, 0, (1.75, 3.05, 1.45), pair(3, 1.3, .95, 1.1, .6))
            self.part("U14", 14.55, 11.4, 0, (2.1, 2.1, .9), pair(4, 1.55, .5, .85, .3))
            self.part("U15", 3.4, 6.3, 0, (2.1, 3.1, 1.3), pair(4, 1.9, .65, 1.1, .4))
            for j, (cx, cy) in enumerate([(22.35,9.95), (18.1,6.0), (15.3,9.25), (4.5,3.7)]):
                self.part(f"C{j+14}", cx, cy, 0 if j == 1 else 180, (1.7,.95,.95),
                          [(-.8,0,.9,.95),(.8,0,.9,.95)])
            for i in range(3):
                self.part(f"R{i+9}", 22.65, 2.05 + 2.65*i, 0, (1.7,.95,.6),
                          [(-.8,0,.9,.95),(.8,0,.9,.95)])
            self.part("U8", 14.55, 24.1, 0, (2.1, 2.1, 0.9), pair(4, 1.55, 0.5, 0.85, 0.3))
            self.part("C13", 15.3, 21.95, 180, (1.7, .95, .95),
                      [(-.8, 0, .9, .95), (.8, 0, .9, .95)])
            for i in range(3):
                y = 24.9 + 6.55*i
                self.part(f"U{i+9}", 21.15, y, 0, (4.6, 4.5, 2.3),
                          pair(2, 3, 2.54, 1.6, 0.90))
                self.part(f"R{i+3}", 22.7, y-3.28, 0, (3.4,1.8,.7),
                          [(-1.45,0,1.15,1.8),(1.45,0,1.15,1.8)])
                self.part(f"R{i+6}", 18.90, y-3.28, 0, (1.7,.95,.6),
                          [(-.8,0,.9,.95),(.8,0,.9,.95)])
        elif self.bleed:
            for i in range(4):
                self.part(
                    f"R{i+3}", 21.6, 25.5 + 3.65*i, 0, (3.2, 1.7, 0.65),
                    [(-1.45, 0, 1.15, 1.8), (1.45, 0, 1.15, 1.8)],
                )
        if self.bleed in ("loop","edge"):
            self.part("U16", 9.2, 6.5, 0, (2.1,2.1,.9), pair(4,1.55,.5,.85,.30))
            self.part("U17", 3.1, 17.45, 0, (1.75,3.05,1.45),
                      [(-1.30,-.95,1.10,.60), (-1.30,.95,1.10,.60), (1.30,0,1.10,.60)])
            for ref,x,y in [("R12",4.8,9.05),("C18",10,4.45),("C19",4.3,19.65)]:
                self.part(ref,x,y,180,(1.7,.95,.6 if ref=="R12" else .95),
                          [(-.8,0,.9,.95),(.8,0,.9,.95)])
            self.part("J7", 2.05, 10.7, 0, (1.7,2.2,0), [(0,0,1.7,2.2)])
        if self.bleed=="edge":
            self.part("U18",10.95,42.95,270,(1.75,3.05,1.45),pair(3,1.3,.95,1.1,.6))
            self.part("C20",9.25,40.3,180,(1.7,.95,.95),[(-.8,0,.9,.95),(.8,0,.9,.95)])
        assert set(self.parts) == set(PARTS)

    def line(self, net, width, *points, side=0):
        points = [self.pads[p].pos if isinstance(p, str) else p for p in points]
        for a, b in zip(points, points[1:]):
            if math.dist(a, b) > 0.0001:
                self.tracks.append((net, side, width, a, b))

    def via(self, net, x, y):
        self.vias.append((net, x, y))
        return x, y

    def fixed(self):
        # Incoming power necks only at the switch. Tie both VIN pins including
        # the exposed pad. Keep all open holes outside paste apertures.
        self.line("VS", 2.35, "J3.1", (9.8, 32.915))
        self.line("VS", 1.05, (9.8, 32.915), "U7.11")
        self.line("VS", 0.22, "U7.3", "U7.11")
        self.line("VS", 0.22, "U7.4", (12, 32.6))
        self.line("VS", 0.3, "U7.4", (12, 31.35), "C12.1")
        self.line("VS", 0.65, "C2.1", (9.05, 32.915))
        self.line("VS", 0.22, "U7.4", "U7.3")
        self.line("VOUT", 0.35, "U7.8", "U7.9", "U7.10")
        for i in (8, 9, 10):
            p = self.pads[f"U7.{i}"]
            self.line("VOUT", 0.36, p.pos, (p.x, 35.6))
        self.line("VOUT", 1.43, (13.08, 34.7), (13.08, 36.0))
        self.line("VOUT", 1.2, (13.08, 36), (14.03, 36.95), "C3.1")
        if self.bleed in ("drain", "loop", "edge"):
            self.line("VOUT", 3.6, (13.08,36.5), (13.08,38.63), (21.0,46.55), (21.45,46.55))
        else:
            self.line("VOUT", 3.4, (13.08, 36.5), (14.55, 37.97))
            self.line("VOUT", 5.0, (14.55, 37.97), (21.45, 44.87), (21.45, 46.55))
        self.line("VOUT", 2.15, (21.45, 46.55), "J6.2", "J5.2", "J4.2")
        if self.bleed in ("drain", "loop", "edge"):
            self.line("VOUT", 1.70, (21.25,20.25), "R3.1", "R4.1", "R5.1", (21.25, 44.67))
            for i in range(3):
                y = self.pads[f"R{i+3}.2"].y
                self.line(f"D{i+1}", 1.55, (24.15,y-.61), (24.15,y+2.56))
                self.line(f"D{i+1}", 1.25, (23.66,y-.4), (23.66,y+2.40))
            self.line("V33", .26, "U8.8", "C13.1")
        elif self.bleed:
            # Independent ground vias. Land the bus on switched copper,
            # downstream of U7, clear of the C3 bypass return.
            # Balance the thermal mass on both ends of the 1206 lands.
            # Spread top copper to the switch output and the four GND vias.
            self.line("VOUT", 2.6, (19.55, 25.5), (19.55, 42.97))
            self.line("GND", 2.6, (23.18, 25.5), (23.18, 36.45))
        self.line("SLEW", 0.20, "U7.1", "C4.1")
        self.line("GND", 0.21, "U7.6", "U7.7")
        self.line("GND", 0.23, "U7.6", self.via("GND", 10.8, 34.65))
        self.line(
            "POWER", 0.20, "U7.5", (11.5, 31.55), (10.75, 30.8), (10.75, 29.15), "R2.1"
        )
        # Strap address and clock pins, then bypass adjacent logic parts.
        if self.bleed=="edge":
            self.line("V33", .23, "U18.5", (10.95,40.7), "C20.1")
        for start, end in ([(1, 5)] if self.bleed=="edge" else [(1, 5), (23, 24)]):
            self.line("GND", 0.25, f"U1.{start}", f"U1.{end}")
        if self.bleed in ("drain", "loop", "edge"):
            for j in range(4):
                self.line("V33", .23, f"U{j+12}.{5 if j==1 else 8}", f"C{j+14}.1")
            self.line("V33", .23, "U15.7", "U15.8")
            if self.bleed in ("loop","edge"):
                self.line("V33", .23, "U16.8", "C18.1")
                self.line("RESET_N", .18, "U15.6",(6.01,6.625),(6.385,6.25),"U16.2")
                self.line("RESET_N", .18, "U16.2",(8.5,6.25),(9,6.75),"U16.6")
                self.line("SEND", .18, "U16.3", (6.83,6.75), (6.44,7.14), (6.44,8.21), "R12.1")
                self.line("LOOP", .18, "R12.2", "J7.1")
                self.line("V33", .23, "U17.3", "C19.1")
        else:
            self.line("GND", 0.25, "U5.12", "U5.13")
        self.line("V33", 0.23, "U4.7", "U4.8", "C8.1")
        self.line("V33", 0.28, "U5.14", "C9.1")
        self.line("V33", 0.28, "U1.28", "C5.1")
        for n, i in ((2, 6), (3, 7), (6, 10)):
            self.line(
                "V33",
                0.28,
                f"U{n}.5",
                (self.pads[f"U{n}.5"].x, self.pads[f"C{i}.1"].y),
                f"C{i}.1",
            )
        self.line("V33", 0.26, "Y1.1", "C11.1")
        self.line("V33", 0.26, "Y1.4", "Y1.1")
        self.line("XO", 0.22, "Y1.3", (6.67, 51.7), (3.345, 48.375), "U1.25")

        # Escape the two inner gate outputs underneath U5 so the common
        # permit can stay continuous across all three inputs.
        self.line("PWM0", 0.18, "U5.3", self.via("PWM0", 12.25, 47.65))
        self.line("PWM1", 0.18, "U5.6", self.via("PWM1", 12.25, 49.6))
        self.line(
            "RUN",
            0.18,
            "U5.2",
            (12.6, 47.0),
            (13.0, 47.4),
            (13, 48.55),
            (12.6, 48.95),
            "U5.5",
        )
        self.line("RUN", 0.18, (13.0, 48.55), (13.4, 48.95), "U5.9")

        self.line(
            "PWM0",
            0.18,
            (12.25, 47.65),
            (11.5, 48.4),
            (11.5, 50.25),
            (16.485, 55.235),
            "J4.1",
            side=1,
        )
        self.line("PWM1", 0.18, (12.25, 49.6), (15.345, 52.695), "J5.1", side=1)

    def write(self):
        table(
            self.dest / "pads.csv",
            "part pin net X_mm Y_down_mm width_mm height_mm drill_mm".split(),
            [
                (p.ref, p.index, p.net, p.x, p.y, p.w, p.h, p.drill)
                for p in self.pads.values()
            ],
        )
        table(
            self.dest / "placement.csv",
            "part value x_mm y_down_mm clockwise_deg width_mm length_mm height_mm".split(),
            [(ref, PARTS[ref][0], *values) for ref, values in self.parts.items()],
        )
        board(self)


def board(pcb):
    refs = pcb.parts

    def pad_net(p):
        if p.net == "NC":
            signal = PARTS[p.ref][2][p.index - 1][1]
            return f"unconnected-({p.ref}-{signal}-Pad{p.index})"
        return p.net

    nets = sorted({pad_net(p) for p in pcb.pads.values()})
    names = {n: i + 1 for i, n in enumerate(nets)}

    def net(n):
        full = n if n.startswith("unconnected-") else "/" + n
        return f'(net {names[n]} "{full}")'

    pro = json.loads((DIR.parent / "Titan.kicad_pro").read_text())
    pro["meta"]["filename"] = f"{pcb.name}.kicad_pro"
    pro["board"]["design_settings"]["rules"].update(
        min_clearance=0.15,
        min_track_width=0.16,
        min_hole_clearance=0.20,
        min_copper_edge_clearance=0.40,
        min_via_diameter=0.6,
        min_through_hole_diameter=0.30,
    )
    pro["net_settings"]["classes"][0].update(
        clearance=0.15, track_width=0.18, via_diameter=0.6, via_drill=0.3
    )
    (pcb.dest / f"{pcb.name}.kicad_pro").write_text(json.dumps(pro, indent=2) + "\n")
    a = [
        f'(kicad_pcb (version 20240108) (generator "pcbnew") (general (thickness {THICK}))',
        '(paper "A4")(layers (0 "F.Cu" signal)(1 "In1.Cu" power)(2 "In2.Cu" power)(31 "B.Cu" signal)(35 "F.Paste" user)(38 "B.Mask" user)(39 "F.Mask" user)(36 "B.SilkS" user "b.silkscreen")(37 "F.SilkS" user "f.silkscreen")(44 "Edge.Cuts" user)(49 "F.Fab" user))',
        '(setup (pad_to_mask_clearance 0))(net 0 "")',
        *(net(n) for n in nets),
        f'(gr_rect(start {pt((0, 0))})(end {pt(SIZE)})(stroke(width .10)(type default))(fill none)(layer "Edge.Cuts"))',
    ]
    for ref, (x, y, angle, w, h, height) in refs.items():
        kind = "through_hole" if ref in ("J3", "J4", "J5", "J6") else "smd"
        a.append(f'(footprint "TB:{ref}" (layer "F.Cu")(at {pt((x, y))})(attr {kind})')
        value = (
            PARTS[ref][0]
            if ref[0] not in "RC"
            else next(r[-1].split()[0] for r in ITEMS if r[0] == ref)
        )
        for field, val in [("reference", ref), ("value", value)]:
            a.append(
                f'(fp_text {field} "{val}" (at 0 0)(layer "F.Fab") hide (effects(font(size .7 .7)(thickness .12))))'
            )
        a.append(
            f'(fp_rect(start {-w / 2} {-h / 2})(end {w / 2} {h / 2})(stroke(width .08)(type default))(fill none)(layer "F.Fab"))'
        )
        for p in pcb.pads.values():
            if p.ref != ref:
                continue
            spec = "smd roundrect"
            options = '(layers "F.Cu" "F.Paste" "F.Mask")(roundrect_rratio .10)'
            if p.drill:
                spec = "thru_hole " + ("rect" if p.index == 1 else "circle")
                options = f'(drill {p.drill})(layers "*.Cu" "*.Mask")'
            elif ref.startswith("J"):
                options = '(layers "F.Cu" "F.Mask")(roundrect_rratio .10)'
            elif ref == "U7" and p.index == 11:
                options = '(layers "F.Cu" "F.Mask")(roundrect_rratio .04)(solder_mask_margin -.03)'
            elif ref == "U7" and p.index >= 8:
                options = '(layers "F.Cu" "F.Paste" "F.Mask")(roundrect_rratio .08)(solder_mask_margin -.02)(solder_paste_margin -.02)'
            elif ref == "U7":
                options += "(solder_mask_margin .05)"
            a.append(
                f'(pad "{p.index}" {spec}(at {p.x - x:.4f} {p.y - y:.4f})(size {p.w} {p.h}){options}{net(pad_net(p))})'
            )
        if ref == "U7":
            for u in (-0.674, 0.674):
                a.append(
                    f'(pad "" smd roundrect(at {u} 0)(size 1.148 1.02)(layers "F.Paste")(roundrect_rratio .05))'
                )
        a.append(")")
    for n, side, width, x, y in pcb.tracks:
        a.append(
            f'(segment(start {pt(x)})(end {pt(y)})(width {width})(layer "{LAYERS[side]}")(net {names[n]}))'
        )
    for n, x, y in pcb.vias:
        a.append(
            f'(via(at {pt((x, y))})(size .6)(drill .3)(layers "F.Cu" "B.Cu")(net {names[n]}))'
        )
    for n, layer in PLANE.items():
        a.append(
            f'(zone(net {names[n]})(net_name "/{n}")(layer "{layer}")(hatch edge .5)(connect_pads yes (clearance .25))(min_thickness .20)(filled_areas_thickness no)(fill yes(thermal_gap .3)(thermal_bridge_width .3))(polygon(pts(xy 120.48 90.48)(xy 144.92 90.48)(xy 144.92 151.75)(xy 120.48 151.75))))'
        )
    header = 1.6 if pcb.bleed in ("drain", "loop", "edge") else 5
    for text, x, y in [
        ("TB-" + pcb.revision, 15, header),
        ("SERVO", 15, header+1.6 if pcb.bleed in ("drain", "loop", "edge") else 7),
        ("S", 18.91, 57.8),
        ("+", 21.45, 57.8),
        ("-", 23.99, 57.8),
        ("+", 1.5, 36.3),
        ("-", 1.5, 26),
    ]:
        a.append(
            f'(gr_text "{text}"(at {pt((x, y))})(layer "F.SilkS")(effects(font(size .85 .85)(thickness .14))))'
        )
    for ref, (x, y, angle, w, h, _) in refs.items():
        if ref[0] in "UY":
            p = pcb.pads[ref + ".1"]
            tx = p.x + (0 if ref == "Y1" else (-1 if p.x < x else 1) * (p.w / 2 + 0.42))
            ty = p.y if ref != "Y1" else p.y + 1.18
            if ref == "U18":
                tx,ty=p.x,p.y+1.02
            if ref == "U3":
                tx, ty = p.x, p.y - 0.92
            if ref in ("U9", "U10", "U11"):
                tx, ty = p.x, p.y - .94
            if ref == "U7":
                tx, ty = p.x + (0.29 if pcb.bleed in ("drain", "loop", "edge") else 0.55), p.y - 0.6
            a.append(
                f'(gr_circle(center {pt((tx, ty))})(end {pt((tx + 0.14, ty))})(stroke(width .12)(type default))(fill solid)(layer "F.SilkS"))'
            )
    for txt, x, y in [
        ("G", 6.225, 58.25),
        ("OE", 8.765, 58.25),
        ("C", 11.305, 58.25),
        ("D", 13.845, 58.25),
        ("3V3", 16.385, 58.25),
        ("OE", 11.6, 1.9),
        *([("A" if pcb.bleed=="edge" else "Z", 1.05, 13.4)] if pcb.bleed in ("loop","edge") else []),
        ("U1", 5.65, 40.45),
        ("U5", 13.85, 51.95),
        ("U4", 1.6, 38.0),
        ("U7", 15.55, 30.0),
        ("U2", 3.0, 13.0),
        ("U3", 20.8, 19.0),
        ("U6", 6.5, 24.0),
    ]:
        a.append(
            f'(gr_text "{txt}"(at {pt((x, y))})(layer "F.SilkS")(effects(font(size .8 .8)(thickness .13))))'
        )
    a.append(")")
    (pcb.dest / f"{pcb.name}.kicad_pcb").write_text("\n".join(a) + "\n")
    libraries(pcb.dest, pcb.name)


def generate(bleed=False):
    from window_route import route

    pcb = Layout(bleed)
    pcb.fixed()
    route(pcb)
    pcb.write()
    return pcb


if __name__ == "__main__":
    generate()
