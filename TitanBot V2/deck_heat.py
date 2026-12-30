"""B09 and D002 heat path study. Evaluate the same drive loads before and after a bond change."""

from dataclasses import dataclass
import numpy as np
from scipy.linalg import expm

from design import OUT, save, table
from journal_study import rows
from registered_bom import rows as drawings
from power import cycle, dissipation
from acm_fit import fit
from cooling_loop import conductance


@dataclass(frozen=True)
class Case:
    k: float = 0.9
    fill: float = 0.9
    # Screening inputs, not measured properties of Pololu 2130.
    pcb_K_W: float = 12.0
    plate_W_K: float = 0.12
    split: float = 0.70
    other_W: float = 0.50
    depth_mm: float = 1.0
    board_J_K: float = 1.5
    plate_fraction: float = 1.0


CASES = {
    "reference": Case(k=0.20),
    "epoxy": Case(),
    "equal": Case(split=0.5),
    "one_board": Case(split=1.0),
    "voids": Case(fill=0.60),
    "poor_path": Case(pcb_K_W=35.0, plate_W_K=0.06, plate_fraction=0.5),
    "corner": Case(
        k=0.75,
        fill=0.70,
        depth_mm=1.05,
        pcb_K_W=25.0,
        plate_W_K=0.08,
        split=0.80,
        other_W=1.0,
    ),
}


def geometry():
    parts = {p["id"]: p for p in drawings("integrated/make.csv")}
    pad, plate = parts["D021"], parts["D002"]
    assert parts["D021"]["quantity"] == "2"
    area = float(pad["flat_area_mm2"])
    volume = float(plate["volume_mm3"])
    assert area == 98 and float(pad["z_mm"]) == 1.0
    return area, volume * 1e-9 * 2700 * 896


def network(spec, dt):
    area, cap = geometry()
    pad = spec.depth_mm * 1000 / (spec.k * area * spec.fill)
    g = 1 / (pad + spec.pcb_K_W)
    c = np.array([spec.board_J_K, spec.board_J_K, cap * spec.plate_fraction])
    # Two independent boards conduct into the same bridge. No direct
    # board-to-air cooling credit. The bridge also receives external heat.
    k = np.array([[g, 0.0, -g], [0.0, g, -g], [-g, -g, 2 * g + spec.plate_W_K]])
    a = expm(-dt * k / c[:, None])
    b = (np.eye(3) - a) @ np.linalg.inv(k)
    return a, b, k, c, pad


def front(spec, dt=1.0):
    a, b, _, _, pad = network(spec, dt)
    state = np.zeros(3)
    curve = []
    for tick in range(1200):
        motor, _ = cycle(tick % 60)
        heat = 0.35 + 0.39 * motor**2
        q = np.array([spec.split * heat, (1 - spec.split) * heat, spec.other_W])
        for _ in range(round(1 / dt)):
            state = a @ state + b @ q
            curve.append(state.copy())
    return np.array(curve), pad


def rear(g, eff):
    # Retain the previous 9 J/K rear node with the same 0.90 A electronics
    # allowance. Only the bridge loss moves to the two B09 nodes.
    out = np.zeros((1200, len(g)))
    state = np.zeros_like(g)
    delta = -np.expm1(-g / 9)
    for i in range(1200):
        motor, servo = cycle(i % 60)
        heat = dissipation(motor, servo, 0.90, eff) - (0.35 + 0.39 * motor**2)
        state += delta * (heat / g - state)
        out[i] = state
    return out


def input_rows():
    samples = []
    for name in ("o-match", "o-trial"):
        for row in rows(name + "-system"):
            s = int(row["seed"])
            flow, eps, ambient, eff = fit(s, 0.08, 0.08)[1][3:]
            samples.append([s, ambient, conductance(flow, eps), eff])
    return np.array(samples).T


def indication(hot, ambient, coupling, bias=1.0, lag=8.0):
    # Screen a cold start against the O rise estimate. Evaluate on one
    # second intervals. Interpolate heat linearly, record the last crossing.
    T = ambient.copy()
    base = np.minimum(36.0, np.round((ambient + bias) * 16) / 16)
    decay = np.exp(-1 / lag)
    prev = ambient
    maximum = np.full_like(ambient, -np.inf)
    entry = maximum.copy()
    for i, temp in enumerate(hot, 1):
        v = ambient + coupling * (temp - ambient)
        T = v + (T - prev) * decay - (v - prev) * lag * (1 - decay)
        prev = v
        reading = np.round((T + bias) * 16) / 16
        estimate = reading + np.maximum(0.0, reading - base)
        maximum = np.maximum(maximum, estimate)
        if i % 60 == 0 and i < 1200:
            entry = np.maximum(entry, estimate)
    return (entry <= 58.5) & (maximum < 61)


def run():
    seeds, ambient, g, eff = input_rows()
    back = rear(g, eff)
    traces = []
    records = []
    summary = {}
    # Same sample and ambient for every illustrative trace.
    idx = int(np.argmax(ambient))
    for name, case in CASES.items():
        f, pad = front(case)
        hot = np.maximum(f[:, 0, None], back) + ambient
        peak = hot.max(axis=0)
        passes = peak <= 67
        half = indication(hot, ambient, 0.50) & passes
        full = indication(hot, ambient, 1.0) & passes
        summary[name] = dict(
            pad_K_W=round(pad, 5),
            hot_C=round(float(peak.max()), 4),
            board_C=round(float(f[:, 0].max() + ambient.max()), 4),
            deck_C=round(float(f[:, 2].max() + ambient.max()), 4),
            rear_C=round(float((back + ambient).max()), 4),
            cool=int(passes.sum()),
            half=int(half.sum()),
            full=int(full.sum()),
        )
        for i, seed in enumerate(seeds):
            records.append(
                [
                    name,
                    int(seed),
                    *np.round(
                        [
                            ambient[i],
                            g[i],
                            eff[i],
                            pad,
                            f[:, 0].max() + ambient[i],
                            f[:, 2].max() + ambient[i],
                            back[:, i].max() + ambient[i],
                            peak[i],
                        ],
                        5,
                    ),
                    int(passes[i]),
                    int(half[i]),
                    int(full[i]),
                ]
            )
        for j, (driver, other, plate) in enumerate(f):
            traces.append(
                [
                    name,
                    int(seeds[idx]),
                    j + 1,
                    *np.round(
                        np.array([driver, other, plate, back[j, idx]]) + ambient[idx], 4
                    ),
                ]
            )
    table(
        OUT / "o-bond.csv",
        "case seed ambient_C g_W_K eff bond_K_W driver_C plate_C rear_C hot_C below_67 at_half at_full".split(),
        records,
    )
    table(
        OUT / "o-bond-trace.csv",
        "case seed second driver_C other_C plate_C rear_C".split(),
        traces,
    )
    curves = {
        k: np.array([r[3:] for r in traces if r[0] == k])
        for k in ("reference", "epoxy")
    }
    chart = [
        [
            i + 1,
            float(curves["reference"][i, 0]),
            *map(float, curves["epoxy"][i, [0, 2, 3]]),
        ]
        for i in range(0, 1200, 2)
    ]
    save(
        "o-bond.json",
        dict(
            cases=summary,
            seed=int(seeds[idx]),
            n=len(seeds),
            plate_J_K=geometry()[1],
            chart=chart,
        ),
    )
    print(summary, flush=True)


if __name__ == "__main__":
    run()
