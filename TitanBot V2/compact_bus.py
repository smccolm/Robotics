"""As-built-intent AF01 DC transfer matrix, shared by MuJoCo and the load sweep."""
import csv
import json
from functools import lru_cache
from math import ceil

import numpy as np

from design import OUT, ROOT
from harness_check import COPPER, N_PATH, stamp
from window_copper import branches

# Source resistance at the protected pack terminals, then the actual flying pair.
PACK = .100
SWITCH = .010
XH = .020
LEAK = .000705  # per 6SEPC560MW at rated voltage, used as a sensitivity
SOURCE_R = .014
NAMES = "FL FR RL RR".split()
POWER = ("PACK","FUSED","SW","RAW","ACT","VS","VM","V5")


def lead(awg,mm):
    cut = 5*ceil((1.05*mm+10)/5)
    return .002 + cut*COPPER[awg]*(1+.00393*50)/1e6


@lru_cache(maxsize=12)
def network(xh=XH, contact=SWITCH, pack=PACK, level=-1, reinforced=True,
            servo_contact=.010, foil=1., camera_axis=False, outer=1., return_test=None, monitor_ohm=N_PATH,mj1=False):
    if not np.isfinite(monitor_ohm) or monitor_ohm<=0:raise ValueError("Invalid monitor resistance")
    data=json.loads((OUT/"af-plane.json").read_bytes())
    edges=[]
    motor=dict.fromkeys(NAMES,0.)
    # Diagnostic only. A pair of added series resistances for AA1.1
    # and AA2.2. None within the pair opens just that conductor.
    returns={}
    if return_test is not None:
        if (len(return_test)!=2 or all(r is None for r in return_test) or
            any(r is not None and (not np.isfinite(r) or r<0) for r in return_test)):
            raise ValueError("Require at least one finite, nonnegative return path")
    def add(a,b,r,emf=0.):
        edges.append((a,b,r,emf))
    for net,a,b,r,layer in data["tracks"]:
        r/=foil
        if layer in (0,1):r/=outer
        # The pour contains its own layer's original tracks. Do not put
        # those tracks in parallel with themselves. AJ keeps both rails in their pours.
        if reinforced and (net,layer) in (("VS",0),("V5",1)):
            continue
        if net in POWER:
            add(a,b,r)
        else:
            assert net[2:] in ("_OUTA","_OUTB")
            motor[net[:2]]+=r
    with (ROOT/"fabrication/compact/harness.csv").open() as f:
        for w in csv.DictReader(f):
            group=w["bundle"]
            if group in NAMES:
                motor[group]+=lead(int(w["AWG"]),float(w["nominal_mm"]))+xh
            elif (group in ("BAT","Edge","PAN","JAW_L","JAW_R","FAN","PING","CAM")
                  and w["signal"] in (*POWER,"VOUT","GND")):
                term=xh if group in ("FAN","PING","CAM") else servo_contact if group in ("PAN","JAW_L","JAW_R") else 0
                resistance=lead(int(w["AWG"]),float(w["nominal_mm"]))+term
                if return_test is not None and group=="Edge" and w["signal"]=="GND":
                    extra=return_test[("AA1.1","AA2.2").index(w["id"])]
                    returns[w["id"]]=(w["from"],w["to"],None if extra is None else resistance+extra)
                    if extra is None:continue
                    resistance+=extra
                add(w["from"],w["to"],resistance)
    with (ROOT/"fabrication/current/wires.csv").open() as f:
        for w in csv.DictReader(f):
            if w["wire"] in ("W001","W002"):
                # For the 4195 charge the full supplied length even after dressing.
                pair_r=.002+80*COPPER[22]*(1+.00393*50)/1e6 if mj1 else lead(int(w["awg"]),float(w["routed_mm"]))
                add(w["start"],w["end"],pair_r)
                add(w["end"],"XM."+w["net"],.002)
    add("BAT.PACK","BAT.GND",pack,1)
    add("F1.1","F1.2",.014)
    add("SW1.2","SW1.3",contact)
    add("MON.1","MON.2",monitor_ohm)
    add("SW2.2","SW2.3",contact)
    for pin in ("J3.1","J3.21","J3.22"):
        add(pin,"J1.22",.004)
    for p in ("Z2.2","Z2.3"):
        add(p,"Z1.1",.004)
    for side in "LR":
        add("DRV"+side+".8","DRV"+side+".16",.003)
    for k in "LMS":
        add(k+".3",k+".4",.002)
        # A local reference for the floating output rail. The motor module's
        # source impedance is in Supply, not charged here a second time.
        add(k+".5",k+".4",SOURCE_R if k!="M" else .00001)
    edges.extend(branches("edge"))
    # Retain a finite pin-to-plane barrel and solder allowance.
    sheets=[s for net,s in data["sheets"].items() if net=="GND" or reinforced]
    for sheet in sheets:
        for p in sheet["ports"]:
            add(p,"Cu:"+p,.0005)
    idx,A,rhs=stamp(edges)
    for sheet in sheets:
        z=np.array(sheet["levels"][level]["impedance"])/foil
        if sheet is not data["sheets"]["GND"]:z/=outer
        ids=[idx["Cu:"+p] for p in sheet["ports"]]
        D=np.c_[-np.ones(len(z)),np.eye(len(z))]
        A[np.ix_(ids,ids)]+=D.T@np.linalg.solve(z,D)
    B=np.zeros((len(A),17 if camera_axis else 16))
    B[:,0]=rhs
    def sink(i,p,n,f=1.):
        B[idx[p],i]-=f
        B[idx[n],i]+=f
    for i,k in enumerate("LMS",1):
        sink(i,k+".2",k+".3")
    # Same normalized logic draw as the reference harness. Fixed shares are
    # approximations. J1 includes the controller and its onboard 3.3 V loads.
    for p,n,f in [("J1.21","J1.22",.50),("CAM.V5","CAM.GND",.28),("FAN.V5","FAN.GND",.17),
                  ("Z1.3","Z1.1",.02),("PING.V5","PING.GND",.02),("U5.14","U5.7",.01)]:
        sink(4,p,n,f)
    for i,k in enumerate(("DRVL","DRVR"),5):
        sink(i,k+".15",k+".16")
    for i,k in enumerate(("PAN","JAW_R","JAW_L"),7):
        sink(i,k+".VS",k+".GND")
    for i in range(3):
        sink(10+i,f"R{i+3}.1",f"U{i+9}.3")
    sink(13,"PCA.VS","PCA.RET")
    sink(14,"C4.1","C4.2")
    sink(15,"C5.1","C5.2")
    if camera_axis:sink(16,"CAM.V5","CAM.GND")
    X=np.linalg.solve(A,B)
    residual=float(abs(A@X-B).max())
    assert residual<1e-7
    def diff(a,b):
        return X[idx[a]]-X[idx[b]]
    rows=np.stack([*(diff(k+".2",k+".3") for k in "LMS"),
                   diff("MON.2","SENSE.2"),
                   *(diff(k+".VS",k+".GND") for k in ("PAN","JAW_R","JAW_L")),
                   diff("J1.21","J1.22"),diff("CAM.V5","CAM.GND"),diff("FAN.V5","FAN.GND"),
                   diff("PING.V5","PING.GND"),diff("U5.14","U5.7"),diff("Z1.3","Z1.1"),
                   diff("DRVL.15","DRVL.16"),diff("DRVR.15","DRVR.16"),
                   diff("SW1.2","SW1.3")/contact,diff("SW2.2","SW2.3")/contact,
                   diff("MON.1","MON.2")/monitor_ohm,diff("AA2.2","BAT.2"),
                   diff("C4.1","C4.2"),diff("C5.1","C5.2"),
                   diff("PCA.VS","PCA.RET"),diff("S.5","S.4")])
    if return_test is not None:
        # Positive current leaves AA01 toward the deck.
        wave=[]
        for name in ("AA1.1","AA2.2"):
            a,b,r=returns[name]
            wave.append(diff(b,a)/r if r is not None else np.zeros_like(X[0]))
        rows=np.vstack([rows,*wave])
    # Reciprocal transfer from the two bridge loads, each referenced locally.
    vm=-rows[13:15,5:7]
    assert np.allclose(vm,vm.T) and np.min(np.linalg.eigvalsh(vm))>0
    return rows,tuple(motor.values()),vm,residual


def install(r):
    from cassette import copper
    s=r.drive_supply
    if not (s.installed and s.three_series and r.gate.paired_jaws):
        raise ValueError("AF needs the AA01 supply and 3S controller")
    if hasattr(s,"af_vm"):
        raise ValueError("AF motor loop already fitted")
    _,r.af_R,s.af_vm,_=network()
    # Replace the lead loop, retain the seed-specific source impedance. Use
    # the largest single-sided path as the common capacitor feed. This bounds
    # either bridge's DC feed for nonnegative motoring current on both sides.
    s.resistance+=float(s.af_vm.max())-copper(80)-.020


def solve(ocv,logic,vm,branches,bleed,opto,*,drive=3.3,servo=5.06,logic_v=5.,
          eta_vm=.86,eff=.90,xh=XH,contact=SWITCH,pack=PACK,level=-1,split=.5,reinforced=True,
          servo_contact=.010,foil=1.,reservoir_A=None,camera_A=None,outer=1.,return_test=None,monitor_ohm=N_PATH,mj1=False):
    if not np.isfinite(outer) or outer<=0:raise ValueError('Invalid outer copper ratio')
    if len(branches)!=3 or len(bleed)!=3 or not 0<=split<=1 or opto is None:
        raise ValueError("AF requires three servo loads, discharge branches and the AA01 LED load")
    # The reference group includes 28% for CAM. Replace only its share,
    # retaining all other logic currents and both endpoints of the CAM pair.
    delta=0.
    if camera_A is None:
        a=network(xh,contact,pack,level,reinforced,servo_contact,foil,outer=outer,return_test=return_test,monitor_ohm=monitor_ohm,mj1=mj1)[0]
    else:
        if not np.isfinite(camera_A) or camera_A<0:raise ValueError("Invalid camera current")
        delta=camera_A-.28*logic
        a=network(xh,contact,pack,level,reinforced,servo_contact,foil,camera_axis=True,outer=outer,return_test=return_test,monitor_ohm=monitor_ohm,mj1=mj1)[0]
    load=sum(branches)+sum(bleed)+opto
    leak=(LEAK if load else 0.) if reservoir_A is None else reservoir_A
    watts=np.array([(logic+delta)*logic_v/eff,vm*drive/eta_vm,(load+2*leak)*servo/eff])
    demands=[logic,vm*split,vm*(1-split),*branches,*bleed,opto,leak,leak]
    if camera_A is not None:demands.append(delta)
    fixed=a[:,0]*ocv+a[:,4:]@np.array(demands)
    vin=fixed[:3]
    z=a[:3,1:4]
    for _ in range(16):
        amps=watts/np.maximum(4.,vin)
        vin=fixed[:3]+z@amps
        if np.max(abs(watts-amps*vin))<1.e-8:
            break
    else:
        raise ArithmeticError("AF constant power solve failed")
    y=fixed+a[:,1:4]@amps
    if max(abs(y[15]-sum(amps)),abs(y[16]-sum(amps[1:])),abs(y[17]-sum(amps)))>1.e-7:
        raise ArithmeticError("AF input currents disagree")
    diagnostic={}
    if return_test is not None:
        if abs(y[23]+y[24]-load)>1e-7:
            raise ArithmeticError("Servo load and the two harness returns disagree")
        diagnostic=dict(aa_logic_return_A=float(y[23]),aa_power_return_A=float(y[24]),aa_load_A=load)
    return dict(**diagnostic,bus=float(y[3]),pack_A=float(y[15]),act_A=float(y[16]),
                inputs=tuple(map(float,vin)),servos=tuple(map(float,y[4:7]+servo)),
                logic=tuple(map(float,y[7:13]+logic_v)),bridges=tuple(map(float,y[13:15]+drive)),
                reservoir_V=tuple(map(float,y[19:21]+servo)),reservoir_A=2*leak,
                aa_input_V=float(y[21]+servo),source_servo_V=float(y[22]+servo),
                return_mV=float(y[18]*1000),rail_W=float(watts.sum()),
                source_loss_W=float(ocv*y[15]-watts.sum()))
