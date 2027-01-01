"""A/B study of bearing drag and loaded radius. No new material data implied."""

import os

os.environ["OPENBLAS_NUM_THREADS"] = "1"
import sys
from concurrent.futures import ProcessPoolExecutor
from dataclasses import replace
import numpy as np
from journal_loads import dot, start, reference, N
from buffered import drive

CASES = {
    "datum": (0.0, 0.0),
    "float": (0.12, 0.0),
    "sliding": (0.12, 0.12),
    "adverse": (0.25, 0.30),
    "bearing": (0.025, 0.004),
    "thick": (0.06, 0.010),
}
GREASE = {"bearing": 0.030, "thick": 0.080}


class Bearing:
    """Set Coulomb bounds from last step's radial and thrust reactions."""

    def __init__(self, mu, grease=0.0):
        self.grease = grease
        self.journal_mm = .90
        self.thrust_mm = 1.65
        self.side_peak = 0.0
        self.thrust_peak = 0.0
        self.mu = mu
        self.i = 0
        self.max_torque = 0.0
        self.active = False
        self.max_radial = 0.0

    def __call__(self, r):
        m, d = r.m, r.d
        if not self.i:
            self.j = np.array(
                [
                    m.joint(f"{p}_{s}").id
                    for p in ("FL", "FR", "RL", "RR")
                    for s in range(9)
                ]
            )
            self.ids = m.jnt_bodyid[self.j]
            self.dof = m.jnt_dofadr[self.j]
            self.root = m.body_rootid[self.ids[0]]
        if self.i and self.mu and (not self.active or self.i % 500 == 0):
            import mujoco as mj

            friction = d.efc_type == int(mj.mjtConstraint.mjCNSTR_FRICTION_DOF)
            used = np.isin(d.efc_id, self.dof) & friction
            if used.any():
                self.active = True
                assert np.allclose(
                    d.efc_frictionloss[used],
                    m.dof_frictionloss[d.efc_id[used]],
                    atol=1e-12,
                    rtol=1e-9,
                )
        f = d.cfrc_int[self.ids, 3:]
        thrust = abs(dot(d.xaxis[self.j], f))
        radial = np.sqrt(np.maximum(0, dot(f, f) - thrust**2))
        # 0.9 mm journal, assumed mean shoulder rubbing radius 1.65 mm.
        if self.grease:
            # Assign axial force to the loaded end. Resolve the two radial
            # reactions 25.30 mm apart by force and moment balance.
            axis = d.xaxis[self.j]
            arm = d.xanchor[self.j] - d.subtree_com[self.root]
            moment = 1000 * (d.cfrc_int[self.ids, :3] - np.cross(arm, f))
            first = -np.cross(axis, moment)
            axial = dot(axis, f)
            radial_force = f - axial[:, None] * axis
            a = (radial_force - first / 12.65) * 0.5
            b = radial_force - a
            ra, rb = np.sqrt(dot(a, a)), np.sqrt(dot(b, b))
            # f is the load on the roller. A positive axial component
            # puts the abutment on the negative end in compression.
            self.side_peak = max(
                self.side_peak,
                np.max(
                    np.maximum(ra + np.maximum(0, axial), rb + np.maximum(0, -axial))
                ),
            )
            tau = self.grease + self.mu * (ra + rb + thrust)
        else:
            tau = self.mu * (self.journal_mm * radial + self.thrust_mm * thrust)
        self.thrust_peak = max(self.thrust_peak, thrust.max())
        m.dof_frictionloss[self.dof] = tau * 0.001
        self.max_torque = max(self.max_torque, tau.max())
        self.max_radial = max(self.max_radial, radial.max())
        self.i += 1


def run(args):
    from grasp import trial
    from validation import setup, Supply

    seed, case, beam, dt, *mode = args
    loss, mu = CASES[case]
    probe = Bearing(mu, GREASE.get(case, 0.0))
    spec = drive(seed, "keyed")
    spec = replace(
        spec,
        transitions=mode[0] if mode else 9,
        rolling=case in GREASE,
        drag_case=case,
        wheels=tuple(replace(w, dr=w.dr - loss) for w in spec.wheels),
    )
    units, sensors = setup("keyed", beam)
    i = seed - start
    _, fit, pair, torque, *_ = units[i]
    assert pair is not None
    row = trial(
        seed,
        fit=fit,
        profile="washer",
        dt=dt * 0.001,
        drag=tuple(t * 0.001 for t in torque),
        supply=Supply(seed, "installed"),
        pickups=sensors[i],
        drive=spec,
        wrench_probe=probe,
    )
    assert probe.i == round(6250 / dt) and (not mu or probe.active)
    if case == "datum" and dt == 1:
        assert all(
            abs(row[4 + k] - float(reference(beam)[i][name])) < 1e-6
            for k, name in enumerate(["forward_m", "strafe_m", "yaw_rad"])
        )
    return [
        seed,
        case,
        beam,
        dt,
        loss,
        mu,
        *row[4:7],
        round(float(probe.max_torque), 6),
        round(float(probe.max_radial), 6),
        round(float(probe.thrust_peak), 6),
        round(float(probe.side_peak), 6),
        *row[12:16],
        row[-1],
    ]


def pilot():
    seeds = sorted(
        {
            int(min(reference("broad"), key=lambda r: float(r[k]))["seed"])
            for k in ("forward_m", "strafe_m", "yaw_rad")
        }
        | {start, 1250175, 1250026}
    )
    jobs = [(seed, case, "broad", 1.0) for seed in seeds for case in CASES]
    with ProcessPoolExecutor(max_workers=6) as pool:
        rows = list(pool.map(run, jobs))
    from design import OUT, table

    table(OUT / "journal-pilot.csv", HEADER, rows)
    for r in rows:
        print(r, flush=True)


HEADER = "seed case beam dt_ms radius_loss_mm mu forward_m strafe_m yaw_rad drag_Nmm radial_N thrust_N end_screen_N servo_V pack_V peak_coil_A peak_pack_A status".split()


def sweep(name, cases, beams, mode=9):
    from design import OUT, table

    jobs = [
        (seed, case, b, 1.0, mode)
        for case in cases
        for b in beams
        for seed in range(start, start + N)
    ]
    with ProcessPoolExecutor(max_workers=min(8, os.cpu_count() or 1)) as pool:
        rows = []
        for r in pool.map(run, jobs, chunksize=2):
            assert len(r) == len(HEADER)
            rows.append(r)
            if len(rows) % 40 == 0:
                print(
                    len(rows), r[1], sum(x[-1] == "ok" for x in rows[-320:]), flush=True
                )
    table(OUT / (name + ".csv"), HEADER, rows)


def critical():
    from journal_study import rows

    cases = []
    for dataset in ("rolling-drive", "rolling-stress"):
        batch = rows(dataset)
        seeds = {
            int(op(batch, key=lambda r: float(r[field]))["seed"])
            for op, fields in [
                (min, ("forward_m", "strafe_m", "yaw_rad", "pack_V", "servo_V")),
                (
                    max,
                    (
                        "end_screen_N",
                        "thrust_N",
                        "radial_N",
                        "drag_Nmm",
                        "peak_coil_A",
                        "peak_pack_A",
                    ),
                ),
            ]
            for field in fields
        }
        seeds.update(int(q["seed"]) for q in batch if q["status"] != "ok")
        cases.extend(
            (s, batch[0]["case"], b, dt, 10)
            for s in sorted(seeds)
            for b in ("broad", "narrow")
            for dt in (0.5, 0.25)
        )
    return cases


def refine():
    from design import OUT, table

    jobs = critical()
    print("refine", len(jobs), flush=True)
    with ProcessPoolExecutor(max_workers=min(10, os.cpu_count() or 1)) as pool:
        rows = list(pool.map(run, jobs))
    table(OUT / "rolling-refine.csv", HEADER, rows)
    print(len(rows), [r for r in rows if r[-1] != "ok"], flush=True)


if __name__ == "__main__":
    if "--slide" in sys.argv:
        sweep("journal-sliding", ["sliding"], ["broad"])
    elif "--bearing" in sys.argv:
        sweep("journal-bearing", ["bearing"], ["broad", "narrow"])
    elif "--thick" in sys.argv:
        sweep("journal-thick", ["thick"], ["broad"])
    elif "--drive" in sys.argv:
        sweep("rolling-drive", ["bearing"], ["broad", "narrow"], 10)
    elif "--stress" in sys.argv:
        sweep("rolling-stress", ["thick"], ["broad", "narrow"], 10)
    elif "--refine" in sys.argv:
        refine()
    else:
        pilot()
