"""DFRobot wheel reconstruction and dry coupling. See fabrication/wheel.md."""

import math
from functools import lru_cache
import cadquery as cq
import mecanum as g
from design import MOTOR_X, MOTOR_Y, ROLLERS, WHEEL_RHO, WHEEL_WIDTH
from thread import thread

O = (0, 0, 0)
Z = (0, 0, 1)
X = (1, 0, 0)
Y = (0, 1, 0)
outer = WHEEL_WIDTH / 2


def tube(r, zlo, zhi, inside=0):
    p = cq.Workplane("XY", origin=(0, 0, zlo)).circle(r)
    return (p.circle(inside) if inside else p).extrude(zhi - zlo)


def hexagon(af, zlo, zhi):
    return (
        cq.Workplane("XY", origin=(0, 0, zlo))
        .polygon(6, af / math.cos(math.pi / 6))
        .extrude(zhi - zlo)
    )


@lru_cache(None)
def adapter():
    # The photographed end is wider. Only length and the 6.71 dimension
    # are published. Across-flats interpretation must be verified.
    end = tube(4.38, 0, g.SHOULDER).edges("%Circle").fillet(0.28)
    key = hexagon(g.AF, g.SHOULDER - 0.4, g.LENGTH).edges("|Z").fillet(0.13)
    key = key.faces(">Z").edges().chamfer(0.09)
    flats = tube(2.73, -0.1, g.SOCKET).intersect(cq.Workplane("XY").box(6, 3.76, 20))
    return end.union(key).cut(flats).cut(tube(1.25, 8.95, g.LENGTH + 0.2))


@lru_cache(None)
def barrel():
    pts = [(g.radius(s), s) for s in [g.HALF * (i / 10 - 1) for i in range(21)]]
    # A continuous interpolated surface, hollow for one pin from cap to cap.
    return (
        cq.Workplane("XZ")
        .moveTo(g.BEARING, -g.HALF)
        .lineTo(*pts[0])
        .spline(pts[1:], includeCurrent=True)
        .lineTo(g.BEARING, g.HALF)
        .close()
        .revolve(360, (0, 0), (0, 1))
    )


@lru_cache(None)
def pin():
    return tube(g.PIN, -16.55, 16.55).edges("%Circle").chamfer(0.1)


@lru_cache(None)
def screw():
    # Receiver and tip share a single helical datum. The concealed screw
    # length and drive are illustrative, not independent purchase lines.
    shank = tube(0.975, -g.LAND, -0.12).union(tube(0.68, -0.26, 0.20))
    head = tube(1.86, -g.LAND - 1.42, -g.LAND).faces("<Z").edges().fillet(0.62)
    cut = cq.Workplane("XY").box(2.54, 0.46, 1.75).translate((0, 0, -g.LAND - 1.36))
    head = head.cut(cut.union(cut.rotate(O, Z, 90)))
    return shank.union(head).union(thread(5.2, False, 2, 0.4), clean=False)


@lru_cache(None)
def receiver():
    return tube(2.36, 0, 7.6).cut(thread(6.4, True, 2, 0.4), clean=False)


@lru_cache(None)
def socket():
    # The five inboard screw heads are seated just below an annular lip.
    p = tube(18.70, -outer, 0, 16.35).faces("<Z").edges().fillet(0.74)
    p = p.union(tube(16.5, -g.LAND, -8.55)).union(tube(5.45, -g.LAND, 2.40))
    # Tie each boss into the rim across the former 0.25 mm slot.
    # The bridge sits outside the screw clearance circle and ends at the split.
    bridge = cq.Workplane("XY").box(2.8, 2.1, 8.95).translate((0, 16.0, -4.475))
    for i, (x, y) in enumerate(g.positions()):
        p = p.union(bridge.rotate(O, Z, -i * 360 / g.SCREWS))
        p = p.union(tube(2.50, -8.95, 0).translate((x, y, 0)))
        p = p.cut(tube(1.10, -g.LAND - 0.2, 0.1).translate((x, y, 0)))
    p = p.cut(hexagon(g.BORE, -g.LAND - 0.2, 2.5))
    return p


@lru_cache(None)
def body():
    p = tube(18.70, 0, outer, 16.1).faces(">Z").edges().fillet(0.80)
    p = p.union(tube(16.3, 7.60, 9.6, 4.0)).union(tube(5.45, 2.4, 7.8, 1.72))
    # The split line is at z=0. Saddle the five tapped posts along the
    # outer wall as well as their end face. Keep the thread bodies separate
    # for inspection and the roller subassembly BOM.
    root = (cq.Workplane("XY").box(2.8, 2.0, 7.7).translate((0,15.95,3.85))
            .cut(tube(2.36, -.10, 8).translate((0, g.POST, 0))))
    for i in range(g.SCREWS):
        p = p.union(root.rotate(O,Z,-i*360/g.SCREWS))
    # Five ventilation pockets between the receiver footprints.
    for x, y in g.polygon(5, 9.6):
        p = p.cut(tube(2.95, 7.4, 10).translate((-x, -y, 0)))
    return p


@lru_cache(None)
def insert():
    # Ten drafted pockets leave a swept, asymmetric crest on each vane.
    # A full 0.8 mm floor closes the web right up to the thrust land.
    p = tube(14.80, 9.6, 12.8, 1.72).faces(">Z").edges().filter(lambda e: e.Length()>85).fillet(0.32)
    p = p.union(tube(4.70, 12.6, 13.0, 1.72)).union(tube(4.0, 13, 13.82, 3.25))
    p = p.rotate(O, Z, 17)
    def profile(points):
        return [(r*math.cos(math.radians(a)), r*math.sin(math.radians(a))) for r,a in points]
    # Same vertex order at floor and mouth. Offset the trailing edge much
    # further than the leading edge to reflect a narrow band of light.
    floor = [(5.7,-9),(9.8,-1),(12.25,7),(12.55,16),(10.1,11),(6,0)]
    mouth = [(4.88,-15),(9.8,-6),(13.6,2),(13.92,30),(9.85,21),(5.05,9)]
    pocket = (cq.Workplane("XY", origin=(0,0,10.4)).polyline(profile(floor)).close()
              .workplane(offset=2.65).polyline(profile(mouth)).close().loft(ruled=True))
    for i in range(10):
        p = p.cut(pocket.rotate(O, Z, 36*i))
    p = p.edges().filter(lambda e: abs(e.Center().z-12.8)<1e-5 and e.Length()<10).fillet(0.13)
    assert p.val().isValid() and len(p.val().Solids()) == 1
    return p


def inclined(p, hand):
    return p.rotate(O, Y, hand * 45).translate((0, WHEEL_RHO, 0))


@lru_cache(None)
def seat(hand, sign, *, edge=1.17):
    # ±14.1 from the roller centre to the bearing face. One blind pin
    # seat in each moulding. Rounded load path to the inner split rim.
    if hand == 1:
        return seat(-1, sign, edge=edge).mirror("YZ")
    tip = inclined(tube(2.28, 14.10, 17.70).faces(">Z").edges().fillet(edge), hand)
    stem = (
        cq.Workplane("XZ", origin=(0, 24.8, 0))
        .center(11.24 * hand, 11.24)
        .ellipse(2.42, 2.38)
        .workplane(offset=2.8)
        .center(-1.62 * hand, 0.91)
        .ellipse(3.00, 2.67)
        .workplane(offset=4.7)
        .center(-2.00 * hand, 0.18)
        .ellipse(4.08, 2.92)
        .workplane(offset=1.6)
        .center(-0.44 * hand, -0.22)
        .ellipse(4.20, 2.88)
        .loft(ruled=True)
    )
    # Trim the contact face perpendicular to the inclined pin and terminate
    # at the outside of the rim. The two bodies meet without overlap.
    trim = inclined(tube(6.2, 5, 14.10), hand)
    # The interpolating loft can double back through the rim and OCC
    # reports a valid part even when its cylindrical cut leaves material.
    p = stem.cut(tube(18.70, -20, 20)).cut(trim).union(tip)
    p = p.cut(inclined(tube(0.92, 12, 16.89), hand))
    assert p.val().isValid() and len(p.val().Solids()) == 1
    return p if sign == 1 else p.rotate(O, Y, 180)


@lru_cache(None)
def web(hand, sign):
    part = seat(hand, sign)
    solids = [part.rotate(O, Z, -i * 360 / ROLLERS).val() for i in range(ROLLERS)]
    return cq.Workplane("XY").add(cq.Compound.makeCompound(solids))


def mesh_key(name, label):
    base = name[:-3]
    if base in ("Inboard web", "Outboard web", "Roller", "Wheel pin"):
        return base + str(g.HAND[g.LABELS.index(label)])
    return base


@lru_cache(None)
def registered_rim(tag,hand):
    from wheel_register import FOLDER, HANDS
    folder=FOLDER
    if tag.startswith("O"):
        from rolling_cad import DEST
        folder=DEST
    return cq.importers.importStep(str(folder / f"{tag}-{HANDS[hand]}.step"))


@lru_cache(None)
def orient_journal(part, tilt):
    return part.rotate(O, Y, tilt).rotate(O, X, -90)


@lru_cache(None)
def cartridge():
    import rolling_cad as o
    return [("Roller",o.boot(),"tire"),("Core",o.core(),"alloy"),
            ("Blind bearing",o.bearing().translate((0,0,-o.B)),"alloy"),
            ("Outer bearing",o.bearing().translate((0,0,o.B)),"alloy"),
            ("Wheel pin",o.pin(),"alloy")]


def install(a, u, v, label, retained=True):
    centre = (u * MOTOR_X, v * MOTOR_Y, 15.15)
    turn = (X, -90) if v > 0 else ((0, 1, -1), 180)
    hand = -u * v

    def add(name, obj, material, point=centre, rot=turn):
        a.add(name + " " + label, obj, point, material, label, rot)

    if retained in ("spring","cushion","keyed","rolling"):
        import spring_cad
        spring_cad.install(a, u, v, label, buffered=retained!="spring")
    elif retained:
        import retainer
        retainer.install(a,u,v,label)
    else:
        add("TT coupling", adapter(), "ivory", (u * MOTOR_X, v * g.FACE, 15.15))
    keyed=retained in ("keyed","rolling")
    if keyed:
        from wheel_register import axle
        for tag,name in [("N01","Hub"),("N02","Rim")]:
            add(name,registered_rim(tag.replace("N","O") if retained=="rolling" else tag,hand),"nylon")
    else:
        add("Hub", socket(), "nylon")
        add("Rim", body(), "nylon")
        for sign in (-1, 1):
            add("Inboard web" if sign < 0 else "Outboard web", web(hand, sign), "nylon")
    add("Spider", insert(), "ivory")
    for x, y in g.positions():
        pos = (centre[0] + v * x, centre[1], centre[2] - y)
        add("Wheel screw", screw(), "alloy" if keyed else "nylon", pos)
        if not keyed: add("Wheel boss", receiver(), "nylon", pos)
    for i in range(ROLLERS):
        angle = math.tau * i / ROLLERS
        p = (
            centre[0] - WHEEL_RHO * math.sin(angle),
            centre[1],
            centre[2] - WHEEL_RHO * math.cos(angle),
        )
        parts = cartridge() if retained=="rolling" else [
            ("Roller", barrel(), "tire"), ("Wheel pin", axle() if keyed else pin(), "alloy")]
        for name, part, m in parts:
            # On the starboard wheels the journal points to negative world Y.
            # Rotate the local component, including the helical datum, as a unit.
            # The old pin was symmetric so reversing it made no visible difference.
            tilt = hand * 45 + (180 if keyed and v < 0 else 0)
            add(name, orient_journal(part, tilt), m, p, (Y, math.degrees(angle)))
