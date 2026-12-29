"""Fresh joint design screen. Loads during translation, strafe, yaw and stop.
A compliance proxy is used for the grip. It is not contact-resolved grasp physics.
"""

import os

os.environ["OPENBLAS_NUM_THREADS"] = "1"
import random
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from math import cos, hypot, radians, sin

from scipy.stats import beta

from design import OUT, save, table
from qualify import tolerances
from rig import Rig


class Grip:
    def __init__(self, rng):
        u = rng.uniform
        self.width = u(14, 18)
        self.friction = u(0.40, 0.64)
        self.torque = u(0.12, 0.18) * u(0.46, 0.62)  # derated Nm
        self.radius = u(56.55, 57.45)
        self.arm = u(21.72, 22.28)
        self.inset = u(6.22, 6.78)
        self.travel = u(10.9, 12.5)
        self.k = 1 / (0.67 / 6 + 1 / u(0.48, 0.95))  # finger in series with pad, N/mm
        self.prev = 0
        self.force = 0
        self.min_margin = 100.0
        self.min_rail = 5.05
        self.peak_servo = 0.0
        self.velocity = []

    def __call__(self, r):
        if not r.armed:
            self.force = 0
            return 0.0
        angle = radians(self.travel * (162 * r.out[5] - 32) / 130)
        gap = 2 * (self.arm - self.radius * sin(angle) - self.inset * cos(angle))
        limit = 1000 * self.torque / self.radius
        self.force = min(limit, max(0, (self.width - gap) / 2 * self.k))
        amps = 2 * (0.055 + 0.40 * self.force / limit + 0.13 * (self.prev != r.out[5]))
        amps += 0.28 if abs(r.axes[3] - r.out[4]) > 0.02 else 0.08
        self.prev = r.out[5]
        self.peak_servo = max(self.peak_servo, amps)
        rail = min(5.05, r.volts - 0.95) - 0.096 * amps
        self.min_rail = min(self.min_rail, rail)
        # Include centrifugal/tangential terms at a token 166 mm ahead of CG.
        yaw = r.pose()[2]
        vx = r.d.qvel[0] - 0.166 * r.d.qvel[5] * sin(yaw)
        vy = r.d.qvel[1] + 0.166 * r.d.qvel[5] * cos(yaw)
        self.velocity.append((vx, vy))
        if 600 <= r.now < 3600:
            ox, oy = self.velocity[-6]
            accel = hypot(vx - ox, vy - oy) / 0.05
            demand = 0.05 * hypot(9.81, accel)
            self.min_margin = min(self.min_margin, 2 * self.force * self.friction / demand)
        return amps * 5 / (0.88 * max(5.5, r.volts))


def trial(seed, fit):
    rng = random.Random(seed)
    u = rng.uniform
    g = Grip(rng)
    r = Rig(
        seed,
        mass=u(1.45, 1.95) + 0.05,
        mu=u(0.62, 0.98),
        soc=u(0.36, 1),
        wire=u(0.12, 0.18),
        R=u(3.6, 4.5),
        K=u(0.205, 0.256),
        distance=u(1, 5),
        extra=2,
        ambient=u(15, 39),
        burst=True,
    )
    r.tool = g
    r.arm()
    marks = []
    for i, count in enumerate([60, 100, 100, 100, 65]):
        r.axes = [0.94 * (i == 1), 0.94 * (i == 2), 0.86 * (i == 3), 0.65 if i < 3 else -0.5, 1]
        if i == 4:
            r.signal = False
        for _ in range(count):
            r.step()
        marks.append(r.pose())
    f = marks[1][0]
    s = marks[2][1] - marks[1][1]
    y = marks[3][2] - marks[2][2]
    bad = []
    for fail, label in [
        (not fit, "fit"),
        (f < 0.1 or s < 0.075 or y < 0.5, "motion"),
        (r.collision, "contact"),
        (r.ctrl.state != 2 or hypot(*r.d.qvel[:2]) > 0.045 or abs(r.d.qvel[5]) > 0.25, "stop"),
        (g.min_margin < 1, "slip"),
        (r.low < 6.4 or g.min_rail < 4.75, "rail"),
        (r.peak > 1.6 or r.max_a > 4.5, "peak"),
    ]:
        if fail:
            bad.append(label)
    return [
        seed,
        int(fit),
        *map(
            lambda v: round(float(v), 5),
            (f, s, y, g.width, g.min_margin, g.min_rail, r.low, r.peak, r.max_a),
        ),
        ",".join(bad) or "ok",
    ]


def run(start=42000, n=160):
    valid = tolerances(seed=start + 1000, n=n, return_mask=True)
    with ProcessPoolExecutor(max_workers=min(6, os.cpu_count() or 1)) as pool:
        rows = list(pool.map(trial, range(start, start + n), valid, chunksize=3))
    status = Counter(r[-1] for r in rows)
    k = status["ok"]
    report = dict(
        first_seed=start,
        n=n,
        passed=k,
        lower=float(beta.ppf(0.05, k, n - k + 1)) if k else 0.0,
        statuses=dict(status),
        min_servo_V=min(r[7] for r in rows),
        min_pack_V=min(r[8] for r in rows),
        worst_retention_ratio=min(r[6] for r in rows),
    )
    table(
        OUT / "mission.csv",
        [
            "seed",
            "fit",
            "forward_m",
            "strafe_m",
            "yaw_rad",
            "token_width_mm",
            "retention_ratio",
            "min_servo_V",
            "min_pack_V",
            "peak_coil_A",
            "peak_input_A",
            "status",
        ],
        rows,
    )
    print(report)
    save("mission.json", report)


if __name__ == "__main__":
    run()
