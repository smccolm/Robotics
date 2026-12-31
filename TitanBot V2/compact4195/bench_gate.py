"""Independent first-article gate. This command never flashes or authorizes a drive."""
import argparse,csv,itertools,math
from pathlib import Path
modes=("straight","strafe","pivot","crawl")
tests=list(itertools.product(("3777-3V3","3777-5V","4195-5V"),("FL","FR","RL","RR"),modes))
fields="test station mode serial loaded_rpm pack_peak_A vm_peak_A bus_min_V servo_min_V servo_max_V logic_min_V hot_C stop_ms fit_ok service_ok temp_ok phase_ok motor_10turn hub_10turn max_lash_deg magnetic_ok".split()
def template(file):
    with file.open("x",newline="",encoding="utf8") as f:
        w=csv.writer(f,lineterminator="\n")
        w.writerow(fields)
        for k in tests:w.writerow([*k]+[""]*(len(fields)-3))
def evaluate(rows):
    data={(r["test"],r["station"],r["mode"]):r for r in rows}
    if set(data)!=set(tests) or len(rows)!=len(tests):return ["incomplete test matrix"]
    errors=[]
    for drive in ("3777-3V3","3777-5V","4195-5V"):
        devices=[]
        for station in ("FL","FR","RL","RR"):
            ids={data[drive,station,k]["serial"].strip() for k in modes}
            if len(ids)!=1 or "" in ids:errors.append((drive,station,"serial"))
            devices.extend(ids)
        if len(set(devices))!=4:errors.append((drive,"four distinct specimens required"))
    for key,r in data.items():
        lee=key[0]=="4195-5V"
        try:
            values=[float(r[k]) for k in fields[4:] if lee or fields.index(k)<fields.index("phase_ok")]
            if not all(map(math.isfinite,values)):raise ValueError()
            rpm,pack,vm,bus,lo,hi,logic,hot,stop,fit,swap,thermal=values[:12]
            checks=dict(rails=10.05<=bus<=12.825 and 4.8<=lo<=hi<=5.5 and 4.75<=logic<=5.25,
                        current=0<pack<=4.5 and 0<vm<=2.5,stop=0<stop<=300,
                        physical=(fit==swap==thermal==1 and 0<hot<100),speed=rpm>0)
            if lee:
                phase,m,h,lash,field=values[12:]
                reference=data[("3777-3V3",*key[1:])]
                checks.update(feedback=phase==field==1 and m==5760 and h==640 and 0<=lash<=9,
                              baseline=rpm>=float(reference["loaded_rpm"]))
            for name,result in checks.items():
                if not result:errors.append((*key,name))
        except (ValueError,TypeError,KeyError):
            errors.append((*key,"missing or nonfinite measurement"))
    return errors
if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("file",type=Path)
    p.add_argument("--template",action="store_true")
    args=p.parse_args()
    if args.template:template(args.file)
    else:
        with args.file.open(encoding="utf-8-sig") as f:bad=evaluate(list(csv.DictReader(f)))
        if bad:raise SystemExit(f"HOLD: {len(bad)} findings, first {bad[0]}")
        print("Measurement screen passed. Review raw traces, fit records and thermal qualification independently.")
