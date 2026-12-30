"""Contact-resolved payload challenge in the V2 MuJoCo plant. Dimensions in SI."""

import os

os.environ["OPENBLAS_NUM_THREADS"] = "1"

import random
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from math import cos, degrees, hypot, radians, sin
from xml.etree.ElementTree import SubElement as add

import mujoco as mj
import numpy as np
from scipy.stats import beta

from design import (
    LEDGE_LEN,
    OUT,
    PAD_ANGLE,
    PAD_HEIGHT,
    PAD_LENGTH,
    PAD_THICKNESS,
    SHOE_SECTIONS,
    TOKEN_GRIP,
    save,
    table,
)
from mission import Grip
from protocol import WAIT, READY, OPENING
from qualify import tolerances
from rig import Rig, base

vec = base.vec
SIDES = (1, -1)
RELEASE_MS = 600
END_MS = 3600
HEAD = [
    "seed",
    "fit",
    "width_mm",
    "friction",
    "forward_m",
    "strafe_m",
    "yaw_rad",
    "dx_mm",
    "dy_mm",
    "dz_mm",
    "air_gap_ms",
    "peak_Nm",
    "min_servo_V",
    "min_pack_V",
    "peak_coil_A",
    "peak_input_A",
    "post_loss_z_mm",
    "max_stop_x_mm",
    "max_stop_y_mm",
    "max_stop_z_mm",
    "drag_L_mNm",
    "drag_R_mNm",
    "status",
]
TRACE = [
    "ms",
    "left_deg",
    "right_deg",
    "left_mNm",
    "right_mNm",
    "x_mm",
    "y_mm",
    "z_mm",
    "contacts",
    "servo_A",
    "servo_V",
    "pack_V",
    "trip",
]


class Fixture:
    def __init__(self, g, seed, profile="flat", impratio=5, dt=0.001, foot=None):
        self.foot=foot
        self.g = g
        self.wide_open = False
        self.grip_friction = profile in ("washer", "relaxed", "intermediate")
        self.response = profile
        sampler = random.Random(seed + 112233)
        self.drag = (
            [sampler.uniform(0.020, 0.030) for _ in SIDES]
            if self.grip_friction
            else [float(profile[4:]) * 0.001] * 2
            if profile.startswith("drag")
            else [0.0, 0.0]
        )
        self.profile = "trim" if any(self.drag) else profile
        profile = self.profile
        self.bracket = profile in ("shelf", "trim", "hybrid", "angled")
        self.impratio = impratio
        self.dt = dt
        self.hit_support = False
        self.force_buf = np.zeros(6)
        u = random.Random(seed + 811000).uniform
        self.pose = (u(-0.001, 0.001), u(-0.0008, 0.0008), radians(u(-3, 3)))
        self.skew = u(-0.24, 0.24)
        self.balance = u(0.93, 1.07)
        self.limit = [g.torque * self.balance, g.torque / self.balance]
        self.peak_torque = 0.0
        self.min_rail = 5.05
        self.amps = 0.0
        self.prev = 0.0
        self.max_shift = np.zeros(3)
        self.stop_shift = np.zeros(3)
        self.air_gap = self.longest = 0
        self.trace = []
        self.contact_start = None

    def attach(self, root, chassis):
        g = self.g
        root.find("option").set("impratio", str(self.impratio))
        root.find("option").set("timestep", str(self.dt))
        mot = root.find("actuator")
        # 5 g for each finger/servo horn replaces lumped mass on the deck.
        inertial = chassis.find("inertial")
        inertial.set("mass", str(float(inertial.get("mass")) - 0.010))
        for i, s in enumerate(SIDES):
            key = f"jaw{i}"
            arm = add(chassis, "body", name=key, pos=vec(0.116, s * g.arm * 0.001, 0.06685))
            joint = add(
                arm,
                "joint",
                name=key,
                axis=vec(0, 0, -s),
                damping=".007",
                armature=".000014",
                frictionloss=str(self.drag[i]),
            )
            if self.response == "washer":
                joint.set("solreffriction", ".003 1")
                joint.set("solimpfriction", ".985 .999 .001")
            elif self.response == "intermediate":
                joint.set("solreffriction", ".006 1")
                joint.set("solimpfriction", ".97 .99 .001")
            add(
                arm,
                "inertial",
                mass=".006" if self.bracket else ".005",
                pos=".03083 0 -.0016" if self.bracket else ".027 0 0",
                diaginertia="2e-7 2.22e-6 2.10e-6" if self.bracket else "6e-8 1.64e-6 1.65e-6",
            )
            add(arm, "geom", type="box", size=".0305 .0035 .003", pos=".027 0 0")
            # Box tangent to the working face. Compliance is represented by the
            # hinge spring, not by artificial attraction between the solids.
            angle = radians(
                PAD_ANGLE
                if self.profile in ("taper", "angled")
                else 4.25
                if self.profile == "hybrid"
                else 0.0
            )
            inset = g.inset + (PAD_THICKNESS - 3 if self.profile == "taper" else 0)
            add(
                arm,
                "geom",
                name=f"pad{i}",
                type="box",
                size=vec(PAD_LENGTH * 0.0005 / cos(angle), 0.0005, PAD_HEIGHT * 0.0005),
                pos=vec(
                    (g.radius - 7 - 0.5 * sin(angle)) * 0.001,
                    -s * (inset - 0.5 * cos(angle)) * 0.001,
                    0,
                ),
                euler=vec(0, 0, s * angle),
                priority="3",
                friction=vec(g.friction, 0.0001, 0.0001),
                contype="8",
                conaffinity="5",
            )
            if self.bracket:
                # Under-finger land, web, and a supporting foot.
                for j, (outer, inner, bottom, top) in enumerate(SHOE_SECTIONS):
                    if j==2 and self.foot:
                        self.foot.attach(root,arm,i,s,g.radius,vec)
                        continue
                    add(
                        arm,
                        "geom",
                        name=f"shoe{i}_{j}",
                        type="box",
                        size=vec(
                            LEDGE_LEN * 0.0005, (inner - outer) * 0.0005, (top - bottom) * 0.0005
                        ),
                        pos=vec(
                            (g.radius - 7) * 0.001,
                            -s * (inner + outer) * 0.0005,
                            (top + bottom) * 0.0005,
                        ),
                        priority="3",
                        friction=".35 .0001 .0001",
                        contype="8",
                        conaffinity="21",
                    )
            # Compliance at the pad center as equivalent torsional stiffness.
            stiffness = 1000 * g.k * ((g.radius - 7) * 0.001) ** 2
            add(
                mot,
                "position",
                name=key,
                joint=key,
                kp=str(stiffness),
                forcelimited="true",
                forcerange=vec(-self.limit[i], self.limit[i]),
            )
        world = root.find("worldbody")
        # Token base rests on a separate support. No weld or stabilizing force.
        tray = add(world, "body", name="support", mocap="true", pos=".166 0 .08095")
        add(
            tray,
            "geom",
            name="tray",
            type="box",
            size=vec(.011,self.foot.stand*.0005,.001) if self.foot else ".011 .003 .001",
            contype="16",
            conaffinity="12",
        )
        x, y, a = self.pose
        t = add(
            world,
            "body",
            name="token",
            pos=vec(0.166 + x, y, 0.09695),
            quat=vec(cos(a / 2), 0, 0, sin(a / 2)),
        )
        add(t, "freejoint", name="free_token")
        dims = (0.018, g.width * 0.001, 0.030)
        inertia = [0.050 * (sum(d * d for d in dims) - v * v) / 12 for v in dims]
        add(t, "inertial", mass=".050", pos="0 0 0", diaginertia=vec(*inertia))
        add(
            t,
            "geom",
            type="box",
            name="token",
            size=vec(*(d / 2 for d in dims)),
            contype="4",
            conaffinity="27",
        )

    def bind(self, r):
        self.body_id = r.m.body("token").id
        self.geom_id = r.m.geom("token").id
        self.tray_id = r.m.geom("tray").id
        self.pads = [r.m.geom(f"pad{i}").id for i in range(2)]
        self.joints = [r.m.jnt_qposadr[r.m.joint(f"jaw{i}").id] for i in range(2)]
        self.gain = r.m.actuator_gainprm[4:, 0].copy()
        self.bias = r.m.actuator_biasprm[4:, 1].copy()
        self.enabled = True
        self.offset = None
        self.frame_phase = 0
        # Sensitivity cases only. The actual B05 decoder needs measurement.
        self.memory_ms = 0
        self.cut_us = None
        self.missing_since = None
        self.startup_ms = 0
        self.request_since = None
        self.quiet_delay = None
        self.off_request = None
        self.pulses = False
        r.tool = self

    def __call__(self, r):
        if r.now == RELEASE_MS:
            r.d.mocap_pos[0, 2] = -0.1
        target = r.out[5] if r.armed else 0.0

        # Restore the bound servo stiffness only on a permitted PWM frame.
        # Disabling the previous model irreversibly zeroed the two gains.
        phase = r.ctrl.jaw_phase
        permitted = r.armed and phase not in (WAIT, READY)
        if self.startup_ms:
            # TB-U01: while inhibited, no stale decoder command can regain
            # torque on a new request before the first admitted full frame.
            if not permitted:
                self.request_since = None
            elif self.request_since is None:
                self.request_since = r.now
                self.offset = None
            permitted = (permitted and r.now-self.request_since >= self.startup_ms
                         and (self.offset is not None or r.now % 20 == self.frame_phase))
        if self.quiet_delay is not None:
            if r.ctrl.quiet_request(r.now):
                if self.off_request is None:
                    self.off_request = r.now
                permitted = permitted and r.now-self.off_request < self.quiet_delay
            else:
                self.off_request = None
        gate = getattr(r,"gate",None)
        if gate is not None:
            permitted = gate.current is not None
        self.pulses = permitted if gate is None else permitted and gate.current_pulses
        if permitted:
            self.missing_since = None
        elif self.missing_since is None:
            self.missing_since = r.now
            if self.memory_ms and self.cut_us is not None and self.offset is not None:
                # Asynchronous OE can shorten the positive-going channel.
                # One accepted partial command on channel 1, other jaw unchanged.
                ticks = (self.cut_us*4096+10000)//20000
                if self.cut_us < 1500+self.offset:
                    r.d.ctrl[4] = (radians(self.g.travel + self.skew)
                                    * (ticks-307)*20000/(130*4096))
        retained = (not permitted and self.offset is not None
                    and r.now-self.missing_since < self.memory_ms)
        if not (permitted or retained) or (gate is None and self.offset is None and r.now % 20 != self.frame_phase):
            r.m.actuator_gainprm[4:, 0] = 0
            r.m.actuator_biasprm[4:, 1] = 0
            self.enabled = False
        previous_offset = self.offset
        if permitted and (gate is not None or r.now % 20 == self.frame_phase):
            if not self.enabled:
                r.m.actuator_gainprm[4:, 0] = self.gain
                r.m.actuator_biasprm[4:, 1] = self.bias
                self.enabled = True
            # Mirror the MCU rounding to the nearest nominal 50 Hz PCA9685 tick.
            width = r.ctrl.jaw_width(True) if self.wide_open else int(162 * target) - 32

            self.offset = width if gate is None else round((gate.current[0]-gate.current[1])*10000/4096)

            def ticks(us):
                return (us * 4096 + 10000) // 20000

            r.d.ctrl[4:] = [
                radians(self.g.travel + s * self.skew)
                * s
                * ((ticks(1500 + s * width) if gate is None else gate.current[i]) - ticks(1500))
                * 20000
                / (130 * 4096)
                for i,s in enumerate(SIDES)
            ]
        # Use previous solved servo torques to load the supply next tick.
        self.amps = 0.0
        self.branches=(0.,0.,0.)
        if permitted or retained:
            changing = self.offset != previous_offset if phase == OPENING else self.prev != target
            if retained:
                changing = self.cut_us is not None and self.missing_since == r.now
            jaws = tuple(
                0.055 + 0.40 * min(1.0, abs(t) / cap) + 0.13 * changing
                for t, cap in zip(r.d.actuator_force[4:], self.limit)
            )
            pan = 0.28 if abs(r.axes[3] - r.out[4]) > 0.02 else 0.08
            if phase == OPENING:
                pan = 0.0
            elif retained:
                pan = 0.08
            self.amps = sum(jaws) + pan
            self.branches = (pan, jaws[1], jaws[0])  # SIDES = left, right
        self.prev = target
        if r.metered:
            return 0.0  # metered rail updated from all three branches at tick end
        self.rail = min(5.05, r.volts - 0.95) - 0.096 * self.amps
        self.min_rail = min(self.min_rail, self.rail)
        return self.amps * 5 / (0.88 * max(5.5, r.volts))

    def observe(self, r, record):
        d = r.d
        shift = 1000 * (d.xmat[1].reshape((3, 3)).T @ (d.xpos[self.body_id] - d.xpos[1])) - [
            166,
            0,
            66.85,
        ]
        touching = set()
        for idx, col in enumerate(d.contact.geom):
            if self.geom_id in col:
                mj.mj_contactForce(r.m, d, idx, self.force_buf)
                if self.force_buf[0] > 0.005:
                    touching.add(col[1] if col[0] == self.geom_id else col[0])
            elif self.tray_id in col:
                self.hit_support = True
        count = sum(pid in touching for pid in self.pads)
        self.peak_torque = max(self.peak_torque, max(abs(d.actuator_force[4:])))
        if count == 2 and self.contact_start is None:
            self.contact_start = r.now
        if RELEASE_MS < r.now <= END_MS:
            self.max_shift = np.maximum(self.max_shift, np.abs(shift))
            self.air_gap = 0 if count == 2 else self.air_gap + 10
            self.longest = max(self.longest, self.air_gap)
        if r.now > END_MS:
            self.stop_shift = np.maximum(self.stop_shift, np.abs(shift))
        if record:
            self.trace.append(
                [
                    r.now,
                    *[degrees(d.qpos[j]) for j in self.joints],
                    *(d.actuator_force[4:] * 1000),
                    *shift,
                    count,
                    self.amps,
                    self.rail,
                    r.volts,
                    r.ctrl.state,
                ]
            )
        self.final_z = shift[2]


def plant(seed, profile="trim", impratio=5, dt=0.001, drag=None, drive=None, foot=None, rear=False):
    rng = random.Random(seed)
    g = Grip(rng)
    fixture = Fixture(g, seed, profile, impratio, dt, foot)
    if drag is not None:
        assert len(drag) == 2 and fixture.grip_friction and all(0.020 <= t <= 0.030 for t in drag)
        fixture.drag = list(drag)
    u = rng.uniform
    r = Rig(
        seed,
        mass=u(1.45, 1.95) + (drive.added_kg if drive else 0),
        mu=u(0.62, 0.98),
        soc=u(0.36, 1),
        wire=u(0.12, 0.18),
        R=u(3.6, 4.5),
        K=u(0.205, 0.256),
        distance=u(1, 5),
        extra=2,
        ambient=u(15, 39),
        burst=True,
        fixture=fixture,
        drive=drive,
        rear=rear,
    )
    fixture.bind(r)
    return r


def command(r):
    i = 0 if r.now < RELEASE_MS else min(4, 1 + (r.now - RELEASE_MS) // 1000)
    r.axes = [
        0.94 * (i == 1),
        0.94 * (i == 2),
        0.86 * (i == 3),
        0.65 if i < 3 else -0.5,
        0.96 if r.tool.grip_friction else TOKEN_GRIP if r.tool.profile == "trim" else 1,
    ]
    if i == 4:
        r.signal = False


def trial(
    seed,
    fit=True,
    profile="flat",
    impratio=5,
    dt=0.001,
    record=False,
    drag=None,
    supply=None,
    pickups=None,
    drive=None,
    reactions=None,
    seat_trace=None,
    wrench_probe=None,
    control_trace=None,
    prepare=None,
    observe_tick=None,
    foot=None,
    rear=False,
):
    r = plant(seed, profile, impratio, dt, drag, drive, foot, rear)
    if wrench_probe is not None:
        assert r.seated
        r.wrench_probe = wrench_probe
    if seat_trace is not None:
        assert r.seated
        r.axle_trace = seat_trace
    r.drive_supply = supply
    if pickups is not None:
        # A cached specimen can be replayed at several time steps in one worker.
        # Preserve the same optical parameters with independent counter states.
        from copy import deepcopy
        r.encoders = deepcopy(pickups)
    fixture = r.tool
    g = fixture.g
    if prepare is not None:
        prepare(r)
    r.arm()
    marks = []
    for i, count in enumerate([60, 100, 100, 100, 65]):
        for _ in range(count):
            command(r)
            if control_trace is not None:
                before = r.now, r.ticks.tolist(), r.out[:4], r.d.qvel[r.v].tolist()
            r.step()
            if control_trace is not None:
                control_trace.append((*before, r.ctrl.state))
            fixture.observe(r, record)
            if observe_tick:
                observe_tick(r)
        marks.append(r.pose())
    f = marks[1][0]
    s = marks[2][1] - marks[1][1]
    y = marks[3][2] - marks[2][2]
    dx, dy, dz = fixture.max_shift
    stopped = r.ctrl.state == 2 and hypot(*r.d.qvel[:2]) <= 0.045 and abs(r.d.qvel[5]) <= 0.25
    if fixture.grip_friction:
        for _ in range(200):
            r.step()
            fixture.observe(r, record)
            if observe_tick:
                observe_tick(r)
    reasons = []
    for fail, label in [
        (not fit, "fit"),
        (f < 0.1 or s < 0.075 or y < 0.5, "motion"),
        (r.collision or fixture.hit_support, "contact"),
        (not stopped, "stop"),
        (fixture.grip_friction and np.any(fixture.stop_shift > np.array([6, 4, 5])), "retention"),
        (dx > 5 or dy > 3 or dz > 5 or fixture.longest > 20, "grasp"),
        (r.low < 6.4 or fixture.min_rail < 4.75, "rail"),
        (r.peak > 1.6 or r.max_a > 4.5, "peak"),
    ]:
        if fail:
            reasons.append(label)
    row = [
        seed,
        int(fit),
        *[
            round(float(v), 6)
            for v in (
                g.width,
                g.friction,
                f,
                s,
                y,
                dx,
                dy,
                dz,
                fixture.longest,
                fixture.peak_torque,
                fixture.min_rail,
                r.low,
                r.peak,
                r.max_a,
                fixture.final_z,
                *fixture.stop_shift,
                fixture.drag[0] * 1000,
                fixture.drag[1] * 1000,
            )
        ],
        ",".join(reasons) or "ok",
    ]
    if reactions is not None:
        assert r.seated or len(r.axial)==4
        for j in range(4):
            reactions.extend([round(float(x),6) for x in (*r.peak_stop[:,j],*(r.extreme_travel[:,j]*1000))])
    if record:
        return row, np.array(fixture.trace).round(6).tolist()
    return row


def cohort(start, n, profile, impratio=5, dt=0.001):
    from itertools import repeat

    mask = tolerances(seed=start + 1000, n=n, return_mask=True)
    with ProcessPoolExecutor(max_workers=min(6, os.cpu_count() or 1)) as pool:
        rows = list(
            pool.map(
                trial,
                range(start, start + n),
                mask,
                repeat(profile),
                repeat(impratio),
                repeat(dt),
                chunksize=2,
            )
        )
    statuses = Counter(r[-1] for r in rows)
    print(
        sum(r[16] < -25 for r in rows),
        "lost",
        profile,
        impratio,
        dt,
        start,
        dict(statuses),
        np.round(np.quantile(np.array([r[7:10] for r in rows]), 0.95, axis=0), 3),
        flush=True,
    )
    return rows


def report(rows):
    n = len(rows)
    status = Counter(row[-1] for row in rows)
    k = status["ok"]
    shifts = np.array([row[7:10] for row in rows])
    return dict(
        n=n,
        passed=k,
        first_seed=rows[0][0],
        statuses=dict(status),
        lower=float(beta.ppf(0.05, k, n - k + 1)) if k else 0.0,
        p95_mm=np.quantile(shifts, 0.95, axis=0).round(4).tolist(),
        min_servo_V=min(row[12] for row in rows),
        min_pack_V=min(row[13] for row in rows),
        peak_winding_A=max(row[14] for row in rows),
        dropped_after_loss=sum(row[16] < -25 for row in rows),
    )


def release(seed, drag=None, supply=None, wide=False, drive=None):
    # Separate positive control. Keep the link and request a deliberate opening.
    r = plant(seed, "washer", drag=drag, drive=drive)
    r.drive_supply = supply
    r.tool.wide_open = wide
    r.arm()
    for i in range(155):
        r.axes = [0, 0, 0, 0, 0.96 if i < 80 else 0.0]
        r.step()
        r.tool.observe(r, False)
        if i == 79:
            before = r.tool.final_z
    angle = max(abs(degrees(v)) for v in r.d.qpos[r.tool.joints])
    opened = bool(r.armed and abs(before) < 5 and angle < 5 and r.tool.final_z < -25)
    return [
        seed,
        round(float(before), 4),
        round(float(r.tool.final_z), 4),
        round(angle, 4),
        int(opened),
    ]


def run(only_new=False):
    import json

    results = json.loads((OUT / "grasp.json").read_text()) if only_new else {}
    for kind in [
        "washer",
        "intermediate",
        "relaxed",
        "washer_fine",
        "flat",
        "taper",
        "shelf",
        "hybrid",
        "trim",
        "holdout",
        "fine",
        "soft",
        "stiff",
        "final",
    ]:
        if only_new and kind in results:
            continue
        profile = (
            kind
            if kind in ("flat", "taper", "shelf", "hybrid", "washer", "relaxed", "intermediate")
            else "washer"
            if kind in ("final", "washer_fine")
            else "trim"
        )
        start = {"holdout": 53000, "final": 63000}.get(kind, 42000)
        n = 160 if kind in ("holdout", "final") else 24
        ratio = {"soft": 2, "stiff": 10}.get(kind, 5)
        dt = 0.0005 if kind in ("fine", "washer_fine") else 0.001
        rows = cohort(start, n, profile, ratio, dt)
        table(OUT / f"grip-{kind}.csv", HEAD, rows)
        results[kind] = dict(**report(rows), impratio=ratio, dt=dt)
    for level in (5, 10, 15, 20):
        if not only_new:
            rows = cohort(42000, 18, f"drag{level}")
            table(OUT / f"grip-drag{level}.csv", HEAD, rows)
    with ProcessPoolExecutor(max_workers=min(6, os.cpu_count() or 1)) as pool:
        opens = list(pool.map(release, range(63000, 63160), chunksize=3))
    table(
        OUT / "grip-release.csv",
        ["seed", "before_z_mm", "after_z_mm", "max_angle_deg", "opened"],
        opens,
    )
    results["release"] = {"n": len(opens), "passed": sum(r[-1] for r in opens)}
    for kind in ("flat", "trim", "washer"):
        row, trace = trial(42004, profile=kind, record=True)
        table(OUT / f"grip-{kind}-trace.csv", TRACE, trace)
        results[kind].update(trace=trace, example=row)
    save("grasp.json", results)


if __name__ == "__main__":
    run()
