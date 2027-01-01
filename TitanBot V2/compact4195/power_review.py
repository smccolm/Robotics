"""Nominal and adverse sensitivity cases. No measured Lee motor constants."""
if __package__:
    from .boards import ROOT,HERE,put
else:
    from boards import ROOT,HERE,put
import itertools, csv, json, math
import monitor_copper as sheet
from ag_profile import LOGIC,LOCAL_LEAK,SERVO as ORIGINAL
from compact_bus import solve, lead
from harness_check import pulse_test
from meter import ERROR,quantize
from protocol import TRIPS

def write(name,rows):
    with (HERE/"checks"/name).open("w",newline="",encoding="utf8") as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]),lineterminator="\n")
        w.writeheader()
        w.writerows(rows)

def monitor():
    from monitor_load import transient
    rows=[]
    thermal=[]
    def sample(*args):
        thermal.extend(dict(zip(("net","um","factor","grid_mm","dt_ms","amps","start_C","self_K","coupled_K","error"),r)) for r in transient(*args))
    for board in [ROOT/"electronics/monitor",HERE/"boards/Monitor"]:
        for step in [.05,.025,.0125]:
            squares=sum(sheet.path(net,step,directory=board,thermal=sample if board.name=="Monitor" else None)[0] for net in ["SW","RAW"])
            for thickness in (35,70):
                for temp in (70,85):
                    # 80% effective thickness, 4.5 mOhm IC + 1 mOhm for J1 terminations.
                    path=5.5+1000*squares*sheet.sheet_ohm(.8*thickness,temp)
                    rows.append(dict(layout="4195" if board.parent.name=="boards" else "reference",
                        grid_mm=step,nominal_um=thickness,C=temp,squares=round(squares,6),path_mOhm=round(path,5),
                        pass_6p5=int(path<=6.5)))
    write("monitor.csv",rows)
    write("heat.csv",thermal)
    return [r for r in rows if r["grid_mm"]==.0125 and r["nominal_um"]==35]

def setting(sign):
    tol=.001+25e-6*50
    top=42200*(1+sign*tol)
    bottom=9760*(1-sign*tol)
    return (1+sign*.01)*(1+top/bottom)+sign*(10e-9*top+.020)

SERVO=tuple(setting(s) for s in (-1,0,1))

# Additional resistance relative to the compact_bus reference paths.
MON_TAIL=0.  # no power pigtails, both mated contacts included below
# 9.87 mm J3 extensions on 35 um outer copper, derated to 80%.
# Retain the reference lead loss for spreading, via and solder uncertainty.
VS_TAIL=(9.87/2.55)*sheet.sheet_ohm(.8*35,85)
# Replace the reference jumper with the new J1.1 copper run at 85 C
# and 80% finished foil. Allow 2 mOhm for the pair of solder joints.
# rc below is the additional mated contact loss, including pin and spring.
HOST_RETURN=.002+(6.790/.8)*sheet.sheet_ohm(.80*35,85)
HOST_DELTA=HOST_RETURN-lead(22,20.59)
def corner(ocv,sv,lv,motor,rc,*,pack=.15):
    """Keep voltage and current paired for each servo split."""
    s=sv-3.1*1.5*rc
    l=lv-1.64*1.5*rc
    v=5.2-motor*1.5*rc
    worst=[]
    for edge in range(4):
        demand=[1.5 if k==edge else .75 for k in range(3)] if edge<3 else [1.]*3
        worst.append(solve(ocv,1.64,motor,[i+LOCAL_LEAK for i in demand],
            (s/9800+.000001,)*3,3*(s-.9)/489,drive=v,servo=s,logic_v=l,eff=.85,eta_vm=.85,
            pack=pack,mj1=True,contact=.02,servo_contact=.02,outer=.5,foil=.8,monitor_ohm=.0065+MON_TAIL+rc*2,return_test=(rc+HOST_DELTA,rc+VS_TAIL)))
    return worst

def power(settings=SERVO):
    rows=[]
    # Keep baseline AF01 port losses. Charge up to 20 mOhm for both N01
    # disconnects together, 10 mOhm per AA lead and 10 mOhm per regulator
    # contact. Two return contacts share the regulator load. Sweep both
    # nominal and pessimistic socket resistance, using bounded rail loss.
    for ocv,sv,lv,motor,rc in itertools.product((10.8,11.2,11.4,11.6,12.6),settings,LOGIC,(1.,1.5,2.,2.4),(.005,.010)):
        worst=corner(ocv,sv,lv,motor,rc)
        bus=min(x['bus'] for x in worst)
        amps=max(x['pack_A'] for x in worst)
        lo=min(min(x['logic']) for x in worst)
        servo=min(min(x['servos']) for x in worst)-3.1*(rc+VS_TAIL)
        pulse=dict(shunt_V=quantize(bus-ERROR),pack_A=quantize(amps+ERROR))
        ms,code=pulse_test(pulse,three_series=True)
        flags=[k for k,fail in [('bus',bus<10.05),('current',amps>4.5),('servo',servo<4.8),
                ('logic',lo<4.75),('guard',code!=1)] if fail]
        rows.append(dict(ocv_V=ocv,servo_V=sv,logic_V=lv,VM_A=motor,contact_mOhm=rc*1000,
            pack_A=round(amps,5),bus_V=round(bus,5),min_servo_V=round(servo,5),min_logic_V=round(lo,5),
            trip=TRIPS[code],ms=ms,failures=" ".join(flags)))
    if settings==SERVO:write("power.csv",rows)
    return [dict(contact_mOhm=r,n=len(rs),failed=sum(bool(x['failures']) for x in rs),
               min_servo=min(x['min_servo_V'] for x in rs),min_logic=min(x['min_logic_V'] for x in rs),
               max_pack_A=max(x['pack_A'] for x in rs)) for r in [5,10]
            for rs in [[x for x in rows if x['contact_mOhm']==r and x['ocv_V']>=11.6 and x['VM_A']<=2.]]]

if __name__=="__main__":
    result=dict(monitor=monitor(),prior_feedback=power(ORIGINAL),full_load=power())
    put(HERE/"checks/power.json",json.dumps(result,indent=2)+"\n")
    print(result)
