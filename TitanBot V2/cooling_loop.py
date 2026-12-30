"""Host sensor model for the O controller. Times are milliseconds, units SI and C."""

from math import exp, floor

from airflow import CFM, CP, RHO
from power import dissipation


def conductance(flow, effectiveness):
    return 1 / 36 + flow * CFM * RHO * CP * effectiveness


def losses(motor, voltage, efficiency, servo, bridge, fan=True):
    return (
        dissipation(0, servo, 0.90 if fan else 0.69)
        + bridge
        + motor * voltage * (1 / efficiency - 1)
    )


class Sensors:
    """Separate sensor physics from the controller's own sample deadlines."""

    def __init__(self, controller, initial=31.0, bias=0.0, lag=8.0, coupling=1.0):
        self.c = controller
        self.bias = bias
        self.body = initial
        self.coupling = coupling
        self.lag = lag
        self.held = initial
        self.requested = self.prev = None
        self.stuck = False
        self.unplugged = False
        self.edge_failure = False
        self.count = 0

    def step(self, now, edges, hot, ambient):
        if not self.edge_failure:
            self.count = edges
        dt = 0.01 if self.prev is None else ((now - self.prev) & 0xFFFFFFFF) * 0.001
        self.prev = now
        target = ambient + self.coupling * (hot - ambient)
        self.body = (
            target
            if not self.lag
            else target + (self.body - target) * exp(-dt / self.lag)
        )
        # The fixture reports completion 15 ms after the one-shot request.
        # START reads busy in that transaction. OS remains low for a hung ADC.
        if not self.c.probe_waiting:
            self.held = self.body
            self.requested = now
        ready = (
            self.c.probe_waiting
            and not self.stuck
            and (now - self.requested) & 0xFFFFFFFF >= 15
        )
        cfg = -1 if self.unplugged else (0xE1A0 if ready else 0x61A0)
        return self.c.cooling_poll(
            now, self.count, cfg, round((self.held + self.bias) * 16) * 16
        )

    def settle(self, hot, ambient, rpm=4500):
        # Begin each short driving test with the already spinning blower.
        # Supply the preceding 0.5 s of real ticks to the native checks.
        # Time and edge counters wrap just before motion at t=0.
        for now in range(-500, 0, 10):
            self.step(now, floor(now * rpm / 30000), hot, ambient)
