"""Y · 3S pack and fixture study with X servo contact supervision."""

from meter import ocv, TRIPLE

# An added cell up to 47 g plus an allowance for the pack and mounts.
# This is a mass hypothesis. Measure the complete change on the bench.
MASS_KG = .060


def install(r, *, baseline=False, loop=False):
    if not (r.metered and r.drive.three_series and r.gate and r.gate.p.close_us):
        raise ValueError("Y requires the O drive with Y mass, N monitor and X board")
    r.drive_supply.three_series = True
    r.ctrl.use_three_series(baseline)
    if loop:
        from control import API
        API.use_loop(r.ctrl.obj)
        r.gate.loop = True
        r.drive_supply.extra_logic_A += .004 if r.gate.paired_jaws else .003
    r.volts = r.low = 1.5 * ocv(r.soc)
    if getattr(r,"compact",False):
        from compact_bus import install as install_deck
        install_deck(r)


def measure(point, source=TRIPLE, *, drive=3.432, eta=.85, amps=3, setting=5.08):
    """Adverse rails. Sweep actual channel split and meter polarities."""
    from meter import sample, quantize, ERROR
    from drain_study import LED_MAX
    from harness_check import pulse_test
    from protocol import TRIPS
    from itertools import product
    branch = (setting/9800+.000001,)*3
    results = []
    for k in range(3):
        loads = [amps*(.5 if i==k else .25) for i in range(3)]
        v,i,term,logic,vl,vm,vs=sample(point,1.54,2.30,loads,.85,setting,drive,eta,
                                     window=True,bleed=branch,opto=LED_MAX,source=source)
        for dv,di in product((-ERROR,ERROR),repeat=2):
            vb, ib = quantize(v+dv), quantize(i+di)
            at,state=pulse_test({"shunt_V":vb,"pack_A":ib},three_series=True)
            results.append((v,i,term,logic,vb,ib,TRIPS[state]))
    return (min(r[0] for r in results), max(r[1] for r in results),
            min(r[2] for r in results),min(r[3] for r in results),
            min(r[4] for r in results),max(r[5] for r in results),
            sum(r[-1]=="armed" for r in results))


def study():
    from collections import Counter
    from design import OUT, table, save
    from drain_study import records, sweep
    x = records("x-loads.csv")
    y = list(sweep(three_series=True))
    for earlier, later in zip(x,y,strict=True):
        assert earlier["mode"] == later[0]
        assert abs(float(earlier["ocv"])*1.5-later[1]) < 1e-10
        for name,b in zip(list(earlier)[2:12],later[2:12],strict=True):
            assert abs(float(earlier[name])-b)<1e-9
    table(OUT/"y-loads.csv",list(x[0]),y)
    modes={}
    for mode in dict.fromkeys(r[0] for r in y):
        a=[r for r in x if r["mode"]==mode]
        b=[r for r in y if r[0]==mode]
        modes[mode]=dict(old=Counter(r["state"] for r in a),new=Counter(r[-1] for r in b),
            baseline_A=max(float(r["pack_A"]) for r in a), pack_A=max(r[13] for r in b),
            logic_V=min(r[15] for r in b), terminal_V=min(r[14] for r in b),
            extra12_V=min(r[17] for r in b), dropout_V=min(r[16] for r in b),
            bus_V=min(r[12] for r in b), draw_A=max(r[11] for r in b))
    # Compare the selected pack, an aged pack and an out-of-spec pair of switches.
    rows=[]
    for source in (TRIPLE,(.150,.010),(.150,.020)):
        for mV in range(10200,12601,25):
            values=measure(mV/1000,source)
            rows.append([mV/1000,*source,*values])
    table(OUT/"y-source.csv","ocv source_ohm each_switch_ohm bus_V pack_A terminal_V logic_V sensed_low_V sensed_high_A allowed_of_12".split(),rows)
    cuts=[next(r[0] for r in rows if r[1:3]==list(pair) and r[-1]==12)
          for pair in (TRIPLE,(.150,.010),(.150,.020))]
    # Exact per-cell comparison, 16 X and Y values per voltage/efficiency
    # across all paths and meter signs at the most demanding servo setting.
    curve=[]
    for ocv in (7.4,7.6,8.4):
        for eta in (.85,.90,.95):
            a=[r for r in x if r["mode"]=="stress" and float(r["ocv"])==ocv and float(r["eff"])==eta and float(r["setting"])==5.08]
            b=[r for r in y if r[0]=="stress" and abs(r[1]-ocv*1.5)<1e-6 and r[2]==eta and r[3]==5.08]
            assert len(a)==len(b)==16
            curve.append([ocv/2, eta,max(float(r["pack_A"]) for r in a),max(r[13] for r in b)])
    save("y-electric.json",dict(modes=modes,thresholds=cuts,curve=curve,source=rows))
    print(modes["stress"],cuts)


def sustained(ocv_v=11.1, bias=.049, duration=6000):
    """Bench demand against the compiled Y controller with paired room probes."""
    from control import Controller
    from local_plant import LocalPlant
    from protocol import INSPECTED
    from meter import sample, quantize
    from drain_study import LED_MAX
    c=Controller()
    c.use_three_series()
    c.strafe(.16)
    c.transitions(10)
    probes=LocalPlant(c,31,True)
    c.use_recovery()
    assert c.send(0,INSPECTED) and c.send(0,1)
    trace=[]
    for t in range(0,6001,10):
        if t%50==0 and (t==0 or c.state==1):
            assert c.send(t,2,(0,0,.86,0,.5))
        loaded=100<=t<100+duration and (t==0 or c.state==1)
        b=(1.5,.75,.75) if loaded else (0.,)*3
        led=LED_MAX if loaded else 0
        bank=(5.08/9800+.000001,)*3 if loaded else (0.,)*3
        v,i,*_=sample(ocv_v,1.54,2.30 if loaded else 0,b,.85,5.08,3.432,.85,
                      window=True,bleed=bank,opto=led,source=TRIPLE)
        vb,ib=quantize(v+bias),quantize(i+bias)
        probes.step(t,int(t*.15),31,31)
        out=c.tick(t,v=vb,a=ib,ticks=(t//50,)*4)
        watch=c.response()
        trace.append([t,int(loaded),v,i,vb,ib,watch['energy_J'],c.state,max(abs(x) for x in out[:4])])
    return trace


def report():
    from design import OUT,save,table
    from drain_study import records
    import json
    from statistics import median
    import numpy as np
    x,b,y=map(records,("x-missions.csv","y-initial.csv","y-missions.csv"))
    normal=[]
    faults=[]
    for old,initial,new in zip(x,b,y,strict=True):
        for key in ("seed","group","phase_us","ppm","servo_setting_V","beam","bus_slack_us"):
            assert old[key]==initial[key]==new[key]
        if old["group"] in ("broad","narrow","fast","slow"):
            normal.append((old,initial,new))
        else:
            faults.append(new)
    passed=sum(int(r["pass"]) for _,_,r in normal)
    t=sustained()
    table(OUT/"y-duration.csv","time_ms load bus_V pack_A sensed_V sensed_A watch_J trip pwm".split(),t)
    cut=next(r[0] for r in t if r[7]!=1)
    m=dict(passed=passed,total=len(normal),initial=sum(int(r["pass"]) for _,r,_ in normal),
         units=len({r["seed"] for _,_,r in normal}),
         fault_count=len(faults),off=sum(r["latched"]=="1" and r["torque_enabled_end"]==r["power_end"]=="0" for r in faults),
         peak_A=max(float(r["peak_pack_A"]) for _,_,r in normal),
         min_bus=min(float(r["min_bus_V"]) for _,_,r in normal),
         min_V=min(float(r["min_servo_V"]) for _,_,r in normal),
         delta_J=median(float(r["energy_J"])-float(o["energy_J"]) for o,_,r in normal),
         bad=[[r["group"],r["seed"],r["failures"]] for _,_,r in normal if r["pass"]!="1"])
    summary=dict(missions=m,trace=np.round(t,5).tolist(),cut_ms=cut,induced_ms=cut-100,
                 demand=json.loads((OUT/"y-electric.json").read_bytes()))
    save("y-study.json",summary)
    print(m,cut)


def refine():
    """Repeat the initial stall with smaller steps and both optical beams."""
    from verified_trials import COLUMNS,settings
    from recovery_study import run_one
    from validation import setup
    from window_trials import Window
    from drain_study import profile
    from design import table, OUT
    i=193
    runs=[]
    for beam in ("narrow","broad"):
        units,probes=setup("o-trial",beam)
        assert units[i][0]==1630193
        timing=profile(beam,i,settings(beam,i))
        for variant in ("initial","series"):
            for dt in (1,.5,.25):
                row,_=run_one((beam,beam,dt,units[i],probes[i]),
                           window=Window(phase=timing.phase_us/1000,servo=timing.output),
                           timing=timing,three_series=variant)
                runs.append([variant,*row])
                print(beam,variant,dt,row[7:10],row[-12],flush=True)
    table(OUT/"y-turn.csv",["design",*COLUMNS],runs)


if __name__=="__main__":
    import sys
    if "--refine" in sys.argv:
        refine()
    elif "--report" in sys.argv:
        report()
    else:
        study()
