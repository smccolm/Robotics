"""Nominal routing centre lines. Trim to measured connector exits at assembly."""

import math

import numpy as np

from cassette import audit, wires, JACKET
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


def run():
    rows = []
    cables = []

    def add(name, net, awg, n, r, points, col, extra=25):
        length, coords = path(points, r)
        # Include terminal drops in the cut schedule. Minimum radii in this file
        # describe the backbone. Allow slack at each crimp and verify bend exits.
        zs = {
            "BLE": (75, 75.7),
            "RF": (78, 72),
            "PWM": (75.7, 48.6),
            "I2C": (75.7, 60),
            "FAN": (80, 75.7),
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
            (15, 61.6)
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
        cut = 150 if name == "RF" else math.ceil((length + extra) / 5) * 5
        rows.append([name, net, n, awg, r, round(length, 2), cut])
        cables.append(
            dict(
                name=name, color=col, width=1.25 if awg == 18 else 0.9, conductors=n, points=coords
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
    add(
        "RF",
        "1U to 2G4 feed",
        None,
        1,
        6,
        [(-26.2, 0, 79), (-48, 0, 79), (-48, -17, 79), (-119, -17, 79), (-119, -6, 79)],
        "#232d38",
    )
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
    add(
        "FAN",
        "5015 power and tach",
        24,
        3,
        6,
        [(-63, 20, 80), (-51, 20, 80), (-51, 36, 80), (16, 36, 80), (16, 27, 80)],
        "#9c9eac",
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
            add(
                "ENC-" + end + side,
                "Fork to J2",
                24,
                3,
                5,
                [
                    (46.5 * x, 8 * s, 15),
                    (39 * x, 8 * s, 15),
                    (39 * x, 8 * s, 54),
                    (10, 8 * s, 54),
                    (10, -27, 54),
                ],
                "#5e778c",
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
