"""Cross-check a hot AJ step with a separate ngspice circuit and publish traces."""
import subprocess
import sys
import numpy as np
from aj_transient import response,waves,circuit
from design import ROOT,OUT,save,table
from deck import PADS,layout
import json

DECK=ROOT/"electronics/ag/AJ.cir"
RAW=OUT/"aj-spice.csv"


def netlist():
    # Shared inductors precede their branches. Each H source contributes
    # a series voltage proportional to one sensed port current (R matrix).
    r,L,c,e=circuit(896,25,30,2)
    lines=["AJ passive load edge, incremental signals relative to the no-load DC bias",
           "Rref reg 0 1G","Ireg 0 reg PWL(0 0 8u 0 10u 3)","Lpcb reg tap 60n","Lpair tap header 44n"]
    for i,node in enumerate(("reg","c4","c5","pan","right","left")):
        lines.extend([f"R{i} {node} p{i} {e[i]}",f"C{i} p{i} 0 {c[i]}u"])
    for j,node in enumerate(("c4","c5","pan","right","left")):
        src="tap" if j<2 else "header"
        lines.append(f"L{j} {src} a{j} { [24,24,210,170,230][j] }n")
        lines.append(f"Vs{j} a{j} b{j}0 0")
        for k,q in enumerate(r[j]):
            dest=node if k==4 else f"b{j}{k+1}"
            lines.append(f"H{j}{k} b{j}{k} {dest} Vs{k} {q:.14g}")
        if j>1:
            lines.append(f"I{j} {node} 0 PWL(0 0 1u {1.5 if j==2 else .75})")
    lines.extend([".options reltol=1e-7 abstol=1e-10 vntol=1e-9",".tran 25n 50u 0 5n",
                  ".control","set wr_singlescale","set numdgt=12","run","linearize",
                  "wrdata .cache/aj-wave.txt v(reg) v(c4) v(c5) v(pan) v(right) v(left)",
                  "quit",".endc",".end"])
    return "\n".join(lines)+"\n"


def check():
    DECK.write_text(netlist(),encoding="ascii",newline="\n")
    subprocess.run(["docker","run","--rm","--network","none","--mount",
        f"type=bind,source={ROOT},target=/work","titan-v2-tools:local",
        "ngspice","-b","electronics/ag/AJ.cir"],check=True,cwd=ROOT)
    data=np.loadtxt(ROOT/".cache/aj-wave.txt")
    data[:,0]*=1.e6
    table(RAW,"us source C4 C5 pan right left".split(),data)
    print("Largest difference",difference())


def difference():
    assert DECK.read_text(encoding="ascii")==netlist()
    data=np.loadtxt(RAW,skiprows=1,delimiter=",")
    t,v=response(896,25,30,2)
    expected=3*(v[:,:,8]+v[:,:,:3]@np.array([.5,.25,.25]))
    np.testing.assert_allclose(t,data[:,0],atol=1e-7)
    return float(abs(expected-data[:,1:]).max())


def fit(write=False):
    layout()
    parts=json.loads((OUT/"af-model.json").read_bytes())["parts"]
    rows=[]
    for ref in ("C4","C5"):
        _,x,y,*_=PADS[ref+".1"]
        x+=1.25
        for n,g,c,nv,nt,lo,ds,*_ in parts:
            if n=="AF01" or n.startswith(ref+"_"):
                continue
            if n.startswith(("C4_","C5_")):
                continue
            # Worst can diameter 6.8, allow 10 mm below board. Other parts
            # retain nominal AABBs, including encoder at the adjacent end.
            hi=np.array(lo)+np.array(ds)*65535
            d=np.maximum(0,np.maximum(np.array(lo)-[x,y,44.4],[x,y,34.4]-hi))
            radial=np.hypot(*d[:2])-3.4
            rows.append([ref,n,radial,d[2],np.hypot(max(0,radial),d[2])])
    rows.sort(key=lambda r:r[-1])
    assert rows[0][-1]>.65
    if write:
        table(OUT/"aj-fit.csv","ref neighbor radial_mm axial_mm gap_mm".split(),rows[:24])
    return rows[0]


def scope():
    cases=[]
    for load in (3,30,141,470):
        traces=[]
        for bulk in (0,896):
            t,v=response(bulk,25,load,2)
            a,b=waves(t,v,bulk,3,0,8)
            traces.append(dict(pair=bulk,apply=a[::2,-3].round(6).tolist(),
                               release=b[::2,-3].round(6).tolist()))
        cases.append(dict(load=load,traces=traces))
    report=dict(cap_gap=fit(write=True),spice_error_V=difference(),dt_us=.05,cases=cases,
                pcb=json.loads((OUT/"af-plane.json").read_bytes())["pcb"])
    save("aj-scope.json",report)
    print(report["cap_gap"],report["spice_error_V"])


if __name__=="__main__":
    if "--spice" in sys.argv:
        check()
    scope()
