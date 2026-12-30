"""New duty histories for Q vs R. These inputs stay separate from tuning cases."""

import numpy as np
from scipy.signal import lfilter
from dataclasses import replace
from deck_heat import network, CASES
from paired_heat import signals, tile
from thermal_local import hottest_until, replay
from response_study import run, measured, RECORD
from design import save, table, OUT


def sample(seed, group, path="current"):
    rng = np.random.default_rng(seed)
    adverse = group == "adverse"
    # Keep continuous low-power rest intervals in normal use. Vary the
    # duration, order and amplitude rather than replaying the 60 s cycle.
    n = 1200
    m, s = [], []
    while len(m) < n:
        stages = [
            (rng.integers(16, 24), 1.22),
            (rng.integers(14, 19), 0.98),
            (rng.integers(4, 8), 1.38),
        ]
        rng.shuffle(stages)
        for d, p in stages:
            m.extend([p * rng.uniform(0.90, 1.1)] * d)
            s.extend([0.12] * d)
        d = rng.integers(2, 5)
        m.extend([0] * d)
        s.extend([rng.uniform(0.90, 1.3)] * d)
        d = rng.integers(9, 17) if not adverse else rng.integers(3, 14)
        m.extend([0] * d)
        s.extend([0.12] * d)
    m, s = np.array(m[:n]), np.array(s[:n])
    air = rng.uniform(32, 36) if adverse else rng.uniform(25, 36)
    eff = rng.uniform(0.85, 0.95)
    flow = rng.uniform(0.028, 0.052) if adverse else rng.uniform(0.055, 0.14)
    spec = replace(
        CASES["epoxy"],
        pcb_K_W=rng.uniform(25, 40) if adverse else rng.uniform(12, 25),
        plate_W_K=rng.uniform(0.05, 0.09) if adverse else rng.uniform(0.08, 0.14),
        plate_fraction=rng.uniform(0.5, 1),
        board_J_K=rng.uniform(1.25, 1.8),
        split=rng.uniform(0.55, 0.84),
        other_W=rng.uniform(0.50, 1),
    )
    spec = tile(
        spec,
        rng.uniform(0.74, 0.78),
        rng.uniform(0.5, 5) if adverse else rng.uniform(0.5, 2),
    )
    # These two changes are requirements on a future heat path. Compare
    # identical loads without crediting either change to the present CAD.
    if path == "deck":
        spec = replace(spec, plate_W_K=2 * spec.plate_W_K)
    elif isinstance(path, float):
        spec = replace(spec, plate_W_K=spec.plate_W_K + path)
    elif path == "joint":
        spec = replace(spec, pcb_K_W=0.5 * spec.pcb_K_W)
    a, b, *_ = network(spec, 1.0)
    q = 0.35 + 0.39 * m**2
    # The hot side can reverse when the payload shifts.
    split = np.full(n, spec.split)
    if rng.uniform() < 0.5:
        split[rng.integers(120, 900) :] = 1 - spec.split
    front = np.array([split * q, (1 - split) * q, np.full(n, spec.other_W)]).T
    temp = np.zeros((n + 1, 5))
    state = np.zeros(3)
    for i, source in enumerate(front):
        state = a @ state + b @ source
        temp[i + 1, :2] = state[:2]
    power = np.column_stack(
        (
            np.full(n, 0.90 * 5 * (1 / 0.89 - 1)),
            s * 5 * (1 / 0.88 - 1),
            m * 3.3 * (1 / eff - 1),
        )
    )
    k = np.exp(-flow / 9)
    back = lfilter([(1 - k) / flow], [1, -k], power.sum(axis=1))
    k = np.exp(-1 / 6)
    spread = rng.uniform(4, 10)
    grad = spread * lfilter([1 - k], [1, -k], power, axis=0)
    temp[1:, 2:] = back[:, None] + grad
    temp += air
    gain = np.full_like(temp, rng.uniform(0.95, 1.0))
    defect = "attached"
    onset = -1
    if adverse:
        defect = ["right", "left", "rear", "all", "attached"][seed % 5]
        if defect != "attached":
            idx = {"right": [0], "left": [1], "rear": [2, 3, 4], "all": list(range(5))}[
                defect
            ]
            onset = int(rng.choice([0, 120, 240, 480]))
            duration = int(rng.choice([1, 60, 240]))
            gain[:, idx] += np.clip((np.arange(n + 1) - onset + 1) / duration, 0, 1)[
                :, None
            ] * (rng.uniform(0.18, 0.72) - gain[0, 0])
    corner = rng.choice([-1, 1])
    aa = signals(temp, air, gain, rng.uniform(0.5, 1.5), corner)
    bb = signals(temp, air, gain, rng.uniform(0.5, 1.5), rng.choice([-1, 1]), True)
    volts = np.linspace(8.25, 7.15, n)
    meter = measured(m, s, eff, volts, rng.uniform(-1, 1))
    qtime, _, _, qtrip = replay(np.column_stack((aa, bb)))
    prev = run(temp, aa, bb, meter, version=3)
    result = run(temp, aa, bb, meter)
    # Continue from the first whole second at or after drive cutoff.
    # Idle assumption keeps 0.35 W in the bridges, the fan and logic live.
    # Include a worst surface check at every step, not just the last point.
    stop = int(np.ceil(result[0]))
    soak = 0
    if result[4] != 1:
        post = temp[stop].copy() - air
        init = np.zeros(3)
        for source in front[:stop]:
            init = a @ init + b @ source
        bulk = 0 if not stop else back[stop - 1]
        skin = post[2:] - bulk
        base = np.array([0.90 * 5 * (1 / 0.89 - 1), 0.12 * 5 * (1 / 0.88 - 1), 0])
        decay = np.exp(-flow / 9)
        soak = temp[stop].max()
        for _ in range(300):
            init = a @ init + b @ np.array([0.175, 0.175, spec.other_W])
            bulk = decay * bulk + (1 - decay) * base.sum() / flow
            skin = k * skin + (1 - k) * spread * base
            soak = max(soak, air + max(init[:2]), air + bulk + max(skin))
    return [
        group,
        seed,
        defect,
        onset,
        round(air, 3),
        round(eff, 5),
        round(flow, 6),
        qtime,
        qtrip,
        hottest_until(qtime, temp),
        round(float(temp.max()), 4),
        round(float(soak), 4) if soak else "",
        *result,
        *prev,
        int(split[-1] != split[0]),
    ]


def running_at_10s(samples):
    """Count uninterrupted schedules. A trip at the sample instant is a stop."""
    stops = sorted(float(time) for time, trip in samples if int(trip) != 1)
    return [len(samples) - sum(s <= t for s in stops) for t in range(0, 1201, 10)]


def validation():
    import json

    finish = json.loads((OUT / "r-view.json").read_bytes())["extra_W_K"]
    rows = []
    report = {}
    for group, start in [
        ("normal", 1700000),
        ("adverse", 1800000),
        ("fresh_normal", 2300000),
        ("fresh_adverse", 2400000),
        ("deck", 2300000),
        ("joint", 2300000),
        ("finish_box", 2300000),
        ("finish_subset", 2300000),
        ("finish_box_adverse", 2400000),
        ("finish_subset_adverse", 2400000),
        ("finish_installed", 2300000),
        ("finish_installed_adverse", 2400000),
    ]:
        path = group if group in ("deck", "joint") else "current"
        if group.startswith("finish_"):
            path = finish[{"box": 0, "subset": 1, "installed": 2}[group.split("_")[1]]]
        use = "adverse" if group.endswith("adverse") else "normal"
        batch = [sample(start + i, use, path) for i in range(160)]
        for row in batch:
            row[0] = group
        rows.extend(batch)
        report[group] = dict(
            count=len(batch),
            running=running_at_10s([(r[12], r[16]) for r in batch]),
            finish_W_K=path if isinstance(path, float) else 0,
            prior_finish=sum(r[23] <= 67 and r[26] == 1 for r in batch),
            prior_over=sum(r[23] > 67 for r in batch),
            q_over=sum(r[9] > 67 for r in batch),
            q_finish=sum(r[9] <= 67 and r[8] == 1 for r in batch),
            r_over=sum(r[13] > 67 for r in batch),
            r_finish=sum(r[13] <= 67 and r[16] == 1 for r in batch),
            soak_over=sum(bool(r[11]) and r[11] > 67 for r in batch),
            cold_stop=sum(
                r[16] != 1 and r[10] <= 67 and r[2] == "attached" for r in batch
            ),
            peak_C=max(r[13] for r in batch),
            peak_after_C=max(r[11] or 0 for r in batch),
            no_cut_over=sum(r[10] > 67 for r in batch),
        )
        print(
            group,
            {k: v for k, v in report[group].items() if k != "running"},
            flush=True,
        )
    table(
        OUT / "r-validation.csv",
        "group seed fault onset_s air_C efficiency rear_W_K q_s q_trip q_peak_C free_C idle_peak_C".split()
        + RECORD
        + ["prev_" + key for key in RECORD]
        + ["reversed"],
        rows,
    )
    save("r-validation.json", report)


if __name__ == "__main__":
    validation()
