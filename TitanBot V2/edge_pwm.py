"""AA01. A single falling edge transfers the pulse from J5 to J6."""
from ctypes import create_string_buffer
from functools import lru_cache
from math import radians

from control import API
from verified_pwm import Gate, IDLE


@lru_cache(16384)
def bank(pan, offset, opening=False, prior=IDLE, last_pan_low=147):
    buf = create_string_buffer(16)
    value = API.frame_edge(buf, pan, offset, int(opening), prior, last_pan_low)
    if value == IDLE:
        raise ValueError("Invalid AA01 frame")
    return value, buf.raw


def counts(buf):
    # LED2 is a fixed window programmed at setup. P1 must already be high
    # before the opening of that window. Derive both edges from raw bytes.
    start, handoff, guard, end = [int.from_bytes(buf[i:i+2], "little") for i in (4,6,8,10)]
    if not 32 < start < guard < handoff < end < 4096:
        raise ValueError("P1 does not cover the start of P2")
    return handoff - start, end - handoff


class EdgeGate(Gate):
    paired_jaws = True
    encode = staticmethod(bank)
    pair = staticmethod(counts)

    def __init__(self,*args,**kwargs):
        super().__init__(*args,**kwargs)
        self.falls = []
        self.pending = None
        self.incomplete = 0
        self.handoffs = 0
        self.partial_left = 0

    def event(self,what,data):
        if what == "rise" and data == 1 and self.q:
            # The U1 end-of-LOW model samples OFF once at the P1 rise.
            # A later I2C STOP cannot change the current high interval.
            pair = counts(self.buf)
            self.schedule(self.time + pair[0]*self.tick, "handoff", pair)
            self.schedule(self.time + sum(pair)*self.tick, "pair", pair)
            self.log(what)
            return
        if what == "handoff":
            if self.q:
                self.handoffs += 1
                self.falls.append((self.time,0,data[0]))
                self.pending = data[0]
            else:
                self.partial_left += 1
            self.log(what)
            return
        if what == "pair":
            if self.q:
                assert self.pending == data[0]
                self.falls.append((self.time,1,data[1]))
            elif self.pending is not None:
                self.incomplete += 1
            self.pending = None
        super().event(what,data)

    def apply(self,r):
        # A left command may already have arrived at the last plant boundary.
        self.falls.clear()
        if self.pending is not None:
            self.falls.append((self.time,0,self.pending))
        super().apply(r)

    def advance_jaws(self,r,sub):
        # The ordinary 10 ms boundary supplies power/decoder state. During
        # steady operation, let each decoder latch at its own falling edge.
        if self.current is None or not self.falls:
            return
        now = r.now*1000 + sub*r.dt*1e6
        while self.falls and self.falls[0][0] <= now:
            _,i,ticks = self.falls.pop(0)
            s = 1-2*i
            r.d.ctrl[4+i] = (radians(r.tool.g.travel+s*r.tool.skew) * s *
                             (ticks-307)*20000/(130*4096))

    def state(self):
        return dict(super().state(),edge=True,handoffs=self.handoffs,incomplete=self.incomplete)
