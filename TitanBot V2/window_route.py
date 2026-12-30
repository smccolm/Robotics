"""Deterministic escape routing between fixed power, clock and decoupling paths."""

from heapq import heappop, heappush

import numpy as np
import shapely as sh

DX = 0.10
WIRE = 0.18
VIA = 0.60
CLEAR = 0.17
MOVES = [(1, 0), (0, 1), (-1, 0), (0, -1), (1, 1), (-1, -1), (1, -1), (-1, 1)]


def grid(q):
    return tuple(round(v / DX) for v in q)


def at(node):
    return tuple(round(v * DX, 3) for v in node[:2])


def obstacles(pcb, net):
    # Block the swept track and via discs on a 0.1 mm grid, including the
    # hole-to-copper gap. Keep via drills off paste even on their own nets.
    x, y = [np.arange(round(v / DX) + 1) * DX for v in (25.4, 62.23)]
    edges = np.minimum(np.minimum(x, 25.4 - x)[:, None], np.minimum(y, 62.23 - y))
    mask = np.stack([edges < 0.53, edges < 0.53, edges < 0.78])

    def cover(layer, geometry, margin):
        shape = geometry.buffer(margin, quad_segs=10)
        x0, y0, x1, y1 = shape.bounds
        i = slice(max(0, int(x0 / DX)), int(x1 / DX) + 2)
        j = slice(max(0, int(y0 / DX)), int(y1 / DX) + 2)
        mask[layer, i, j] |= sh.intersects_xy(shape, x[i, None], y[None, j])

    for p in pcb.pads.values():
        shape = sh.box(p.x - p.w / 2, p.y - p.h / 2, p.x + p.w / 2, p.y + p.h / 2)
        if p.net != net:
            cover(0, shape, CLEAR + WIRE / 2)
            if p.drill:
                cover(1, shape, CLEAR + WIRE / 2)
        cover(2, shape, CLEAR + VIA / 2)
    for n, side, w, a, b in pcb.tracks:
        if n == net:
            continue
        shape = sh.LineString([a, b])
        cover(side, shape, CLEAR + (w + WIRE) / 2)
        cover(2, shape, CLEAR + (w + VIA) / 2)
    for n, i, j in pcb.vias:
        shape = sh.Point(i, j)
        cover(2, shape, VIA + CLEAR)
        if n != net:
            for layer in (0, 1):
                cover(layer, shape, CLEAR + (VIA + WIRE) / 2)
    return mask


def path(mask, source, dest=None, layer=0):
    first = (*grid(source.pos), layer)
    gx, gy = grid(dest.pos) if dest else first[:2]

    def h(x, y, side):
        u, v = abs(x - gx), abs(y - gy)
        return max(u, v) * 10 + min(u, v) * 4 + (0 if not side or dest.drill else 75)

    prev = {first: None}
    dist = {first: 0}
    queue = [(0, 0, first)]
    found = None
    while queue:
        _, cost, q = heappop(queue)
        if dist[q] != cost:
            continue
        x, y, side = q
        if dest is None:
            if not mask[2, x, y]:
                found = q
                break
        elif x == gx and y == gy and (side == 0 or dest.drill):
            found = q
            break
        parent = prev[q]
        for dx, dy in MOVES:
            a, b = x + dx, y + dy
            if mask[side, a, b]:
                continue
            key = (a, b, side)
            turn = parent and (x - parent[0], y - parent[1]) != (dx, dy)
            step = cost + (14 if dx and dy else 10) + (16 if turn else 0)
            if step < dist.get(key, 1e9):
                prev[key] = q
                dist[key] = step
                heappush(queue, (step + (h(*key) if dest else 0), step, key))
        if dest and not mask[2, x, y]:
            key = (x, y, 1 - side)
            step = cost + 75
            if step < dist.get(key, 1e9):
                prev[key] = q
                dist[key] = step
                heappush(queue, (step + h(*key), step, key))
    if not found:
        raise ValueError(
            f"No escape for {source.name} to {dest.name if dest else source.net}"
        )
    chain = []
    while found:
        chain.append(found)
        found = prev[found]
    chain.reverse()
    corners = [chain[0]]
    for a, b, c in zip(chain, chain[1:], chain[2:]):
        if any(2 * j != i + k for i, j, k in zip(a, b, c)):
            corners.append(b)
    return [*corners, chain[-1]]


def route(pcb):
    # These chains already share hand-routed copper. Only the listed lead
    # needs a via to the inner plane. PTH ground tails land on plane 1.
    shared = "U1.2 U1.3 U1.4 U1.5 U1.23 U5.12 U4.7 U4.8 U5.14 U1.28 U2.5 U3.5 U6.5 U7.6 U7.7 Y1.1 Y1.4".split()
    extra = []
    if pcb.bleed in ("drain", "loop", "edge"):
        shared.extend("U8.8 U12.8 U13.5 U14.8 U15.7 U15.8".split())
        extra = ["U8.1 U8.3", "U8.3 U8.6", "U14.3 U8.1",
                 "R6.2 U9.1", "R7.2 U10.1", "R8.2 U11.1",
                 "U8.2 U11.2", "U8.7 U9.2", "U8.5 U10.2",
                 "R6.1 R7.1", "R7.1 R8.1", "R7.1 C12.1",
                 "U12.7 U13.1", "U12.5 U13.3", "U12.2 U13.6",
                 "U13.4 U14.1", "U14.7 U15.1", "U14.5 U15.3",
                 "U14.6 U15.6", "U6.4 U14.6", "U6.2 U14.2",
                 "U12.1 R9.1", "U12.3 R10.1", "U12.6 R11.1",
                 "U9.4 U12.1", "U10.4 U12.3", "U11.4 U12.6",
                 "U5.11 U4.6", "U5.12 U6.2", "U5.13 U14.5"]
    if pcb.bleed in ("loop","edge"):
        shared.extend(["U16.8","U17.3"])
        extra.remove("U14.5 U15.3")
        extra.remove("U14.6 U15.6")
        extra = ["U15.3 U16.1", "U16.1 U16.5",
                 "U17.2 U15.6", "U16.7 U14.5"] + extra
    if pcb.bleed=="edge":
        shared.remove("U1.23")
        shared.append("U18.5")
        extra.extend(["U1.7 U18.1","U1.8 U18.3"])
    for p in pcb.pads.values():
        if p.name in shared or p.net not in ("GND", "V33") or p.drill:
            continue
        corners = path(obstacles(pcb, p.net), p)
        pcb.line(p.net, 0.22, p.pos, *[at(k) for k in corners[1:]])
        pcb.via(p.net, *at(corners[-1]))
    for pair in extra + [
        "C1.1 R1.2",
        "C1.1 U3.2",
        "U2.4 R1.1",
        "U3.4 U6.2",
        "U8.1 R2.1" if pcb.bleed in ("drain", "loop", "edge") else "U6.4 R2.1",
        "U1.9 U4.1",
        "U1.6 U5.1",
        "U1.7 U5.4",
        "U18.4 U5.10" if pcb.bleed=="edge" else "U1.8 U5.10",
        "U5.8 J6.1",
        "U4.5 U5.2",
        "U1.26 J1.3",
        "U1.27 J1.4",
        "U2.2 J2.1",
        "U2.2 J1.2",
        "U6.1 R1.1",
        "U6.1 U4.2",
        *([] if pcb.bleed in ("drain", "loop", "edge") else ["U6.2 U4.6"]),
    ]:
        p, q = [pcb.pads[k] for k in pair.split()]
        assert p.net == q.net, (p, q)
        chain = path(obstacles(pcb, p.net), p, q)
        for k, (a, b) in enumerate(zip(chain, chain[1:])):
            if a[2] != b[2]:
                pcb.via(p.net, *at(a))
            else:
                pcb.line(
                    p.net,
                    WIRE,
                    p.pos if k == 0 else at(a),
                    q.pos if k == len(chain) - 2 else at(b),
                    side=a[2],
                )
    print(f"{len(pcb.vias)} vias, {len(pcb.tracks)} segments")
