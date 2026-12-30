"""Exercise R outside its matched histories. Keep failures and false trips in the report."""

from itertools import product
import numpy as np
from design import OUT, save, table
from deck_heat import CASES
from paired_heat import signals, tile
from thermal_local import hottest_until, profiles, replay
from response_study import RECORD, measured, run, summary
from power import cycle

N = 1200
T = np.arange(N + 1)
MOTOR, SERVO = np.array([cycle(i % 60) for i in range(N)]).T


def exercise():
    rows = []
    charts = {}

    def compare(name, temp, gain, meter, corner, lag, info, chart=False, initial=0):
        air = info[0]
        n = len(temp) - initial - 1
        a = signals(temp, air, gain, lag, corner)[initial:]
        b = signals(temp, air, gain, lag, corner, True)[initial:]
        temp = temp[initial:]
        assert meter.shape == (n, 2)
        qtime, _, _, qtrip = replay(np.column_stack((a, b)))
        r, trace = run(temp, a, b, meter, trace=True)
        first = run(temp, a, b, meter, version=1)
        second = run(temp, a, b, meter, version=2)
        rows.append(
            [
                name,
                *info,
                corner,
                lag,
                initial,
                qtime,
                qtrip,
                hottest_until(qtime, temp),
                *first,
                *second,
                *r,
            ]
        )
        if chart and name not in charts:
            stride = max(1, len(trace) // 240)
            detail = (
                np.flatnonzero(trace[:, 5] >= 237) if name.endswith("_abrupt") else []
            )
            ids = np.unique(
                np.r_[np.arange(0, len(trace), stride), detail, len(trace) - 1]
            ).astype(int)
            ticks = trace[ids, 5]
            charts[name] = [
                [round(float(v), 3) for v in entry]
                for entry in np.column_stack(
                    (
                        ticks,
                        np.interp(ticks, np.arange(n + 1), temp[:, 0]),
                        trace[ids, 6:9],
                        trace[ids, 1:5],
                        trace[ids, 9],
                    )
                )
            ]

    # At the extreme meter corners vary voltage, efficiency, sensor error
    # and load split independently. Keep the Q ceramic interface in place.
    for air, eff, sign, side, lag in product(
        [26.0, 36.0], [0.85, 0.95], [-1, 1], [0, 1], [0.45, 1.5]
    ):
        supply = 8.40 if sign == -1 else 7.0
        meter = measured(MOTOR, SERVO, eff, supply, sign)
        info = [air, eff, supply, sign, side]
        for case in ("corner", "poor_path"):
            sample = tile(CASES[case], 0.74, 1)
            temp = (
                profiles(
                    sample,
                    np.array([eff]),
                    np.array([0.055]),
                    10 if case == "corner" else 4,
                )[:, 0, :]
                + air
            )
            if side:
                temp[:, [0, 1]] = temp[:, [1, 0]]
            for fault in ("normal", "off", "partial", "abrupt", "gradual", "warm"):
                gain = np.full_like(temp, 0.95)
                if fault == "off":
                    gain[:, side] = 0.25
                if fault == "partial":
                    gain[:, side] = 0.75
                if fault == "abrupt":
                    # One-second thermal inputs interpolate across [239,240].
                    gain[T >= 240, side] = 0.25
                if fault == "gradual":
                    gain[:, side] = 0.95 - 0.70 * np.clip((T - 240) / 300, 0, 1)
                start = 360 if fault == "warm" else 0
                compare(
                    case + "_" + fault,
                    temp,
                    gain,
                    meter[start:],
                    sign,
                    lag,
                    info,
                    air == 36 and side == 0 and sign == -1 and lag == 1.5,
                    start,
                )
    # Repeat the obstruction with real heat on BOTH drivers to prevent
    # the original one-hot fixture's cold channels from diagnosing it for us.
    for air, eff, sign, corner in product([25.0, 36.0], [0.85, 0.95], [-1, 1], [-1, 1]):
        supply = 8.4 if sign == -1 else 7.0
        info = [air, eff, supply, sign, 0]
        for label, flow in [("low_flow", 0.028), ("clear", 0.10)]:
            temp = (
                profiles(
                    tile(CASES["corner"], 0.74, 1),
                    np.array([eff]),
                    np.array([flow]),
                    10,
                )[:, 0, :]
                + air
            )
            for where in ("attached", "rear", "motor", "all"):
                gain = np.full_like(temp, 0.95)
                if where == "motor":
                    gain[:, 4] = 0.25
                if where == "rear":
                    gain[:, 2:] = 0.25
                if where == "all":
                    gain[:] = 0.25
                compare(
                    label + "_" + where,
                    temp,
                    gain,
                    measured(MOTOR, SERVO, eff, supply, sign),
                    corner,
                    1.5,
                    info,
                )
        for current in (1.38, 1.0):
            # Aggregate blocked-inlet sensitivity applied to the motor
            # converter. Front boards also dissipate the sustained bridge loss.
            from deck_heat import network
            from cooling_loop import losses

            x = np.zeros(3)
            a, b, *_ = network(tile(CASES["corner"], 0.74, 1), 1.0)
            q = 0.35 + 0.39 * current**2
            temp = np.full((N + 1, 5), air)
            for i in range(N):
                x = a @ x + b @ np.array([0.75 * q, 0.25 * q, 0.50])
                temp[i + 1, :2] += x[:2]
            rear = losses(current, 3.3, eff, 0.12, 0.39 * current**2)
            temp[:, 4] += rear / 0.0485452124 * (-np.expm1(-0.0485452124 * T / 9))
            gain = np.full_like(temp, 0.95)
            gain[:, 4] = 0.25
            compare(
                "sustained" if current > 1 else "moderate",
                temp,
                gain,
                measured(np.full(N, current), 0.12, eff, supply, sign),
                corner,
                1.5,
                info,
                air == 36 and sign == -1 and corner == -1,
            )

    table(
        OUT / "r-challenge.csv",
        "case air_C eff V meter_error hand adc_error lag_s start_s q_s q_trip q_peak_C".split()
        + [prefix + key for prefix in ("first_", "second_", "") for key in RECORD],
        rows,
    )
    report = {}
    for name in sorted(set(row[0] for row in rows)):
        batch = [row for row in rows if row[0] == name]
        stats = summary([row[-len(RECORD) :] for row in batch])
        stats["first"] = summary(
            [row[-3 * len(RECORD) : -2 * len(RECORD)] for row in batch]
        )
        stats["second"] = summary(
            [row[-2 * len(RECORD) : -len(RECORD)] for row in batch]
        )
        stats.update(
            q_over=sum(int(row[11] > 67) for row in batch),
            q_finish=sum(int(row[10] == 1 and row[11] <= 67) for row in batch),
        )
        report[name] = stats
        print(
            name,
            stats["count"],
            stats["q_over"],
            stats["exceeded"],
            stats["continuous"],
            stats["peak_C"],
        )
    save("r-challenge.json", dict(cases=report, chart=charts))


if __name__ == "__main__":
    exercise()
