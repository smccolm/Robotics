"""AD summaries. A failed fit or optical sample stays in the denominator."""
from design import OUT,table,save
from mounted_report import rows
import numpy as np


def view():
    motions=rows("ad-refine")
    traces=[]
    counts=[]
    travel=[]
    for variant in ("AC","fit"):
        sample,=[r for r in motions if r["variant"]==variant and r["seed"]=="1250165" and float(r["step_ms"])==.25]
        a=np.loadtxt(OUT/f"ad-{variant.lower()}-trace.csv",skiprows=1,delimiter=",")
        assert a.shape==(100,13)
        counts.append(float(sample["overlap_ms"]))
        travel.append(float(sample["strafe_m"])*1e3)
        a[:,2]+=travel[-1]-a[-1,2]
        traces.append(a)
    p,q=traces
    assert (p[:,0]==q[:,0]).all()
    s=np.column_stack([p[:,0]-1600,p[:,2],q[:,2],*[x[:,j] for j in range(4,8) for x in (p,q)]])
    code=int(float(sample["code"]))
    table(OUT/"ad-view.csv",("ms ac_mm ad_mm ac_FL ad_FL ac_FR ad_FR ac_RL ad_RL ac_RR ad_RR").split(),s)
    save("ad-view.json",dict(before=travel[0],after=travel[1],ac=counts[0],ad=counts[1],
                             left=f"G{4+code}",right=f"G{4-code}",trace=s.tolist()))


def report():
    data=[]
    incoming={r["seed"]:r["shortage"]=="0" and r["optics"]=="1" and r["fit"]=="1" for r in rows("ad-lot")}
    for tag in ("paired","plan","new"):
        samples=rows("ad-"+tag)
        assert len(samples)==(800 if tag=="plan" else 640)
        for version in sorted({r["variant"] for r in samples}):
            subset=[r for r in samples if r["variant"]==version]
            missions=[r for r in subset if r["group"] in ("broad","narrow","slow","fast")]
            faults=[r for r in subset if r not in missions]
            def accept(r):
                return (tag!="new" or incoming[r["seed"]]) and (version=="AC" or float(r["fit_ok"])==1.)
            def values(name):
                return [float(r[name]) for r in missions]
            data.append([tag,version,len(missions),sum(accept(r) for r in missions),
                sum(int(r["pass"]) for r in missions),sum(accept(r) and r["pass"]=="1" for r in missions),
                len(faults),sum(r["latched"]=="1" and r["power_end"]=="0" for r in faults),
                min(values("forward_m")),min(values("strafe_m")),min(values("turn_rad")),
                min(values("stand_gap_mm")),min(values("overlap_ms")),np.mean(values("overlap_ms")),
                max(values("peak_N")),max(values("peak_pack_A")),min(values("min_servo_V"))])
            print(data[-1])
    table(OUT/"ad-study.csv",("cohort variant n incoming missions joint injections off min_fwd_m min_side_m min_yaw_rad "
                             "stand_mm min_four_ms mean_four_ms max_wheel_N pack_A servo_V").split(),data)


if __name__=="__main__":
    view()
    report()
