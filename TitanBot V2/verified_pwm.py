"""V servo controller. Integer microseconds for the host, fractional for PCA edges.

The mechanical plant consumes completed pulse pairs at its next 10 ms boundary.
Timing calculations here are hypotheses to test against a logic analyser.
"""

from ctypes import create_string_buffer
from dataclasses import dataclass
from functools import lru_cache
from heapq import heappush, heappop
from math import exp, log

from control import API
from protocol import WAIT, READY, OPENING

IDLE = -999
TICK = 20000 / 4096
# 100 kHz. Five two-byte reads (3 INA and 2 probe ADCs), address, register,
# LED0..2, then 16 bytes read including the sample reference. Excludes CPU time.
BEFORE = 5 * 5 * 90
WRITE = BEFORE + 14 * 90
CHECK = WRITE + 19 * 90


@lru_cache(16384)
def bank(pan, offset, opening=False, prior=IDLE, last_pan_low=(96 + 307) % 256):
    buf = create_string_buffer(16)
    value = API.frame_verified(buf, pan, offset, int(opening), prior, last_pan_low)
    if value == IDLE:
        raise ValueError("Out of range V frame")
    return value, buf.raw


def width(buf, ch):
    start = int.from_bytes(buf[4 * ch : 4 * ch + 2], "little")
    stop = int.from_bytes(buf[4 * ch + 2 : 4 * ch + 4], "little")
    return 0 if stop & 4096 else (stop - start) % 4096


@dataclass(frozen=True)
class Timing:
    phase_us: float = 0
    ppm: float = 0
    # Model both nominal RC dynamics and measured-envelope challenges.
    tau_us: float = 24900
    high: float = 1.75
    low: float = 1.05
    source: float = 3.3
    sink: float = 0
    output: float = 5.06
    capacitance: float = 220
    resistance: float = 253
    decoder_ms: float = 200
    cutoff: float = 4.8
    extra_us: int = 0
    # Empty for U01. W01 uses four VOUT resistors, each with a separate
    # return via. An open branch is represented by infinite resistance.
    bleeders: tuple = ()
    backfeed_mA: float = 0
    ramp_us: float = 750
    delay_us: float = 0
    tail_us: float = 0
    # X01 normally closed branches. Latencies from the U7 ON signal.
    close_us: float = 0
    open_us: float = 0
    led_A: float = 0
    logic_v: float = 5.


class Gate:
    paired_jaws = False
    encode = staticmethod(bank)

    @staticmethod
    def pair(buf):
        return width(buf, 1), width(buf, 2)

    def __init__(self, timing=Timing(), record=False):
        self.p = timing
        self.bleed_A = ()
        self.led_A = 0.0 if timing.close_us else None
        self.stuck = self.drain_trip = False
        self.loop = self.broken = False
        self.cut_us = None
        self.discharge = 1 / (
            1 / timing.resistance + sum(1 / r for r in timing.bleeders)
        )
        self.residual = timing.backfeed_mA * self.discharge / 1000
        self.start_v = self.end_v = 0.0
        self.tick = TICK / (1 + timing.ppm / 1e6)
        self.buf = self.encode(1500, 0)[1]
        self.events = []
        self.ticket = 0
        self.prior = IDLE
        self.drive = None
        self.accepted = 0
        self.failure = ""
        self.failed_at = None
        self.rc = 0.0
        self.time = 0.0
        self.permit = self.q = self.delay = self.power = False
        self.on = self.off = self.last_pair = self.last_pan = -1e9
        self.disabled = -1000
        self.pan = 0.0
        self.latest = None
        self.trace = [] if record else None
        self.inject = None
        self.last_read = 0
        self.voltage = 0.0
        self.pulses = False
        self.latched = False
        self.mixed = 0
        self.split = None
        self.max_error_us = 0.0
        self.charge = 0.0
        self.schedule(timing.phase_us + 32 * self.tick, "clock")

    def schedule(self, t, action, data=None):
        self.ticket += 1
        heappush(self.events, (t, self.ticket, action, data))

    def log(self, kind):
        if self.trace is not None:
            self.trace.append(
                [
                    round(self.time, 4),
                    kind,
                    int(self.permit),
                    int(self.q),
                    int(self.delay),
                    int(self.power),
                    round(self.rc, 6),
                    round(self.rail(self.time), 6),
                    *[width(self.buf, i) for i in range(3)],
                    self.accepted,
                ]
            )

    def rail(self, t):
        if self.on < 0:
            return 0.0
        if self.power:
            ramp = min(1.0, max(t - self.on - self.p.delay_us, 0.0) / self.p.ramp_us)
            return self.start_v + (self.p.output - self.start_v) * ramp
        if self.p.close_us:
            # Ignore internal discharge until the dark contact closes.
            # A constant backfeed charges the isolated capacitor in the gap.
            coast = max(0, min(t-self.off, self.p.close_us)-self.p.tail_us)
            initial = self.end_v + coast*self.p.backfeed_mA/(1000*self.p.capacitance)
            return self.residual + (initial-self.residual)*exp(
                -max(t-self.off-max(self.p.close_us,self.p.tail_us),0)
                / (self.discharge*self.p.capacitance))
        return self.residual + (self.end_v - self.residual) * exp(
            -max(t - self.off - self.p.tail_us, 0)
            / (self.discharge * self.p.capacitance)
        )

    def contact_fault(self, stuck):
        if not self.p.close_us:
            raise ValueError("The contact monitor requires X01, Z01 or AA01")
        self.stuck = stuck
        self.supply()

    def supply(self):
        request = self.delay or self.permit
        # On Z01 RESET_N alone clears U15. This run starts after POR.
        # On X01 U15 /CLR = REQ. U12 sees low D nodes while the three
        # normally closed contacts are closed. A high BAD coincident
        # with DELAY clocks a sticky trip until REQ goes low.
        if self.p.close_us:
            if not request and not self.loop:
                self.drain_trip = False
            elif self.delay and (self.stuck or self.time < self.on+self.p.open_us
                                 or self.rail(self.time) < 2.4):
                self.drain_trip = True
                self.q = False
                if self.loop:
                    if self.cut_us is None:
                        self.cut_us = self.time
                    if self.permit:
                        self.allow(False)
                        return
        on = request and not self.drain_trip
        if on != self.power:
            level = self.rail(self.time)
            self.power = on
            if on:
                self.start_v = level if self.p.bleeders else 0.0
                self.on = self.time
                self.charge = self.p.output * self.p.capacitance / 10000
                self.latest = None
            else:
                self.end_v = level if self.p.bleeders else self.p.output
                self.off = self.time

    def advance(self, t):
        assert t >= self.time
        target = self.p.source if self.permit else self.p.sink
        self.rc = target + (self.rc - target) * exp(-(t - self.time) / self.p.tau_us)
        self.time = t

    def allow(self, value):
        if self.loop and (self.drain_trip or self.broken):
            value = False
        if self.permit == value:
            return
        self.permit = value
        self.supply()
        if value != self.delay:
            target = self.p.source if value else self.p.sink
            threshold = self.p.high if value else self.p.low
            dt = self.p.tau_us * log((self.rc - target) / (threshold - target))
            self.schedule(self.time + dt, "threshold", (self.time, value))
        self.edge = self.time

    def event(self, what, data):
        if what == "clock":
            self.q = self.delay and self.permit and not self.drain_trip
            # Read each channel at the end of its LOW interval. V gives
            # both jaws a common ON count. A STOP before then can change
            # the whole current pair while the sampled gate remains high.
            if self.q:
                for i in (0, 1):
                    on = int.from_bytes(self.buf[4 * i : 4 * i + 2], "little")
                    self.schedule(self.time + (on - 32) * self.tick, "rise", i)
            self.schedule(self.time + 4096 * self.tick, "clock")
        elif what == "rise" and self.q:
            if data:
                self.schedule(
                    self.time + max(width(self.buf, 1), width(self.buf, 2)) * self.tick,
                    "pair",
                    (width(self.buf, 1), width(self.buf, 2)),
                )
            elif width(self.buf, 0):
                self.schedule(
                    self.time + width(self.buf, 0) * self.tick,
                    "pan",
                    width(self.buf, 0),
                )
        elif what == "pair" and self.q:
            self.latest = data
            if self.split and data not in self.split:
                self.mixed += 1
            self.max_error_us = max(
                self.max_error_us, abs(sum(data) * self.tick - 3000)
            )
            self.last_pair = self.time
            self.accepted += 1
        elif what == "pan" and self.q:
            self.pan = max(-1.0, min(1.0, (data * TICK - 1500) / 400))
            self.last_pan = self.time
        elif what == "permit":
            self.allow(data)
        elif what == "stop":
            self.buf = data
        elif what == "threshold":
            if data[0] != self.edge:
                return
            self.delay = data[1]
            if not self.delay:
                self.q = False
            self.supply()
        self.log(what)

    def command(self, now, enabled, pan, offset, opening):
        # Warm boot has already held outputs disabled for 250 ms.
        t = now * 1000
        self.failure = ""
        self.charge = 0.0
        if self.latched:
            self.failure = "bus"
            enabled = False
        if enabled and not API.verify_dwell(
            now, self.disabled, int(self.prior != IDLE)
        ):
            self.failure = "dwell"
            enabled = False
        if enabled:
            next_offset, wanted = self.encode(pan, offset, opening, self.prior, self.buf[2])
            n, flip = self.inject or (12, None)
            self.inject = None
            actual = wanted[:n] + self.buf[n:]
            if n < 12:
                self.split = [self.pair(v) for v in (self.buf, wanted)]
            stop = t + BEFORE + (n + 2) * 90 + self.p.extra_us
            self.schedule(stop, "stop", actual)
            read = bytearray(actual)
            if flip is not None:
                read[flip // 8] ^= 1 << (flip % 8)
            ok = n == 12 and API.verify_bank(wanted, bytes(read), len(read))
            self.last_read = CHECK + self.p.extra_us if n == 12 else stop - t
            check = t + self.last_read
            if self.last_read >= 10000:
                raise ValueError("I2C exceeds modeled control period")
            if ok:
                self.prior = next_offset
                self.schedule(check, "permit", True)
            else:
                self.failure = "bus"
                self.latched = True
                self.schedule(check, "permit", False)
        else:
            # Immediate inhibit at the software stop boundary.
            check = t
            self.schedule(t, "permit", False)
        if self.failure and self.failed_at is None:
            self.failed_at = now
        if not enabled or self.failure:
            if self.prior != IDLE:
                self.disabled = int(check // 1000)
            self.prior = IDLE
        # Consume this interval. Mechanical actuation uses the previous
        # boundary and thus never anticipates an unfinished pulse.
        end = t + 10000
        while self.events and self.events[0][0] < end:
            at, _, what, data = heappop(self.events)
            self.advance(at)
            self.event(what, data)
        self.advance(end)
        previous = self.voltage
        self.voltage = self.rail(end)
        if self.p.bleeders:
            # Charge over this control interval. Sub-ms peaks are assessed
            # separately at the fastest accepted slew in bleed_study.py.
            self.charge = max(0, self.voltage - previous) * self.p.capacitance / 10000
            on = self.power or self.off + self.p.tail_us >= t
            if self.p.close_us:
                # Bound input draw on any frame overlapping the leading
                # edge. The load after shutoff is local capacitor current.
                # Assume the fastest contact can reclose before U7 opens.
                self.led_A = self.p.led_A if on else 0.0
                on = on and (self.on+self.p.open_us >= t or self.off+self.p.tail_us >= t)
            self.bleed_A = tuple(
                self.p.output / r if on else 0.0 for r in self.p.bleeders
            )
            if self.p.close_us and self.led_A:
                self.bleed_A = tuple(x+self.p.output/9800 for x in self.bleed_A)
        self.pulses = self.q and self.latest is not None
        live = (
            self.latest is not None
            and self.voltage >= self.p.cutoff
            and end - self.last_pair <= self.p.decoder_ms * 1000
        )
        self.drive = self.latest if live else None
        return not self.failure

    @property
    def return_low(self):
        return self.loop and (self.drain_trip or self.broken)

    def apply(self, r):
        on = r.armed and r.ctrl.jaw_phase not in (WAIT, READY)
        self.current = self.drive
        self.current_pulses = self.pulses
        self.current_pan = self.pan
        if not self.command(
            r.now,
            on,
            1500 + int(400 * r.out[4]),
            r.ctrl.jaw_width(True),
            r.ctrl.jaw_phase == OPENING,
        ):
            bus = self.failure == "bus"
            API.servo_fault(r.ctrl.obj, int(bus), r.now)
            r.ctrl.state = 7 if bus else 5
            r.armed = False
            r.out = [0.0] * 6

        if self.loop and self.permit and r.armed:
            API.confirm_power(r.ctrl.obj,r.now+10)
        if self.return_low and (r.armed or r.ctrl.brake):
            # A comparator edge can occur between two 10 ms samples.
            # Report lockout by the next boundary and coast the drive.
            r.ctrl.lose_return(r.now+10)
            r.armed = False
            r.out = [0.0] * 6

    def state(self):
        closed = not self.p.close_us or (self.time < self.on+self.p.open_us if self.power else self.time >= self.off+self.p.close_us)
        return dict(
            permit=self.permit,
            run=self.q,
            power=self.power,
            voltage=round(self.voltage, 4),
            rc=round(self.rc, 3),
            counts=self.latest if self.drive else None,
            delivered=self.accepted,
            read_us=self.last_read,
            trip_ms=self.failed_at,
            latched=self.latched,
            split=self.mixed,
            error_us=round(self.max_error_us, 3),
            # The scope can still see capacitor current through R3-R6
            # after the upstream source has stopped supplying the bank.
            bleed_mA=round(sum(self.voltage / r for r in self.p.bleeders) * 1000, 2) if closed else 0,
            dark=closed if self.p.close_us else None,
            drain_trip=self.drain_trip,
            loop=self.loop, return_low=self.return_low, cut_us=self.cut_us,
            contact_stuck=self.stuck,
            led_mA=round(1000*self.p.led_A, 2) if self.power else 0,
        )


def install(r, timing=Timing(), record=False, *, edge=False):
    supply = r.drive_supply
    supply.window_board = True
    supply.servo_setting = timing.output
    supply.extra_logic_A = 0.040
    if edge:
        from edge_pwm import EdgeGate
        r.gate = EdgeGate(timing, record)
    else:
        r.gate = Gate(timing, record)
    if r.tool:
        r.tool.wide_open = True
    return r.gate
