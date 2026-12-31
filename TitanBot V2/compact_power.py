"""Paired hot board analysis. Use the complete fixed-module voltage range as controls."""
from collections import Counter
from itertools import product
import csv
import json
from compact_bus import solve,network
from ag_profile import LOCAL_LEAK
from design import OUT,save,table
from harness_check import pulse_test
from meter import ERROR,quantize
from protocol import TRIPS


def peak(ocv=11.4,servo=5.04,logic_v=5.,index=0,**kwargs):
    bank=[1.5 if j==index else .75 for j in range(3)] if index<3 else [1.]*3
    bank=[a+LOCAL_LEAK for a in bank]
    bleed=(servo/9800+.000001,)*3
    return solve(ocv,1.54,2.30,bank,bleed,3*(servo-.9)/489,drive=3.432,
                 servo=servo,logic_v=logic_v,eff=.85,eta_vm=.85,**kwargs)


def case(ocv,sv,lv,**kwargs):
    p=[peak(ocv,sv,lv,i,**kwargs) for i in range(4)]
    low=min(a["bus"] for a in p)
    current=max(a["pack_A"] for a in p)
    minimum=min(min(a["servos"]) for a in p)
    logic=min(min(a["logic"]) for a in p)
    pulse=dict(shunt_V=quantize(low-ERROR),pack_A=quantize(current+ERROR))
    ms,code=pulse_test(pulse,three_series=True)
    failures=[name for name,bad in [("servo",minimum<4.8),("logic",logic<4.75),
        ("current",current>4.5),("bus",low<10.05),("trip",code!=1)] if bad]
    return [ocv,sv,lv,minimum,logic,low,current,max(a["act_A"] for a in p),
            max(a["source_loss_W"] for a in p),TRIPS[code],ms,"+".join(failures)]


def sweep():
    rows=[]
    for revised,voltage,sv,lv in product((False,True),(10.5,10.8,11.1,11.4,12.,12.6),
                                         (4.8,5.,5.04,5.06,5.08,5.2),(4.8,5.,5.2)):
        rows.append([int(revised),*case(voltage,sv,lv,reinforced=revised)])
    head=("planes ocv_V servo_source_V logic_source_V min_servo_V min_logic_V bus_V "
          "main_A actuator_A upstream_W trip ms failures").split()
    table(OUT/"af-peak.csv",head,rows)
    thresholds=[]
    for pack,sw in ((.1,.01),(.15,.01),(.15,.02)):
        for i in range(408,505):
            row=case(i/40,5.08,5.08,pack=pack,contact=sw)
            thresholds.append([pack,sw,*row])
    table(OUT/"af-threshold.csv",["pack_ohm","switch_ohm",*head[1:]],thresholds)
    # Cross with a degraded pack and both switches hot. Keep failed controls.
    tolerance=[]
    for foil,terminal,lv,sv in product((1.,.90,.80),(.005,.010,.015,.020),
                                        (4.8,4.9,5.,5.08),(5.,5.04,5.06,5.08)):
        result=case(11.1,sv,lv,pack=.15,contact=.02,foil=foil,servo_contact=terminal)
        tolerance.append([foil,terminal,*result])
    table(OUT/"af-tolerance.csv",["foil_fraction","servo_contact_ohm",*head[1:]],tolerance)
    for label,val in (("tracks",False),("filled",True)):
        print(label,case(11.4,5.04,5.,reinforced=val))
    print("First clear OCV by source",[(p,s,min((v for q,t,v,*x in thresholds if q==p and t==s and not x[-1]),default=None))
          for p,s in ((.1,.01),(.15,.01),(.15,.02))])
    print("Mesh check", [case(11.4,5.04,5.,level=i)[3:5] for i in range(3)])
    print("Motors",network()[1])


def evidence(prefix="af-live"):
    results={}
    for key in ("new","plan","reaction","cuts"):
        with (OUT/(prefix+"-"+key+".csv")).open() as f:
            rows=list(csv.DictReader(f))
        if key=="cuts":
            results[key]=dict(cases=len(rows),max_drop=max(float(r["max_drop_mm"]) for r in rows))
        elif key=="reaction":
            results[key]=dict(cases=len(rows),passed=sum(int(r["pass"]) for r in rows))
        else:
            faults=[r for r in rows if r["group"] in ("fault","read_error","release_bus")]
            normal=[r for r in rows if r not in faults]
            results[key]=dict(cases=len(normal),passed=sum(int(r["pass"]) for r in normal),
              issues=Counter(r["failures"] for r in normal if not int(r["pass"])),
              injected=len(faults),stopped=sum((r["latched"],r["power_end"],r["torque_enabled_end"])==("1","0","0") for r in faults),
              minima={k:min(float(r[k]) for r in normal) for k in ("min_vm_V","min_bus_V","min_logic_V","min_servo_V","min_input_margin_V")},
              maxima={k:max(float(r[k]) for r in normal) for k in ("peak_pack_A","peak_servo_A","peak_surface_C")})
    save(prefix+".json",results)
    print(json.dumps(results,indent=2))


if __name__=="__main__":
    import sys
    sweep()
    if "--report" in sys.argv:
        evidence()
