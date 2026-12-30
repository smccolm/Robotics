"""Single source for the V2 study. CAD units mm, electrical units SI."""

import csv
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent
OUT = ROOT / "results"
OUT.mkdir(exist_ok=True)
# Origin is on the bottom face of the lower plate. X forward, Y port.
FRAME = (264, 86, 3)
POSTS = [(a * x, b * 36) for a in (-1, 1) for b in (-1, 1) for x in (33, 126)]
PCB = (94, 72, 1.6)
MOUNTS = [(x, y) for x in (-42, 42) for y in (-31, 31)]
PERMIT_X = 86.5
PERMIT_SIZE = (23, 58, 1.6)
PERMIT_MOUNTS = [(PERMIT_X, -25), (PERMIT_X, 25)]
ASSEMBLY_SCREWS = 76
MOTOR_X = 60.4
MOTOR_Y = 62
ROLLERS = 9
WHEEL_WIDTH = 30.62
WHEEL_RHO = 24.8
ROLLER_HALF = 13.9
# Through mounting at both ends of the padded motor saddles.
CLAMPS = [(a * x, b * y) for a in (-1, 1) for b in (-1, 1) for x in (73, 96) for y in (11, 40)]
# x, y of M3 accessory screws into tapped bosses.
BLOWER = [(-116, -37), (-55, -37), (-116, 37), (-55, 37)]
NOSE = [(113, y) for y in (-35, 35)] + [(79, y) for y in (-35, 35)]
PITCH = 0.5
DIA = 3
CLEARANCE = 3.8
DUTY = 0.59
PWM = 20000
TIMEOUT_MS = 160
MASS = 1.65
# Payload study. Rejected angled contact versus nominal pad and lower support. Units mm.
PAD_ANGLE = 8.5
PAD_THICKNESS = 3.8
PAD_LENGTH = 14.0
PAD_HEIGHT = 6.0
LEDGE_TOP = -15.75
LEDGE_REACH = 8.5
LEDGE_LEN = 14.0
TOKEN_GRIP = 0.86
# (outer, inner, bottom, top) from the finger pivot line and pad mid-height.
SHOE_SECTIONS = (
    (-2.5, 5.5, -5, -3),
    (3.5, 5.5, LEDGE_TOP, -5),
    (3.5, LEDGE_REACH, LEDGE_TOP - 2, LEDGE_TOP),
)
# Four headers, one column per actual header position. Leave strapped and
# Octal PSRAM pins unrouted. Harness labels are unique, not GPIO aliases.
PORTS = {
    "J1": [
        "V33",
        "V33",
        None,
        "FL_A",
        "FL_B",
        "FR_A",
        "FR_B",
        "RL_A",
        "RL_B",
        "RR_A",
        "RR_B",
        "ENABLE",
        None,
        None,
        "ENC_FL",
        "ENC_FR",
        "ENC_RL",
        "ENC_RR",
        "SDA",
        "SCL",
        "V5",
        "GND",
    ],
    "J3": [
        "GND",
        None,
        None,
        "BLE_RX",
        "BLE_TX",
        "TRIG",
        "ECHO3",
        "FAULT_N",
        "RUN_OK",
        None,
        None,
        None,
        None,
        None,
        None,
        None,
        "SERVO_OE",
        "FAN_TACH",
        None,
        None,
        "GND",
        "GND",
    ],
}
GPIO_ROWS = {
    "J1": [None, None, None, 4, 5, 6, 7, 15, 16, 17, 18, 8, 3, 46, 9, 10, 11, 12, 13, 14, None, None],
    "J3": [None, 43, 44, 1, 2, 42, 41, 40, 39, 38, 37, 36, 35, 0, 45, 48, 47, 21, 20, 19, None, None],
}
GPIO = {
    n: p for row, nets in PORTS.items() for n, p in zip(nets, GPIO_ROWS[row]) if n and p is not None
}
assert len(GPIO) == len(set(GPIO.values())) and not set(GPIO.values()) & {
    0,
    3,
    19,
    20,
    35,
    36,
    37,
    45,
    46,
}


def finish_step(path):
    """Remove OCCT line padding before we record an exchange file's digest."""
    path.write_bytes(b"\n".join(line.rstrip() for line in path.read_bytes().splitlines())+b"\n")


def table(path, headers, rows):
    with Path(path).open("w", encoding="utf-8", newline="") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(headers)
        w.writerows(rows)


def save(name, obj):
    (OUT / name).write_text(json.dumps(obj, indent=2, allow_nan=False) + "\n", encoding="utf-8")
