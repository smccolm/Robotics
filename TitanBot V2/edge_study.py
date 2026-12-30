"""Verify AA01 against the exported pins, wire transactions and plant."""
import json
from itertools import product
import sys
import numpy as np

from design import OUT, ROOT, save, table
from drain_study import records, sweep, profile
from edge_pwm import EdgeGate, bank, counts
from verified_pwm import Gate, Timing, bank as old_bank, width, TICK
from loop_study import truth, drive
from window_board import check


def logic():
    # TI SN74LVC1G58 Table 7-1, in ABC binary order. U5 is a quad AND.
    x=check(OUT/"Edge.xml","edge")
    assert [x["U1",i] for i in (1,2,3,4,5,23,24)]==["GND"]*6+["V33"]
    assert [x["U18",i] for i in (2,5,6)]==["GND","V33","GND"]
    rows=[]
    for p1,p2,run in product((0,1),repeat=3):
        n={"GND":0,"V33":1,x["U1",7]:p1,x["U1",8]:p2,x["U4",5]:run}
        a,b,c=(n[x["U18",j]] for j in (3,1,6))
        n[x["U18",4]]=(0,1,0,1,1,1,0,0)[4*a+2*b+c]
        for i,j,k in ((4,5,6),(9,10,8)):
            n[x["U5",k]]=n[x["U5",i]] & n[x["U5",j]]
        pair=n[x["J5",1]],n[x["J6",1]]
        assert pair==(run*p1,run*p2*(1-p1))
        rows.append([p1,p2,run,a,b,c,n["RIGHT"],*pair])
    return rows


def prefixes():
    out=[]
    for board,encoder in (("Z",old_bank),("AA",bank)):
        # Superset of the 8 us slew-limited transitions. All accepted jaw
        # commands including the first after isolation, at each possible STOP.
        regs=np.array([list(encoder(1500,i)[1]) for i in range(-88,131)])
        def decode(buf):
            left=buf[...,6]+256*buf[...,7]-buf[...,4]-256*buf[...,5]
            right=buf[...,10]+256*buf[...,11]-buf[...,8]-256*buf[...,9]
            if board=="AA":
                assert np.all(buf[...,8:12]==[184,1,6,3])  # counts 440 .. 774
                assert np.all(buf[...,4:6]==[160,0])
                assert np.all(left+160>440)
                right=774-160-left
            return np.stack((left,right),axis=-1)
        endpoints=decode(regs)
        for k in range(13):
            got=decode(np.where(np.arange(16)<k,regs[None,:,:],regs[:,None,:]))
            new,old=endpoints[None,:,:],endpoints[:,None,:]
            invalid=np.any((got!=old)&(got!=new),axis=2)
            mixed=(~invalid)&np.any(got!=old,axis=2)&np.any(got!=new,axis=2)
            out.append([board,k,int(invalid.sum()),int(mixed.sum()),int(got.min()),int(got.max()),
                        float(np.abs(got.sum(axis=2)*TICK-3000).max())])
    return out


def phases():
    # Same measured-in-ticks oscillator origins, warm start and byte-7
    # failure on both boards. Challenge the RC release at two other corners.
    rows=[]
    for case in ("broad","slow","fast"):
        for board,cls in (("Z",Gate),("AA",EdgeGate)):
            bad=off=passed=partial=0
            for i in range(4096):
                from verified_trials import settings
                from dataclasses import replace
                p=profile(case,0,settings(case,0))
                p=replace(p,ppm=0 if case=="broad" else p.ppm,phase_us=i*TICK)
                gate=cls(p)
                gate.loop=True
                for now in range(0,80,10):
                    assert gate.command(now,True,1500,96,False)
                assert gate.power and gate.accepted>0
                before=gate.accepted
                gate.inject=(7,None)
                assert not gate.command(80,True,1500,100,False)
                for now in range(90,310,10):
                    gate.command(now,False,1500,0,False)
                passed+=int(gate.accepted>before)
                bad+=int(gate.mixed>0)
                partial+=getattr(gate,"partial_left",0)+getattr(gate,"incomplete",0)
                off+=int(gate.latched and not gate.power and not gate.drive and not gate.q)
            rows.append([case,board,4096,passed,bad,partial if board=="AA" else "",off])
            print(rows[-1],flush=True)
    return rows

def spice():
    # Threshold crossing times are interpolated between solver samples.
    a=np.loadtxt(ROOT/"exports/aa.dat",skiprows=1)
    assert a.shape[1]==7 and a[-1,0]>.004
    a[:,0]*=1e6
    def interval(ch):
        v=a[:,ch]-1.65
        ix=np.flatnonzero(np.diff(v>0))
        assert len(ix)==2 and v[0]<0
        return [float(a[i,0]-v[i]*(a[i+1,0]-a[i,0])/(v[i+1]-v[i])) for i in ix]
    edges=np.array([interval(i) for i in (4,5,6)])
    widths=edges[:,1]-edges[:,0]
    old,new=old_bank(1500,96)[1],bank(1500,100)[1]
    target=[*counts(new),width(old,2)]
    np.testing.assert_allclose(widths,np.array(target)*TICK,atol=.06,rtol=0)
    gap_ns=float(edges[1,0]-edges[0,1])*1000
    # Preserve the high-resolution transitions, with a 10 us background.
    keep=np.arange(len(a))%65==0
    for x in edges.flatten().tolist()+[440*TICK]:
        keep|=np.abs(a[:,0]-x)<.4
    table(OUT/"aa-scope.csv","us p1 p2 right pwm1 pwm2 z_pwm2".split(),np.round(a[keep],8))
    save("aa-spice.json",dict(us=widths.tolist(),gap_ns=gap_ns))
    print(widths,gap_ns)


def cuts():
    # Independent loss of RUN, anywhere on a 1 us grid. After a short
    # pulse a hypothetical decoder keeps its previous value. Screen an
    # unsafe last command even though torque eventually disappears.
    t=np.arange(0,3200)
    summary=[]
    wave=None
    for board,encoder,decode in (("Z",old_bank,Gate.pair),("AA",bank,counts)):
        for offset in range(-88,131):
            prev=offset-4 if offset>=-84 else offset+4
            last=np.array(decode(encoder(1500,prev)[1]))*TICK
            pair=np.array(decode(encoder(1500,offset)[1]))*TICK
            starts=np.array([0,pair[0] if board=="AA" else 0])
            delivered=np.clip(t[:,None]-starts,0,pair)
            complete=(delivered==pair)
            live=np.where(delivered>=1000,delivered,last)
            one=complete[:,0]^complete[:,1]
            error=live.sum(axis=1)-3000
            summary.append([board,offset,int(one.sum()),int((abs(error)>100).sum()),
                            round(float(np.max(abs(error))),5)])
            if offset==100:
                b=np.column_stack((live,error))
                wave=np.column_stack((t,b)) if board=="Z" else np.column_stack((wave,b))
    table(OUT/"aa-cut.csv","board offset_us single_complete over_100us worst_abs_us".split(),summary)
    table(OUT/"aa-loss.csv","cut_us z_left z_right z_error aa_left aa_right aa_error".split(),np.round(wave,6))
    return summary,wave


def screen():
    states=logic()
    assert len(truth("edge"))==512
    table(OUT/"aa-truth.csv","p1 p2 run a b c right j5 j6".split(),states)
    wire=prefixes()
    table(OUT/"aa-prefix.csv","board bytes invalid mixed min_ticks max_ticks sum_error_us".split(),wire)
    timed=phases()
    table(OUT/"aa-phases.csv","case board phases completed mixed truncated off".split(),timed)
    assert all(r[6]==4096 and (r[4]==128 if r[1]=="Z" else r[4]==r[5]==0) for r in timed)
    loads=list(sweep(three_series=True,loop="edge"))
    table(OUT/"aa-loads.csv",list(records("z-loads.csv")[0]),loads)
    stress=[r for r in loads if r[0]=="stress"]
    cuts_data,wave=cuts()
    # Contact, final wire break and switch opening during traction.
    trips=[]
    for fault,t in product(("contact","wire","run"),(0,230,470)):
        for axes in ((.6,0.,0.),(0.,.6,0.),(0.,0.,.86)):
            trace,r=drive("edge",fault,t,axes,steps=t//10+85)
            cut=trace[trace[:,3]==0]
            delay=int(cut[0,0]-t)
            assert delay<=(30 if t==0 else 10) and delay>0
            assert not cut[:,5].any() and r.ctrl.loop_lock and not r.arm()
            if not t:
                assert not trace[:,5].any()
            trips.append([fault,t,*axes,delay,trace[:,7].max(),trace[:,11].max(),
                          r.gate.partial_left,r.gate.incomplete])
    table(OUT/"aa-trips.csv","fault t_ms x y yaw delay_ms drift_mm rotation_deg cut_l cut_r".split(),trips)
    summary=dict(phases=sum(r[2] for r in timed if r[1]=="AA"),
        mixed_old=sum(r[4] for r in timed if r[1]=="Z"),
        mixed_new=sum(r[4] for r in timed if r[1]=="AA"),
        prefix_old=sum(r[3] for r in wire if r[0]=="Z"),
        prefix_new=sum(r[3] for r in wire if r[0]=="AA"),
        late_ms=max(r[5] for r in trips if r[1]),drift_mm=max(r[6] for r in trips),
        rotation_deg=max(r[7] for r in trips),trips=len(trips),
        stress=sum(r[-1]=="armed" for r in stress),max_A=max(r[13] for r in stress),
        servo_V=min(r[14] for r in stress),logic_V=min(r[15] for r in stress),
        cuts={k:dict(single=sum(r[2] for r in cuts_data if r[0]==k),
                     over=sum(r[3] for r in cuts_data if r[0]==k),
                     worst=max(r[4] for r in cuts_data if r[0]==k)) for k in ("Z","AA")})
    print(summary,flush=True)
    save("aa-screen.json",summary)

def report():
    cases=records("aa-missions.csv")
    by_group={g:[r for r in cases if r["group"]==g] for g in {r["group"] for r in cases}}
    good=[r for r in cases if r["group"] in ("broad","narrow","fast","slow")]
    bad=[r for r in cases if r["group"] in ("fault","read_error","release_bus")]
    assert (len(good),len(bad))==(704,96)
    s=json.loads((OUT/"aa-screen.json").read_bytes())
    s.update(spice=json.loads((OUT/"aa-spice.json").read_bytes()),
        passed=sum(int(r["pass"]) for r in good),
        latched=sum(r["latched"]=="1" and r["power_end"]==r["torque_enabled_end"]=="0" for r in bad),
        mixed=sum(int(r["mixed_pair"]) for r in cases),
        release_mixed=sum(int(r["mixed_pair"]) for r in by_group["release_bus"]),
        max_shift=max(float(r["max_shift_mm"]) for r in good),
        pair_error=max(float(r["max_error_us"]) for r in cases),
        truncated=sum(int(r["truncated_left"])+int(r["truncated_right"]) for r in cases))
    print(s,flush=True)
    s["scope"]=np.loadtxt(OUT/"aa-scope.csv",delimiter=",",skiprows=1).tolist()
    s["loss"]=np.loadtxt(OUT/"aa-loss.csv",delimiter=",",skiprows=1)[::2].tolist()
    save("aa-study.json",s)


if __name__=="__main__":
    if "--spice" in sys.argv:
        spice()
    else:
        if "--report" not in sys.argv:
            screen()
        report()
