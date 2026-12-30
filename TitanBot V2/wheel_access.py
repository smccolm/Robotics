"""Fixture access and assembly checks for the handed wheel drawing."""

import sys
import hashlib
import cadquery as cq
from design import OUT, table, MOTOR_Y
import mecanum as g
import mecanum_cad as m
import retainer as h
import spring_cad as sc
from mecanum_cad import tube, O, X, Y, Z
from wheel_process import FOLDER, HANDS, spin, access
import axle_cad


def tooling():
    blade = cq.Workplane("XY").box(2.24, 0.36, 1.15).translate((0, 0, -12.07))
    return blade.union(blade.rotate(O, Z, 90)).union(tube(1.42, -41, -12.57))


def shaft():
    return h.through_shaft().val().rotate(O, Y, -90).translate((0, 25.5, 0)).rotate(O, X, 90)


def stock(hand):
    rim = m.body().val().Solids()[0]
    components = [spin(access(hand), i) for i in range(9)]
    components.extend(m.receiver().val().translate((x, y, 0)) for x, y in g.positions())
    part = rim.fuse(*components)
    assert part.isValid() and len(part.Solids()) == 1
    assert abs(part.Volume() - rim.Volume() - sum(c.Volume() for c in components)) < 0.25
    return part


def assembled():
    # Use STEP round trips for the two mouldings and each independent
    # machined component. The local wheel origin stays on the split plane.
    def read(tag):
        return cq.importers.importStep(str(FOLDER / (tag + ".step"))).val()

    for hand, name in HANDS.items():
        wheel = cq.Assembly(name="Wheel_L_" + name.replace("-", "_"))

        def add(part, key, colour):
            wheel.add(part, name=key, color=cq.Color(colour))

        add(read("K03-" + name + "-in"), "K03", "gray25")
        add(read("L04-" + name + "-out"), "L04", "gray25")
        add(read("K01-cap"), "K01", "ivory")
        screw = read("L08-screw")
        for i, (x, y) in enumerate(g.positions()):
            add(screw.translate((x, y, 0)), f"L08_{i + 1}", "gray60")
        for tag, tint in [("L07-roller", "gray12"), ("L06-pin", "gray80"), ("L05-plug", "orange")]:
            part = read(tag)
            if tag == "L05-plug":
                part = part.translate((0, 0, 16.90))
            placed = part.rotate(O, Y, 45 * hand).translate((0, 24.8, 0))
            for i in range(9):
                add(spin(placed, i), tag[:3] + "_" + str(i + 1), tint)
        path = FOLDER / ("Wheel-L-" + name + ".step")
        wheel.export(str(path))
        imported = cq.importers.importStep(str(path)).val()
        assert imported.isValid() and len(imported.Solids()) == 35
        print(name, len(imported.Solids()), imported.Volume(), flush=True)


def export():
    from wheel_study import check_mesh

    files = []

    def part(tag, p, n):
        path = FOLDER / (tag + ".step")
        cq.exporters.export(p, str(path))
        check = cq.importers.importStep(str(path)).val()
        assert (
            check.isValid() and len(check.Solids()) == 1 and abs(check.Volume() - p.Volume()) < 0.01
        )
        for f in (path, path.with_suffix(".stl")):
            if f.suffix == ".stl":
                check.exportStl(
                    str(f),
                    tolerance=0.002 if tag.startswith("L07") else 0.008,
                    angularTolerance=0.045 if tag.startswith("L07") else 0.075,
                    relative=False,
                )
                check_mesh(f, check.Volume())
            files.append(
                [f.name, n, round(check.Volume(), 6), hashlib.sha256(f.read_bytes()).hexdigest()]
            )
            print(files[-1], flush=True)

    part("L05-plug", tube(0.89, 0, 0.8).val(), 36)
    part("L06-pin", m.pin().val(), 36)
    part("L07-roller", m.barrel().val(), 36)
    part("L08-screw", m.screw().val(), 20)
    for hand, name in HANDS.items():
        part("L04-" + name + "-out", stock(hand), 2)
    table(FOLDER / "assembly-parts.csv", "file qty mm3 sha256".split(), files)
    from wheel_study import hub_schedule

    hub_schedule(FOLDER)


def checks():
    guide = sc.cup(4.39).val()
    file = sc.SP / "D063_Short_cup.step"
    cq.exporters.export(guide, str(file))
    check = cq.importers.importStep(str(file)).val()
    assert check.isValid() and abs(check.Volume() - guide.Volume()) < 1e-5
    rows = []

    def compare(a, b, label, phase=0, negative=False):
        v = a.intersect(b).Volume()
        print(label, phase, round(v, 6), flush=True)
        rows.append([label, phase, round(v, 8), int(negative), int((v > 1.0e-5) == negative)])

    # Discrete rotation check at a full pitch, plus partial engagement.
    # With an ideal matched helical thread, translating one pitch per turn
    # preserves phase along the constant-profile portion of the screw.
    rec = m.receiver().val()
    screw = m.screw().val()
    for n in [0, 0.125, 0.25, 0.5, 0.75, 1, 4.25, 8.5, 12.75, 13]:
        compare(screw.rotate(O, Z, -360 * n).translate((0, 0, -0.4 * n)), rec, "M2 screw", n)
    compare(screw.translate((0, 0, -0.20)), rec, "M2 wrong phase", 0.5, True)
    compare(tooling().val(), screw, "cross bit")
    for x, y in g.positions():
        # Envelope of the driver shaft AND the rotating screw head.
        # This extends to the seated head datum. Other heads sit at least
        # 2*POST*sin(pi/5) away. Roller bodies are installed later.
        swept = tube(1.87, -62, -g.LAND).val().translate((x, y, 0))
        compare(swept, m.socket().val(), "driver / hub", round(x, 4))
        for hand in HANDS:
            compare(swept, m.web(hand, -1).val(), "driver / web " + HANDS[hand], round(x, 4))
        compare(
            tube(0.975, -40, 0.0).val().translate((x, y, 0)),
            m.socket().val(),
            "screw passage",
            round(x, 4),
        )
    # K01 Ø29.6 stays inside the rim ID. Test the complete approach envelope.
    compare(tube(14.8, 9.6, 44, 1.72).val(), m.body().val(), "white face")
    # Assembly datum is now on the robot centre line. Work on one removed
    # output shaft with its encoder from the short end. No motor in situ.
    rod = h.tie(sc.EXTEND).val().translate((0, 0, h.SHAFT_IN))
    encoder = axle_cad.disk().val().translate((0, 0, 7.40))
    sleeve = h.sleeve(sc.RECESS).val().translate((0, 0, g.FACE))
    rotor = shaft()
    bore = tube(0.8, 7.20, 104).val()
    compare(bore, rotor, "drawbar passage")
    compare(bore, encoder, "encoder passage")
    compare(bore, sleeve, "sleeve passage")
    compare(tube(4.3, -15, 7.20).val(), encoder, "5.5 AF counterhold")
    # From rest back out of engagement. Include the pinched shaft ends.
    for dx in [0, 0.25, 1.0, 3.0, 5.0, 7.5, 8.0]:
        compare(encoder.translate((0, 0, -dx)), rotor, "shutter insertion", dx)
        compare(sleeve.translate((0, 0, dx)), rotor, "D061 insertion", dx)
    for dx in [0, 0.20, 0.50, 1.0, 3.0, 6.0, 10.0, 12.0, 13.0]:
        hub = m.socket().val().translate((0, 0, MOTOR_Y + dx))
        compare(hub, sleeve, "hex slide", dx)
    compare(
        m.socket().val().rotate(O, Z, 10).translate((0, 0, MOTOR_Y)),
        sleeve,
        "key out of phase",
        10,
        True,
    )
    # Gauge through the ring ID for the whole key and neck. Bound both
    # cup and cap tools and test the rotating locknut against its thread.
    compare(tube(4.079, h.STOP - sc.RECESS, 90, 4.077).val(), sleeve, "D062 key passage")
    cap = h.cap().val().translate((0, 0, h.CAP_FACE))
    for dx in (0.41, 0.42):
        compare(
            cap.translate((0, 0, dx)), guide.translate((0, 0, sc.NUT)), "short cup", dx, dx > 0.41
        )
    compare(
        tube(1.51, h.CAP_FACE - 9.60, 100, 1.06).val(),
        m.body().val().translate((0, 0, MOTOR_Y)),
        "cap pilot",
    )
    compare(
        tube(1.51, h.CAP_FACE - 9.60, 100, 1.06).val(),
        m.insert().val().translate((0, 0, MOTOR_Y)),
        "cap face",
    )
    nut, nylon = h.locknut()
    for n in [0, 0.125, 0.25, 0.5, 0.75, 1, 3.5, 5, 7.5, 8.0]:
        for label, a in [("M1.6 nut", nut), ("M1.6 insert", nylon)]:
            p = a.val().rotate(O, Z, 360 * n).translate((0, 0, sc.NUT + n * h.PITCH))
            compare(rod, p, label, n)
    for i in range(11):
        t = i / 10
        shift = 0.2 * (1 - t)
        length = 5.5 - 0.7 * t
        face = sc.SEAT + shift
        # Conservative annulus enclosing wire, ID and ground end.
        coil = tube(1.92, face, face + length, 1.28).val()
        cup = sc.cup().val().translate((0, 0, face + length + sc.BASE))
        compare(coil, cup, "coil compression", i)
        compare(coil, rod, "coil / bar", i)
        compare(cup, cap.translate((0, 0, shift)), "cup stroke", i)
    compare(
        tube(2.50, sc.NUT + 0.05, 104, 1.65).val(),
        sc.cup().val().translate((0, 0, sc.NUT)),
        "2.7 AF socket",
    )
    table(
        OUT / "wheel-access.csv",
        "check turns_or_mm intersection_mm3 negative_control pass".split(),
        rows,
    )
    print("exceptions", [r for r in rows if not r[-1]], flush=True)
    assert all(r[-1] for r in rows)


if __name__ == "__main__":
    if "--parts" in sys.argv:
        export()
    if "--assembled" in sys.argv:
        assembled()
    if "--check" in sys.argv:
        checks()
