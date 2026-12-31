"""V2: the same controller as the MCU, sampled RF, PWM-averaged motors and MuJoCo."""

import math
import random
import wheel_drive
import sys
from xml.etree import ElementTree as ET

import mujoco as mj
import numpy as np

from optics import Encoder, limits
from control import TRIPS, Controller
from airflow import point, RATED
import cooling_loop

from design import MASS, PWM, ROOT, ROLLERS, WHEEL_RHO, MOTOR_Y

sys.path.insert(0, str(ROOT.parent / "Simulation"))
import dynamics as base

NORMAL_FLOW = point()["delivered"]
RESTRICTED_FLOW = point(free=0.12)["delivered"]


def model(mass, mu, fixture=None, drive=None, rear=False):
    root = ET.fromstring(base.build_xml())
    for i in range(len(base.BLOCKS)):
        root.find(f".//geom[@name='block{i}']").set("group", "1")
    chassis = root.find('.//body[@name="chassis"]')
    # Keep the sibling plant unmodified. The FIT0765/66 pair has nine rollers.
    for wi, wn in enumerate(base.WHEELS):
        hub = chassis.find(f'body[@name="{wn}"]')
        x, y, z = map(float, hub.get("pos").split())
        if drive and drive.level:
            z+=drive.level.offsets[wi]*.001
        hub.set("pos", base.vec(x, math.copysign(MOTOR_Y * 0.001, y), z))
        if drive is not None:
            mass -= wheel_drive.configure(hub, wi, drive)
            continue
        # Frozen F contact centres for reproducing the archived studies.
        for i, roller in enumerate(hub.findall("body")):
            if i >= ROLLERS:
                hub.remove(roller)
                continue
            a = 2 * math.pi * i / ROLLERS
            roller.set(
                "pos",
                base.vec(-WHEEL_RHO * 0.001 * math.sin(a), 0, -WHEEL_RHO * 0.001 * math.cos(a)),
            )
            roller.set("euler", base.vec(0, a, 0))
            for geom, coord in zip(
                roller.findall("geom"), np.linspace(-12.5, 12.5, len(base.STATIONS))
            ):
                v = coord * 0.001 / math.sqrt(2)
                geom.set("pos", base.vec(v, v * base.HAND[wi], 0))
                geom.set("size", base.vec(0.03 - math.hypot(WHEEL_RHO * 0.001, v)))
    if drive is not None and drive.three_series:
        # Delta relative to L's pack/slide. Leave base body, inertia and
        # wheel geometry untouched. A fixed child carries the extra mass.
        from series_pack import MASS_KG
        delta = ET.SubElement(chassis,"body",name="series_mass",pos="0 0 .01545")
        sizes=(.058,.070,.0225)
        inert=[MASS_KG*sum(d*d for j,d in enumerate(sizes) if i!=j)/12 for i in range(3)]
        ET.SubElement(delta,"inertial",mass=str(MASS_KG),pos="0 0 0",diaginertia=base.vec(*inert))
    if drive is None:
        mass -= 4 * (0.028 + ROLLERS * 0.0016)
    chassis.find("inertial").attrib.update(
        mass=str(mass),
        pos=".007 0 .028",
        diaginertia=base.vec(mass * 0.0024, mass * 0.0075, mass * 0.0079),
    )
    root.find("./default/geom").set("friction", base.vec(mu, 0.001, 0.0001))
    chassis.find('./geom[@name="shell"]').attrib.update(pos="0 0 .034", size=".132 .043 .049")
    chassis.find('./geom[@name="plate"]').set("size", ".132 .043 .0015")
    ET.SubElement(
        chassis, "geom", type="box", name="camera", pos=".106 0 .111", size=".014 .016 .022"
    )
    if drive and drive.level:
        drive.level.attach(chassis,base.vec)
    if rear:
        if rear in ("compact","af_copper","af_live","ag_live"):
            from compact_mount import attach
        elif rear=="guard":
            from guard import attach
        else:
            from rear_mount import attach
        attach(chassis,base.vec)
    if fixture is not None:
        fixture.attach(root, chassis)
    else:
        for y in (-0.022, 0.022):
            ET.SubElement(
                chassis, "geom", type="box", pos=base.vec(0.153, y, 0.067), size=".021 .007 .004"
            )
    return mj.MjModel.from_xml_string(ET.tostring(root, encoding="unicode"))


def link(distance, shadow=0, gain=0, excess=0):
    # Channel 6, indoor log-distance surrogate. Threshold is an operating
    # assumption for a chosen rate and interference environment, not sensitivity.
    fspl = 20 * math.log10(4 * math.pi * 2.437e9 / 299792458)
    dbm = 12 + gain - fspl - 27 * math.log10(max(1, distance)) - 4 - shadow - excess
    return dbm, 1 / (1 + math.exp(min(60, max(-60, (dbm + 78) / 2.3))))


def winding(duty, omega, v, R=4.0, K=0.205, ind=190e-6):
    # Analytic periodic RL solution. Drive/coast H-bridge with return clamp.
    # R includes the high-side and low-side FET resistance while driving.
    if abs(duty) < 1e-6:
        return 0.0, 0.0, 0.0
    sign = math.copysign(1, duty)
    e = omega * K * sign
    ton = abs(duty) / PWM
    toff = 1 / PWM - ton
    a, b = R + 0.36, R + 0.10
    ion = max(0, (v - e) / a)
    ioff = min(-0.01, (-v - e - 1.1) / b)
    f = math.exp(-ton * a / ind)
    g = math.exp(-toff * b / ind)
    i0 = max(0, (ion * (1 - f) * g + ioff * (1 - g)) / (1 - f * g))
    peak = i0 * f + ion * (1 - f)
    decay = min(toff, ind / b * math.log1p(peak / -ioff))
    q_on = ion * ton + (i0 - ion) * (1 - f) * ind / a
    q_off = ioff * decay + (peak - ioff) * (1 - math.exp(-b * decay / ind)) * ind / b
    return sign * (q_on + q_off) * PWM, (q_on - q_off) * PWM, peak


class Rig:
    def __init__(
        self,
        seed=5,
        mass=MASS,
        mu=0.85,
        soc=0.84,
        wire=0.147,
        R=4.0,
        K=0.205,
        distance=8,
        shadow=3,
        extra=0,
        ambient=28,
        hot=False,
        burst=False,
        coast=False,
        fixture=None,
        drive=wheel_drive.Drive(),
        rear=False,
    ):
        self.ctrl = Controller(coast)
        self.tool = None
        self.gate = None
        self.drive_supply = None  # Optional external VM study, independent of the pack monitor.
        self.rng = random.Random(seed)
        self.drive = drive
        self.power_sample = None
        self.metered = bool(drive and drive.metered)
        if self.metered:
            import meter
            self.meter = meter
            self.ctrl.use_metered()
        elif drive and drive.buffered:
            self.ctrl.use_buffered()
        if drive and drive.transitions:
            self.ctrl.transitions(drive.transitions)
        self.m = model(mass, mu, fixture, drive, rear)
        self.dt = self.m.opt.timestep
        self.substeps = round(0.010 / self.dt)
        assert abs(self.substeps * self.dt - 0.010) < 1e-10
        self.d = mj.MjData(self.m)
        self.j = np.array([self.m.joint(n).id for n in base.WHEELS])
        self.q = self.m.jnt_qposadr[self.j]
        self.v = self.m.jnt_dofadr[self.j]
        self.roll = np.array(
            [
                [self.m.jnt_qposadr[self.m.joint(f"{n}_{j}").id] for j in range(ROLLERS)]
                for n in base.WHEELS
            ]
        )
        if drive and drive.level:
            self.plate_forces=np.zeros((round(.10/self.dt),4))
            self.force_index=0
            self.roll_ids=np.array([[self.m.body(f"{w}_{i}").id for i in range(ROLLERS)] for w in base.WHEELS])
        self.play_indices = (
            []
            if drive is None
            else [
                (
                    i,
                    self.m.jnt_qposadr[self.m.joint(n + "_lash").id],
                    self.m.jnt_dofadr[self.m.joint(n + "_lash").id],
                )
                for i, n in enumerate(base.WHEELS)
                if drive.wheels[i].free
            ]
        )
        self.axial = [self.m.joint(name+"_axial").id for name in base.WHEELS] if drive and drive.retained and all(w.travel for w in drive.wheels) else []
        self.axial_pos=self.m.jnt_qposadr[self.axial]
        self.peak_stop=np.zeros((2,4))
        self.extreme_travel=np.zeros((2,4))
        self.thrust=np.zeros(4)
        self.axle_trace=None
        self.wrench_probe = None
        if drive and drive.rolling:
            from journal_drag import Bearing, CASES, GREASE
            self.wrench_probe = Bearing(CASES[drive.drag_case][1], GREASE[drive.drag_case])
        self.seated = bool(drive and drive.seated)
        if self.seated:
            self.rims = np.array([self.m.body(n+"_tread").id for n in base.WHEELS])
            self.outboard = np.array([1, -1, 1, -1])
        self.now = 0
        self.soc = soc
        self.wire = wire
        self.R = R
        self.compact = rear in ("af_live","ag_live")
        self.ag=None
        if rear=="ag_live":
            from ag_plant import Pair,FITTED
            self.ag=Pair(ambient,cooler=FITTED)
        if rear=="af_copper":
            from compact_mount import motor_resistance
            self.af_R=motor_resistance()
        else:
            self.af_R=None
        self.K = K
        self.ambient = ambient
        self.temp = 75.0 if hot else ambient
        self.volts = self.meter.ocv(soc) if self.metered else 6.4 + 2 * soc
        self.low = self.volts
        self.amps = 0.0
        self.peak = 0.0
        self.max_a = 0.0
        self.rssi = 0
        self.gap = 0
        self.dropped = 0
        self.distance = distance
        self.shadow = shadow
        self.extra = extra
        self.burst = burst
        self.fade = 0
        self.flags = 7
        self.signal = True
        self.radio = None
        self.rf_loss = 0.
        self.jammed = False
        self.fan = True
        self.inlet_obstructed = False
        self.blower_rpm = float(RATED)
        self.fg_phase = 0.0
        self.flow = NORMAL_FLOW
        self.local = None
        self.sensors = None
        if self.metered and drive.transitions == 10:
            self.sensors = cooling_loop.Sensors(self.ctrl,self.temp)
            self.sensors.settle(self.temp,self.ambient)
        self.override = None
        self.axes = [0.0] * 5
        self.out = [0.0] * 6
        self.encoders = [Encoder() for _ in self.q]
        if drive and drive.level:
            from axle import READ_RADIUS
            for ch,h in zip(self.encoders,drive.level.offsets):
                ch.angle=ch.zero=math.atan2(h,READ_RADIUS)
        self.encoder_mask = 0xF
        self.stray_uA = 0
        self.ranger = None
        self.range = 4.0
        self.collision = False
        self.armed = False
        mj.mj_forward(self.m, self.d)

    def set_stray(self, microamps):
        # Lab-only light on the four nominal channels. Keep shaft and counter
        # state. A saturated low cannot arm a rising transition.
        if microamps == self.stray_uA:
            return
        self.stray_uA = microamps
        for ch in self.encoders:
            ch.limits = limits(dark=1e-7 + microamps * 1e-6)
            if ch.limits is None:
                ch.high = False

    @property
    def ticks(self):
        return np.array([ch.count for ch in self.encoders], dtype=np.uint32)

    def sonar(self):
        rot = self.d.xmat[1].reshape(3, 3)
        # AF sonar can faces are at x=143.7, z=25 in the CAD frame.
        origin = self.d.xpos[1] + rot @ [.1437 if self.ranger else .142, 0, .00985]
        mask = np.array([0, 1, 0, 0, 0, 0], np.uint8)
        hits = [
            mj.mj_ray(
                self.m,
                self.d,
                origin,
                rot @ [math.cos(a), math.sin(a), 0],
                mask,
                1,
                -1,
                np.empty(1, np.int32),
            )
            for a in np.linspace(-math.pi / 24, math.pi / 24, 7)
        ]
        if self.ranger:
            return min((float(h) for h in hits if h>=0),default=None)
        return min([h for h in hits if h > 0] + [4.0])

    def arm(self):
        self.axes = [0.0] * 5
        if self.gate and self.gate.loop and (self.gate.return_low or not self.flags & 1):
            return False
        if not self.signal or self.gate and self.gate.latched:
            return False
        self.armed = self.radio.operator(self.now,1) if self.radio else self.ctrl.send(self.now, 1)
        return self.armed

    def stop(self):
        if self.radio:
            self.radio.operator(self.now,0)
        else:
            self.ctrl.send(self.now, 0)
        self.armed = False
        self.axes = [0.0] * 5
        self.out = [0.0] * 6

    def step(self):
        c = self.ctrl
        if self.now % 20 == 0:
            if self.burst and self.now % 200 == 0:
                self.fade = self.rng.gauss(0, 4)
            self.rssi, loss = link(
                self.distance, self.shadow + self.fade + self.rng.gauss(0, 2), excess=self.extra
            )
            if self.radio:
                self.rf_loss=loss
            elif not self.signal or self.rng.random() < loss:
                self.dropped += 1
                self.gap += 20
            else:
                self.gap = 0
                if self.armed:
                    c.send(self.now, 2, self.axes)
        if self.radio:
            phase=(self.now-(self.radio.epoch or 0))%20
            passed=self.signal and (self.radio.lossless or self.rng.random()>=self.rf_loss)
            if self.armed and not passed:self.dropped+=1
            self.radio.sample(self,uplink=phase==10 and passed,downlink=phase==0 and passed)
        if self.ranger:
            ray=self.sonar if self.override is None else lambda:self.override*.01
            self.range=self.ranger.step(self.now,ray,c,self.ticks)*.01
        elif self.now % 60 == 0:
            self.range = self.sonar()
        if self.drive is not None:
            c.strafe(self.drive.reserve if getattr(self.drive_supply, "installed", False) else 0.0)
        if self.sensors:
            self.sensors.step(self.now,int(self.fg_phase),self.temp,self.ambient)
        self.out = c.tick(
            self.now,
            self.volts,
            self.amps,
            self.temp,
            self.range * 100 if self.ranger or self.override is None else self.override,
            self.flags & ~1 if self.gate and self.gate.return_low else self.flags,
            self.ticks,
        )
        self.armed = c.state == 1
        if self.gate:
            self.gate.apply(self)
        if hasattr(self, "quadrature"):
            self.quadrature.control(self)
        brake = c.shorted
        # The optional payload model already includes pan current. An inhibited
        # PWM output cannot draw movement current from a stale drive request.
        accessory = 0.0
        if self.tool:
            accessory = self.tool(self)
        elif self.armed:
            if abs(self.out[4] - self.axes[3]) > 0.01:
                accessory += 0.26
            if abs(self.out[5] - self.axes[4]) > 0.01:
                accessory += 0.52
        # An assumed 180 ms rotor time constant. Fan-off removes its
        # estimated input from the existing 0.48 A idle allowance.
        target = RATED if self.fan else 0.0
        self.blower_rpm += (target - self.blower_rpm) * (1 - math.exp(-0.01 / 0.18))
        self.fg_phase += self.blower_rpm * 0.01 / 30
        self.flow = (
            (RESTRICTED_FLOW if self.inlet_obstructed else NORMAL_FLOW) * self.blower_rpm / RATED
        )
        cooling = 1 / 54 + (1 / 21 - 1 / 54) * self.flow / NORMAL_FLOW
        blower_credit = 0 if self.fan else 1.05 / (0.89 * max(4, self.volts))
        total_vm = 0.
        conduction = 0.
        bridge_loss = [0., 0.]
        record_loss = getattr(self.drive_supply, 'loss_trace', None)
        if self.metered and not getattr(self.drive_supply, "installed", False):
            raise ValueError("N requires the fitted 3.3 V supply")
        edge_tool = self.tool and self.gate and self.gate.paired_jaws
        stand_probe = getattr(self.tool, 'stand_probe', None) if self.now < 600 else None
        for sub in range(self.substeps):
            if edge_tool:
                self.gate.advance_jaws(self,sub)
            load = 0.48 + accessory - blower_credit
            heat = 0.0
            drive_load = 0.0
            for i, (u, idx) in enumerate(zip(self.out[:4], self.v)):
                series=self.R if self.af_R is None else self.R+self.af_R[i]
                if self.drive_supply is None:
                    current, bus, peak = winding(u, self.d.qvel[idx], self.volts, series, self.K)
                else:
                    current, bus, peak = self.drive_supply.coil(u, self.d.qvel[idx], series, self.K)
                if brake:
                    brake_r = self.drive_supply.brake_r if self.drive_supply else 0.36
                    current = -self.K * self.d.qvel[idx] / (series + brake_r)
                    peak = abs(current)
                self.d.ctrl[i] = getattr(self, "torque_per_amp", .0523) * current
                heat += 0.48 * current**2
                if record_loss is not None or self.sensors:
                    # Upper conduction estimate, max path resistance and
                    # instantaneous peak over each abbreviated PWM solution.
                    conduction += 0.65 * peak**2
                    if self.local:
                        bridge_loss[1-i%2] += 0.65*peak**2/self.substeps
                if self.drive_supply is None:
                    load += bus
                else:
                    drive_load += bus
                self.peak = max(self.peak, peak)
            if self.metered:
                supply = self.drive_supply
                supply.draw(supply.vin or self.volts, drive_load, self.dt)
                total_vm += supply.source
            else:
                if self.drive_supply is not None:
                    load += self.drive_supply.draw(self.volts, drive_load, self.dt)
                self.amps = load
                self.max_a = max(self.max_a, load)
                self.soc = max(0, self.soc - load * self.dt / (2.5 * 3600))
                self.volts = 6.4 + 2 * self.soc - self.wire * load
                self.low = min(self.low, self.volts)
            if not self.sensors:
                self.temp += self.dt * (heat + 0.32 - (self.temp - self.ambient) * cooling) / 7
            mj.mj_step(self.m, self.d)
            if stand_probe:
                stand_probe(self)
            if self.axial:
                self.observe_axles()
            elif self.seated:
                self.observe_seat()
            if self.jammed:
                self.d.qvel[self.v] = 0
                self.d.qpos[self.q] = 0
                for _, q, v in self.play_indices:
                    self.d.qpos[q] = 0
                    self.d.qvel[v] = 0
            if hasattr(self, "quadrature"):
                self.quadrature.sample(self)
            else:
                for i, ch in enumerate(self.encoders):
                    ch.advance(float(self.d.qpos[self.q[i]]), self.encoder_mask & (1 << i))
            if not self.collision:
                self.collision = bool((self.m.geom_group[self.d.contact.geom] == 1).any())
        if self.metered:
            vm = total_vm/self.substeps
            self.meter.update(self, vm)
            if self.local:
                ag=None
                if self.ag is not None:
                    # Same logic, servo and motor loads as meter.update, including
                    # reservoir leakage and the extra control load. No fan rpm
                    # shortcut around an obstructed inlet.
                    h=10+round(30*min(1.,max(0.,self.flow/NORMAL_FLOW)))
                    watts=((.90 if self.fan else .69)+getattr(supply,"extra_logic_A",0.))*self.gate.p.logic_v
                    servo_W=self.power_sample["servo_A"]*supply.servo_setting
                    motor_W=max(0.,vm)*supply.setpoint*(1/supply.eff-1)
                    heat=(watts/9,servo_W/9,.35*motor_W)
                    ag=self.ag.advance(heat,h)
                    self.power_sample["regulators"]=dict(h=h,loss=heat[:2],junction=ag[:2].tolist(),
                        deck=float(ag[2]),pads=ag[3:5].tolist(),bonds=ag[5:9].tolist(),sink=float(ag[9]))
                self.temp=self.local.advance(self.flow,self.fan,vm,supply,self.power_sample["servo_A"],bridge_loss,ag)
            elif self.sensors:
                g = cooling_loop.conductance(self.flow,.065)
                heat = cooling_loop.losses(vm,supply.setpoint,supply.eff,
                                            self.power_sample["servo_A"],conduction/self.substeps,self.fan)
                self.temp += ((self.ambient-self.temp)+heat/g)*(-math.expm1(-g*.01/9))
            if record_loss is not None:
                record_loss.append((vm, self.power_sample["servo_A"],
                                    conduction/self.substeps, self.amps, self.volts,
                                    self.power_sample["servo_V"], self.power_sample["logic_V"],
                                    self.wrench_probe.max_torque, self.wrench_probe.side_peak))
        self.now += 10

    def observe_seat(self):
        # Wrench on the complete wheel subtree by its parent. Sign-reverse
        # the linear force to get external demand on a seated joint.
        m, d = self.m, self.d
        mj.mj_rnePostConstraint(m, d)
        if self.drive.level:
            self.plate_forces[self.force_index]=d.cfrc_ext[self.roll_ids,5].sum(axis=1)
            self.force_index=(self.force_index+1)%len(self.plate_forces)
        if self.wrench_probe is not None:
            self.wrench_probe(self)
        force = d.cfrc_int[self.rims, 3:]
        self.thrust = -np.sum(force * d.xaxis[self.j], axis=1) * self.outboard
        np.maximum(self.peak_stop[0], -self.thrust, out=self.peak_stop[0])
        np.maximum(self.peak_stop[1], self.thrust, out=self.peak_stop[1])
        if self.axle_trace is not None:
            self.axle_trace.append(self.thrust)

    def observe_axles(self):
        # The generalized force includes floor contact. Select individual
        # unilateral limit rows and use their pre-integration direction.
        d=self.d
        self.thrust.fill(0)
        for row in np.flatnonzero(d.efc_type == mj.mjtConstraint.mjCNSTR_LIMIT_JOINT):
            joint=d.efc_id[row]
            if joint in self.axial:
                col=self.axial.index(joint)
                dof=self.m.jnt_dofadr[joint]
                # Dense small problem. Sparse mode uses a packed row.
                if mj.mj_isSparse(self.m):
                    a=d.efc_J_rowadr[row]
                    direction=d.efc_J[a]
                else:
                    direction=d.efc_J[row*self.m.nv+dof]
                face=int(direction<0)
                f=d.efc_force[row]
                self.peak_stop[face,col]=max(self.peak_stop[face,col],f)
                self.thrust[col]=(1 if face else -1)*f
        pos=d.qpos[self.axial_pos]
        self.extreme_travel[0]=np.minimum(self.extreme_travel[0],pos)
        self.extreme_travel[1]=np.maximum(self.extreme_travel[1],pos)
        if self.axle_trace is not None:
            self.axle_trace.append([self.d.time*1e3,*pos*1e3,*self.thrust])

    def pose(self):
        w, x, y, z = self.d.qpos[3:7]
        return (*self.d.qpos[:2], math.atan2(2 * (w * z + x * y), 1 - 2 * (y * y + z * z)))

    def state(self):
        lash = np.zeros(4)
        for i, q, _ in self.play_indices:
            lash[i] = self.d.qpos[q]
        return dict(
            **(self.quadrature.report() if hasattr(self,"quadrature") else {}),
            power=self.power_sample,
            t=self.now / 1000,
            stray_uA=self.stray_uA,
            pose=self.d.qpos[:7].tolist(),
            xyh=self.pose(),
            hubs=(self.d.qpos[self.q] + lash).tolist(),
            shafts=self.d.qpos[self.q].tolist(),
            play_deg=np.degrees(lash).tolist(),
            axial_mm=(self.d.qpos[self.axial_pos]*1000).tolist() if self.axial else [0]*4,
            axial_N=self.thrust.tolist(),
            pull_N=self.peak_stop[1].tolist(),
            rollers=self.d.qpos[self.roll].tolist(),
            rpm=(self.d.qvel[self.v] * 30 / np.pi).tolist(),
            out=self.out,
            V=self.volts,
            A=self.amps,
            degC=self.temp,
            local_C=self.ctrl.local_readings() if self.local else None,
            jaw_phase=self.ctrl.jaw_phase,
            guard=self.ctrl.response() if self.local and self.local.watch else None,
            cooling=self.ctrl.cooling_status(self.now) if self.sensors else None,
            cm=self.range * 100,
            sonar=self.ranger.state() if self.ranger else None,
            rssi=self.rssi,
            dropped=self.dropped,
            brake=self.ctrl.brake,
            gap=self.gap,
            trip=TRIPS[self.ctrl.state],
            collision=self.collision,
            fan=self.fan,
            blower_rpm=round(self.blower_rpm),
            fan_edges=int(self.fg_phase),
            fan_turns=self.fg_phase / 2,
            cfm=round(self.flow, 3),
            signal=self.signal,
            ticks=self.ticks.tolist(),
            speed=math.hypot(*self.d.qvel[:2]),
            soc=self.soc,
        )


def course(seed=0, initial=False, verbose=False, burst=False, coast=False):
    rng = random.Random(seed)
    r = Rig(
        seed,
        drive=None,
        mass=rng.uniform(1.45, 1.95),
        mu=rng.uniform(0.62, 0.98),
        soc=rng.uniform(0.36, 1),
        wire=rng.uniform(0.12, 0.18) + (0.068 if initial else 0),
        R=rng.uniform(3.6, 4.5),
        K=rng.uniform(0.205, 0.256),
        distance=rng.uniform(1, 15),
        shadow=3 if burst else rng.gauss(3, 4),
        burst=burst,
        coast=coast,
        extra=(16 if initial else 2),
        ambient=rng.uniform(15, 39),
    )
    r.arm()
    stages = []
    for i in range(4):
        x, y, h = r.pose()
        r.axes = [0.94 * (i == 0), 0.94 * (i == 1), 0.86 * (i == 2), 0.55, 0.6]
        if i == 3:
            r.signal = False
        for k in range(100 if i < 3 else 65):
            r.step()
            if verbose and k % 50 == 49:
                print(i, k, np.round(r.pose(), 3), np.round(r.out, 2), r.ctrl.state, r.low)
        stages.append([float(v) for v in r.pose()])
    fwd = stages[0][0]
    side = stages[1][1] - stages[0][1]
    turn = stages[2][2] - stages[1][2]
    residual = math.hypot(*r.d.qvel[:2])
    yaw_left = abs(r.d.qvel[5])
    reasons = []
    for condition, name in [
        (fwd < 0.10, "forward"),
        (side < 0.075, "strafe"),
        (turn < 0.5, "turn"),
        (r.ctrl.state != 2, "trip_" + TRIPS[r.ctrl.state]),
        (residual > 0.045, "coast"),
        (yaw_left > 0.25, "spin"),
        (r.collision, "contact"),
        (r.peak > 1.6, "peak"),
    ]:
        if condition:
            reasons.append(name)
    return [
        seed,
        round(fwd, 5),
        round(side, 5),
        round(turn, 5),
        round(residual, 5),
        round(yaw_left, 4),
        round(r.low, 4),
        round(r.peak, 4),
        r.dropped,
        ",".join(reasons) or "ok",
    ]


if __name__ == "__main__":
    print(course(7, verbose=True))
