"""4195 operating point shared by interactive MuJoCo and the course replay."""
import math
from types import SimpleNamespace
from lab import Bench

class Feedback:
    def __init__(self,r):
        self.channels=[SimpleNamespace(count=0,travel=0,motor=0,hub=0,dir=0,
            seeking=False,ramp=0,origin=0,loaded=0,rpm=0,previous=0) for i in r.q]
        r.encoders=self.channels
        self.play=dict((i,q) for i,q,_ in r.play_indices)
        self.supply=r.drive_supply

    def sample(self,r):
        for i,ch in enumerate(self.channels):
            if not r.encoder_mask & (1<<i):continue
            shaft=r.d.qpos[r.q[i]]
            load=shaft+r.d.qpos[self.play[i]] if i in self.play else shaft
            ch.motor=round(shaft*576/math.tau)
            hub=round(load*64/math.tau)
            ch.travel+=abs(hub-ch.hub)
            ch.count=ch.travel*20//64
            ch.hub=hub

    def control(self,r):
        # Follow dual.h take-up, slew and overspeed trim. This fixture does
        # not simulate UART faults or certify the bench admission sequence.
        cap=.60 if r.volts<10.4 or abs(r.amps)>3.95 else .70 if r.volts<10.75 or abs(r.amps)>3.6 else .82
        for i,ch in enumerate(self.channels):
            u=r.out[i]
            sign=int(u>.04)-int(u<-.04)
            ch.rpm=.75*ch.rpm+.25*(ch.motor-ch.previous)*6000/576
            ch.previous=ch.motor
            if sign!=ch.dir:
                ch.dir=sign
                ch.origin,ch.loaded=ch.motor,ch.hub
                ch.seeking=bool(sign)
                ch.ramp=0
            if sign*(ch.motor-ch.origin)>=2 and sign*(ch.hub-ch.loaded)>0:
                ch.seeking=False
            ch.ramp=min(abs(u),ch.ramp+.048,.30 if ch.seeking else cap)
            trim=max(0,(sign*ch.rpm-145*abs(u))*.0025)
            r.out[i]=sign*min(ch.ramp,max(0,abs(u)-trim))

    def report(self):
        return dict(motor576=[w.motor for w in self.channels],
                    hub64=[w.hub for w in self.channels],VM=self.supply.vm)

class StudioBench(Bench):
    def fit_supply(self,seed):
        super().fit_supply(seed)
        r=self.r
        supply=r.drive_supply
        supply.vm=supply.setpoint=supply.low=supply.high=5.
        from dataclasses import replace
        supply.servo_setting=5.324
        r.gate.p=replace(r.gate.p,output=supply.servo_setting)
        supply.extra_logic_A+=.05
        r.R=5/.6
        # Effective output-side back EMF and torque are separate estimates
        # because gearbox losses are not identified. 155 rpm study corner.
        r.K=(5-.075*r.R)*60/(math.tau*155)
        r.torque_per_amp=.105
        r.quadrature=Feedback(r)

def replay():
    import compact_demo as course
    from compact4195.viewer_build import read,put
    from compact4195.viewer_release import vehicle_sources
    def steer(t,reference,xy,heading):
        axes=course.command(t,reference,xy,heading)
        # Arrest residual rotation during the stationary entry and exit.
        if reference[-1]=="360° pivot" and reference[2]>math.tau-.10:
            axes[2]=max(-.8,min(.8,(reference[3]+17*(reference[2]-heading.yaw)+.31*(reference[3]-heading.rate))/1.52))
        if reference[-1]=="Settle":
            axes[2]=max(-.18,min(.18,(11*(reference[2]-heading.yaw)-.25*heading.rate)/1.52))
        return axes
    with course.Fixture() as device:
        rows=course.simulate(device,StudioBench,steer)
    put("compact-demo",dict(sources=vehicle_sources(),model=read("af-model")["sha256"],dt=course.DT,
                            **course.analyze(rows),frames=rows))

if __name__=="__main__":replay()
