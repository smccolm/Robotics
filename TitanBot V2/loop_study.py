"""Z hardware return. Compare the real controller on Y and Z in the same plant."""
from itertools import product
from math import log
import json
import numpy as np
from design import OUT, ROOT, table, save
from drain_study import sweep, records
from lab import Bench
from window_board import check


def truth(variant="loop"):
    from xml.etree import ElementTree as ET
    from permit import GATES
    x=check(OUT/(variant.title()+".xml"),variant)
    xml=ET.parse(OUT/"Return.xml")
    p={(q.get("ref"),int(q.get("pin"))):n.get("name").lstrip("/")
       for n in xml.findall("nets/net") for q in n.findall("node")}
    assert len(p)==33 and p["J1",6]==p["J1",7]=="RUN_OK"
    assert x["U17",2]==x["U15",6]=="RESET_N"
    assert x["U15",2]==x["U15",7]=="V33"
    assert x["R12",1]=="SEND" and x["R12",2]==x["J7",1]=="LOOP"
    def logic(ref,pins,vals,op,board=x):
        a,b,out=[board[ref,i] for i in pins]
        vals[out]=int(op(vals[a],vals[b]))
    output=[]
    # One qualified sample from low DELAY, then remove the request.
    # contact bits are Schmitt output values. Low means a closed discharge path.
    for d1,d2,d3,delay,reset,old,aux,en,oe in product((0,1),repeat=9):
        n=dict(D1=d1,D2=d2,D3=d3,DELAY=delay,RESET_N=reset,V33=1,REQ=1)
        for i,j in [(1,7),(3,5),(6,2)]:
            n[x["U12",j]]=n[x["U12",i]]
        n[x["U13",4]]=int(not all(n[x["U13",i]] for i in (1,3,6)))
        logic("U14",(1,2,7),n,lambda a,b:a and b)
        fault=int(n[x["U15",6]] and (old or n[x["U15",1]]))
        n[x["U15",3]]=1-fault
        for pins in ((1,2,7),(5,6,3)):
            logic("U16",pins,n,lambda a,b:a and b)
        logic("U14",(5,6,3),n,lambda a,b:a and b)
        logic("U5",(12,13,11),n,lambda a,b:a and b)
        assert x["U7",5]=="POWER" and x["U4",6]=="CLR_OK"
        n.update(RUN_OK=n["SEND"]*aux,ENABLE=en,SERVO_OE=oe)
        for pins in (GATES[0],GATES[1],GATES[3],GATES[2]):
            logic("U1",pins,n,lambda a,b:not (a and b),p)
        health=int(reset and not old and (not delay or d1*d2*d3))
        assert n["POWER"]==n["SAFE"]==n["SEND"]==health
        assert n["CLR_OK"]==delay*health and n["SLEEP"]==en*aux*health
        assert n["PWM_OE"]==int(oe or not n["SLEEP"])
        output.append([d1,d2,d3,delay,reset,old,aux,en,oe,fault,n["POWER"],n["RUN_OK"],n["SLEEP"],n["PWM_OE"]])
    return output


def corners():
    # Screened V33, loaded driver tolerance and ground error are assumptions.
    # Capacitance includes the wire bundle and both inputs. Parallel pulls sit
    # on the same run signal. An open at W118 leaves only the CPU pull-down.
    for v,r,pull,c,ref in product((3.15,3.45),(148.5,151.5),(9900,10100),(90,270,500),(-.05,.05)):
        line=r+.4+45
        load=pull/2
        high=(v-.2)*load/(line+load)+ref
        low=.2*load/(line+load)+ref
        threshold=max(.75*(v+.05),2.1)
        tc=(line*load/(line+load))*c*1e-6
        fall=tc*log((high-low)/(.5-low))
        release=pull*c*1e-6*log(v/(.5-.05))
        yield [v,r,pull,c,ref,high,low,high-threshold,.5-low,fall,release]


def scope():
    a=np.loadtxt(ROOT/"exports/z.dat",skiprows=1)
    assert a.shape[1]==13 and a[-1,0]>=.159
    use=a[a[:,0]>.06999]
    assert min(use[:,11])>3 and min(use[:,3])<.1
    assert np.max(a[(a[:,0]>.01)&(a[:,0]<.069),8])>4
    after=a[a[:,0]>.071]
    assert np.max(after[:,8])<.5 and np.max(after[:,5])<.2
    assert after[-1,10]<.2 and after[-1,3]>3
    def first(col,threshold):
        return round(float((use[use[:,col]<threshold][0,0]-.07)*1e6),5)
    data=dict(run_us=first(6,.5),gpio_us=first(7,.75),sleep_us=first(8,.5),
              rail_us=first(9,.5),req_us=first(10,.5))
    # Keep every SPICE sample at the edge and downsample the slow decay.
    b=a[(np.arange(len(a))%50==0)|(np.abs(a[:,0]-.070)<.000006)]
    b[:,0]*=1000
    table(OUT/"z-scope.csv","ms fault D1 held safe power run_ok gpio39 sleep vout req enable delay".split(),np.round(b,9))
    save("z-spice.json",data)
    return data


def drive(rail="loop",fault="contact",at=230,axes=(.6,0.,0.),steps=90):
    b=Bench()
    owner=object()
    b.command(owner,dict(op="supply",mode=rail))
    r=b.r
    b.command(owner,dict(op="inspect",session=r.ctrl.session))
    b.command(owner,dict(op="arm"))
    assert r.armed
    r.axes=[0.]*5
    rows=[]
    for i in range(steps):
        if r.now==(0 if at==0 else 100):
            r.axes=[*axes,0.,0.]
        if r.now==at:
            origin=r.d.qpos[:2].copy()
            heading=r.pose()[2]
            b.command(owner,dict(op="fault",name=fault))
        if r.now==at+100:
            b.command(owner,dict(op="fault",name="clear"))
        r.step()
        g=r.gate
        speed=float(np.linalg.norm(r.d.qvel[:2]))
        distance=float(np.linalg.norm(r.d.qpos[:2]-origin)*1000) if r.now>at else 0
        angle=np.degrees(abs((r.pose()[2]-heading+np.pi)%(2*np.pi)-np.pi)) if r.now>at else 0
        rows.append([r.now,int(g.power),int(g.drain_trip),int(r.armed),int(r.ctrl.loop_lock),
                     max(map(abs,r.out[:4])),speed,distance,g.voltage,int(g.q),r.ctrl.state,angle])
    return np.array(rows),r


def moving():
    trials=[]
    for rail in ("series","loop"):
        for fault in (["contact"] if rail=="series" else ["contact","wire","run"]):
            for t in (0,230,470):
                for kind,cmd in (("forward",(.6,0.,0.)),("strafe",(0.,.6,0.)),("turn",(0.,0.,.86))):
                    trace,r=drive(rail,fault,t,cmd,steps=(t//10+85))
                    a=trace[trace[:,0]>t]
                    cut=a[a[:,3]==0]
                    off=int(cut[0,0]-t) if len(cut) else -1
                    drift=float(a[:,7].max())
                    yaw=float(abs(r.d.qvel[5]))
                    old=r.ctrl.session
                    r.stop()
                    restart=r.arm()
                    if rail=="loop":
                        assert off>0 and not a[a[:,0]>=t+off,5].any()
                        if t:
                            assert trace[t//10-1,5]>.1 and off<=10
                        else:
                            assert not a[:,5].any() and drift<.4
                        assert r.ctrl.loop_lock and not restart and old==r.ctrl.session
                        assert not r.gate.power and not r.gate.q
                    if kind=="forward" and t==230 and fault=="contact":
                        table(OUT/("z-"+rail+"-motion.csv"),
                              "ms power trip armed lock duty speed_m_s displacement_mm Vout gate state yaw_change_deg".split(),
                              np.round(trace,7))
                    trials.append([rail,fault,t,kind,off,drift,a[-1,6],yaw,float(a[:,11].max()),int(r.ctrl.loop_lock),int(restart)])
    table(OUT/"z-trip.csv","rail fault onset_ms motion disabled_ms displacement_mm end_m_s end_rad_s max_yaw_deg lock restarted".split(),trials)
    return trials


def study():
    truth_table=truth()
    table(OUT/"z-truth.csv","D1 D2 D3 delay reset_n prior_trip aux enable oe latched power run_ok sleep pwm_oe".split(),truth_table)
    edges=np.array(list(corners()))
    table(OUT/"z-edges.csv","supply R12 pull C_pF ref high low high_margin low_margin fall_us open_us".split(),edges)
    assert (edges[:,7:9]>0).all()
    loads=list(sweep(three_series=True,loop=True))
    table(OUT/"z-loads.csv",list(records("y-loads.csv")[0]),loads)
    peak=[r for r in loads if r[0]=="stress"]
    a=records("z-missions.csv")
    ok=[r for r in a if r["group"] in ("broad","narrow","fast","slow")]
    bad=[r for r in a if r not in ok]
    assert len(ok)==704 and len(bad)==96
    motion=moving()
    selected=[row for row in motion if row[0]=="loop"]
    contact=[row for row in selected if row[1]=="contact" and row[2]>0]
    summary=dict(truth=len(truth_table),levels=len(edges),high_V=edges[:,7].min(),low_V=edges[:,8].min(),
                 max_open_us=edges[:,-1].max(),max_fall_us=edges[:,-2].max(),
                 peak_armed=sum(r[-1]=="armed" for r in peak),peak_A=max(r[13] for r in peak),
                 servo_V=min(r[14] for r in peak),logic_V=min(r[15] for r in peak),
                 passed=sum(int(r["pass"]) for r in ok),
                 safe_end=sum(r["power_end"]==r["torque_enabled_end"]=="0" and r["latched"]=="1" for r in bad),
                 mixed=sum(int(r["mixed_pair"]) for r in bad),
                 cutoff=len(selected),locked=sum(r[-2] for r in selected),
                 rearmed=sum(r[-1] for r in selected),late_ms=max(r[4] for r in contact),
                 max_displacement_mm=max(r[5] for r in contact),
                 max_yaw_deg=max(r[8] for r in contact),
                 startup_travel_mm=max(r[5] for r in selected if not r[2]),
                 startup_ms=max(r[4] for r in selected if not r[2] and r[1]=="contact"))
    print(summary,flush=True)
    summary.update(spice=json.loads((OUT/"z-spice.json").read_bytes()))
    for k in ("series","loop"):
        path=np.loadtxt(OUT/("z-"+k+"-motion.csv"),delimiter=",",skiprows=1)
        summary[k]=path.tolist()
    save("z-loop.json",summary)


if __name__=="__main__":
    import sys
    if "--spice" in sys.argv:
        print(scope())
    else:
        study()
