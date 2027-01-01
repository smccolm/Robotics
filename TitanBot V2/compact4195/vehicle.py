"""4195 operating point shared by interactive MuJoCo and the course replay."""
import math
from types import SimpleNamespace
from lab import Bench
from wheel_drive import Drive


from functools import lru_cache
from dataclasses import replace
from .viewer_release import read
from .hub import Reader


@lru_cache(maxsize=1)
def p60_inertia():
    wheel=read("compact-wheels")
    if wheel["variant"]!="P60":raise ValueError("Rebuild P60 wheel library")
    return wheel["inertia"]


class P60Drive(Drive):
    def contact_nodes(self):
        # Clip the support angles to the actual ends of the 24 mm tread.
        # A full 40 degree sector would put the last tangency at s=13.64.
        import mecanum as g
        half_length=-read("compact-wheels")["geometry"]["silicone"][2][2]
        lo,hi=0.,g.ALPHA
        for _ in range(48):
            mid=.5*(lo+hi)
            if g.tangent(mid)[0]>half_length:hi=mid
            else:lo=mid
        for i in range(self.count):
            t=lo*(2*i/(self.count-1)-1)
            yield g.WHEEL_RHO*math.tan(t), g.R-g.WHEEL_RHO/math.cos(t)

    @property
    def inertia(self):
        return dict(p60_inertia())


PACK=.15  # ohm sensitivity at the wrap, pending pulse test
AH=3.35  # minimum rated


class Feedback:
    def __init__(self,r):
        self.channels=[SimpleNamespace(count=0,travel=0,motor=0,hub=0,dir=0,
            seeking=False,ramp=0,origin=0,loaded=0,rpm=0,previous=0) for i in r.q]
        r.encoders=self.channels
        self.readers=[Reader(1 if i%2==0 else -1) for i in range(len(r.q))]
        self.play=dict((i,q) for i,q,_ in r.play_indices)
        self.supply=r.drive_supply

    def sample(self,r):
        for i,ch in enumerate(self.channels):
            if not r.encoder_mask & (1<<i):continue
            shaft=r.d.qpos[r.q[i]]
            load=shaft+r.d.qpos[self.play[i]] if i in self.play else shaft
            ch.motor=round(shaft*576/math.tau)
            hub=self.readers[i].measure(load)
            ch.travel+=abs(hub-ch.hub)
            ch.count=ch.travel*20//64
            ch.hub=hub

    def control(self,r):
        # Follow dual.h take-up, slew and overspeed trim. This fixture does
        # not simulate UART faults or certify the bench admission sequence.
        cap=.4 if r.volts<10.5 or abs(r.amps)>3.95 else .5 if r.volts<10.9 or abs(r.amps)>3.6 else .6
        peak=max(abs(u) for u in r.out)
        scale=min(1.,.82/max(peak,.001),4*cap/max(sum(abs(u) for u in r.out),.001))
        for i,ch in enumerate(self.channels):
            u=r.out[i]*scale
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
            ch.ramp=min(abs(u),ch.ramp+.048,.30 if ch.seeking else .82)
            trim=max(0,(sign*ch.rpm-145*abs(u))*.0025)
            r.out[i]=sign*min(ch.ramp,max(0,abs(u)-trim))

    def report(self):
        return dict(motor576=[w.motor for w in self.channels],
                    hub64=[w.hub for w in self.channels],VM=self.supply.vm)

class StudioBench(Bench):
    def wheelset(self):
        drive=super().wheelset()
        # The first angle is rotor motion referred through the nominal gear
        # ratio. The second is the actual output, magnet and clamped wheel.
        # Use the existing play joint for 5 deg full gearbox lash (assumed).
        from .p60_studio import mount,HANDS
        # Match the installed shaft heights relative to the 15.15 mm datum.
        offsets=tuple(mount(corner)[2,3]-15.15 for corner in HANDS)
        level=replace(drive.level,realized=offsets) if drive.level else None
        drive=replace(drive,level=level,wheels=tuple(
            replace(w,free=math.radians(2.5),seat=0.,phase=0.,offset=0.,dr=0.,travel=0.) for w in drive.wheels))
        return P60Drive(**vars(drive))

    def fit_supply(self,seed):
        super().fit_supply(seed)
        r=self.r
        # Plain 2 mm journal and narrow printed thrust land. Trial friction
        # coefficient pending spin-down measurements on the actual bush lot.
        if r.wrench_probe is not None:
            r.wrench_probe.grease=0.
            r.wrench_probe.mu=.06
            r.wrench_probe.journal_mm=1.
            r.wrench_probe.thrust_mm=1.30
        # Contact compliance on the tread alone. At rest the 4-corner mean
        # is 0.1756 mm vs 0.176 mm in the phase-zero 6 MPa column study.
        for n in r.roll_ids.ravel():
            start=r.m.body_geomadr[n]
            end=start+r.m.body_geomnum[n]
            r.m.geom_solref[start:end,0]=.01825
            r.m.geom_solimp[start:end,:3]=[.87,.96,.0005]
        supply=r.drive_supply
        supply.pack_R,supply.capacity_Ah,supply.mj1=PACK,AH,True
        supply.vm=supply.setpoint=supply.low=supply.high=5.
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
        # Begin taking up play before the lateral launch. Keep the ordinary
        # 120 ms preview in curves and during the stationary pivot.
        preview=16 if reference[-1] in ("Square corner","Strafe") else 12
        axes=course.command(t,reference,xy,heading,preview=preview)
        # Arrest residual rotation during the stationary entry and exit.
        if reference[-1]=="360° pivot" and reference[2]>math.tau-.10:
            axes[2]=max(-.8,min(.8,(reference[3]+20*(reference[2]-heading.yaw)+.31*(reference[3]-heading.rate))/1.52))
        if reference[-1]=="Settle":
            axes[2]=max(-.18,min(.18,(11*(reference[2]-heading.yaw)-.25*heading.rate)/1.52))
        elif reference[-1]!="360° pivot":
            axes[2]=max(-.65,min(.65,(7*(reference[2]-heading.yaw)-.18*heading.rate)/1.52))
        return axes
    with course.Fixture() as device:
        rows=course.simulate(device,StudioBench,steer)
    put("compact-demo",dict(sources=vehicle_sources(),model=read("af-model")["sha256"],wheel=read("compact-wheels")["sha256"],dt=course.DT,
                            **course.analyze(rows),frames=rows))

if __name__=="__main__":replay()
