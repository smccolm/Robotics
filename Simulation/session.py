"""100 Hz command loop, simulated sensors and rolling telemetry."""

import csv
import io
from collections import deque
from math import atan2, sin, cos, degrees, pi, hypot

import numpy as np

from dynamics import Plant, R, WHEELS, mix, inverse

# Pose targets in world metres and radians for the closed-loop demonstration.
ROUTE = [
    (0.42, 0, 0),
    (0.42, 0.44, 0),
    (0.42, 0.44, pi / 2),
    (-0.42, 0.44, pi / 2),
    (-0.42, 0.44, pi),
    (-0.42, -0.36, pi),
    (-0.42, -0.36, -pi / 2),
    (0, -0.36, -pi / 2),
    (0, -0.36, 0),
    (0, 0, 0),
]
PPR = 20


def wrap(angle):
    return atan2(sin(angle), cos(angle))


class Session:
    def __init__(self, demo=True):
        self.plant = Plant()
        self.reset(demo)

    def reset(self, demo=False):
        self.plant.reset()
        self.demo, self.paused = demo, False
        self.time = self.stage = self.laps = self.frames = 0
        self.drive = np.zeros(3)
        self.last = -1.0
        self.odom = np.zeros(3)
        self.ticks = np.zeros(4, dtype=int)
        self.rpm = np.zeros(4)
        self.imu = np.zeros(6)
        self.distance = self.plant.distance()
        self.log = deque(maxlen=12000)
        self.contact = False
        self.measure()

    def command(self, action, axes=None):
        if action == "reset":
            self.reset()
        elif action == "demo":
            self.reset(True)
        elif action in ("stop", "pause", "resume"):
            self.drive.fill(0)
            self.plant.duty.fill(0)
            if action == "stop":
                self.demo = False
            else:
                self.paused = action == "pause"
        elif action == "drive":
            v = np.array(axes, dtype=float)
            if v.shape != (3,) or not np.isfinite(v).all():
                raise ValueError("Expected three finite drive inputs")
            self.demo = False
            if not self.paused:
                self.last = self.time
                self.drive = np.clip(v, -1, 1)
        else:
            raise ValueError("Unknown action")

    def pilot(self):
        # Ground-truth feedback isolates motion testing from localization error.
        x, y, heading = ROUTE[self.stage]
        dx, dy, da = x - self.x, y - self.y, wrap(heading - self.yaw)
        if hypot(dx, dy) < 0.015 and abs(da) < 0.035:
            self.stage = (self.stage + 1) % len(ROUTE)
            self.laps += int(self.stage == 0)
        c, s = cos(self.yaw), sin(self.yaw)
        return np.clip(
            [(dx * c + dy * s) * 4.8, (dy * c - dx * s) * 4.8, da * 0.95],
            [-0.55, -0.55, -0.4],
            [0.55, 0.55, 0.4],
        )

    def advance(self):
        if self.paused:
            return
        p = self.plant
        if self.demo:
            self.drive = self.pilot()
        elif self.time - self.last >= 0.20:
            self.drive.fill(0)
        p.duty = mix(*self.drive)
        contact = False
        for _ in range(10):
            p.step()
            contact |= p.impact
        self.contact = contact
        self.frames += 1
        self.time = self.frames / 100
        self.measure()
        if self.frames % 5 == 0:
            self.log.append(self.row())

    def measure(self):
        p = self.plant
        self.x, self.y = p.d.qpos[:2]
        w, x, y, z = p.d.qpos[3:7]
        self.yaw = atan2(2 * (w * z + x * y), 1 - 2 * (y * y + z * z))
        self.speed = hypot(*p.d.qvel[:2])
        ticks = np.rint(p.d.qpos[p.q] * PPR / (2 * pi)).astype(int)
        dx, dy, da = inverse((ticks - self.ticks) * 2 * pi * R / PPR)
        mid = self.odom[2] + da / 2
        self.odom += [dx * cos(mid) - dy * sin(mid), dx * sin(mid) + dy * cos(mid), da]
        self.ticks = ticks
        self.rpm += 0.24 * (p.d.qvel[p.v] * 30 / pi - self.rpm)
        self.imu += 0.15 * (p.d.sensordata - self.imu)
        if self.frames % 6 == 0:
            self.distance = p.distance()
            self.compass = round(degrees(self.yaw) * 2) / 2 % 360

    def row(self):
        p = self.plant
        row = dict(
            t_s=self.time,
            x_m=self.x,
            y_m=self.y,
            z_m=p.d.qpos[2],
            yaw_deg=degrees(self.yaw),
            speed_m_s=self.speed,
            odo_x_m=self.odom[0],
            odo_y_m=self.odom[1],
            odo_deg=degrees(self.odom[2]),
            compass_deg=self.compass,
            range_m=self.distance,
            contact=int(self.contact),
            voltage_V=p.volts,
            current_A=p.amps,
            charge_pct=p.soc * 100,
            demo=int(self.demo),
            lap=self.laps,
        )
        row.update(zip(("gx_rad_s", "gy_rad_s", "gz_rad_s", "ax_m_s2", "ay_m_s2", "az_m_s2"), self.imu))
        row.update(zip(("forward", "left", "turn"), self.drive))
        for i, n in enumerate(WHEELS):
            row[n + "_rpm"], row[n + "_pwm"], row[n + "_ticks"] = (
                self.rpm[i],
                p.duty[i],
                int(self.ticks[i]),
            )
        return {
            k: round(float(v), 6) if isinstance(v, (float, np.floating)) else v for k, v in row.items()
        }

    def state(self):
        p = self.plant
        return dict(
            self.row(),
            pose=p.d.qpos[:7].tolist(),
            hubs=p.d.qpos[p.q].tolist(),
            rollers=p.d.qpos[p.roll].tolist(),
            paused=self.paused,
            stage=self.stage,
        )

    def csv(self):
        buf = io.StringIO()
        writer = csv.DictWriter(buf, fieldnames=self.row().keys())
        writer.writeheader()
        writer.writerows(self.log)
        return buf.getvalue().encode()
