"""TitanBot in SI units. X forward, Y left, Z up. Free base + 4 hubs + 40 passive rollers."""

from math import cos, sin, pi, sqrt
from xml.etree import ElementTree as ET

import mujoco as mj
import numpy as np

DT = 0.001
R = 0.030
LX, LY = 0.0604, 0.062
WHEELS = ("FL", "FR", "RL", "RR")
HAND = (-1, 1, 1, -1)
COUNT = 10
RHO = 0.0248
STATIONS = np.linspace(-0.011, 0.011, 7)
# x, y, full width, full depth, full height, in metres
BLOCKS = [
    (0, 1.025, 2.5, 0.05, 0.11),
    (0, -1.025, 2.5, 0.05, 0.11),
    (1.275, 0, 0.05, 2.1, 0.11),
    (-1.275, 0, 0.05, 2.1, 0.11),
    (0.86, 0, 0.17, 0.44, 0.195),
    (-0.85, 0.36, 0.26, 0.25, 0.17),
    (-0.65, -0.70, 0.45, 0.14, 0.125),
    (0.48, 0.76, 0.27, 0.15, 0.14),
]


def radius(s):
    # Spheres tangent to the 30 mm envelope as the oblique roller turns.
    return R - sqrt(RHO**2 + 0.5 * s * s)


def mix(x, y, yaw):
    """Normalized requests. Full yaw alone corresponds to R*w/(LX+LY)."""
    speeds = np.array([x - y - yaw, x + y + yaw, x + y - yaw, x - y + yaw], dtype=float)
    return speeds / max(1.0, max(abs(speeds)))


def inverse(v):
    fl, fr, rl, rr = v
    return np.array([fl + fr + rl + rr, -fl + fr + rl - rr, (-fl + fr - rl + rr) / (LX + LY)]) * 0.25


def vec(*values):
    return " ".join(f"{n:.10g}" for n in values)


def build_xml():
    root = ET.Element("mujoco", model="TitanBot")
    add = ET.SubElement
    add(root, "compiler", angle="radian", inertiafromgeom="false")
    add(
        root,
        "option",
        timestep=str(DT),
        integrator="implicitfast",
        cone="elliptic",
        impratio="5",
        iterations="30",
        tolerance="1e-9",
    )
    add(
        add(root, "default"),
        "geom",
        solref=".004 1",
        solimp="0.93 0.99 0.0005",
        friction=".92 .001 .0001",
        condim="3",
        contype="2",
        conaffinity="1",
    )
    world = add(root, "worldbody")
    add(world, "geom", name="floor", type="plane", size="2 2 .01", contype="1", conaffinity="2")
    for i, (x, y, w, d, h) in enumerate(BLOCKS):
        add(
            world,
            "geom",
            name=f"block{i}",
            type="box",
            size=vec(w / 2, d / 2, h / 2),
            pos=vec(x, y, h / 2),
            contype="1",
            conaffinity="2",
        )
    body = add(world, "body", name="chassis", pos="0 0 .0301")
    add(body, "freejoint")
    add(body, "inertial", pos="-.004 0 .031", mass=".80", diaginertia=".0019 .0046 .0053")
    add(body, "geom", type="box", name="shell", pos="0 0 .032", size=".123 .05 .047")
    add(body, "geom", type="box", name="plate", pos="0 0 -.01365", size=".1212 .07 .0015")
    add(body, "site", name="imu", pos="0 0 .043", size=".002")
    motors = add(root, "actuator")
    for i, name in enumerate(WHEELS):
        x, y = LX if i < 2 else -LX, LY if i % 2 == 0 else -LY
        wheel = add(body, "body", name=name, pos=vec(x, y, 0))
        add(
            wheel,
            "joint",
            name=name,
            axis="0 1 0",
            armature=".000045",
            damping=".00012",
            frictionloss=".0012",
        )
        add(wheel, "inertial", pos="0 0 0", mass=".028", diaginertia=".000005 .000008 .000005")
        add(wheel, "geom", type="cylinder", size=".020 .012", zaxis="0 1 0")
        add(motors, "motor", joint=name, name=name)
        for j in range(COUNT):
            a = j * 2 * pi / COUNT
            # Local X is tangential, Z radial. The hinge axis lies in local XY.
            roller = add(
                wheel,
                "body",
                name=f"{name}_{j}",
                euler=vec(0, a, 0),
                pos=vec(-RHO * sin(a), 0, -RHO * cos(a)),
            )
            add(
                roller,
                "joint",
                name=f"{name}_{j}",
                axis=vec(1, HAND[i], 0),
                damping="0.0000008",
                armature="0.00000003",
            )
            add(roller, "inertial", pos="0 0 0", mass=".0016", diaginertia="6e-8 6e-8 8e-8")
            for s in STATIONS:
                add(
                    roller,
                    "geom",
                    type="sphere",
                    size=vec(radius(s)),
                    pos=vec(s / sqrt(2), HAND[i] * s / sqrt(2), 0),
                )
    sensors = add(root, "sensor")
    add(sensors, "gyro", name="gyro", site="imu")
    add(sensors, "accelerometer", name="accel", site="imu")
    return ET.tostring(root, encoding="unicode")


class Plant:
    def __init__(self):
        self.m = mj.MjModel.from_xml_string(build_xml())
        self.d = mj.MjData(self.m)
        self.hubs = np.array([self.m.joint(n).id for n in WHEELS])
        self.q = self.m.jnt_qposadr[self.hubs]
        self.v = self.m.jnt_dofadr[self.hubs]
        self.roll = self.q[:, None] + np.arange(1, COUNT + 1)
        self.blocks = np.array([self.m.geom(f"block{i}").id for i in range(len(BLOCKS))])
        self.m.geom_group[self.blocks] = 1
        self.reset()

    def reset(self):
        mj.mj_resetData(self.m, self.d)
        mj.mj_forward(self.m, self.d)
        self.soc = 1.0
        self.volts = 8.4
        self.amps = 0.15
        self.duty = np.zeros(4)
        self.impact = False

    def step(self):
        # Aggregate gearbox-output constants, assumed 6 V, ~200 RPM and 1.5 A stall.
        available = max(0.0, min(6.0, self.volts - 1.8)) if self.soc > 0 else 0.0
        current = np.clip((self.duty * available - 0.281 * self.d.qvel[self.v]) / 4.0, -1.5, 1.5)
        self.d.ctrl[:] = 0.075 * current
        self.amps = 0.15 + float(np.maximum(self.duty * current, 0.0).sum())
        self.soc = max(0.0, self.soc - self.amps * DT / (2.5 * 3600))
        self.volts = 6.4 + 2 * self.soc - 0.105 * self.amps
        mj.mj_step(self.m, self.d)
        self.impact = bool((self.m.geom_group[self.d.contact.geom] == 1).any())

    def distance(self):
        """Closest echo in a horizontal fan. Ray test explicitly excludes robot geometry."""
        mask = np.array([0, 1, 0, 0, 0, 0], dtype=np.uint8)
        hit = np.empty(1, dtype=np.int32)
        rot = self.d.xmat[1].reshape(3, 3)
        origin = self.d.xpos[1] + rot @ [0.122, 0, 0.00735]
        distances = [
            mj.mj_ray(self.m, self.d, origin, rot @ [cos(a), sin(a), 0.0], mask, 1, -1, hit)
            for a in np.linspace(-pi / 24, pi / 24, 7)
        ]
        return min((d for d in distances if 0 <= d <= 4), default=None)
