"""R power and response watch. Read the same Q waveforms through the compiled controller."""

import ctypes as ct
import numpy as np
from control import API
from design import OUT, save, table
from power import cycle
from paired_heat import matrix, inlet
from thermal_local import hottest_until, FP

CAUSES = "none energy response drop gap logic witness duty drift".split()
RECORD = "active_s guarded_C indicated_peak_C last_C trip cause energy_J load_J rise_C fall_C".split()


def measured(motor, servo, eff, volts=7.8, corner=0):
    """Sensor-only inputs. Include logic, fan and servo loads at the pack terminals."""
    watts = 5 * (0.9 / 0.89 + servo / 0.88) + motor * 3.3 / eff
    v = np.broadcast_to(volts, np.shape(watts))
    # The 50 mV and 50 mA allowance includes quantization.
    vraw = np.rint(v * 800) / 800
    iraw = np.rint(watts / v * 800) / 800
    return np.column_stack((vraw, iraw)) + corner * 0.04875


def run(temp, a, b, meter, trace=False, version=4):
    analog = np.ascontiguousarray(np.column_stack((a, b)), dtype=np.float32)
    inputs = np.ascontiguousarray(meter, dtype=np.float32)
    seconds = len(analog) - 1
    assert seconds >= 1 and analog.shape == (seconds + 1, 10)
    assert inputs.shape == (seconds, 2) and temp.shape == (seconds + 1, 5)
    assert np.isfinite(analog).all() and np.isfinite(inputs).all()
    result = (ct.c_float * 8)()
    hist = np.zeros((seconds * 10, 10), np.float32) if trace else None
    ticks = API.replay_response(
        analog.ctypes.data_as(FP),
        seconds,
        result,
        inputs.ctypes.data_as(FP),
        hist.ctypes.data_as(FP) if trace else None,
        int(version),
    )
    t = ticks / 100
    row = [
        t,
        hottest_until(t, temp),
        round(result[0], 3),
        round(result[1], 3),
        int(result[2]),
        int(result[3]),
        *(round(v, 4) for v in result[4:]),
    ]
    if trace:
        return row, hist[: ticks // 10 + 1]
    return row


class Matched:
    def __init__(self):
        self.motor, self.servo = np.array([cycle(i % 60) for i in range(1200)]).T
        self.meter = tuple(measured(1.38, 0.12, 0.85, 8.4, -1)[0])
        self.inputs = {}

    def schedule(self, temp, a, b, eff, i):
        if i not in self.inputs:
            self.inputs[i] = measured(self.motor, self.servo, eff)
        return run(temp, a, b, self.inputs[i])

    def inlet_run(self, temp, a, b):
        return run(temp, a, b, np.tile(self.meter, (len(temp) - 1, 1)))


def summary(rows):
    values = np.array(rows)
    guarded, trip, cause = values[:, 1], values[:, 4], values[:, 5]
    return dict(
        count=len(rows),
        continuous=int(np.sum((trip == 1) & (guarded <= 67))),
        stopped=int(np.sum(trip != 1)),
        exceeded=int(np.sum(guarded > 67)),
        peak_C=round(float(guarded.max()), 4),
        latest_s=round(float(values[:, 0].max()), 3),
        causes={name: int(np.sum(cause == i)) for i, name in enumerate(CAUSES)},
    )


def matched():
    watch = Matched()
    rows, _ = matrix(watch)
    table(
        OUT / "r-schedules.csv",
        ["case", "seed", "ambient_C", "unguarded_C", *RECORD],
        rows,
    )
    cases = {
        name: summary([r[4:] for r in rows if r[0] == name])
        for name in sorted(set(r[0] for r in rows))
    }
    obstruction = inlet(watch)
    table(
        OUT / "r-inlet.csv",
        ["location", "mode", "a_corner", "b_corner", *RECORD],
        obstruction,
    )
    blocked = summary([r[4:] for r in obstruction])
    print("Blocked", blocked, flush=True)
    save("r-matched.json", dict(cases=cases, inlet=blocked))


if __name__ == "__main__":
    matched()
