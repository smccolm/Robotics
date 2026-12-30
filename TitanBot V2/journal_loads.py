"""N03 roller and split-rim load recovery from the metered N missions.
All centres are world-space millimetres after conversion from MuJoCo.
"""

import os

os.environ["OPENBLAS_NUM_THREADS"] = "1"
import csv
from concurrent.futures import ProcessPoolExecutor
from functools import lru_cache
import numpy as np
import mecanum as g
from design import OUT, table
from buffered import COHORTS, drive, N, BEAMS

# Exclude 0.10 tip chamfer. Treat only the unthreaded outboard land as support.
A = (16.45 + 14.10) / 2
B = (14.55 + 14.10) / 2
SPAN = A + B
start = COHORTS["keyed"][0]
LABELS = (
    "radial_N",
    "thrust_N",
    "blind_N",
    "entry_N",
    "bend_Nmm",
    "twist_Nmm",
    "split_N",
)
HEADER = "seed beam dt_ms wheel station event_ms peak_Nmm radial_N thrust_N blind_N entry_N bend_Nmm twist_Nmm split_N split_ms joint_error_Nmm matched_Nmm event_radial_N event_s_mm event_thrust_N event_blind_N event_entry_N status".split()


def dot(a, b):
    return np.einsum("...i,...i->...", a, b)


def norm(a):
    return np.sqrt(dot(a, a))


def reactions(force, moment, axis):
    thrust = dot(force, axis)
    radial = force - axis * thrust[..., None]
    # Moment per unit arm along the axle. Dropping torque about the pin
    # leaves two transverse equilibrium equations per bearing.
    first = -np.cross(axis, moment)
    inner = (B * radial - first) / SPAN
    outer = (A * radial + first) / SPAN
    return radial, thrust, inner, outer


@lru_cache(None)
def distribution():
    # Same three relative pad stiffness ratios as wheel_joint. For each
    # pad maximize over the direction of the opening moment independently.
    mat = np.column_stack((np.ones(5), list(g.positions())))
    out = []
    for ratio in (0.5, 1.0, 2.0):
        scaled = mat.copy()
        scaled[0] *= ratio
        weights = scaled @ np.linalg.inv(mat.T @ scaled)
        np.testing.assert_allclose(mat.T @ weights, np.eye(3), atol=1e-12)
        for row in weights:
            out.append((row[0], np.linalg.norm(row[1:])))
    return np.array(out)


def opening(load, arm, normal):
    # Quasi-static outer rim in isolation. Only roller contributions.
    thrust = dot(load.sum(axis=2), normal)
    torque = np.cross(arm, load).sum(axis=2)
    bend = norm(np.cross(normal, torque))
    return np.max(np.stack([thrust, bend], axis=2) @ distribution().T, axis=2)


class Probe:
    def __init__(self, n):
        self.i = 0
        self.wrench = np.empty((n, 36, 6))
        self.axis = np.empty((n, 36, 3))
        self.pos = np.empty_like(self.axis)
        self.centre = np.empty((n, 4, 3))
        self.normal = np.empty_like(self.centre)
        self.expected = np.empty((n, 36))

    def __call__(self, r):
        d, m = r.d, r.m
        i = self.i
        if not i:
            self.j = np.array(
                [m.joint(f"{name}_{s}").id for name in g.LABELS for s in range(9)]
            )
            self.ids = m.jnt_bodyid[self.j]
            self.vel = m.jnt_dofadr[self.j]
            self.root = m.body_rootid[self.ids[0]]
            assert np.all(m.body_parentid[self.ids] == np.repeat(r.rims, 9))
            assert np.all(m.body_rootid[self.ids] == self.root)
            self.sign = np.repeat([-1, -1, 1, 1], 9)
            self.armature = m.dof_armature[self.vel]
        # cfrc_int is the wrench ON the roller. Negate for the load on the pin.
        self.wrench[i] = -d.cfrc_int[self.ids]
        self.axis[i] = d.xaxis[self.j] * self.sign[:, None]
        c = d.subtree_com[self.root]
        self.pos[i] = d.xanchor[self.j] - c
        self.centre[i] = d.xpos[r.rims] - c
        self.normal[i] = d.xaxis[r.j] * r.outboard[:, None]
        self.expected[i] = (
            -(d.qfrc_passive[self.vel] - self.armature * d.qacc[self.vel]) * self.sign
        )
        self.i += 1

    def reduce(self, dt):
        assert self.i == len(self.pos)
        force = self.wrench[:, :, 3:]
        moment = 1000 * (self.wrench[:, :, :3] - np.cross(self.pos, force))
        axis = self.axis
        assert (
            np.max(
                abs(
                    dot(axis.reshape(-1, 4, 9, 3), self.normal[:, :, None, :]) - 2**-0.5
                )
            )
            < 1e-7
        )
        twist = dot(axis, moment)
        error = np.max(abs(twist - 1000 * self.expected))
        radial, thrust, inner, outer = reactions(force, moment, axis)
        # Equivalent span-centre force plus couple. Retain both face moments.
        bend = np.maximum(A * norm(inner), B * norm(outer))
        s = np.clip(
            dot(radial, -np.cross(axis, moment))
            / np.maximum(dot(radial, radial), 1e-15),
            -g.HALF,
            g.HALF,
        )
        # A second reduction moves the force to its least-squares location
        # on the actual barrel, preserving the residual couple.
        matched = np.maximum((A + s) * norm(inner), (B - s) * norm(outer))
        load = (outer + np.maximum(thrust, 0)[..., None] * axis).reshape(-1, 4, 9, 3)
        arms = (self.pos * 1000 + B * axis).reshape(-1, 4, 9, 3) - self.centre[
            :, :, None, :
        ] * 1000
        split = opening(load, arms, self.normal)
        envelope = np.maximum(matched, bend)
        k, j = np.unravel_index(np.argmax(envelope), bend.shape)
        station = int((j % 9 if j // 9 in (0, 2) else -(j % 9)) % 9 + 1)
        row = [
            g.LABELS[j // 9],
            station,
            round(k * dt, 4),
            envelope[k, j],
            norm(radial).max(),
            abs(thrust).max(),
            norm(inner).max(),
            norm(outer).max(),
            bend.max(),
            abs(twist).max(),
            split.max(),
            round(np.argmax(split) // 4 * dt, 4),
            error,
            matched.max(),
            norm(radial[k, j]),
            s[k, j],
            thrust[k, j],
            norm(inner[k, j]),
            norm(outer[k, j]),
        ]
        return [row[0], row[1], *[round(float(v), 8) for v in row[2:]]]


@lru_cache(None)
def reference(beam):
    with (OUT / ("keyed-" + beam + ".csv")).open() as f:
        return list(csv.DictReader(f))


def replay(args):
    from validation import setup, Supply
    from grasp import trial

    seed, beam, dt = args
    units, sensors = setup("keyed", beam)
    idx = seed - start
    _, fit, pair, torque, *_ = units[idx]
    assert pair is not None
    p = Probe(round(6250 / dt))
    r = trial(
        seed,
        fit=fit,
        profile="washer",
        dt=dt * 0.001,
        drag=tuple(t * 0.001 for t in torque),
        supply=Supply(seed, "installed"),
        pickups=sensors[idx],
        drive=drive(seed, "keyed"),
        wrench_probe=p,
    )
    if dt == 1:
        ref = reference(beam)[idx]
        assert seed == int(ref["seed"]) and r[-1] == ref["status"] == "ok"
        for i, key in enumerate(("forward_m", "strafe_m", "yaw_rad")):
            assert abs(float(ref[key]) - r[4 + i]) < 1e-6, (key, r[4 + i], ref[key])
    return [seed, beam, dt, *p.reduce(dt), r[-1]]


def collect():
    jobs = [(seed, b, 1.0) for b in BEAMS for seed in range(start, start + N)]
    with ProcessPoolExecutor(max_workers=min(8, os.cpu_count() or 1)) as pool:
        rows = []
        for result in pool.map(replay, jobs, chunksize=2):
            assert len(result) == len(HEADER)
            rows.append(result)
            if len(rows) % 40 == 0:
                print(len(rows), max(r[6] for r in rows), flush=True)
        selected = {
            max(rows, key=lambda r: r[HEADER.index(field)])[0]
            for field in ("peak_Nmm", "matched_Nmm", *LABELS)
        }
        jobs = [
            (seed, b, dt)
            for seed in sorted(selected)
            for b in BEAMS
            for dt in (0.5, 0.25)
        ]
        rows.extend(pool.map(replay, jobs))
    table(OUT / "journal-loads.csv", HEADER, rows)
    print("completed", len(rows), sorted(selected), flush=True)


if __name__ == "__main__":
    collect()
