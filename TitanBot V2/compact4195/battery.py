"""Y22 terminal loads for the current Compact 4195. Run python -m compact4195.battery."""
import csv
import json
from collections import Counter
from math import isclose
from statistics import mean

import numpy as np
from ag_profile import LOCAL_LEAK
from compact_bus import LEAK, solve
from .vehicle import PACK, AH
from meter import ocv, ERROR, quantize
from harness_check import pulse_test
from protocol import TRIPS
from .power_review import corner, SERVO, LOGIC
from .viewer_release import ROOT, HERE, FAB, keyset, read

SPACE = HERE / "Y22.step"
DT = .01
FIELDS = ("terminal_W", "pack_A", "terminal_V", "bus_V", "ocv_V", "logic_A", "vm_A", "servo_A")


def inputs():
    return keyset([SPACE,HERE/"battery_cad.py",HERE/"vehicle.py", HERE/"battery.py", HERE/"power_review.py", HERE/"checks/power.csv",
                   HERE/"buy.csv", FAB/"af-model.json", FAB/"compact-demo.json",
                   ROOT/"meter.py", ROOT/"compact_bus.py", ROOT/"ag_profile.py",
                   ROOT/"harness_check.py", ROOT/"src/control.h", ROOT/"results/af-plane.json",
                   ROOT/"fabrication/compact/harness.csv", ROOT/"fabrication/current/wires.csv"])


def packaging():
    """Read installed supplier limit. The protection PCB stays sealed."""
    from .battery_cad import PACK as name, lead
    shell, = [p for p in read("af-model")["parts"] if p[0]==name]
    extent=np.round(np.array(shell[6])*65535,4).tolist()
    assert extent==[58,72,21]
    return dict(origin=np.round(shell[5],4).tolist(),extent=extent,sku="3s1pmj1",continuous_A=10,
                lead_mm=[round(lead(i)[1],3) for i in range(2)],minimum_Ah=AH)


def terminal(open_V, r, solution, logic, vm, servo):
    amps = solution["pack_A"]
    v = open_V-r*amps
    return dict(terminal_W=v*amps, pack_A=amps, terminal_V=v, bus_V=solution["bus"],
                ocv_V=open_V, logic_A=logic, vm_A=vm, servo_A=servo)


def scan():
    # The historical CSV records separate extrema over four servo splits.
    # Repeat all four solves. Use the same split for W, A and V at any given point.
    rows = []
    with (HERE/"checks/power.csv").open() as f:
        for case in csv.DictReader(f):
            e,s,l,m,rc = (float(case[k]) for k in ("ocv_V","servo_V","logic_V","VM_A","contact_mOhm"))
            splits = corner(e,s,l,m,rc*.001)
            v = min(d["bus"] for d in splits)
            i = max(d["pack_A"] for d in splits)
            assert round(i,5) == float(case["pack_A"]) and round(v,5) == float(case["bus_V"])
            ms, code = pulse_test(dict(shunt_V=quantize(v-ERROR), pack_A=quantize(i+ERROR)), three_series=True)
            assert TRIPS[code] == case["trip"]
            for idx,d in enumerate(splits):
                row = terminal(e,.15,d,1.64,m,d["aa_load_A"]+d["reservoir_A"])
                rows.append(dict(**row,servo_split=("pan","right","left","equal")[idx],
                                 servo_setting=s,logic_setting=l,socket_mOhm=rc,
                                 trip=TRIPS[code],trip_ms=ms,accepted=not bool(case["failures"])))
    return rows


def application(e,logic,vm,action,eff):
    # Same hand-control estimates as meter.update. Replace the jaw command
    # during mixed use, retaining the traction waveform without double counting.
    loads = {"Off":(0.,0.,0.),"Hold":(.08,.055,.055),"Pan":(.28,.055,.055),
             "Close":(.28,.585,.585),"Release":(0.,.585,.585)}
    sv = 5.324
    branches = loads[action]
    bleed, led = (0.,)*3, 0.
    if action != "Off":
        branches = tuple(x+LOCAL_LEAK for x in branches)
        bleed, led = (sv/9800+.000001,)*3, 3*(sv-.9)/489
    d = solve(e,logic,vm,branches,bleed,led,drive=5.,servo=sv,logic_v=5.02,
              eta_vm=eff,eff=.9,reservoir_A=LEAK,pack=PACK,mj1=True)
    return terminal(e,PACK,d,logic,vm,sum(branches)+sum(bleed)+led+d["reservoir_A"])


def action(tick):
    t = tick%600
    return "Pan" if t < 100 else "Close" if t < 200 else "Release" if 400 <= t < 500 else "Hold"


def stats(samples):
    p = np.array([s["terminal_W"] for s in samples])
    n = int(p.argmax())
    def rolling(size):
        return float(np.convolve(p,np.ones(size)/size,"valid").max()) if len(p)>=size else None
    return dict(seconds=round(len(p)*DT,3),avg_W=float(p.mean()),peak_W=float(p[n]),peak_tick=n,
                peak_100ms_W=rolling(10),peak_1s_W=rolling(100),Wh=float(p.sum()*DT/3600),
                min_bus_V=min(s["bus_V"] for s in samples),max_A=max(s["pack_A"] for s in samples),
                mean_A=mean(s["pack_A"] for s in samples),at_peak=samples[n])


def endurance(samples):
    """Repeat loads down the project OCV curve to the first guarded DC limit.

    Approximate each sample by its fitted constant bus load and effective series
    resistance. Integrate mean current per 0.1% SOC band, screen every load in it.
    """
    i = np.array([s["pack_A"] for s in samples])
    v = np.array([s["bus_V"] for s in samples])
    r = (np.array([s["ocv_V"] for s in samples])-v)/i
    assert (r > 0).all()
    p = v*i
    hours = 0.
    for n in range(1000,0,-1):
        e = 1.5*ocv((n-.5)*.001)
        bus = .5*(e+np.sqrt(e*e-4*p*r))
        amps = p/bus
        if min(bus) < 10.15 or max(amps) > 4.40:
            break
        hours += .001*AH/amps.mean()
    return dict(hours=round(float(hours),3),remaining_pct=round(n*.1,1))


def export(path, rows):
    with path.open("w",encoding="utf8",newline="") as f:
        w = csv.DictWriter(f,fieldnames=list(rows[0]),lineterminator="\n")
        w.writeheader()
        w.writerows(rows)


def sag_sweep():
    # Change only pack resistance and resting voltage. Hold the remaining
    # network and rail settings fixed so a current trip cannot mask a sag.
    out = []
    for resistance in (.10,PACK,.20,.25):
        for mv in range(10800,12601,25):
            e = mv/1000
            cases = corner(e,max(SERVO),max(LOGIC),1.5,.010,pack=resistance)
            d = max(cases,key=lambda r:r["pack_A"])
            ms,code = pulse_test(dict(shunt_V=quantize(min(r["bus"] for r in cases)-ERROR),
                                      pack_A=quantize(d["pack_A"]+ERROR)),three_series=True)
            out.append(dict(pack_mOhm=round(resistance*1000),trip=TRIPS[code],trip_ms=ms,
                **terminal(e,resistance,d,1.64,1.5,d["aa_load_A"]+d["reservoir_A"])))
    return out


def main():
    from .vehicle import StudioBench
    demo = read("compact-demo")
    assert demo["dt"] == DT
    # Frame 0 is the left boundary. A sample describes the preceding 10 ms.
    frames = demo["frames"][1:]
    assert all(r["ms"]-l["ms"]==10 for l,r in zip(demo["frames"],frames))
    drive = [f["supply"] for f in frames]
    for f,d in zip(frames,drive):
        assert quantize(d["bus_V"])==f["V"] and quantize(d["pack_A"])==f["A"]
        assert isclose(d["terminal_W"],(d["ocv_V"]-PACK*d["pack_A"])*d["pack_A"])
    rig = StudioBench(compact=True).r
    eff = rig.drive_supply.eff
    fan = .9+rig.drive_supply.extra_logic_A
    e = 1.5*ocv(rig.soc)
    assert rig.drive_supply.setpoint == 5 and rig.gate.p.logic_v == 5.02
    scenarios = {}
    csv_rows = []
    def add(key,name,desc,labels,samples,pulse=False):
        assert len(labels)==len(samples)
        phases = list(dict.fromkeys(labels))
        values = []
        for t,(label,s) in enumerate(zip(labels,samples)):
            values.append([phases.index(label),*(round(float(s[k]),6) for k in FIELDS)])
            csv_rows.append(dict(profile=key,end_s=round((t+1)*DT,2),activity=label,
                                 **{k:round(float(s[k]),7) for k in FIELDS}))
        summary = stats(samples)
        scenarios[key]=dict(name=name,note=desc,phases=phases,values=values,stats=summary,
                            endurance=None if pulse else endurance(samples))
        print(key,summary["avg_W"],summary["peak_W"],summary["Wh"],scenarios[key]["endurance"])
    labels = [f["phase"] for f in frames]
    add("course","Drive demo","Recorded 4195 course with fan, controller and servos at 84% starting charge.",labels,drive)
    add("mixed","Drive + gripper","Course motor demand with a repeated 6 s pan, close, hold and release cycle.",
        [label+" / "+action(t) for t,label in enumerate(labels)],
        [application(s["ocv_V"],s["logic_A"],s["vm_A"],action(t),eff) for t,s in enumerate(drive)])
    add("grip","Gripper cycle","One pan, close, hold and release cycle with the blower running.",
        [action(t) for t in range(600)],[application(e,fan,0.,action(t),eff) for t in range(600)])
    for key,name,load in (("idle","Idle",fan-.21),("watch","Idle + blower",fan)):
        add(key,name,"Electronics awake. Motor demand is zero and servo outputs are disabled.",
            [name]*1000,[application(e,load,0.,"Off",eff)]*1000)
    scan_rows = scan()
    accepted = [r for r in scan_rows if r["accepted"]]
    refused = [r for r in scan_rows if not r["accepted"]]
    def peak(rows):return max(rows,key=lambda r:r["terminal_W"])
    sensitivity = sag_sweep()
    ok = accepted+[r for r in sensitivity if r["trip"]=="armed"]
    rejected = refused+[r for r in sensitivity if r["trip"]!="armed"]
    worst = peak(ok)
    # Include both contact impedances, all servo splits and adverse pack DCIR.
    duty_cases=[]
    from itertools import product
    for r,e,s,l,rc in product((.10,.15,.20),(11.6,11.8,12.,12.3,12.6),SERVO,LOGIC,(.005,.010)):
        if e<11.8 and r>.15:continue
        for j,d in enumerate(corner(e,s,l,1.5,rc,pack=r)):
            case=terminal(e,r,d,1.64,1.5,d["aa_load_A"]+d["reservoir_A"])
            ms,code=pulse_test(dict(shunt_V=quantize(d["bus"]-ERROR),
                                    pack_A=quantize(d["pack_A"]+ERROR)),three_series=True)
            duty_cases.append(dict(**case,pack_mOhm=round(r*1000),servo_setting=s,logic_setting=l,
                                   socket_mOhm=rc*1000,split=j,trip=TRIPS[code]))
    assert all(r["trip"]=="armed" and r["bus_V"]>10.15 for r in duty_cases)
    export(FAB/"battery-duty.csv",duty_cases)
    reviewed = peak(duty_cases)
    for key,name,case in (("review","Drive + servo peak",reviewed),("peak","Overload test · 2.4 A drive",worst)):
        add(key,name,f'300 ms DC screen at {case.get("pack_mOhm",150)} mΩ with 3 A of servo demand and all four motors loaded.',
            ["Load pulse"]*30,[case]*30,True)
    checks = Counter(r["trip"] for r in scan_rows[::4])
    bounds = dict(accepted=worst,rejected=peak(rejected),review=reviewed,groups=dict(checks),
                  design_max_A=max(r["pack_A"] for r in duty_cases),
                  design_bus_min=min(r["bus_V"] for r in duty_cases),
                  max_A=max(ok,key=lambda r:r["pack_A"]))
    print(bounds)
    by_phase = {k:stats([s for s,label in zip(drive,labels) if label==k]) for k in dict.fromkeys(labels)}
    result = dict(sag=sensitivity,inputs=inputs(),dt=DT,fields=FIELDS,packaging=packaging(),scenarios=scenarios,
                  phase_stats=by_phase,screen=bounds,efficiency=eff)
    export(FAB/"battery-traces.csv",csv_rows)
    export(FAB/"battery-screen.csv",scan_rows)
    export(FAB/"battery-sag.csv",sensitivity)
    (FAB/"battery.json").write_text(json.dumps(result,separators=(",",":"),allow_nan=False)+"\n",
                                    encoding="utf8",newline="\n")


if __name__=="__main__":
    main()
