"""Six-component section resultants from seated-wheel mission replays."""

import os

os.environ["OPENBLAS_NUM_THREADS"] = "1"
import sys
from concurrent.futures import ProcessPoolExecutor
from dataclasses import replace
from functools import lru_cache
import numpy as np
from design import ROOT
from mecanum import LABELS
import spring_trials as st
import pickup
from rotor_fea import EXT

CACHE = ROOT / ".cache/shaft-reactions"
SIDE = np.array([1, -1, 1, -1])


class Probe:
    """Capture the pre-integration pose and interaction at each dynamics evaluation."""

    def __init__(self, n):
        self.i = 0
        self.frames = np.empty((n, 4, 18))

    def __call__(self, r):
        m, d = r.m, r.d
        if not self.i:
            self.rotors = m.jnt_bodyid[r.j]
            self.roots = m.body_rootid[r.rims]
            assert np.all(m.body_parentid[r.rims] == self.rotors)
        a = self.frames[self.i]
        # Wrench by wheel on shaft, about the COM of the floating root subtree.
        a[:, :6] = -d.cfrc_int[r.rims]
        a[:, 6:9] = d.subtree_com[self.roots] - d.xanchor[r.j]
        a[:, 9:] = d.xmat[self.rotors]
        self.i += 1

    def tip(self):
        assert self.i == len(self.frames)
        a = self.frames
        # Local X along wheel-forward at zero, Y along the flat normal, Z outboard.
        # Flipping Y at left ensures a proper (right-handed) rotation on each side.
        basis = a[:, :, 9:].reshape(-1, 4, 3, 3)[:, :, :, [0, 2, 1]]
        basis[:, :, :, 1] *= -SIDE[None, :, None]
        basis[:, :, :, 2] *= SIDE[None, :, None]
        f = a[:, :, 3:6]
        arm = a[:, :, 6:9] * 1000.0 + EXT * basis[:, :, :, 2]
        torque = a[:, :, :3] * 1000.0 + np.cross(arm, f)
        local = lambda vec: np.einsum("twji,twj->twi", basis, vec)
        return np.concatenate([local(f), local(torque)], axis=2)


@lru_cache(None)
def sensors(beam):
    if beam == "broad":
        return st.inputs(st.NEW, st.NEW_STREAM)[1]
    assert beam == "narrow"
    d = st.fork_fit.screen(st.NEW_STREAM)
    return pickup.channels(d, pickup.measure(d, pickup.FINAL, "narrow_bright"))


def replay(seed, beam="broad", step=1.0):
    from grasp import trial
    from regulated import Supply

    idx = seed - st.NEW
    units, _ = st.inputs(st.NEW, st.NEW_STREAM)
    _, fit, choice, torque, *_ = units[idx]
    assert choice is not None
    probe = Probe(round(6250 / step))
    row = trial(
        seed,
        fit=fit,
        profile="washer",
        dt=step * 0.001,
        drag=tuple(t * 0.001 for t in torque),
        supply=Supply(seed, "installed"),
        pickups=sensors(beam)[idx],
        drive=replace(st.drive(seed), transitions=2),
        wrench_probe=probe,
    )
    wrench = probe.tip()
    assert row[-1] == "ok" and np.isfinite(wrench).all()
    if step == 1.0:
        ref = rows(beam)[idx]
        assert seed == int(ref["seed"])
        for i, k in enumerate(["forward_m", "strafe_m", "yaw_rad"]):
            assert row[4 + i] == float(ref[k]), (seed, beam, k)
        # Cross-check the sign, magnitudes and all four station IDs against I.
        for j, station in enumerate(LABELS):
            for sign, key in [(-1, "push"), (1, "pull")]:
                peak = max(0.0, max(sign * wrench[:, j, 2]))
                assert abs(peak - float(ref[station + "_" + key + "_N"])) < 1e-6, (
                    seed,
                    station,
                    peak,
                )
    return wrench


@lru_cache(None)
def rows(beam):
    return st.h.read("pulse-" + beam)


def path(seed, beam, step):
    return CACHE / f"{seed}-{beam}-{step:g}.npy"


def capture(args):
    w = replay(*args)
    np.save(path(*args), w, allow_pickle=False)
    return np.max(abs(w), axis=(0, 1))


def run(jobs):
    CACHE.mkdir(parents=True, exist_ok=True)
    with ProcessPoolExecutor(8) as pool:
        for i, t in enumerate(pool.map(capture, jobs), 1):
            if i == 1 or i % 25 == 0 or i == len(jobs):
                print(i, len(jobs), np.round(t, 3), flush=True)


def full():
    return [
        (int(r["seed"]), b, 1.0)
        for b in ["broad", "narrow"]
        for r in rows(b)
        if r["status"] != "insert"
    ]


def selected():
    return [
        (s, "broad", dt)
        for s in sorted({int(r["seed"]) for r in st.h.read("spring-refined")})
        for dt in (0.5, 0.25)
    ]


if __name__ == "__main__":
    run(
        full() + selected()
        if "--all" in sys.argv
        else [(720000, "broad", 1.0), (720000, "narrow", 1.0)]
    )
