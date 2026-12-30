"""Revision H. Local z points out from the centre plane. Dimensions in mm."""

from functools import lru_cache
import cadquery as cq

from thread import thread
from design import MOTOR_X, MOTOR_Y
import mecanum as g
from mecanum_cad import tube, hexagon, O, X, Y

SHAFT_IN = 7.20
SHAFT_OUT = 43.80
BORE = 2.00
D_DEPTH = round(SHAFT_OUT - g.FACE, 4)
STOP = round(MOTOR_Y - g.LAND, 4)
SHOULDER = round(STOP - g.FACE, 4)
KEY = 12.13
PITCH = 0.35
CAP_FACE = MOTOR_Y + 13.0
CAP = 1.6
GAP = 0.20
NUT = 1.70
METAL = 1.20
HEX = 2.70
NUT_FACE = CAP_FACE + CAP + GAP
THREAD_AT = NUT_FACE - 8 * PITCH
THREADED = 16 * PITCH
END = THREAD_AT + THREADED
BAR = 1.52
HEAD_AF = 5.5
HEAD = 1.60
HEAD_CLEAR = 0.20


@lru_cache(None)
def through_shaft():
    # Preserve B01 as received in vendor/. D058 is a separate operation on
    # the removed output rotor. Geometry inside the gearbox is a proxy.
    from mechanics import oem

    stock = oem(3777)[1]
    cutter = cq.Solid.makeCylinder(BORE / 2, 42, (0, -21, 0), Y)
    s = stock.cut(cutter)
    assert s.isValid() and len(s.Solids()) == 1
    return cq.Workplane("XY").add(s.Solids()[0])


@lru_cache(None)
def sleeve(recess=0.0):
    # Two axial datums: bottom of sinker-EDM socket seats on the shaft tip,
    # shoulder seats on the wheel hub. Relieve the male hex at the root.
    collar = tube(5.10, 0, SHOULDER - recess).edges("%Circle").chamfer(0.15)
    key = hexagon(g.AF, SHOULDER + 0.35, SHOULDER + KEY).edges("|Z").fillet(0.13)
    key = key.faces(">Z").edges().chamfer(0.09)
    neck = tube(3.10, SHOULDER - recess - 0.3, SHOULDER + 0.50)
    cut = tube(2.73, -0.1, D_DEPTH).intersect(cq.Workplane("XY").box(6, 3.76, 20))
    cut = cut.edges("|Z").fillet(0.03)
    return collar.union(neck).union(key).cut(cut).cut(tube(1.15, D_DEPTH - 0.1, 30))


@lru_cache(None)
def tie(extra=0.0):
    # The local origin is the under-head face. Smooth through the gearbox.
    a = THREAD_AT + extra - SHAFT_IN
    head = hexagon(HEAD_AF, -HEAD, 0).edges("<Z").chamfer(0.14)
    shank = tube(BAR / 2, -0.25, a - 0.20)
    runout = tube(0.54, a - 0.3, a + 0.11)
    tip = thread(THREADED, False, 1.6, PITCH).translate((0, 0, a))
    return head.union(shank).union(runout).union(tip, clean=False)


@lru_cache(None)
def cap():
    # Retain the hub on its annular recess. The pilot clears the bore and
    # terminates short of the seat at the bottom of the hex.
    stem = tube(1.51, -9.60, 0.16).faces("<Z").edges().chamfer(0.12)
    flange = tube(3.0, 0, CAP).faces(">Z").edges().chamfer(0.10)
    return stem.union(flange).cut(tube(1.06, -10, CAP + 0.2))


@lru_cache(None)
def locknut():
    # B70, installed state. The polymer ring is drawn in its thread-formed
    # condition. The OD and rolled rim are illustrative.
    body = hexagon(HEX, 0, METAL).faces("<Z").edges().chamfer(0.07)
    rim = tube(1.34, METAL - 0.10, NUT, 1.075).faces(">Z").edges("%Circle").fillet(0.065)
    # Start at the same angular datum as the male after eight full turns.
    tap = thread(7 * PITCH, True, 1.6, PITCH).translate((0, 0, -PITCH))
    steel = body.union(rim).cut(tap, clean=False)
    polymer = tube(1.075, METAL, NUT - 0.045).cut(tap, clean=False)
    return steel, polymer


def modules():
    steel, ring = locknut()
    return [
        ("Axle sleeve", sleeve(), "post", g.FACE),
        ("Axle drawbar", tie(), "screw", SHAFT_IN),
        ("Axle cap", cap(), "post", CAP_FACE),
        ("Axle locknut", steel, "screw", NUT_FACE),
        ("Axle lock ring", ring, "oem", NUT_FACE),
    ]


def install(a, u, v, label):
    turn = (X, -90) if v > 0 else ((0, 1, -1), 180)
    for tag, part, material, pos in modules():
        a.add(tag, part, (u * MOTOR_X, v * pos, 15.15), material, label, turn)


def prove(group=None):
    from mecanum_cad import body, socket, insert
    from axle_cad import disk

    axle = through_shaft().val().rotate(O, Y, -90).translate((0, 25.50, 0)).rotate(O, X, 90)
    items = [(name, p.val().translate((0, 0, z))) for name, p, _, z in (modules() if group is None else group)]
    items.extend(
        [
            ("Shaft", axle),
            ("Shutter", disk().val().translate((0, 0, 7.40))),
            ("Hub", socket().val().translate((0, 0, MOTOR_Y))),
            ("Face", insert().val().translate((0, 0, MOTOR_Y))),
            ("Rim", body().val().translate((0, 0, MOTOR_Y))),
        ]
    )
    for i, (name, s) in enumerate(items):
        print(name, s.Volume(), len(s.Solids()), flush=True)
        assert s.isValid() and len(s.Solids()) == 1
        for tag, other in items[:i]:
            v = s.intersect(other).Volume()
            if v > 1e-6:
                print(name, tag, v, flush=True)
            assert v < 1e-6, (name, tag, v)
    return dict(items)


if __name__ == "__main__":
    prove()
