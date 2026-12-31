"""B15 echo generator for the compact rig. Times in microseconds, lengths in metres."""
from ctypes import c_uint32
from math import sqrt
from weakref import finalize

from control import API

MODES=("normal","missing","short","long","held","late","duplicate","frozen","jitter")


class Capture:
    def __init__(self):
        self.ptr=API.make_sonar()
        finalize(self,API.free_sonar,self.ptr)
        self.words=(c_uint32*6)()

    def start(self,t,high=False):
        return bool(API.sonar_start(self.ptr,t,high))

    def edge(self,t,high):
        API.sonar_edge(self.ptr,t,high)

    def read(self,t,ctrl=None,ticks=(0,0,0,0)):
        return API.sonar_read(self.ptr,t,self.words,ctrl.obj if ctrl else None,(c_uint32*4)(*ticks))

    def state(self):
        phase,error,width,pulse,age,blocked=self.words
        return dict(phase=("empty","wait","high","complete","rejected")[phase],
                    error="unchanged" if blocked else ("","held high","edge order","missing rise","pulse width","expired")[error],
                    width_us=width,guard_us=pulse,age_us=None if age==0xffffffff else age)


def speed(temp):
    return 331.3*sqrt(1+temp/273.15)


def waveform(t,metres,temp=20.,bias=0,mode="normal"):
    """TTL transition times at the input. The nominal 300 us delay is assumed."""
    up=t+300
    if mode=="missing" or metres is None:return []
    if mode=="frozen":return [(up,1),(up+2800,0)]
    if mode=="jitter":return [(up,1),(up+2800+(t//1000%37)-18,0)]
    if mode=="held":return [(up,1)]
    if mode=="short":return [(up,1),(up+60,0)]
    if mode=="late":return [(t+8000,1),(t+11000,0)]
    if mode=="long":return [(up,1),(up+38000,0)]
    if mode=="duplicate":return [(up,1),(up+100,0),(up+240,1),(up+3240,0)]
    if mode!="normal":raise ValueError(mode)
    if not .02<=metres<=4.:return []
    return [(up,1),(up+round(2.e6*metres/speed(temp))+bias,0)]


class Ranging:
    """Simulate actual trigger phases, pulse flight and 10 ms control sampling.

    A ray is taken at the current physics frame for each trigger since the
    prior frame. The sampled pose can lag or lead launch by up to one tick.
    The legacy receiver is used only as an offline comparison.
    """
    def __init__(self,*,legacy=False,temp=20.,bias=0,phase=0,period=65000):
        self.capture=Capture()
        self.temp=temp
        self.bias=bias
        self.legacy=legacy
        self.mode="normal"
        self.start_at=0
        self.next_us=phase
        self.period=period
        self.pending=[]
        self.line=0
        self.rise=self.stamp=self.width=0
        self.last_trigger=None
        self.fault_at=None
        self.cm=0.

    def drain(self,t):
        while self.pending and self.pending[0][0]<=t:
            at,high=self.pending.pop(0)
            if high==self.line:continue
            self.line=high
            self.capture.edge(at,high)
            if high:self.rise=at
            elif 100<at-self.rise<24000:
                self.width=at-self.rise
                self.stamp=at

    def step(self,ms,ray,ctrl=None,ticks=(0,0,0,0)):
        t=ms*1000
        while self.next_us<=t:
            at=self.next_us
            self.next_us+=self.period
            self.drain(at)
            active=self.mode if at>=self.start_at else "normal"
            if active!="normal" and self.fault_at is None:self.fault_at=at
            if self.capture.start(at,self.line):
                self.last_trigger=at
                self.pending.extend(waveform(at,ray(),self.temp,self.bias,active))
        self.drain(t)
        guarded=self.capture.read(t,ctrl,ticks)
        self.cm=(self.width*.01715 if self.stamp and t-self.stamp<180000 else 0.) if self.legacy else guarded
        return self.cm

    def state(self):
        return dict(**self.capture.state(),case=self.mode,cm=self.cm,trigger_us=self.last_trigger,
                    fault_us=self.fault_at)
