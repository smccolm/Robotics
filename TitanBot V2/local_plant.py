"""Real-time five-probe model. Same front thermal network as the schedule replay."""

import math
import numpy as np
from cooling_loop import conductance
from deck_heat import Case, network
from thermal_local import COMMANDS, adc, resistance


class LocalPlant:
    def __init__(self, c, ambient):
        self.c = c
        self.ambient = ambient
        self.front = np.zeros(3)
        self.gradient = np.zeros(3)
        self.body = np.full(5, float(ambient))
        self.temp = self.body.copy()
        self.a, self.b, *_ = network(Case(), 0.01)
        self.rear = 0.0
        self.edge_failure = self.stuck = self.unplugged = self.hot = False
        self.edges = 0
        c.use_local()
        for ms in range(-500, 0, 10):
            self.step(ms, math.floor(ms * 0.15), ambient, ambient)

    def step(self, ms, edges, hot, ambient):
        if not self.edge_failure:
            self.edges = edges
        ch = COMMANDS.index(self.c.local_command())
        self.body += (self.temp - self.body) * (-math.expm1(-0.01 / 0.8))
        if ch < 5:
            t = self.body[ch]
            r = resistance(t)
            t += 1000 * 3.3**2 * r / (r + 22000) ** 2 / 0.35
            value = int(adc(t)) if -10 < t < 70 else -1
            if ch == 1 and self.unplugged:
                value = 4095
            if ch == 4 and self.hot:
                value = int(adc(64.0))
        else:
            value = 4095 if ch == 6 else 0
        self.c.local_poll(ms, self.edges, 1810 if self.stuck else value)

    def advance(self, flow, fan, vm, supply, servo, bridge):
        g = conductance(flow, 0.065)
        heat = np.array(
            [
                (0.90 if fan else 0.69) * 5 * (1 / 0.89 - 1),
                servo * 5 * (1 / 0.88 - 1),
                max(0.0, vm) * supply.setpoint * (1 / supply.eff - 1),
            ]
        )
        self.rear += (heat.sum() / g - self.rear) * (-math.expm1(-0.01 * g / 9))
        self.gradient += (4 * heat - self.gradient) * (-math.expm1(-0.01 / 6))
        self.front = self.a @ self.front + self.b @ np.array(
            [0.175 + bridge[0], 0.175 + bridge[1], 0.5]
        )
        self.temp[:2] = self.ambient + self.front[:2]
        self.temp[2:] = self.ambient + self.rear + self.gradient
        return float(self.temp.max())
