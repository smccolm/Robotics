"""Portable wheel speed loop, also used unchanged by the desktop model."""
from math import pi
def clamp(v,limit):return max(-limit,min(v,limit))

class Regulator:
    def __init__(self,c):
        self.radius=c['radius']*.001
        self.k=(c['track']+c['axle'])*.001
        self.ticks=c['ratio']*c['edges']/(2*pi)
        self.kv=c['vref']*60/(2*pi*c['rpm'])
        self.cut=c['cutoff']
        self.speed=[0.]*4
        self.acc=[0.]*4
        self.sign=[0]*4
        self.still=[0]*4
        self.fault=''
        self.under=0
        self.duty=[0.]*4

    def update(self,cmd,counts,bus,dt=.02):
        f,s,r=cmd
        self.under=self.under+dt if bus<self.cut else 0
        if self.under>.1:self.fault='Battery cutoff'
        if bus>6.05 or bus<3.2:self.fault='Supply range'
        if dt>.065:self.fault='Watchdog'
        for i,(y,w) in enumerate([(-1,-1),(1,1),(1,-1),(-1,1)]):
            target=(f+y*s+w*self.k*r)/self.radius
            rate=counts[i]/self.ticks/dt
            self.speed[i]=.6*rate+.4*self.speed[i]
            self.still[i]=self.still[i]+dt if abs(self.duty[i])>.26 and abs(counts[i])<2 else 0.
            if self.still[i]>=.18:self.fault='Encoder / stall '+str(i+1)
            err=target-self.speed[i]
            if target*self.sign[i]<=0:self.acc[i]=0.
            self.sign[i]=target
            self.acc[i]=clamp(self.acc[i]+.24*dt*err,.24)
            requested=target*self.kv/max(3.5,bus)+.023*err+self.acc[i]
            if abs(target)<.01:requested=0.
            self.duty[i]=clamp(self.duty[i]+clamp(requested-self.duty[i],.095),.68)
        if self.fault:self.duty=[0.]*4
        return self.duty
