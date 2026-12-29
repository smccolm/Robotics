"""Encoder geometry shared between the optical model, STEP and the PCB.
KiCad component view from the nose, +Y robot left = page right, +Z = page up.
The rear assembly is an identical populated board rotated 180 about Z.
"""

from design import MOTOR_X

FACE = 44.70
HEIGHT = 18.80
SHAFT = 15.15
BASE = FACE + 3.75
TIP = BASE + 6.8
AXIS = MOTOR_X - (TIP - 3.2)
FLOOR = MOTOR_X - (BASE + 2.0)
# Set both foil noses in the relief of D054, crop the opposite edges to the
# actual slot depth. That keeps the light path registered to the fork tips.
SLOT_DEPTH = 4.80
PROJECTION = 0.32
MASK_LENGTH = SLOT_DEPTH + PROJECTION
MASK_STOCK = 5.92
WINDOW = 1.80
TIP_SETBACK = 2.85
MASK_AT = SLOT_DEPTH - TIP_SETBACK
READ_RADIUS = MOTOR_X - TIP + TIP_SETBACK
GAUGE = MOTOR_X - TIP - 2.7
TAPE_LENGTH = 3.80
PULL = 20000
DISK = 9.25
SLOTS = 20
ROOT_RADIUS = 6.4
SLOT = 1.20
FORK_Y = 7.20
SHUTTER_Y = 7.40
WIDTH = 27.8
MOUNTS = [(-10.5, 11.10), (10.5, 11.10)]
KEEL = [(u * 36.8, v * 5.75) for u in [-1, 1] for v in [-1, 1]]
# Harness signals on J1. Top row on board, solder pigtails on back.
DEST = {"F": (16, 22, 1, 15), "R": (17, 22, 2, 18)}
PARTS = {
    "J1": ("PIGTAIL", [(n, x, -12.2) for n, x in zip(("A", "GND", "V33", "B"), (-9, -5, 5, 9))]),
    "U1": (
        "SN74LVC2G17DBVR",
        [
            (n, x, y - 6.5)
            for n, x, y in [
                ("QA", -1.3, -0.95),
                ("GND", -1.3, 0),
                ("QB", -1.3, 0.95),
                ("B", 1.3, 0.95),
                ("V33", 1.3, 0),
                ("A", 1.3, -0.95),
            ]
        ],
    ),
    "C1": ("100n", [("GND", -1.27, -10.9), ("V33", 1.27, -10.9)]),
}
for i, (x, n) in enumerate([(-FORK_Y, "A"), (FORK_Y, "B")]):
    y = HEIGHT - SHAFT
    PARTS["Q" + str(i + 1)] = (
        "ITR9608-F",
        [
            ("L" + n, x - 5, y - 1.27),
            ("GND", x - 5, y + 1.27),
            ("Q" + n, x + 5, y + 1.27),
            ("GND", x + 5, y - 1.27),
        ],
    )
    PARTS["R" + str(1 + 2 * i)] = ("100R", [("L" + n, x - 5, -1.85), ("V33", x + 2.62, -1.85)])
    PARTS["R" + str(2 + 2 * i)] = (
        f"{PULL // 1000}k",
        [("Q" + n, x + 5 - 1.2 * (1 - i), -5.1), ("V33", x - 2.62 - 1.2 * (1 - i), -5.1)],
    )

BORE = {"Q": 1.15, "C": 0.8, "R": 0.8, "J": 1.1}
