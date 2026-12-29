"""Shaft sensitivity. SI-derived N, mm, MPa. 3-D isoparametric bricks.
Only the exposed double D is known. A fixed root at the flat transition
and a rigid extension out to contact are assumptions, not bearing data.
"""

import os

os.environ["OPENBLAS_NUM_THREADS"] = "1"
import math
import numpy as np
from scipy.sparse.linalg import splu
from skfem import Basis, ElementHex1, ElementVector, MeshHex, asm
from skfem.models.elasticity import lame_parameters, linear_elasticity
from design import OUT, save, table

E = 3000.0
NU = 0.35
L = 7.8
EXT = 62.0 - 43.8
R = 2.7
FLAT = 1.85


def mesh(n, hole):
    # Blocks conform to both tangent breaks of each flat. Join 0/360 nodes
    # explicitly so shear can flow across the seam under torque.
    corner = math.asin(FLAT / R)
    breaks = [
        0,
        corner,
        math.pi / 2,
        math.pi - corner,
        math.pi,
        math.pi + corner,
        1.5 * math.pi,
        2 * math.pi - corner,
        2 * math.pi,
    ]
    angles = np.concatenate([np.linspace(a, b, n + 1)[:-1] for a, b in zip(breaks, breaks[1:])])
    nt = len(angles)
    m = MeshHex.init_tensor(np.arange(nt + 1), np.arange(n + 1), np.arange(4 * n + 1))
    ia, ir, iz = m.p.astype(int)
    keep = np.flatnonzero(ia < nt)
    ids = np.arange(len(keep)).reshape(4 * n + 1, nt, n + 1)
    j = ids[iz, ia % nt, ir]
    assert np.array_equal(j[keep], np.arange(len(keep)))
    t = angles[ia[keep]]
    rmax = np.minimum(R, FLAT / np.maximum(abs(np.sin(t)), 1e-12))
    r = hole / 2 + (rmax - hole / 2) * ir[keep] / n
    return MeshHex(np.array([r * np.cos(t), r * np.sin(t), L * iz[keep] / (4 * n)]), j[m.t])


def cross_matrix(x):
    a, b, c = x
    return np.array([[0, -c, b], [c, 0, -a], [-b, a, 0]])


def solve(n, hole):
    m = mesh(n, hole)
    b = Basis(m, ElementVector(ElementHex1()), intorder=2)
    lam, mu = lame_parameters(E, NU)
    K = asm(linear_elasticity(lam, mu), b).tocsc()
    tip = np.flatnonzero(m.p[2] > L - 1e-6)
    # Resultant force and moment map at the end face, plus least-squares
    # projection of translations and small rotations for load transfer.
    arm = m.p[:, tip].T - [0, 0, L]
    B = np.concatenate([np.vstack([np.eye(3), cross_matrix(r)]) for r in arm], axis=1)
    lift = B.T @ np.linalg.inv(B @ B.T)
    assert np.max(abs(B @ lift - np.eye(6))) < 1.0e-10
    f = np.zeros((b.N, 6))
    f[b.nodal_dofs[:, tip].T.ravel()] = lift
    free = b.nodal_dofs[:, m.p[2] > 0].T.ravel()
    u = np.zeros_like(f)
    u[free] = splu(K[free, :][:, free].tocsc()).solve(f[free])
    residual = K @ u - f
    assert np.max(abs(residual[free])) < 1e-7
    net = residual.reshape((-1, 3, 6))
    force = net.sum(axis=0)
    torque = sum(cross_matrix(x - [0, 0, L]) @ v for x, v in zip(m.p.T, net))
    balance = float(np.max(abs(np.vstack([force, torque]) + np.eye(6))))
    assert balance < 1e-6
    compliance = f.T @ u
    assert np.max(abs(compliance - compliance.T)) < 1e-8
    stress = []
    for mode in u.T:
        grad = b.interpolate(mode).grad
        eps = 0.5 * (grad + grad.swapaxes(0, 1))
        sigma = (
            2 * mu * eps
            + lam * eps.trace(axis1=0, axis2=1)[None, None] * np.eye(3)[:, :, None, None]
        )
        stress.append([sigma[i, j] for i, j in ((0, 0), (1, 1), (2, 2), (0, 1), (1, 2), (0, 2))])
    stress = np.array(stress).transpose(1, 2, 3, 0)
    # Outer integration points within the clamp or loaded-end boundary
    # layers are retained for the peak, excluded in the interior statistic.
    depth = b.global_coordinates()[2]
    active = (depth > 1.0) & (depth < L - 1.0)
    return (
        dict(
            nodes=int(m.nvertices),
            cells=int(m.nelements),
            volume_mm3=float(b.dx.sum()),
            residual=balance,
        ),
        compliance,
        stress,
        active,
    )


def sweep(calc, normal, drive, side):
    stats, C, S, active = calc
    data = []
    # Ground contact at R30. Direction of side force chosen to add to
    # bending. Repeat at 5 degree increments relative to rotating flats.
    for angle in range(0, 361, 5):
        a = math.radians(angle)
        c, s = np.cos(a), np.sin(a)
        rot = np.array([[c, -s, 0], [s, c, 0], [0, 0, 1]])
        F = rot @ np.array([drive, normal, side])
        moment = np.cross(rot @ np.array([0, -30, EXT]), F)
        loads = np.r_[F, moment]
        ux, uy, uz, rx, ry, rz = C @ loads
        v = np.hypot(ux + EXT * ry, uy - EXT * rx)
        xx, yy, zz, xy, yz, xz = S @ loads
        vm = np.sqrt(
            0.5 * ((xx - yy) ** 2 + (yy - zz) ** 2 + (zz - xx) ** 2) + 3 * (xy**2 + xz**2 + yz**2)
        )
        data.append(
            [angle, float(vm.max()), float(np.quantile(vm[active], 0.99)), float(v), float(uz)]
        )
    peak, p99, hub = np.max(np.asarray(data)[:, 1:4], axis=0)
    return dict(
        normal_N=normal,
        tangent_N=drive,
        lateral_N=side,
        peak_MPa=float(peak),
        interior_p99_MPa=float(p99),
        hub_mm=float(hub),
        min_tensile_ratio=66.0 / peak,
    ), data


def run():
    cases = {
        "static": (1.95 * 9.81 / 4, 0.0, 0.0),
        "turn": (5.0, 1.0, 1.0),
        "bump": (10.0, 2.0, 2.0),
    }
    result = []
    chart = []
    for n, hole in [(3, 2.0), (4, 2.0), (5, 2.0), (5, 1.95)]:
        calc = solve(n, hole)
        row = dict(n=n, bore_mm=hole, **calc[0])
        for name, loads in cases.items():
            row[name], vals = sweep(calc, *loads)
            if n == 5 and hole == 2.0:
                chart = [old + new[1:] for old, new in zip(chart, vals)] if chart else vals
        result.append(row)
        print(
            n,
            hole,
            [
                (
                    key,
                    round(row[key]["peak_MPa"], 2),
                    round(row[key]["interior_p99_MPa"], 2),
                    round(row[key]["hub_mm"], 3),
                )
                for key in cases
            ],
            flush=True,
        )
    table(
        OUT / "rotor-stress.csv",
        ["angle_deg"]
        + [f"{key}_{v}" for key in cases for v in ["peak_MPa", "p99_MPa", "hub_mm", "tip_z_mm"]],
        np.round(chart, 6),
    )
    save(
        "rotor.json",
        dict(E_MPa=E, nu=NU, proxy_MPa=66.0, runs=result, chart=np.round(chart, 6).tolist()),
    )


if __name__ == "__main__":
    run()
