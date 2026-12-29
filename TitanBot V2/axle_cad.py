"""Axle sensor subassembly. No threads assumed in the TT output shaft."""

from functools import lru_cache
import cadquery as cq
import axle as g
from thread import thread, screw

ZERO = (0, 0, 0)
Y = (0, 1, 0)


@lru_cache(None)
def bracket():
    from mechanics import slab

    p = slab(10.2, 27.6, 8.5, r=0.45).translate((-5.1, 0, 0))
    # Extra depth is an integral number of turns in both orientations.
    for s in (-1, 1):
        p = p.cut(
            thread(6.6, True, 2, 0.4).rotate(ZERO, (1, 0, 0), 180).translate((-6.3, s * 5.75, 6.6)),
            clean=False,
        )
        p = p.cut(
            thread(7.2, True, 2, 0.4).rotate(ZERO, Y, 90).translate((-7.2, s * 10.5, 4.7)),
            clean=False,
        )
    return p


@lru_cache(None)
def disk(flats=3.70):
    from mechanics import slab, ring

    # Shaft axis is Y in the installed assembly. On the drawing it is local Z.
    p = ring(g.DISK, 1.2).union(ring(4, 5.4)).cut(ring(2.735, 6).intersect(slab(6, flats, 6)))
    for i in range(g.SLOTS):
        slot = slab(4, g.SLOT, 2, r=0.27).translate((g.ROOT_RADIUS + 2, 0, -0.4))
        p = p.cut(slot.rotate(ZERO, (0, 0, 1), 360 * i / g.SLOTS))
    return p


def foil(length=g.MASK_LENGTH):
    from mechanics import slab

    # Additional stock for matching the edge opposite the gauge stop.
    aperture = length / 2 - g.PROJECTION - g.TIP_SETBACK
    blank = slab(length, 0.10, 5.5).edges("|Y").fillet(0.08)
    # Precision Micro limits for t=0.10. Keep the 0.50 mm detector strip
    # entirely inside the straight section of the 1.40 mm window.
    opening = slab(g.WINDOW, 0.5, 1.4).edges("|Y").fillet(0.12)
    return blank.cut(opening.translate((aperture, 0, 2.05)))


def register():
    from mechanics import slab

    block = slab(g.GAUGE, 26.4, 9).translate((g.GAUGE / 2, 0, -4.5))
    for s in (-1, 1):
        block = block.cut(
            slab(2 * g.PROJECTION, 6.4, 11, r=0.12).translate((0, s * g.FORK_Y, -5.5))
        )
    return block


@lru_cache(None)
def pcba():
    from mechanics import slab, ring

    board = slab(1.6, g.WIDTH, 30).translate((-0.8, 0, -15))
    spacer = slab(3.75, 26.8, 6).translate((1.875, 0, -6.65))
    items = []

    def rod(d, h):
        return ring(d / 2, h).rotate(ZERO, Y, 90)

    for x, y in g.MOUNTS:
        board = board.cut(rod(2.6, 3).translate((-2, x, -y)))
    for ref, (val, pads) in g.PARTS.items():
        family = ref[0]
        for i, (_, x, y) in enumerate(pads):
            if family == "U":
                items.append(("Encoder land", slab(0.04, 1.1, 0.60), "gold", (0.02, x, -y - 0.3)))
                # Nominal DBV formed feet. Pin 1 upper left from component face.
                items.append(
                    ("Encoder foot", slab(0.16, 0.92, 0.34), "alloy", (0.12, x * 0.9, -y - 0.17))
                )
                continue
            tool = rod(g.BORE[family], 8).translate((-2, x, -y))
            board = board.cut(tool)
            if family == "Q":
                spacer = spacer.cut(tool)
                items.append(("Encoder pins", slab(6, 0.4, 0.4), "alloy", (0.75, x, -y - 0.2)))
            elif family == "C":
                items.append(("Encoder " + val + " lead", rod(0.45, 2.85), "alloy", (-2.35, x, -y)))
            diameter = {"J": 1.9, "Q": 1.9}.get(family, 1.6)
            land = ring(diameter / 2, 0.035, g.BORE[family] / 2).rotate(ZERO, Y, 90)
            items.append(("Encoder pad " + family, land, "gold", (-1.635, x, -y)))
        _, x, y = pads[0]
        mid = (x + pads[-1][1]) / 2
        if family == "U":
            items.append(
                ("Encoder buffer", slab(1.05, 1.6, 2.9, r=0.08), "nylon", (0.725, 0, 5.05))
            )
        elif family == "R":
            items.append(
                (
                    "Encoder " + val,
                    ring(0.95, 3.4).rotate(ZERO, (1, 0, 0), -90),
                    "driver",
                    (1.45, mid - 1.7, -y),
                )
            )
            for side in (-1, 1):
                path = (
                    cq.Workplane("XY")
                    .moveTo(-2.35, side * 3.81)
                    .lineTo(0.75, side * 3.81)
                    .threePointArc((1.244975, side * 3.604975), (1.45, side * 3.11))
                    .lineTo(1.45, side * 1.7)
                )
                wire = cq.Workplane("YZ", origin=(-2.35, side * 3.81, 0)).circle(0.225).sweep(path)
                items.append(("Encoder " + val + " lead", wire, "alloy", (0, mid, -y)))
        elif family == "C":
            items.append(
                (
                    "Encoder bypass",
                    slab(6.86, 5.08, 3.18, r=0.55),
                    "ceramic",
                    (3.93, mid, -y - 1.59),
                )
            )
        elif family == "Q":
            # Slot windows from Everlight DRX-0000076 p6. Recessed mould marks.
            p = slab(6.8, 13, 6, r=0.12).cut(slab(5.2, 5, 8).translate((1.2, 0, -1)))
            for side, w in [(-1, 0.8), (1, 0.5)]:
                p = p.cut(slab(4.95, 0.35, w).translate((1.1, side * 2.58, 3 - w / 2)))
            p = p.cut(rod(0.72, 0.45).translate((3.17, 4.9, 4.55)))
            items.append(("Optical fork", p, "nylon", (7.15, mid, g.SHAFT - g.HEIGHT - 3)))
            # Matched apertures on the inner faces limit rays passing around the disk rim.
            mask = foil()
            for s in (-1, 1):
                items.append(
                    (
                        "Aperture foil",
                        mask,
                        "nylon",
                        (5.75 + g.MASK_LENGTH / 2, mid + s * 2.4, g.SHAFT - g.HEIGHT - 2.75),
                    )
                )
                for t in (-1, 1):
                    items.append(
                        (
                            "Foil bond",
                            slab(g.TAPE_LENGTH, 0.05, 1.55),
                            "tire",
                            (
                                g.TIP - g.FACE - 0.2 - g.TAPE_LENGTH / 2,
                                mid + s * 2.475,
                                g.SHAFT - g.HEIGHT + t * 1.8 - 0.775,
                            ),
                        )
                    )
    return [("Encoder board", board, "pcb", ZERO), ("Fork spacer", spacer, "peek", ZERO)] + items


def install(a, u):
    rot = ((0, 0, 1), 180) if u < 0 else None
    a.add("Fork support", bracket(), (u * 43.1, 0, 3), "peek", "drive", rot)
    for s in (-1, 1):
        a.add(
            "M2x8",
            screw(8, 2),
            (u * 36.8, s * 5.75, 8),
            "screw",
            "drive",
            ((1, 0, 0), 180) if u > 0 else ((0, 1, 0), 180),
        )
        a.add(
            "M2x8",
            screw(8, 2),
            (u * 36.7, s * 10.5, 7.7),
            "screw",
            "drive",
            (Y, 90) if u > 0 else ((1, 0, -1), 180),
        )
    for name, p, finish, (x, y, z) in pcba():
        a.add(name, p, (u * (g.FACE + x), u * y, g.HEIGHT + z), finish, "drive", rot)
