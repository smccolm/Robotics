"""Protected 2S pack, two regulated rails and thermal budget. SI, dt=1 s.
OCV, internal resistance and trips are priors, not cell specifications.
"""

import numpy as np

from design import OUT, save, table


def cycle(tick):
    # 21 s translation, 17 s crab, 6 s yaw, 16 s dwell.
    motor = 1.22 if tick < 21 else 0.98 if tick < 38 else 1.38 if tick < 44 else 0.0
    return motor, (1.05 if 44 <= tick < 47 else 0.12)


def dissipation(motor, servo, logic, efficiency=None):
    bridge = 0.35 + 0.39 * motor**2
    aux = 5 * servo * (1 / 0.88 - 1) + 5 * logic * (1 / 0.89 - 1)
    buck = 0 if efficiency is None else motor * 3.3 * (1 / efficiency - 1)
    return bridge + aux + buck


def endurance(mismatch=False, blocked=False, overload=False, *, fitted=False, conductance=None):
    # Preserve the original direct-pack comparison. For the fitted sensitivity
    # run, interpret the same demand as output current on B56, not pack amps.
    g = conductance if conductance is not None else 1 / (36 if blocked else 11)
    cap = np.array([2.5, 1.98 if mismatch else 2.45])
    soc = np.array([0.96, 0.87 if mismatch else 0.95])
    r = np.array([0.049, 0.102 if mismatch else 0.056])
    temp = np.full(2, 31.0)
    hot = 31.0
    history = []
    reason = "time limit"
    for t in range(4 * 3600):
        motor, servo = cycle(t % 60)
        logic = 0.24 + 0.21 + 0.04 + (0.0 if blocked else 0.210)  # S3, camera, sensors and fan
        if overload and t > 90:
            servo = 4.2
        ocv = np.interp(soc, [0, 0.08, 0.2, 0.5, 0.8, 1], [3.05, 3.42, 3.58, 3.72, 3.98, 4.2])
        # Iterate the input sag since both converters present constant power.
        vm = ocv.sum()
        watts = 5 * (logic / 0.89 + servo / 0.88)
        if fitted:
            watts += motor * 3.3 / 0.90
        for _ in range(7):
            amps = (0 if fitted else motor) + watts / max(4, vm)
            cells = ocv - amps * r
            vm = cells.sum() - 0.042 * amps
        # Lumped assumed dropout knee, output wiring and current limits.
        v5 = min(5.05, vm - 0.83) - 0.08 * logic
        vservo = max(0, min(5.05, vm - 0.95) - 0.096 * servo - max(0, servo - 3) * 1.2)
        heat = dissipation(motor, servo, logic, 0.9 if fitted else None)
        hot += (heat - (hot - 31) * g) / 9
        temp += (amps**2 * r - (temp - 31) / 15) / 46
        row = [t, *cells, vm, amps, v5, vservo, hot, *temp, *soc]
        history.append(row)
        if min(cells) < 3.05 or max(temp) > 52 or min(soc) <= 0:
            reason = "pack protection"
        elif amps > 4.5:
            reason = "input current"
        elif vm < 6.4:
            reason = "undervoltage"
        elif min(v5, vservo) < 4.75:
            reason = "rail sag"
        elif hot > 72:
            reason = "overheat"
        else:
            soc -= amps / (3600 * cap)
            continue
        break
    return np.array(history), reason


def run():
    results = {}
    rows = []
    for name, params in [
        ("nominal", {}),
        ("imbalance", dict(mismatch=True)),
        ("blocked", dict(blocked=True)),
        ("overload", dict(overload=True)),
    ]:
        a, reason = endurance(**params)
        assert np.isfinite(a).all() and np.all(a[:, 1:3] > 2.9)
        # Keep peaks in summaries, decimate only for the interactive chart.
        keys = sorted(set(range(0, len(a), max(1, len(a) // 400))) | {len(a) - 1})
        results[name] = dict(
            seconds=int(a[-1, 0]),
            reason=reason,
            hot_C=round(a[:, 7].max(), 2),
            high_A=round(a[:, 4].max(), 3),
            min_logic_V=round(a[:, 5].min(), 3),
            min_servo_V=round(a[:, 6].min(), 3),
            rows=a[keys, :8].round(4).tolist(),
        )
        rows.extend([name, *row] for row in a.round(5).tolist())
        print(name, reason, a[-1, :8].round(3))
    save("power.json", results)
    table(
        OUT / "power.csv",
        [
            "case",
            "second",
            "cell1_V",
            "cell2_V",
            "bus_V",
            "in_A",
            "logic_V",
            "servo_V",
            "hot_C",
            "cell1_C",
            "cell2_C",
            "soc1",
            "soc2",
        ],
        rows,
    )


if __name__ == "__main__":
    run()
