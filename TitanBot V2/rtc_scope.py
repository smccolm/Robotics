"""Receiver response when an S3 RTC reset releases the pad drivers."""
import subprocess
import sys
import numpy as np
from pulse_scope import netlist,ROOT,OUT,table,save,read

CASES={
    "release":(0,1,"","Both pads released"),
    "load":(0,4,"","Four times external capacitance"),
    "weak":(0,4,"WEAK","Opposing 30 kΩ pulls"),
    "oehighz":(0,1,"EN","GPIO8 still driven high"),
    "enhighz":(0,1,"OE","GPIO47 still driven low"),
    "held":(0,1,"BOTH","Both pads still driven"),
    "offset":(-.45,1,"","Driver ground −450 mV"),
    "broken":(0,1,"OPEN","AA01 link open"),
}
CIR=ROOT/"electronics/return/Reset.cir"


def circuit():
    values={(p["group"],p["pin"]):p for p in read("electronics/deck/contacts.csv")}
    for k,v,n in (("R1","1k","ENABLE"),("R2","4k7","SERVO_OE")):
        pin=values[k,"1"]
        assert pin["value"]==v and pin["net"]==n
    return netlist(CASES,reset=True)


def simulate():
    (ROOT/".cache").mkdir(exist_ok=True)
    CIR.write_text(circuit(),encoding="ascii",newline="\n")
    subprocess.run(["docker","run","--rm","--network","none","--mount",
        f"type=bind,source={ROOT},target=/work","titan-v2-tools:local",
        "ngspice","-b","electronics/return/Reset.cir"],check=True,cwd=ROOT)
    wave=np.loadtxt(ROOT/".cache/bb-wave.txt")
    assert wave.shape[1]==1+5*len(CASES) and wave[-1,0]>=11.999e-6
    t=wave[:,0]*1.e9-100
    results={}
    for i,(key,(_,_,_,label)) in enumerate(CASES.items()):
        v=wave[:,i*5+1:i*5+6]
        def crossing(bad):
            if bad[-1]:return None
            return round(max(0.,t[np.nonzero(bad)[0][-1]+1]),3)
        times=np.arange(-50,4001,5)
        trace=np.array([np.interp(times,t,y) for y in v.T]).T
        results[key]=dict(label=label,ns=times.tolist(),volts=trace.round(6).tolist(),
                          sleep_ns=crossing(v[:,2:4].max(axis=1)>.5),oe_ns=crossing(v[:,4]<2.74),
                          final=v[-1].round(6).tolist())
    save("bb-scope.json",results)
    table(OUT/"bb-receivers.csv","case sleep_ns oe_ns enable_V inhibit_V left_V right_V edge_V".split(),
          [[k,r["sleep_ns"],r["oe_ns"],*r["final"]] for k,r in results.items()])


if __name__=="__main__":
    if "--spice" in sys.argv:simulate()
    assert CIR.read_text(encoding="ascii")==circuit()
    print((OUT/"bb-receivers.csv").read_text())
