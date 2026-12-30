"""N03, linear elasticity of a simply supported circular journal.
Three-dimensional force and couple influence cases in N, mm and MPa.
"""

import os

os.environ["OPENBLAS_NUM_THREADS"] = "1"
import math
import numpy as np
from scipy.sparse.linalg import splu
from skfem import MeshHex, Basis, ElementHex1, ElementVector, asm
from skfem.models.elasticity import lame_parameters, linear_elasticity
from design import OUT, table
from journal_loads import A, B, SPAN

E = 196500.0
NU = 0.272
D = 1.800
SECOND_MOMENT = math.pi * D**4 / 64
AREA = math.pi * D**2 / 4
G = E / (2 * (1 + NU))
KAPPA = 6 * (1 + NU) / (7 + 6 * NU)


def theory():
    # Unit transverse point load on the section at the middle of the roller.
    return A**2 * B**2 / (3 * E * SECOND_MOMENT * SPAN) + A * B / (KAPPA * G * AREA * SPAN)


def solve(n):
    assert n % 2 == 0
    xy = np.linspace(-1.0, 1.0, n + 1)
    z = np.r_[np.linspace(-A, 0, 8 * n + 1), np.linspace(0, B, 8 * n + 1)[1:]]
    raw = MeshHex.init_tensor(xy, xy, z)
    u, v, h = raw.p
    m = MeshHex(
        np.array(
            [D / 2 * u * np.sqrt(1 - v * v / 2), D / 2 * v * np.sqrt(1 - u * u / 2), h]
        ),
        raw.t,
    )
    b = Basis(m, ElementVector(ElementHex1()), intorder=2)
    K = asm(linear_elasticity(*lame_parameters(E, NU)), b).tocsc()
    x, y, z = m.p
    # Nodal quadrature on three identical sections. Distribute load over the
    # section to avoid a point-force singularity. No translational clamp.
    left, mid, right = [np.flatnonzero(z == p) for p in (-A, 0, B)]
    ids = left.reshape(n + 1, n + 1)
    q = np.stack([ids[:-1, :-1], ids[:-1, 1:], ids[1:, 1:], ids[1:, :-1]]).reshape(
        4, -1
    )
    area = 0.5 * abs(
        np.sum(
            x[q] * np.roll(y[q], -1, axis=0) - y[q] * np.roll(x[q], -1, axis=0), axis=0
        )
    )
    weights = np.zeros(m.nvertices)
    np.add.at(weights, q, np.broadcast_to(area / 4, q.shape))
    w = weights[left] / area.sum()
    assert np.all(w > 0) and abs(area.sum() * SPAN - b.dx.sum()) < 1e-9
    f = np.zeros((b.N, 2))
    X, Y, Z = b.nodal_dofs
    f[X[mid], 0] = w
    f[X[left], 0] = -w * B / SPAN
    f[X[right], 0] = -w * A / SPAN
    # Unit positive moment around Y, transferred by a linear axial traction.
    f[Z[mid], 1] = -x[mid] * w / np.sum(w * x[mid] ** 2)
    f[X[left], 1] = w / SPAN
    f[X[right], 1] = -w / SPAN
    by_node = f.reshape(-1, 3, 2)
    assert abs(by_node.sum(axis=0)).max() < 1e-10
    for mode in range(2):
        assert abs(np.cross(m.p.T, by_node[:, :, mode]).sum(axis=0)).max() < 1e-10
    # Remove only the six rigid modes after equilibrating both load cases.
    lo, hi = [np.flatnonzero((x == 0) & (y == 0) & (z == p))[0] for p in (-A, B)]
    off = np.flatnonzero((y == 0) & (x > 0) & (z == -A))[-1]
    free = np.ones(b.N, dtype=bool)
    free[[X[lo], Y[lo], Z[lo], X[hi], Y[hi], Y[off]]] = False
    sol = np.zeros_like(f)
    sol[free] = splu(K[free][:, free].tocsc()).solve(f[free])
    eq = abs(K @ sol - f).max()
    assert eq < 2e-7, eq
    flex = f.T @ sol
    assert np.max(abs(flex - flex.T)) < 1e-9
    lam, mu = lame_parameters(E, NU)
    # Gauss point von Mises stresses. Retain the loaded section, exclude
    # the two terminal diameters when reporting the span peak.
    xp = b.global_coordinates()
    interior = (xp[2] > -A + D) & (xp[2] < B - D)
    peak = []
    for mode in sol.T:
        grad = b.interpolate(mode).grad
        eps = 0.5 * (grad + grad.swapaxes(0, 1))
        stress = (
            2 * mu * eps
            + lam
            * eps.trace(axis1=0, axis2=1)[None, None]
            * np.eye(3)[:, :, None, None]
        )
        dev = (
            stress
            - stress.trace(axis1=0, axis2=1)[None, None]
            * np.eye(3)[:, :, None, None]
            / 3
        )
        vm = np.sqrt(1.5 * (dev * dev).sum(axis=(0, 1)))
        peak.append(vm[interior].max())
    return [
        n,
        m.nvertices,
        m.nelements,
        float(b.dx.sum()),
        eq,
        flex[0, 0],
        theory(),
        flex[0, 0] / theory() - 1,
        flex[1, 1],
        flex[0, 1],
        *peak,
        A * B / SPAN * D / (2 * SECOND_MOMENT),
    ]


def run():
    data = []
    for n in (4, 6, 8, 10):
        row = solve(n)
        data.append([int(v) if i < 3 else float(f"{v:.9g}") for i, v in enumerate(row)])
        print(data[-1], flush=True)
    table(
        OUT / "journal-fea.csv",
        "order_width nodes cells volume_mm3 max_residual_N flexibility_mm_N theory_mm_N relative_delta rotation_rad_Nmm cross_rad_N force_peak_MPa_N couple_peak_MPa_N fiber_MPa_N".split(),
        data,
    )


if __name__ == "__main__":
    run()
