"""AK power leads, coupled cable inductance and incremental SPICE cross-check."""
import subprocess
import sys

import numpy as np

import aj_transient as aj
from ak_step import loops, system, transient, waves
from design import ROOT, OUT, save, table

DECK=ROOT/"electronics/ak/AK.cir"
RAW=OUT/"ak-spice.csv"
STUB,LEAD=.012,.008
PORTS=("reg","c4","c5","tap0","tap1","tap2","pan","right","left")


def netlist():
    _,R,_,c,e=system(896,25,1.,2,17.6,.070,STUB,LEAD)
    lines=["AK incremental load step. All node voltages are changes from DC.",
           "Rref reg 0 1G","Ireg 0 reg PWL(0 0 8u 0 10u 3)",
           "Lpcb reg tap 60n","Lpair tap header 44n"]
    for i,node in enumerate(PORTS):
        if 3<=i<6:
            lines.append(f"Llocal{i} {node} local{i} {LEAD}u")
            node=f"local{i}"
        lines.extend([f"R{i} {node} p{i} {e[i]}",f"C{i} p{i} 0 {c[i]}u"])
    arms=2*(loops()-STUB*np.eye(3))
    for j,node in enumerate(PORTS[1:6]):
        src="tap" if j<2 else "header"
        L=.024 if j<2 else arms[j-2,j-2]
        lines.extend([f"L{j} {src} a{j} {L:.14g}u",f"Vs{j} a{j} b{j}0 0"])
        for k,q in enumerate(R[j,:5]):
            dest=node if k==4 else f"b{j}{k+1}"
            lines.append(f"H{j}{k} b{j}{k} {dest} Vs{k} {q:.14g}")
        if j>=2:
            end=PORTS[j+4]
            lines.extend([f"Lstub{j} {node} s{j} {2*STUB}u",f"Rstub{j} s{j} {end} .0025",
                          f"I{j} {end} 0 PWL(0 0 1u {1.5 if j==2 else .75})"])
    for i,j in ((0,1),(0,2),(1,2)):
        rho=arms[i,j]/np.sqrt(arms[i,i]*arms[j,j])
        lines.append(f"K{i}{j} L{i+2} L{j+2} {rho:.14g}")
    lines.extend([".options reltol=1e-7 abstol=1e-10 vntol=1e-9",".tran 25n 50u 0 3n",
                  ".control","set wr_singlescale","set numdgt=12","run","linearize",
                  "wrdata .cache/ak-wave.txt "+" ".join(f"v({p})" for p in PORTS),
                  "quit",".endc",".end"])
    return "\n".join(lines)+"\n"


def check():
    DECK.write_text(netlist(),encoding="ascii",newline="\n")
    raw=ROOT/".cache/ak-wave.txt"
    raw.unlink(missing_ok=True)
    subprocess.run(["docker","run","--rm","--network","none","--mount",
        f"type=bind,source={ROOT},target=/work","titan-v2-tools:local",
        "ngspice","-b","electronics/ak/AK.cir"],check=True,cwd=ROOT)
    data=np.loadtxt(raw)
    data[:,0]*=1.e6
    table(RAW,["us",*PORTS],data)


def difference():
    assert DECK.read_text(encoding="ascii")==netlist()
    data=np.loadtxt(RAW,skiprows=1,delimiter=",")
    t,v=transient(stub=STUB,lead=LEAD)
    expected=3*(v[:,:,3+aj.DELAY.index(8)]+v[:,:,:3]@aj.SPLITS[0])
    np.testing.assert_allclose(t,data[:,0],atol=1e-7)
    return float(abs(expected-data[:,1:]).max())


def scope():
    cases=[]
    for load in (3,30,141,470):
        t,base=aj.response(896,25,load,2,loops=loops())
        _,local=transient(internal=load/3,stub=STUB,lead=LEAD)
        traces=[]
        for cap,(a,b) in [(0,aj.waves(t,base,896,3,0,8)),(17.6,waves(local))]:
            traces.append(dict(each_uF=cap,apply=a[::2,-3].round(6).tolist(),
                               release=b[::2,-3].round(6).tolist()))
        cases.append(dict(load=load,traces=traces))
    err=difference()
    assert err<1e-5,err
    save("ak-scope.json",dict(dt_us=.05,cases=cases,spice_error_V=err))
    print("Maximum difference in V",err)


if __name__=="__main__":
    if "--spice" in sys.argv:
        check()
    scope()
