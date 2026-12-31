"""AY. Follow the frozen controller's falling pulse to Z02 and both loads."""
import subprocess
import sys
import xml.etree.ElementTree as ET
import numpy as np
from deck import OUT,ROOT,read,save,table

CIR=ROOT/"electronics/return/Pulse.cir"
# Local ground relative to Z02, load multiplier, stuck pin/open, descriptive label.
CASES={
    "normal":(0,1,"","Both pins switch"),
    "heavy":(0,4,"","Four times the capacitance"),
    "oeheld":(0,1,"OE","GPIO47 stays low"),
    "enheld":(0,1,"EN","GPIO8 stays high"),
    "both":(0,1,"BOTH","Both outputs frozen"),
    "open":(0,1,"OPEN","Open AA01 inhibit link"),
    "shift":(-.45,1,"","Driver ground −450 mV"),
}


def nets(name):
    return {n.get("name").strip("/"):{x.get("ref")+"."+x.get("pin") for x in n.findall("node")}
            for n in ET.parse(OUT/(name+".xml")).findall(".//net")}


def gates():
    deck,z,edge=map(nets,("Deck","Return","Edge"))
    for net,nodes in {
            "ENABLE":"J1.12 R1.1 Z1.5","SERVO_OE":"J3.17 R2.1 Z1.4",
            "RUN_OK":"J3.9 R4.1 SW2.6 Z1.6 Z1.7","SLEEP":"Z2.1 X32.2 X37.2 X36.1 X41.1",
            "PWM_OE":"Z2.4 AA1.2"}.items():
        assert deck[net]==set(nodes.split()),net
        for pin in deck[net]:
            if pin.startswith("Z"):assert "J"+pin[1:] in z[net]
    assert edge["PWM_OE"]=={"J1.2","J2.1","U2.2"} and "U2.4" in edge["ALLOW"]
    harness=read("fabrication/compact/harness.csv")
    for pad in ("AA1.2","AA4.1"):
        assert sum(pad==r["from"] for r in harness)==1
    assert "AA4.1" in deck["V5"]
    pins={int(node[3:]):net for net,nodes in z.items() for node in nodes if node.startswith("U1.")}
    assert pins[14]=="V5" and pins[7]=="GND"
    return [(pins[a],pins[b],pins[y]) for a,b,y in [(1,2,3),(4,5,6),(9,10,8),(12,13,11)]]


def netlist(cases=CASES,reset=False):
    # Inputs start in steady drive. Falling EN, rising SERVO_OE. Choose a
    # conservative trip point for the known direction at each NAND input.
    limits={"ENABLE":.5,"RUN_OK":2.1,"INHIBIT":2.1,"SLEEP":.5,"SERVO_OE":2.1,"SERVO_ON":.5}
    nand=gates()
    rows=["AY: GPIO release to both DRV8833 carriers and AA01 U2",
          "* Local edge at 100 ns. Behavioral thresholds and lumped RC. No chip macromodel.",
          "Vlogic v33 0 3.3","Vbias v5 0 4.5","Vclosed run_ok 0 3.2"]
    columns=[]
    if reset:
        rows[0]="BB: High-impedance reset through Z02, local sleep and servo inhibit"
        rows.extend(["Vreset idle 0 PWL(0 3.3 100n 3.3 102n 0)",
                     ".model pad SW(Ron=.05 Roff=1e12 Vt=1.65 Vh=.01)"])
    for k,(shift,c,stuck,_) in cases.items():
        def n(x):return x.lower()+"_"+k if x!="RUN_OK" else "run_ok"
        a,o=n("ENABLE"),n("SERVO_OE")
        en="3.3" if stuck in ("EN","BOTH") else "PWL(0 3.3 100n 3.3 102n 0)"
        oe="0" if stuck in ("OE","BOTH") else "PWL(0 0 100n 0 102n 3.3)"
        if reset:
            # Keep initial drive values, disconnect the outputs on reset.
            # A pin specified as held stays driven for the entire transient.
            rows.extend([f"V8{k} on8{k} 0 3.3",f"V47{k} on47{k} 0 0",
                       f"S8{k} on8{k} pad8{k} "+("v33" if stuck in ("EN","BOTH") else "idle")+" 0 pad",
                       f"S47{k} on47{k} pad47{k} "+("v33" if stuck in ("OE","BOTH") else "idle")+" 0 pad"])
            if stuck=="WEAK":
                rows.extend([f"Rup{k} {a} v33 30k",f"Rdn{k} {o} 0 30k"])
        else:
            rows.extend([f"V8{k} pad8{k} 0 {en}",f"V47{k} pad47{k} 0 {oe}"])
        rows.extend([f"R8{k} pad8{k} {a} 35",f"R47{k} pad47{k} {o} 35",
                     f"R1d{k} {a} 0 1k",f"R1z{k} {a} 0 10k",f"C8{k} {a} 0 {80*c}p",
                     f"R2d{k} {o} v33 4.7k",f"R3z{k} {o} v33 10k",f"C47{k} {o} 0 {80*c}p"])
        for p,q,y in nand:
            u=n(y)
            rows.extend([f"B{u} drv{u} 0 V=(v({n(p)})>{limits[p]} && v({n(q)})>{limits[q]})?0.08:4.4",
                         f"R{u} drv{u} {u} 65",f"C{u} {u} 0 40p"])
        s=n("SLEEP")
        rows.extend([f"Vg{k} ref{k} 0 {shift}",f"Vm{k} vm{k} ref{k} 3.432"])
        for i,cap in enumerate((80,120)):
            v=f"sl{i}{k}"
            rows.extend([f"Rw{v} {s} {v} .15",f"Cl{v} {v} ref{k} {cap*c}p",
                         f"Rb{v} {v} ref{k} 1818",f"Ru{v} vm{k} {v} 44650"])
        # Open the link as EN falls, leaving B31 on the AA01 side.
        if stuck=="OPEN":
            rows.extend(["Vcable cable 0 PWL(0 3.3 99.9n 3.3 100n 0)",
                         ".model link SW(Ron=.2 Roff=1e12 Vt=1.65 Vh=.05)",
                         f"Slink{k} {n('PWM_OE')} u{k} cable 0 link"])
        else:
            rows.append(f"Rlink{k} {n('PWM_OE')} u{k} .2")
        rows.extend([f"Rb31{k} u{k} v5 10k",
                     f"Cu{k} u{k} 0 {120*c}p"])
        columns.extend([f"v({a})",f"v({o})",f"v(sl0{k},ref{k})",f"v(sl1{k},ref{k})",f"v(u{k})"])
    if reset:
        rows.extend([".control","set wr_singlescale","set numdgt=10",
                     "tran .5n 12u 0 .5n","wrdata .cache/bb-wave.txt "+" ".join(columns),
                     "quit",".endc",".end"])
        return "\n".join(rows)+"\n"
    rows.extend([".control","set wr_singlescale","set numdgt=10",
                 "tran .25n 2500n 0 .25n","wrdata .cache/ay-wave.txt "+" ".join(columns),
                 "quit",".endc",".end"])
    return "\n".join(rows)+"\n"


def spice():
    (ROOT/".cache").mkdir(exist_ok=True)
    CIR.write_text(netlist(),encoding="ascii",newline="\n")
    subprocess.run(["docker","run","--rm","--network","none","--mount",
        f"type=bind,source={ROOT},target=/work","titan-v2-tools:local",
        "ngspice","-b","electronics/return/Pulse.cir"],check=True,cwd=ROOT)
    data=np.loadtxt(ROOT/".cache/ay-wave.txt")
    assert data.shape[1]==1+5*len(CASES) and data[-1,0]>=2.499e-6
    edge=data[:,0]*1e9-100
    out={}
    for index,(k,(_,_,_,label)) in enumerate(CASES.items()):
        trace=data[:,index*5+1:index*5+6]
        def stable(bad):
            if bad[-1]:return None
            at=edge[1+np.where(bad)[0][-1]] if bad.any() else 0
            return round(max(0.,at),3)
        t=np.arange(-20,1801,4) if k=="open" else np.arange(-20,241)
        volts=np.array([np.interp(t,edge,y) for y in trace.T]).T
        out[k]=dict(label=label,ns=t.tolist(),volts=volts.round(5).tolist(),
            sleep_ns=stable(trace[:,2:4].max(axis=1)>.5),oe_ns=stable(trace[:,4]<2.74),
            final=trace[-1].round(6).tolist())
    save("ay-scope.json",out)
    table(OUT/"ay-gate.csv","condition sleep_ns oe_ns enable_V inhibit_V left_V right_V edge_V".split(),
          [[k,q["sleep_ns"],q["oe_ns"],*q["final"]] for k,q in out.items()])


if __name__=="__main__":
    if "--spice" in sys.argv:spice()
    assert netlist()==CIR.read_text(encoding="ascii")
    print((OUT/"ay-gate.csv").read_text())
