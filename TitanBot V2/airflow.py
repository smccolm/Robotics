"""ACM-01 thermal and FG sensitivity study. No physical measurements."""

import csv
from math import pi, log
import numpy as np
from acm import EYE, HUB, OUTLET, FAN, DUCT, APERTURES, HOLES, PORT_Y
from design import ROOT, OUT, save, table
from power import endurance

CFM = 0.00047194745  # m3/s
RHO = 1.16  # kg/m3, assumed 31 C
CP = 1006  # J/kg K
GAP = round(DUCT[1] - FAN[1] - PORT_Y, 3)
RATED = 4500
with (ROOT / "sourcing/cbm-curve.csv").open() as stream:
    CURVE = [(float(r["cfm"]), float(r["mmH2O"]) * 9.80665) for r in csv.DictReader(stream)]


def resistance(free=1, gap=GAP, exit_area=None, k_eye=2.6, k_entry=0.55, cd=0.62):
    """Return Pa/CFM² and captured fraction for two parallel outlet paths.
    Static curve. No extra outlet velocity head, no pressure recovery credit.
    """
    if not (0 < free <= 1 and gap >= 0):
        raise ValueError("invalid area or gap")
    throat = np.prod(OUTLET)
    eye = pi * (EYE**2 - HUB**2) / 4 * free
    exhaust = exit_area or np.prod(APERTURES[-1][1:3])
    collector = np.prod(APERTURES[0][1:3])
    # Expansion loss approximation for two steps. Comparison cases keep
    # the outlet area at least as large as the collector.
    k_duct = (
        k_entry
        + (1 - throat / collector) ** 2
        + (throat / collector) ** 2 * (1 - collector / exhaust) ** 2
    )
    duct = throat / k_duct**0.5
    bypass = cd * 2 * sum(OUTLET) * gap
    # Effective areas in mm²; the inlet sees all flow, including bypass.
    coef = 0.5 * RHO * (CFM * 1e6) ** 2 * (k_eye / eye**2 + 1 / (duct + bypass) ** 2)
    return float(coef), float(duct / (duct + bypass))


def intersections(coef, rpm=RATED):
    """Piecewise segment roots. Keep the steep knee in the supplier curve."""
    if not rpm:
        return [(0.0, 0.0)]
    scale = rpm / RATED
    result = []
    for (q0, p0), (q1, p1) in zip(CURVE, CURVE[1:]):

        def residual(t):
            return p0 + (p1 - p0) * t - coef * (q0 + (q1 - q0) * t) ** 2

        if residual(0) * residual(1) > 0:
            continue
        lo, hi = 0, 1
        for _ in range(48):
            m = (lo + hi) / 2
            if residual(m) > 0:
                lo = m
            else:
                hi = m
        q = (q0 + (q1 - q0) * (lo + hi) / 2) * scale
        if not result or abs(q - result[-1][0]) > 1e-9:
            result.append((q, coef * q * q))
    return result


def point(free=1, gap=GAP, rpm=RATED, **kw):
    k, eta = resistance(free, gap, **kw)
    roots = intersections(k, rpm)
    assert len(roots) == 1
    q, p = roots[0]
    return dict(
        rpm=rpm,
        fg_Hz=rpm / 30,
        cfm=q,
        delivered=q * eta,
        leak=q * (1 - eta),
        pa=p,
        k=k,
        free=free,
        gap=gap,
    )


def tolerances(n=12000):
    """Same random parts in both drill choices. Fixed registration at the eye.
    Bolt centre may float independently in the intersection of the two holes.
    """
    rng = np.random.default_rng(5015045)
    o = rng.uniform(-0.30, 0.30, (n, 2, 2)) - rng.uniform(-0.20, 0.20, (n, 2, 2))
    offset = np.linalg.norm(o, axis=2)
    ear = rng.uniform(4.3, 4.7, (n, 2))
    drill = rng.uniform(-0.08, 0.08, (n, 2))
    d = next(row[3] for row in HOLES if row[0] == "ear")
    fits = {}
    for diameter in [4.5, d]:
        spare = (ear + diameter + drill - 8) / 2 - offset
        fits[str(diameter)] = dict(
            passed=int(np.all(spare >= 0, axis=1).sum()), min_mm=round(float(spare.min()), 4)
        )
    # Assumed placement error bands independent of the ear study.
    gaps = GAP + rng.uniform(-0.5, 0.5, n) + rng.uniform(-0.2, 0.2, n)
    sampled = [
        point(gap=g, rpm=r, k_eye=k, k_entry=e, cd=c)["delivered"]
        for g, r, k, e, c in zip(
            gaps,
            rng.uniform(0.85, 1.15, n) * RATED,
            rng.uniform(1, 6, n),
            rng.uniform(0.35, 1.1, n),
            rng.uniform(0.45, 0.80, n),
        )
    ]
    return dict(
        n=n,
        ear=fits,
        seed=5015045,
        flow_p05_50_95=np.percentile(sampled, [5, 50, 95]).round(3).tolist(),
        min_gap_mm=round(float(gaps.min()), 3),
    )


def tach():
    # Synthetic 50% duty. FG collector released through R8, ideal clamped low.
    # Assume the last release freezes high / low after three cycles.
    resistance = 10000
    high, low = 3.3, 0.5
    period = 30 / RATED
    caps = (150e-12, 2e-9)
    rows = []
    for t in np.linspace(0, 5 * period, 1501):
        phase = (t / period + 1e-10) % 1
        release = max(0, (phase - 0.5) * period)
        rc = [high - (high - low) * np.exp(-release / (resistance * c)) for c in caps]
        running = t < 3 * period - 1e-10
        rows.append([t * 1000, *rc, rc[0] if running else high, rc[0] if running else low])
    rise = [log(9) * resistance * c * 1e6 for c in caps]
    edge = [
        [us, *[high - (high - low) * np.exp(-us * 1e-6 / (resistance * c)) for c in caps]]
        for us in np.arange(0, 100.1, 0.1)
    ]
    return dict(
        rows=np.round(rows, 6).tolist(),
        edge=np.round(edge, 6).tolist(),
        rise_us=np.round(rise, 4).tolist(),
        max_mA=high / resistance * 1000,
        hz=1 / period,
    )


def run():
    cases = {}
    thermal = []
    for name, kwargs, eps in [
        ("normal", {}, 0.065),
        ("restricted", dict(free=0.12), 0.065),
        ("off", dict(rpm=0), 0.065),
        ("bypass", {}, 0.015),
    ]:
        pt = point(**kwargs)
        g = 1 / 36 + eps * pt["delivered"] * CFM * RHO * CP
        a, reason = endurance(blocked=name == "off", fitted=True, conductance=g)
        keys = sorted(set(range(0, len(a), max(1, len(a) // 400))) | {len(a) - 1})
        cases[name] = dict(
            **pt,
            effectiveness=eps,
            conductance=g,
            hot_C=round(a[:, 7].max(), 2),
            reason=reason,
            seconds=int(a[-1, 0]),
            peak_A=round(a[:, 4].max(), 3),
            rows=a[keys, :8].round(4).tolist(),
        )
        thermal.extend([name, *r] for r in a[:, :8].round(5).tolist())
        print(name, round(pt["delivered"], 3), reason, a[-1, :8].round(3))
    grid = sorted(
        set(np.arange(0, 2.86, 0.01).round(3))
        | {r[0] for r in CURVE}
        | {cases[n]["cfm"] for n in ["normal", "restricted"]}
    )
    pressure = []
    for q in grid:
        k1, k2 = [cases[n]["k"] for n in ["normal", "restricted"]]
        pressure.append([q, np.interp(q, *zip(*CURVE)), k1 * q * q, k2 * q * q])
    summary = dict(
        cases=cases,
        fit=tolerances(),
        tach=tach(),
        pressure=np.round(pressure, 5).tolist(),
        close=point(gap=0),
        wide=point(gap=2),
        straight=point(exit_area=np.prod(APERTURES[0][1:3])),
    )
    print(summary["fit"])
    save("cooling.json", summary)
    table(OUT / "tach-edge.csv", ["us", "FG_150pF_V", "FG_2nF_V"], summary["tach"]["edge"])
    table(
        OUT / "cooling.csv",
        ["case", "second", "cell1_V", "cell2_V", "bus_V", "pack_A", "logic_V", "servo_V", "hot_C"],
        thermal,
    )
    table(OUT / "airflow.csv", ["cfm", "fan_Pa", "normal_Pa", "restricted_Pa"], summary["pressure"])
    table(
        OUT / "tach.csv",
        ["ms", "FG_150pF_V", "FG_2nF_V", "freeze_high_V", "freeze_low_V"],
        summary["tach"]["rows"],
    )


if __name__ == "__main__":
    run()
