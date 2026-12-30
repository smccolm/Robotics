"""Can an electrical heat pulse prove contact with the intended package?"""

from hashlib import sha256

import numpy as np

from design import OUT, ROOT, save, table


def reduce():
    path = ROOT / "electronics/response/pulse.cir"
    data = np.loadtxt(ROOT / "exports/r-pulse.dat", skiprows=1)
    t, target, bond, other, air, va, vb, vc, power = data.T
    assert np.isfinite(data).all() and (np.diff(t) > 0).all() and t[-1] >= 10
    cold = t < 4
    error = np.max(abs(va[cold] - vb[cold])) * 4096 / 3.3
    assert error < 1e-3 and bond[-1] - other[-1] > 13
    ix = np.unique(np.r_[np.arange(0, len(t), 20), len(t) - 1])
    chart = np.round(data[ix], 6).tolist()
    table(
        OUT / "r-pulse.csv",
        "s target_C bond_C other_C air_C bond_V other_V air_V bond_mW".split(),
        chart,
    )
    save(
        "r-pulse.json",
        dict(
            sha256=sha256(path.read_bytes().replace(b"\r\n", b"\n")).hexdigest(),
            max_delta_counts=float(error),
            peak_mW=round(float(power.max()), 5),
            pulse_C=[round(float(v[cold].max() - v[0]), 5) for v in (bond, other, air)],
            final_C=[round(float(v[-1]), 5) for v in (bond, other, air)],
            chart=[r[:5] for r in chart],
        ),
    )


if __name__ == "__main__":
    reduce()
