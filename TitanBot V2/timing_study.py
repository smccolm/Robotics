"""AX. Run the complete compact firmware in a synthetic board on the host."""
from configparser import ConfigParser
from pathlib import Path
from tempfile import TemporaryDirectory
import os,shutil,subprocess
from deck import ROOT,OUT,table,save

OLD="e76c1f5e6f699d66478e31318a8d11734dbfe696"
SOFTWARE="019657dd53bfcb0296a7aabfaad250ce67a91283"
FIXTURE=ROOT/"timing_board.cpp"
SRC=ROOT/"src"
FIELDS="path point pause_us fault phase_us overhead_us masked start_us age_ms end_us renewals last_on_us first_off_us enabled inhibit trip brake watchdog bank late_pwm sequence scan_us remaining_us pwm".split()


def flags(target="compact_3v3"):
    # PlatformIO's section references contain colons. Expand only the
    # build_flags chain inherited by the actual compact target.
    cfg=ConfigParser(interpolation=None,delimiters=("=",))
    cfg.read(ROOT/"platformio.ini")
    def follow(name):
        for item in cfg[name]["build_flags"].split():
            if item.startswith("$"):
                section,field=item[2:-1].rsplit(".",1)
                assert field=="build_flags"
                yield from follow(section)
            else:
                assert item.startswith("-D")
                yield item[2:].replace("="," ")
    return list(follow("env:"+target))


def compile_board(folder,old,early=False,rtc=False,prototype=False):
    if old:
        def source(p):
            ref=SOFTWARE if old=="software" else OLD
            return subprocess.check_output(["git","show",ref+":TitanBot V2/src/"+p.name],cwd=ROOT)
    else:
        def source(p):return p.read_bytes()
    for f in [SRC/"main.cpp",*sorted(SRC.glob("*.h"))]:
        if old and (f.name in ("pulse_permit.h","rtc_guard.h") or (old!="software" and f.name=="drive_window.h")):continue
        (folder/f.name).write_bytes(source(f))
    if early:
        # Re-run the prototype margin with the same fixture and firmware.
        p=folder/"pulse_permit.h"
        data=p.read_text(encoding="utf-8")
        assert data.count("advance=256,")==1
        p.write_text(data.replace("advance=256,","advance=32,"),encoding="utf-8")
    # All stand-in declarations live in the test translation unit.
    for f in ("driver/timer.h","soc/gpio_struct.h","esp_timer.h","Arduino.h","Wire.h","WiFi.h","WiFiUdp.h","esp_task_wdt.h",
              "driver/periph_ctrl.h","soc/mcpwm_struct.h","soc/gpio_sig_map.h","soc/gpio_reg.h"):
        dst=folder/f
        dst.parent.mkdir(exist_ok=True)
        dst.write_text("")
    extras=flags("compact_rtc_3v3")+["BB_FIXTURE 1"] if rtc else flags()
    if prototype:extras.append("BB_INITIAL 1")
    (folder/"compact_flags.h").write_text("".join("#define "+k+"\n" for k in ["ARDUINO 10819",*extras,*(["AX_WINDOW 1"] if old=="software" else [] if old else ["AX_WINDOW 1","AY_PULSE 1"])]))
    shutil.copyfile(FIXTURE,folder/FIXTURE.name)
    shutil.copyfile(ROOT/"pulse_board.h",folder/"pulse_board.h")
    if rtc:
        for h in ("rtc_board.h","rtc_trials.h"):shutil.copyfile(ROOT/h,folder/h)
    target=folder/("ax.exe" if os.name=="nt" else "ax")
    if os.name=="nt":
        vs=Path(os.environ["ProgramFiles(x86)"])/"Microsoft Visual Studio/Installer/vswhere.exe"
        base=subprocess.check_output([vs,"-latest","-products","*","-requires",
            "Microsoft.VisualStudio.Component.VC.Tools.x86.x64","-property","installationPath"],text=True).strip()
        setup=Path(base)/"VC/Auxiliary/Build/vcvars64.bat"
        subprocess.run(f'call "{setup}" >nul && cl /nologo /std:c++17 /O2 /EHsc /I. /utf-8 /D_CRT_SECURE_NO_WARNINGS timing_board.cpp /Fe:ax.exe',
                       cwd=folder,shell=True,check=True)
    else:
        subprocess.run(["c++","-std=c++17","-O2","-I.","timing_board.cpp","-o",target],cwd=folder,check=True)
    return target


PULSE_FIELDS=("condition clock_hz phase_us ready publish_us due_us cut_us "
              "compare peak enabled inhibit restarts watchdog fault oe_edges").split()


def pulse_cases(binary):
    log=subprocess.check_output([binary,"challenge"],text=True,cwd=binary.parent)
    rows=[line.split(",") for line in log.splitlines()]
    assert len(rows)==2107 and all(len(r)==len(PULSE_FIELDS) for r in rows)
    return rows


def run(cases,old=False,continuous=False):
    cache=ROOT/".cache"
    cache.mkdir(exist_ok=True)
    with TemporaryDirectory(dir=cache) as tmp:
        binary=compile_board(Path(tmp),old)
        if continuous:
            if not old:
                table(OUT/"ay-pulse.csv",PULSE_FIELDS,pulse_cases(binary))
                recover=subprocess.check_output([binary,"resume"],text=True,cwd=tmp)
                table(OUT/"ay-resume.csv",("pause_us near_expiry stop interrupt_first dropped "
                      "woke tripped enabled inhibit").split(),[r.split(",") for r in recover.splitlines()])
                prototype=Path(tmp)/"early"
                prototype.mkdir()
                table(OUT/"ay-early.csv",PULSE_FIELDS,pulse_cases(compile_board(prototype,False,True)))
            log=subprocess.check_output([binary,"train"],text=True,cwd=tmp)
            rows=[list(map(int,line.split(","))) for line in log.splitlines()]
            assert len(rows)==64
            columns=("overhead_us phase_us origin_us duration_us scans work_over_10ms spacing_ge_11ms "
                     "min_spacing_us max_spacing_us max_work_us max_publish_us trip enabled stop_loop_us")
            tag="software" if old=="software" else "previous" if old else "compact"
            table(OUT/f"ax-run-{tag}.csv",columns.split(),rows)
        data="".join(" ".join(map(str,line))+"\n" for line in cases)
        r=subprocess.run([binary],input=data,text=True,check=True,stdout=subprocess.PIPE,cwd=tmp)
    results=[]
    for row in r.stdout.splitlines():
        first,*rest=row.split(";")
        values=first.split(",")
        info=dict(zip(FIELDS,values[:2]+list(map(int,values[2:])),strict=True))
        events=[[int(t),k,int(n)] for t,k,n in (x.split(",") for x in rest)]
        results.append((info,events))
    assert len(results)==len(cases)
    return results


# Reuse the same executable fixture with the pinned old firmware and the release.
# Typical overhead is a scenario input rather than a measured latency bound.
EXAMPLES={
    "nominal":("Moving normally","drive","-",0,0,False),
    "first":("Late first enable","arm","amps",26000,0,False),
    "readback":("Slow servo readback","drive","verify",7500,0,False),
    "held":("Blocked sensor read","drive","volts",30000,0,False),
    "silent":("Control task stalls at 150 ms","silence","-",0,0,False),
    "masked":("Timer blocked before update","silence","-",0,0,True),
    "after":("Freeze after update","silence","-",0,0,2),
    "radio":("Late command reception","drive","receive",32000,0,False),
    "expired":("Old command during readback","expiry","verify",7200,0,False),
    "brake":("Link loss with responsive task","lost","-",0,0,False),
    "range":("No sonar return","range","-",0,0,False),
    "bank":("Servo register mismatch","drive","verify",0,2,False),
    "post":("Sensor stalled after enable","motion","motion",30000,0,False),
    "pwm":("Delay between motor pins","drive","lastPin",7400,0,False),
    "stop":("Delayed STOP packet","stop","receive",12000,0,False)
}


def plan():
    cases=[]
    names=[]
    def add(name,path,point="-",pause=0,fault=0,phase=0,overhead=30,masked=False,start=0,trace=False):
        names.append(name)
        cases.append((path,point,pause,fault,phase,overhead,int(masked),start,int(trace)))
    for name,(_,path,k,v,f,mask) in EXAMPLES.items():
        for phase in range(0,1000,50):
            add(name,path,k,v,f,phase,masked=mask,trace=True)
    # Target both counter wraps within the silence test. The same schedules
    # also straddle the millisecond rollover during startup and driven scans.
    for start in [0,2**32-1137000,1000*2**32-1137000,1000*2**32-400000]:
        for phase in range(0,1000,10):
            for point in ("ready","volts","amps","probeA","probeB","write","verify"):
                add("first_late","arm",point,26000,phase=phase,start=start)
                add("driving_late","drive",point,7500,phase=phase,start=start)
            add("silence","silence",phase=phase,start=start)
            add("timer_masked","silence",phase=phase,start=start,masked=True)
            add("freeze_after","silence",phase=phase,start=start,masked=2)
            add("lost_brake","lost",phase=phase,start=start)
            add("slow_brake","range","probeA",9200,phase=phase,start=start)
            add("post_control","motion","motion",30000,phase=phase,start=start)
            for path in ("arm","drive","brake","range","stop","motion"):
                add("ordinary",path,phase=phase,start=start)
    for path in ("arm","drive"):
        for point in ("ready","volts","amps","probeA","probeB","write","verify"):
            add("nack",path,point,100,1)
        add("mismatch",path,"verify",0,2)
        # Find the boundary on either side of the 10 ms publication check.
        for t in range(4400,4601):
            add("boundary",path,"verify",t)
    for path in ("arm","drive","brake","range","motion"):
        for overhead in (0,30,70,150,250,400,650,800):
            add("cost",path,overhead=overhead)
    return names,cases


def study(old=False):
    names,cases=plan()
    rows=run(cases,old,continuous=True)
    tag="software" if old=="software" else "previous" if old else "compact"
    groups={}
    examples={}
    limits=[]
    for name,(r,events) in zip(names,rows,strict=True):
        state=r["trip"]
        off=r["first_off_us"]
        if events:
            examples.setdefault(name,[]).append(dict(**r,events=events))
            continue
        if name=="cost":
            limits.append([r[k] for k in ("path","overhead_us","last_on_us","end_us","enabled","trip")])
            continue
        g=groups.setdefault(name,dict(cases=0,enabled=0,renewed=0,late=0,writes=0,
            max_on=None,first_off=None,last_off=None,overrun=None,stale=0))
        g["cases"]+=1
        g["enabled"]+=r["enabled"]
        g["renewed"]+=int(r["renewals"]>0)
        g["late"]+=int(r["last_on_us"]>=10000)
        g["writes"]+=int(r["late_pwm"]>0)
        if r["last_on_us"]>=0:g["max_on"]=max(g["max_on"] or 0,r["last_on_us"])
        if off>=0:
            g["first_off"]=min(g["first_off"] if g["first_off"] is not None else off,off)
            g["last_off"]=max(g["last_off"] or 0,off)
        if name in ("silence","timer_masked","freeze_after"):
            delta=(off if off>=0 else r["end_us"])-r["remaining_us"]
            g["overrun"]=max(g["overrun"] or 0,delta)
            g["stale"]+=int(delta>=1000)
        if name=="ordinary":
            if r["path"]=="stop":assert state==0 and not r["enabled"] and r["inhibit"]
            elif r["path"]=="range":assert state==10 and r["brake"] and r["inhibit"]
            else:assert state==1 and r["enabled"] and not r["inhibit"]
        if name=="lost_brake":assert state==2 and r["brake"] and r["enabled"] and r["inhibit"]
        if name in ("nack","mismatch"):assert not r["enabled"] and r["inhibit"],r
        if name=="post_control":
            assert r["watchdog"]
            elapsed=off-r["last_on_us"]
            assert (19000<=elapsed<20000 if old else elapsed==18744),r
        if old=="software":
            if name in ("timer_masked","freeze_after"):assert off==-1 and r["enabled"]
            if name=="silence":assert off>=0 and 0<=delta<1000
        if not old:
            if name in ("first_late","driving_late","slow_brake"):
                assert not r["enabled"] and r["inhibit"] and not r["renewals"] and state==7,r
            if name=="timer_masked":
                assert off>=0 and delta<0 and not r["renewals"] and not r["enabled"] and r["inhibit"],r
            if name in ("silence","freeze_after"):
                assert off>=0 and delta==-256 and not r["enabled"] and r["inhibit"],r
            if name=="boundary":
                # Budget the two 20 kHz periods before the first pin write.
                start_pwm=r["pause_us"]+(5462 if r["path"]=="arm" else 5450)
                assert (r["renewals"]==1)==(start_pwm+100<10000)
                assert not r["late_pwm"]
    print(tag,sum(g["cases"] for g in groups.values()),"checks plus",len(limits),"cost and",
          sum(map(len,examples.values())),"examples")
    for name,g in groups.items():print(name,g)
    table(OUT/f"ax-{tag}.csv","path overhead_us publish_us end_us enabled trip".split(),limits)
    save(f"ax-{tag}.json",dict(source=SOFTWARE if old=="software" else OLD if old else "compact_3v3",interval_us=10000,
         titles={k:v[0] for k,v in EXAMPLES.items()},groups=groups,examples=examples))


if __name__=="__main__":
    import argparse
    parser=argparse.ArgumentParser()
    parser.add_argument("--previous",action="store_true",help="requires the e76c1f5 tree in local Git history")
    parser.add_argument("--software",action="store_true",help="reproduce AX at 019657d")
    args=parser.parse_args()
    study("software" if args.software else args.previous)
