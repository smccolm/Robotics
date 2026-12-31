"""Real-time local sensor model with one or two pickups per surface. Same front thermal network as the schedule replay."""

import math
import numpy as np
from cooling_loop import conductance
from deck_heat import Case, network
from thermal_local import COMMANDS, adc, resistance


class LocalPlant:
    def __init__(self, c, ambient, paired=False, *, compact=False):
        self.c = c
        # BE uses the same 5183 probe in both banks. Preserve the two
        # smaller 3122 backups only on earlier Q01 installations.
        self.driver_backup_mW_C = 0.35 if compact else 0.22
        self.ambient = ambient
        self.front = np.zeros(3)
        self.gradient = np.zeros(3)
        self.body = np.full(5, float(ambient))
        self.temp = self.body.copy()
        spec = Case()
        if paired:
            from paired_heat import tile

            spec = tile(spec, 0.76, 1.0)
        self.a, self.b, *_ = network(spec, 0.01)
        self.rear = 0.0
        self.edge_failure = self.stuck = self.unplugged = self.hot = False
        self.edges = 0
        self.paired = paired
        self.split = self.alias = False
        self.lift_ms = None
        self.watch = False
        self.other = self.body.copy()
        self.backup_ag = None
        if paired:
            c.use_paired()
        else:
            c.use_local()
        for ms in range(-500, 0, 10):
            self.step(ms, math.floor(ms * 0.15), ambient, ambient)

    def step(self, ms, edges, hot, ambient):
        if not self.edge_failure:
            self.edges = edges
        ch = COMMANDS.index(self.c.local_command())
        # A fixture fault imposes a package surface at 56 C only on
        # sensor inputs. Leave propulsion heating in the plant unchanged.
        first = self.temp
        second = self.temp
        if self.split:
            first, second = self.temp.copy(), self.temp.copy()
            first[0] = self.ambient + 0.25 * (56 - self.ambient)
            second[0] = 56
        elif self.lift_ms is not None:
            # Separate fixture. Both pickups see the same 56 C surface
            # for four seconds, then both retain only 25% of its rise.
            first = second = self.temp.copy()
            gain = 1.0 if ms-self.lift_ms < 4000 else 0.25
            first[0] = self.ambient + gain * (56 - self.ambient)
        if self.backup_ag is not None:
            second=second.copy()
            second[2:4]=self.backup_ag
        self.body += (first - self.body) * (-math.expm1(-0.01 / 0.8))
        if self.paired:
            self.other += (second - self.other) * (-math.expm1(-0.01 / 0.8))

        def code(head, backup):
            if ch >= 5:
                return 4095 if ch == 6 or (backup and ch == 5) else 0
            if ch == 4 and self.hot:
                return int(adc(64.0))
            if ch == 1 and self.unplugged and not backup:
                return 4095
            t = head[ch]
            r = resistance(t)
            t += (
                1000
                * 3.3**2
                * r
                / (r + 22000) ** 2
                / (self.driver_backup_mW_C if backup and ch < 2 else 0.35)
            )
            return int(adc(t)) if -10 < t < 70 else -1

        value = 1810 if self.stuck else code(self.body, False)
        if self.paired:
            self.c.paired_poll(
                ms, self.edges, value, value if self.alias else code(self.other, True)
            )
        else:
            self.c.local_poll(ms, self.edges, value)

    def advance(self, flow, fan, vm, supply, servo, bridge, ag=None):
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
        if ag is not None:
            # The motor card still uses the legacy regional model. The two
            # AG cards have independent bonded sites on their bottom copper.
            self.temp[2:4]=ag[[5,7]]
            self.backup_ag=ag[[6,8]]
            return float(max(self.temp.max(),self.backup_ag.max()))
        return float(self.temp.max())
