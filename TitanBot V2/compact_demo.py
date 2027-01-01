"""Compact V2 course. The scenario driver sends ordinary joystick commands."""
import json
from math import atan2, cos, degrees, pi, radians, remainder, sin, tau

import numpy as np
from scipy.interpolate import BPoly

from imu_trials import Fixture
from lab import Bench, OUT

DT = .01
START = (-.10, -.415)
HALF_WIDTH, HALF_HEIGHT, RADIUS = .45, .415, .235
LINE, CORNER, BEND, HOLD = 370, 38, 990, 60
HALF = LINE + CORNER + BEND + HOLD
SPIN = 800
END = 2*HALF + SPIN

# Quintic Bezier spline, reparameterized by arc length. Three collinear
# controls at each end give zero curvature where it meets the straight.
curve = BPoly(np.array([[0,0], [0,.33], [0,.65], [-.35,1], [-.67,1], [-1,1]])[:,None,:]
              * RADIUS, [0.,1.])
u = np.linspace(0.,1.,1001)
arc = np.r_[0, np.linalg.norm(np.diff(curve(u),axis=0),axis=1).cumsum()]
UP = 2*HALF_HEIGHT - RADIUS
TOTAL = UP + arc[-1] + HALF_WIDTH - RADIUS


def profile(t, duration, ramp, length):
    """Cosine speed ramps with a constant-speed middle, in controller ticks."""
    peak = length/(duration-ramp)
    edge = min(t, duration-t)
    if edge >= ramp:
        return peak*(t-ramp/2), peak/DT
    a = pi*edge/ramp
    distance = peak*(edge-ramp*sin(a)/pi)/2
    return (distance if t <= ramp else length-distance), peak*(1-cos(a))/(2*DT)


def leg(t):
    if t < LINE:
        x, speed = profile(t,LINE,60,HALF_WIDTH)
        return (x,0), (speed,0), 'Straight'
    if t < LINE+CORNER:
        return (HALF_WIDTH,0), (0,0), 'Square corner'
    t -= LINE+CORNER
    if t >= BEND:
        return (0,2*HALF_HEIGHT), (0,0), 'Settle'
    s, speed = profile(t,BEND,55,TOTAL)
    if s < UP:
        return (HALF_WIDTH,s), (0,speed), 'Strafe'
    if s < UP+arc[-1]:
        p = np.interp(s-UP,arc,u)
        direction = curve(p,1)
        return (HALF_WIDTH,UP)+curve(p), direction*speed/np.linalg.norm(direction), 'Spline'
    return (TOTAL-s,2*HALF_HEIGHT), (-speed,0), 'Exit'


def target(t):
    if HALF <= t < HALF+SPIN:
        angle, rate = profile(max(0,t-HALF-50),SPIN-100,100,tau) if t < HALF+SPIN-50 else (tau,0.)
        return np.array([0,2*HALF_HEIGHT]), (0,0), angle, rate, '360° pivot'
    back = t >= HALF+SPIN
    pos, vel, label = leg(t-HALF-SPIN if back else t)
    if back:
        return (0,2*HALF_HEIGHT)-np.array(pos), -np.array(vel), tau, 0., label
    return np.array(pos), vel, 0., 0., label


class Heading:
    """Scenario-only heading estimate from the compiled AV poller and AP03 reports."""
    def __init__(self, device):
        self.device = device
        self.yaw = self.rate = self.stamp = 0
        self.raw = None

    def read(self, rig):
        ms = rig.now
        self.yaw += DT*self.rate
        # AP03 precedes the 50 ms sensor poll. Fuse each fresh sample once.
        if ms%20 == 10:
            p = self.device.packet(ms)
            if p["sensor_ms"] != self.stamp and p["gyro_ok"] and p["mag_ok"]:
                self.stamp = p["sensor_ms"]
                self.rate = radians(p["gz_raw"]*.00875)
                mx,my = p["mag_xy"]
                heading = atan2(mx,my) + self.rate*(ms-self.stamp)/1000
                self.yaw += .45*remainder(heading-self.yaw,tau)
                self.raw = [self.stamp,p["gz_raw"],mx,my]
        if ms%50 == 0:
            # Simulated registers at the AV carrier (-90 degrees on the deck).
            # Uniform 30 uT horizontal field along arena X, quantized gyro Z.
            angle = rig.pose()[2]
            self.device.inject(round(degrees(rig.d.qvel[5])/.00875),
                               round(30*68.42*sin(angle)),round(30*68.42*cos(angle)))
        self.device.tick(ms)


def command(t, reference, xy, heading, preview=12):
    pos, _, angle, rate, label = reference
    # Preview velocity (default 120 ms) to compensate motor lag. The position
    # error and AV heading feedback still use the current sample.
    lead = target(min(END,t+preview))[1]
    gain = 12 if label in ("Settle","Square corner","360° pivot") else 11
    vx, vy = lead + gain*(pos-xy)
    yaw = heading.yaw
    turn = rate + 5.*(angle-yaw)
    # Rate damping during the turn and tighter heading lock on exit.
    if label == "360° pivot":
        turn += .24*(rate-heading.rate)
        if angle > tau-.10:turn += 18.*(angle-yaw)
    forward = (vx*cos(yaw)+vy*sin(yaw))/.24
    left = (vy*cos(yaw)-vx*sin(yaw))/.25
    return np.clip([forward,left,turn/1.52],-.92,.92).tolist()


def simulate(device, factory=Bench, controller=command):
    bench = factory(compact=True)
    rig = bench.r
    # Initial placement only. Keep the lower straight clear of the edge of
    # block 01 in the sonar cone. No range override or pose writes during motion.
    rig.d.qpos[:2] = START
    operator = object()
    heading = Heading(device)

    def step():
        rig.step()
        heading.read(rig)

    for _ in range(150):step()
    bench.command(operator,dict(op="inspect",session=rig.ctrl.session))
    for _ in range(12):step()
    bench.command(operator,dict(op="arm"))
    assert bench.owner is operator
    rows = []
    origin = np.array(rig.pose()[:2])
    for t in range(END+1):
        ref = target(t)
        # Position is provided by the simulator. Never infer signed odometry
        # from single-channel encoder edges on a slipping mecanum wheel.
        xy = np.array(rig.pose()[:2])-origin
        axes = controller(t,ref,xy,heading) if t < END-20 else [0,0,0]
        bench.command(operator,dict(op="axes",axes=[*axes,0,0]))
        step()
        s = rig.state()
        pos,_,angle,_,label = ref
        if not rows or label != rows[-1]["phase"] or s['trip']!='armed':
            print(t,label,np.round(s["xyh"],4),round(degrees(heading.yaw),2),
                  np.round(axes,2),round(s["cm"],1),s["trip"],flush=True)
        assert rig.armed and not s["collision"] and s["trip"]=="armed",(s["trip"],s["sonar"])
        assert heading.raw and 0 <= rig.now-heading.stamp <= 60
        rows.append(dict(phase=label,goal=[*(origin+pos),angle],motion=heading.raw,
                         yaw=heading.yaw,ms=rig.now,cm=round(s["cm"],2),age=s["sonar"]["age_us"],
                         echo=s["sonar"]["width_us"],axes=axes,
                         **{k:s[k] for k in ("pose","xyh","hubs","shafts","axial_mm",
                         "rollers","rpm","V","A","speed","ticks", "motor576", "hub64", "VM") if k in s}))
        if s.get("power") and "terminal_W" in s["power"]:
            rows[-1]["supply"] = {k:s["power"][k] for k in
                ("ocv_V","terminal_V","terminal_W","pack_A","bus_V","vm_A","logic_A","servo_A")}
    bench.command(operator,dict(op="stop"))
    return rows


def analyze(rows):
    xyz = np.array([s["xyh"] for s in rows])
    xyz[:,2] = np.unwrap(xyz[:,2])
    distance = np.linalg.norm(np.diff(xyz[:,:2],axis=0),axis=1)
    goal = np.array([s["goal"] for s in rows])
    error = np.linalg.norm(xyz[:,:2]-goal[:,:2],axis=1)
    pivot = xyz[HALF:HALF+SPIN+1]
    turn = degrees(pivot[-1,2]-pivot[0,2])
    drift = np.linalg.norm(pivot[:,:2]-pivot[0,:2],axis=1).max()
    closure = np.linalg.norm(xyz[-1,:2]-xyz[0,:2])
    print("length",distance.sum(),"closure",closure,"pivot drift",drift,"turn",turn)
    print("peak tracking error",error.max(),"RMS",np.mean(error**2)**.5)
    assert abs(turn-360) < .25 and drift < .003
    assert closure < .002 and rows[-1]["speed"] < .002
    assert error.max() < .015 and np.max(abs(goal[:,2]-xyz[:,2])) < radians(4)
    return dict(metres=distance.sum(),pivot=dict(start=HALF,end=HALF+SPIN,
                degrees=turn,drift_mm=1000*drift),closure_mm=1000*closure,
                peak_mm=1000*error.max(),rms_mm=1000*np.mean(error**2)**.5)


def run():
    with Fixture() as device:
        rows = simulate(device)
    summary = analyze(rows)
    data = dict(model=json.loads((OUT/"af-model.json").read_bytes())["sha256"],
                dt=DT,**summary,frames=rows)
    (OUT/"compact-demo.json").write_text(json.dumps(data,separators=(",",":"))+"\n")


if __name__=="__main__":run()
