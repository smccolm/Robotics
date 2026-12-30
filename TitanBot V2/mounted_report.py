"""Summaries for mounted switch and jaw trials. All loads are simulated."""
import csv
import sys
import numpy as np
from design import OUT,save,table


def rows(stem):
    with (OUT/(stem+".csv")).open() as f:
        return list(csv.DictReader(f))


def grip():
    a,b=[np.loadtxt(OUT/f"ab-{k}-drop.csv",delimiter=",",skiprows=1) for k in ("aa","ab")]
    b=b[:len(a)]
    assert np.allclose(a[:,0],b[:,0])
    trace=np.column_stack((a[:,0],a[:,1],b[:,1],a[:,8],b[:,8],a[:,6],b[:,6]))
    table(OUT/"ab-grip.csv","ms aa_left_deg ab_left_deg aa_drop_mm ab_drop_mm aa_Nmm ab_Nmm".split(),trace)
    def lost(stem):
        r=rows("ab-"+stem+"-cuts")
        assert len(r)==640
        return sum(float(x["first_25mm_ms"])>=0 for x in r)
    tests=rows("ab-all")
    save("ab-grip.json",dict(trace=trace.tolist(),original=lost("stock"),tapered=lost("all"),
        clearance=min(float(r["stand_gap_mm"]) for r in tests),
        releases=sum(int(r["opened"]) for r in tests if r["pass"]=="1")))


def report():
    data=[]
    for name in ("all","mobile","tuned","final","balanced","check"):
        motions=rows("ab-"+name)
        intended=[r for r in motions if r["group"] in ("broad","narrow","slow","fast")]
        faults=[r for r in motions if r not in intended]
        cuts=rows("ab-"+name+"-cuts")
        short=[r for r in cuts if r.get("test")!="tail9"]
        extra=[r for r in cuts if r.get("test")=="tail9"]
        assert len(motions)==(320 if name=="check" else 800)
        assert len(cuts)==640
        data.append([name,len(intended),sum(int(r["pass"]) for r in intended),len(faults),
            sum(int(r["latched"]) for r in faults),min(float(r["stand_gap_mm"]) for r in motions),
            sum(int(r["stand_contact"]) for r in motions),min(float(r["forward_m"]) for r in intended),
            min(float(r["strafe_m"]) for r in intended),min(float(r["turn_rad"]) for r in intended),
            max(float(r["peak_pack_A"]) for r in motions),min(float(r["min_servo_V"]) for r in motions),
            len(short),sum(float(x["first_25mm_ms"])>=0 for x in short),
            len(extra),sum(float(x["first_25mm_ms"])>=0 for x in extra)])
        print(data[-1])
    table(OUT/"ac-study.csv",("profile planned passed injected latched stand_mm stand_hits min_x_m "
        "min_y_m min_turn_rad pack_A servo_V cuts drops tail9 drops9").split(),data)


if __name__=="__main__":
    grip()
    if "--grip" not in sys.argv:
        report()
