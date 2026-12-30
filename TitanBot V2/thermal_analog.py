"""Reduce the ngspice charge and cable-open transients to reproducible bounds."""

from hashlib import sha256
import numpy as np
from design import ROOT, OUT, save, table


def run():
    path = ROOT / "electronics/thermal/input.cir"
    rows = np.loadtxt(ROOT / "exports/thermal.dat", skiprows=1)
    t, cold, hot, opened = rows.T
    assert np.isfinite(rows).all() and np.all(np.diff(t) > 0)
    mask = t > 10e-6
    kick = max(-cold[mask].min(), hot[mask].max())
    assert 1 < kick < 2
    # Reject on the first code whose bin centre is above the table.
    high = int(np.floor(4096 * 100300 / 122300 + 0.5))
    rise_ms = (t[np.flatnonzero(opened >= high)[0]] - 10e-6) * 1000
    assert 3 < rise_ms < 5
    save(
        "p-analog.json",
        dict(
            circuit=sha256(path.read_bytes().replace(b"\r\n", b"\n")).hexdigest(),
            chart=[
                [round(a * 1000, 5), round(b, 5), round(c, 5), round(d, 3)]
                for a, b, c, d in np.vstack(
                    (rows[t <= 13e-6], rows[t > 13e-6][::8], rows[-1])
                )
            ],
            kick_counts=round(float(kick), 5),
            first_high_code=high,
            open_ms=round(float(rise_ms), 5),
            scan_ms=80,
            open_and_scan_ms=round(80 + float(rise_ms), 5),
        ),
    )
    table(
        OUT / "p-analog.csv",
        "time_us cold_error_counts hot_error_counts open_code".split(),
        [
            [round(1e6 * a, 6), round(b, 6), round(c, 6), round(d, 4)]
            for a, b, c, d in rows
        ],
    )


if __name__ == "__main__":
    run()
