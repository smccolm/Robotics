"""Nominal routing centre lines. Trim to measured connector exits at assembly."""

import math

import numpy as np

from antenna import feed, RADIUS, BEND
from cassette import audit, wires, JACKET
from axle import PARTS, DEST, FACE, HEIGHT
from design import ROOT, save, table


def path(points, r):
    # Fillet orthogonal bends with true tangent circular arcs.
    p = np.asarray(points, float)
    length = sum(np.linalg.norm(v) for v in np.diff(p, axis=0))
    route = [p[0]]
    prev = 0
    for a, b, c in zip(p, p[1:], p[2:]):
        x, y = a - b, c - b
        assert np.dot(x, y) == 0 and np.linalg.norm(x) >= r + prev and np.linalg.norm(y) >= r, (
            points
        )
        x = x * r / np.linalg.norm(x)
        y = y * r / np.linalg.norm(y)
        for theta in np.linspace(0, math.pi / 2, 13):
            route.append(b + x + y - x * math.sin(theta) - y * math.cos(theta))
        prev = r
        length -= r * (2 - math.pi / 2)
    route.append(p[-1])
    return round(float(length), 2), np.round(route, 4).tolist()


FAN_RADIUS = 0.55  # candidate jacket, measure on B20


def fan_leads():
    # Separate 26 AWG tails. Power joins the ends of the logic harness,
    # keeping stripped joints and strain relief outside this jacket envelope.
    for name, route, color, y, a, b, x, end, z in (
        ("FAN-", "B20 black to logic-OUT- J2.22", "#1e2023", 14.5, -48, -42, 26.67, -29.2, 78.75),
        ("FAN+", "B20 red to logic-OUT+ J2.21", "#b32917", 15.75, -46.5, -40, 24.13, -26.4, 78.75),
        ("FAN-FG", "B20 yellow to J4.18", "#e8b720", 17, -45, 39.5, 16.51, 27, 76.7),
    ):
        length, coords = path(
            [
                (-60.1, y, 86.65),
                (a, y, 86.65),
                (a, b, 86.65),
                (x, b, 86.65),
                (x, end, 86.65),
                (x, end, z),
            ],
            6,
        )
        yield name, route, color, length, coords


def run():
    rows = []
    cables = []

    def add(name, net, awg, n, r, points, col, extra=25):
        length, coords = path(points, r)
        # Include terminal drops in the cut schedule. Minimum radii in this file
        # describe the backbone. Allow slack at each crimp and verify bend exits.
        zs = {
            "BLE": (75, 75.7),
            "PWM": (75.7, 48.6),
            "I2C": (75.7, 60),
            "PERMIT": (75.7, 66.8),
            "SLEEP-A": (66.8, 48.6),
            "SLEEP-B": (66.8, 48.6),
            "OE": (66.8, 60),
            "SONAR": (75.7, 31),
            "CAM": (75.7, 113),
            "BAT": (25, 50),
        }
        start, end = zs.get(
            name,
            (coords[0][2], 75.7)
            if name.startswith("ENC")
            else (48.6, 18)
            if len(name) == 2
            else (68, coords[-1][2]),
        )
        for i, level in [(0, start), (-1, end)]:
            x, y, z = coords[i]
            if level != z:
                length += abs(level - z)
                coords.insert(0 if i == 0 else len(coords), [x, y, level])
        cut = math.ceil((length + extra) / 5) * 5
        rows.append([name, net, n, awg, r, round(length, 2), cut])
        cables.append(
            dict(
                name=name,
                color=col,
                width=0.4 if awg == 30 else 1.25 if awg == 18 else 0.9,
                conductors=n,
                points=coords,
            )
        )

    add(
        "BLE",
        "HM10 to J4 UART and 3V3",
        24,
        4,
        15,
        [(-70, -27, 76), (-47, -27, 76), (-47, 27, 76), (-19, 27, 76)],
        "#74bed2",
    )
    length, points = feed()
    rows.append(["RF", "B12 factory coax to RP-SMA bulkhead", 1, None, BEND, round(length, 3), 150])
    cables.append(dict(name="RF", width=RADIUS, color="#72432a", conductors=1, points=points))
    audit()
    for w in wires():
        net = w["station"] + " converter pad " + str(w["pad"])
        rows.append([w["name"], net, 1, 22, round(w["radius"], 2), round(w["length"], 2), w["cut"]])
        cables.append(
            dict(
                name=w["name"],
                color="#a53223" if w["positive"] else "#292722",
                width=JACKET,
                conductors=1,
                individual=True,
                points=np.round(w["points"], 4).tolist(),
            )
        )
    add(
        "PWM",
        "J2 to bridge inputs and return",
        24,
        9,
        6,
        [(0, -27, 76), (0, -40, 76), (50, -40, 76), (50, -40, 52), (50, -16, 52), (57, -16, 52)],
        "#85a89b",
    )
    add(
        "I2C",
        "J2 to PCA and sensor bus",
        24,
        4,
        6,
        [(19, -27, 76), (44, -27, 76), (44, -10, 76), (59, -10, 76)],
        "#dcaf61",
    )
    for name, route, color, length, coords in fan_leads():
        rows.append([name, route, 1, 26, 6, length, math.ceil((length + 25) / 5) * 5])
        cables.append(
            dict(name=name, color=color, width=FAN_RADIUS, conductors=1, lead=True, points=coords)
        )
    add(
        "CAM",
        "Camera service loop",
        24,
        2,
        7,
        [(25, 27, 76), (54, 27, 76), (54, 27, 113), (92, 27, 113), (92, 12, 113), (106, 12, 113)],
        "#415361",
        50,
    )
    for side, s in [("L", 1), ("R", -1)]:
        for end, x in [("F", 1), ("R", -1)]:
            add(
                end + side,
                "DRV to TT motor",
                22,
                2,
                5,
                [
                    (65, 14 * s, 55),
                    (44 * x, 14 * s, 55),
                    (44 * x, 14 * s, 36),
                    (109 * x, 14 * s, 36),
                    (109 * x, 14 * s, 18),
                    (109 * x, 24 * s, 18),
                ],
                "#a56d50",
            )
    # Eight individually identified wires. Cross over the bridge in the air
    # space below the carrier, then up the starboard edge to the J2 tails.
    for end, sign in [("F", 1), ("R", -1)]:
        for i, ((net, y, down), pin) in enumerate(zip(PARTS["J1"][1], DEST[end]), 1):
            y *= sign
            z = HEIGHT - down
            x = (36 - 1.5 * (i - 1)) * sign
            channel = -37.5 - 1.1 * (i - 1)
            top = 80 + i * 1.2 + (0 if sign == 1 else 5)
            out_x = 2.54 * (pin - 11.5)
            if pin == 22:
                out_x += sign * 0.43
            add(
                "ENC-" + end + str(i),
                f"Encoder {end} J1.{i} {net} to carrier J2.{pin}",
                30,
                1,
                2.75,
                [
                    (sign * (FACE - 2.25), y, z),
                    (48 * sign, y, z),
                    (48 * sign, y, 49 + 1.2 * i),
                    (x, y, 49 + 1.2 * i),
                    (x, channel, 49 + 1.2 * i),
                    (x, channel, top),
                    (out_x, channel, top),
                    (out_x, -27, top),
                    (out_x, -27, 75.7),
                ],
                "#303338",
            )
    # Break out J1 at the carrier, keep J2 local to the front shelf.
    add(
        "PERMIT",
        "J2/J4 to Permit J1",
        24,
        6,
        3,
        [
            (21, 27, 76),
            (43, 27, 76),
            (43, 37, 76),
            (54, 37, 76),
            (54, 37, 69.8),
            (68, 37, 69.8),
            (68, 14, 69.8),
            (78, 14, 69.8),
        ],
        "#b287e6",
    )
    for key, side in [("A", -1), ("B", 1)]:
        add(
            "SLEEP-" + key,
            "Permit J2 to driver " + key + " and return",
            24,
            2,
            3,
            [
                (78, -6, 69.5),
                (70, -6, 69.5),
                (70, 33 * side, 69.5),
                (70, 33 * side, 54),
                (70, 20 * side, 54),
            ],
            "#6d8197",
        )
    add(
        "OE",
        "Permit J2 to PWM OE and ground",
        24,
        2,
        4,
        [(78, -13, 69.5), (78, -25, 69.5), (66, -25, 69.5)],
        "#8da2c3",
    )
    for k, y in enumerate([0, 22, -22]):
        add(
            "CH" + str(k),
            "PCA to actuator",
            22,
            3,
            5,
            [
                (65, y, 71),
                (91, y, 71),
                (91, y, 84 if k == 0 else 57),
                (100, y, 84 if k == 0 else 57),
            ],
            "#d88735",
        )
    add(
        "SONAR",
        "J4 through level buffer",
        24,
        4,
        5,
        [(-12, 27, 77), (-12, 39, 77), (46, 39, 77), (46, 39, 36), (124, 39, 36), (124, 8, 36)],
        "#7ca2ba",
    )
    add(
        "BAT",
        "Pack disconnect to fuse",
        18,
        2,
        7,
        [
            (-18, -28, 28),
            (-18, -8, 28),
            (-44, -8, 28),
            (-44, -8, 53),
            (-63, -8, 53),
            (-63, -20, 53),
        ],
        "#c63f33",
        45,
    )
    table(
        ROOT / "electronics/cut-list.csv",
        ["id", "route", "conductors", "AWG_nominal", "radius_mm", "nominal_mm", "rough_cut_mm"],
        rows,
    )
    save("loom.json", cables)


if __name__ == "__main__":
    run()
