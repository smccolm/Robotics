"""Read the N03 reaction histories. Assumed material screening, not qualification."""

import math
import csv
import numpy as np
from design import OUT, save, table
from journal_loads import A, B, SPAN, LABELS, N, start
from journal_fea import D, E, G, KAPPA

D_MIN = 1.795
PROOF = 1170
GUARD = 2.0


def rows(name):
    with (OUT / (name + ".csv")).open() as f:
        return list(csv.DictReader(f))


def vm(moment, thrust, reaction, twist, d=D_MIN):
    # Deliberately combine separate maxima and extreme fibre stresses.
    section = math.pi * d**2 / 4
    sigma = 32 * moment / (math.pi * d**3) + thrust / section
    shear = 16 * twist / (math.pi * d**3) + 1.5 * reaction / section
    return math.hypot(sigma, math.sqrt(3) * shear)


def compliance(x, d=D_MIN):
    """Each column is unit radial reaction at one land. x from blind support.
    Integrate piecewise moment and shear, with zero translation at both lands.
    """
    t = np.asarray(x, dtype=float)

    def response(s):
        a = np.minimum(s, A)
        b = np.maximum(s - A, 0.0)
        # Left moment x R1, right (L-x) R2. The middle can carry a couple.
        curvature = np.stack(
            [a**3 / 6 + b * A * A / 2, B * b * b / 2 - b**3 / 6], axis=-1
        )
        shear = np.stack([a, -b], axis=-1)
        return -curvature / (E * math.pi * d**4 / 64) + shear / (
            KAPPA * G * math.pi * d**2 / 4
        )

    return response(t) - np.expand_dims(t / SPAN, -1) * response(SPAN)


def bow(blind, entry, d=D_MIN):
    # Parallel translation of the barrel allowed. No favourable tilt assumed.
    # Bound components independently. Include a Lipschitz sampling allowance.
    z = np.linspace(-13.9, 13.9, 1113)
    c = compliance(z + A, d)
    loads = np.array([blind, entry])
    centre = (c.min(axis=0) + c.max(axis=0)) / 2
    deviation = abs(c - centre) @ loads
    slope = max(A * blind, B * entry) * SPAN / (E * math.pi * d**4 / 64) + max(
        blind, entry
    ) * 2 / (KAPPA * G * math.pi * d**2 / 4)
    bound = deviation.max() + slope * (z[1] - z[0]) / 2
    return float(bound), float(abs(centre) @ loads)


def summary():
    trials = rows("journal-loads")
    original = [p for p in trials if float(p["dt_ms"]) == 1.0]
    assert len(original) == 2 * N
    broad, narrow = original[:N], original[N:]
    for a, b in zip(broad, narrow, strict=True):
        assert a["beam"] == "broad" and b["beam"] == "narrow"
        assert all(a[k] == b[k] for k in a if k != "beam")
    assert [int(r["seed"]) for r in broad] == list(range(start, start + N))

    def envelope(selection):
        data = {}
        for name in ("peak_Nmm", "matched_Nmm", "joint_error_Nmm", *LABELS):
            r = max(selection, key=lambda s: float(s[name]))
            data[name] = float(r[name])
            data[name + "_seed"] = int(r["seed"])
        return data

    loads = envelope(trials)
    refined = sorted(set(int(q["seed"]) for q in trials if float(q["dt_ms"]) < 1))
    assert set(refined) == {
        int(max(original, key=lambda p: float(p[k]))["seed"])
        for k in ("peak_Nmm", "matched_Nmm", *LABELS)
    }
    assert {
        (int(p["seed"]), p["beam"], float(p["dt_ms"]))
        for p in trials
        if int(p["seed"]) in refined
    } == {
        (s, b, dt)
        for s in refined
        for b in ("broad", "narrow")
        for dt in (1, 0.5, 0.25)
    }

    def trace(r):
        inp = [
            float(r[k])
            for k in (
                "peak_Nmm",
                "matched_Nmm",
                "blind_N",
                "entry_N",
                "thrust_N",
                "twist_Nmm",
                "split_N",
            )
        ]
        m, q, a, b, t, w, p = inp
        bound, _ = bow(a, b)
        return [
            int(r["seed"]),
            m,
            q,
            vm(m, t, max(a, b), w),
            bound * 1000,
            p,
            b / (D_MIN * 0.45),
        ]

    chart = [[round(v, 6) for v in trace(r)] for r in broad]
    table(
        OUT / "journal-screen.csv",
        "seed center_or_matched_Nmm matched_Nmm bound_MPa bow_um opening_N entry_MPa".split(),
        chart,
    )
    blind, entry = loads["blind_N"], loads["entry_N"]
    stress = vm(
        loads["peak_Nmm"], loads["thrust_N"], max(blind, entry), loads["twist_Nmm"]
    )
    candidates = [("H1075", 862), ("H1025", 1000), ("H900", 1170)]
    table(
        OUT / "journal-material.csv",
        "condition proof_MPa demand_MPa ratio model_target meets".split(),
        [
            [
                name,
                value,
                round(stress, 4),
                round(value / stress, 5),
                GUARD,
                int(value >= GUARD * stress),
            ]
            for name, value in candidates
        ],
    )
    gap = (2.04 - D) / 2
    bow_max, shift = bow(blind, entry)
    fe = rows("journal-fea")
    fine = fe[-1]
    p = loads["radial_N"]
    report = dict(
        nominal_builds=N,
        identical_beams=True,
        replays=len(trials),
        refined=refined,
        motion_failures=sum(r["status"] != "ok" for r in trials),
        load=loads,
        refinement=[
            dict(
                dt_ms=dt,
                **envelope(
                    [
                        q
                        for q in trials
                        if float(q["dt_ms"]) == dt and int(q["seed"]) in refined
                    ]
                ),
            )
            for dt in (1.0, 0.5, 0.25)
        ],
        chart=chart,
        min_shaft_mm=D_MIN,
        envelope_MPa=round(stress, 5),
        ratio=round(PROOF / stress, 5),
        entry_MPa=round(entry / (D_MIN * 0.45), 6),
        blind_MPa=round(blind / (D_MIN * 2.35), 6),
        mid_force_fea_mm=round(float(fine["flexibility_mm_N"]) * p, 7),
        mid_force_fea_MPa=round(float(fine["force_peak_MPa_N"]) * p, 6),
        mid_force_beam_MPa=round(float(fine["fiber_MPa_N"]) * p, 6),
        peak_bow_mm=round(bow_max, 7),
        shift_mm=round(shift, 7),
        remaining_mm=round(gap - bow_max, 7),
        preload_comparison_N=15,
        preload_excess_N=round(15 - loads["split_N"], 6),
        physical_qualification=False,
    )
    save("journal-report.json", report)
    print({k: v for k, v in report.items() if not isinstance(v, (dict, list))})


if __name__ == "__main__":
    summary()
