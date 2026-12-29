"""Linear static screening in N, mm, MPa. See limitations in the design record."""

import os

os.environ["OPENBLAS_NUM_THREADS"] = "1"
import numpy as np
from scipy.sparse import coo_matrix
from scipy.sparse.linalg import spsolve
from skfem import Basis, ElementHex1, ElementVector, MeshHex, asm, condense, solve
from skfem.models.elasticity import lame_parameters, linear_elasticity

from design import FRAME, NOSE, POSTS, ROOT, save
import csv


def q4(hx, hy, t, E, nu):
    # Reissner-Mindlin: nodal (w, theta-x, theta-y). Selectively reduced shear.
    B = E * t**3 / (12 * (1 - nu**2)) * np.array([[1, nu, 0], [nu, 1, 0], [0, 0, (1 - nu) / 2]])
    G = 5 / 6 * E * t / (2 * (1 + nu))
    dx = np.array([-1, 1, 1, -1])
    dy = np.array([-1, -1, 1, 1])

    def mat(x, y):
        n = (1 + x * dx) * (1 + y * dy) / 4
        nx = dx * (1 + y * dy) / (2 * hx)
        ny = dy * (1 + x * dx) / (2 * hy)
        b = np.zeros((3, 12))
        g = np.zeros((2, 12))
        b[0, 1::3] = b[2, 2::3] = nx
        b[1, 2::3] = b[2, 1::3] = ny
        g[0, 0::3] = nx
        g[1, 0::3] = ny
        g[0, 1::3] = g[1, 2::3] = -n
        return b, g

    b0, g0 = mat(0, 0)
    stab = 0.015 * min(1, t / max(hx, hy)) ** 2
    K = G * (1 - stab) * g0.T @ g0
    for x in (-1, 1):
        for y in (-1, 1):
            b, g = mat(x / np.sqrt(3), y / np.sqrt(3))
            K += (b.T @ B @ b + stab * G * g.T @ g) / 4
    return K * hx * hy, 6 * B @ b0 / t**2


def deck(spacing=2.0, thickness=3.0, g=4.0, E=69000.0, payload=0.35, wet=0.56, carrier=False):
    # Eight bearing patches constrain translation only. The mesh resolves both
    # access slots. Small holes and local bolt/insert contact require coupons.
    lx, ly, _ = (36, 81, 3) if carrier else FRAME
    nx, ny = round(lx / spacing), round(ly / spacing)
    X, Y = np.meshgrid(np.linspace(-lx / 2, lx / 2, nx + 1), np.linspace(-ly / 2, ly / 2, ny + 1))
    xy = np.stack([X.ravel(), Y.ravel()], axis=1)
    index = np.arange(X.size).reshape(X.shape)[:-1, :-1].ravel()
    elem = index[:, None] + np.array([0, 1, nx + 2, nx + 1])
    mid = xy[elem].mean(1)
    valid = ~((abs(abs(mid[:, 0]) - 44) < 5) & (abs(mid[:, 1]) < 17))
    if carrier:
        valid[:] = True
        for x, y in [(-14, -37), (-14, 37)]:
            valid &= np.linalg.norm(mid - [x, y], axis=1) > 1.9
    elem = elem[valid]
    dof = (3 * elem[:, :, None] + np.arange(3)).reshape(-1, 12)
    ke, stress = q4(lx / nx, ly / ny, thickness, E, 0.38 if carrier else 0.33)
    K = coo_matrix(
        (
            np.tile(ke.ravel(), len(elem)),
            (dof.repeat(12, 1).ravel(), np.tile(dof, (1, 12)).ravel()),
        ),
        shape=(3 * X.size,) * 2,
    ).tocsr()
    fixed = np.zeros(X.size, dtype=bool)
    f = np.zeros(K.shape[0])
    for x, y in [(-14, -37), (-14, 37)] if carrier else POSTS:
        dist = np.linalg.norm(xy - [x, y], axis=1)
        fixed |= dist <= max(3, dist.min() + 0.01)
    mass = len(elem) * lx / nx * ly / ny * thickness * 2.7e-6
    if carrier:
        with (ROOT / "fabrication/make.csv").open() as file:
            part = next(row for row in csv.DictReader(file) if row["id"] == "D048")
        mass = float(part["volume_mm3"]) * 1.30e-6
        wet = 0
        # Upward inertial case away from the aluminium bridge, linear response.
        # Allow an extra 2 g per module for connector, leads and screws.
        with (ROOT / "exports/converter-fasteners.csv").open() as file:
            for row in csv.DictReader(file):
                axis = [float(row["global_x"]) + 102, float(row["global_y"])]
                region = np.linalg.norm(xy - axis, axis=1) <= 1.85
                load = {"2849": 2.6, "2851": 3.0}[row["product"]] + 2
                f[::3][region] -= load * 0.001 * 9.81 * g / (2 * region.sum())
    np.add.at(f, 3 * elem.ravel(), -(wet + mass) * 9.81 * g / (len(elem) * 4))
    # Gripper tip at x=170 produces both upward and downward mount reactions.
    for x, y in [] if carrier else NOSE:
        mask = np.linalg.norm(xy - [x, y], axis=1) <= max(3.3, spacing)
        weight = (170 - 79) / 34 if x == 113 else (113 - 170) / 34
        f[0::3][mask] -= payload * 9.81 * g * weight / (2 * mask.sum())
    free = np.setdiff1d(np.unique(dof), np.nonzero(fixed)[0] * 3)
    u = np.zeros(len(f))
    u[free] = spsolve(K[free][:, free], f[free])
    residual = K @ u - f
    assert np.max(abs(residual[free])) < 1e-5
    assert abs(residual[0::3].sum() + f[::3].sum()) < 1e-4
    sx, sy, txy = (u[dof] @ stress.T).T
    vm = np.sqrt(sx**2 + sy**2 - sx * sy + 3 * txy**2)
    grid = np.zeros(len(valid))
    grid[valid] = vm
    return dict(
        elements=len(elem),
        step=spacing,
        t_mm=thickness,
        deflection_mm=float(abs(u[::3]).max()),
        peak_MPa=float(vm.max()),
        p99_MPa=float(np.quantile(vm, 0.99)),
        reaction_N=float(abs(residual).max()),
        mass_kg=mass,
        applied_N=abs(float(f[::3].sum())),
        reaction_sum_N=float(residual[::3].sum()),
        field=grid.reshape(ny, nx).round(4).tolist(),
        displacement=u[0::3].reshape(X.shape).round(6).tolist(),
    )


def finger(n=3, load=6, E=1900.0):
    # Independent 3D brick model. Solid 7 x 6 section beyond the horn clamp.
    L, w, h = 48, 7, 6
    m = MeshHex.init_tensor(
        np.linspace(0, L, 8 * n + 1), np.linspace(0, w, n + 1), np.linspace(0, h, n + 1)
    )
    basis = Basis(m, ElementVector(ElementHex1()))
    K = asm(linear_elasticity(*lame_parameters(E, 0.35)), basis)
    fixed = basis.get_dofs(lambda x: np.isclose(x[0], 0)).all()
    nodes = basis.get_dofs(lambda x: np.isclose(x[0], L)).nodal["u^2"]
    f = basis.zeros()
    f[nodes] = load / len(nodes)
    u = solve(*condense(K, f, D=fixed))
    react = K @ u - f
    assert abs(sum(react[1::3]) + load) < 1e-6
    analytic = load * L**3 / (3 * E * (h * w**3 / 12))
    return dict(
        bricks=m.nelements,
        tip_mm=float(u[nodes].mean()),
        beam_mm=analytic,
        root_nominal_MPa=6 * load * L / h / w**2,
    )


def run():
    studies = []
    for h, t in [(3, 1.5), (3, 3), (2, 3), (1.5, 3)]:
        obj = deck(h, t)
        studies.append({k: v for k, v in obj.items() if k not in ("field", "displacement")})
    jaws = [finger(n) for n in (2, 4, 6)]
    carrier_cases = []
    for spacing in (1.5, 1, 0.75, 0.5, 0.45, 0.375, 0.30):
        last = deck(spacing=spacing, E=3800, carrier=True)
        carrier_cases.append({k: v for k, v in last.items() if k not in ("field", "displacement")})
    save(
        "fea.json", dict(cases=studies, **obj, jaw=jaws, carrier=dict(cases=carrier_cases, **last))
    )
    print("D048", [(p["step"], p["peak_MPa"], p["deflection_mm"]) for p in carrier_cases])
    print(
        [(o["elements"], round(o["deflection_mm"], 5), round(o["peak_MPa"], 2)) for o in studies],
        jaws[-1],
    )


if __name__ == "__main__":
    run()
