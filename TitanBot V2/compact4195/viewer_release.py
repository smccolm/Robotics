"""Shared input contract for the live viewer and Cycles."""
import json
from pathlib import Path
from hashlib import sha256
from compact_display import stamp

HERE=Path(__file__).resolve().parent
ROOT=HERE.parent
FAB=HERE/"studio"
DISPLAY=FAB/"compact-display.json"

def read(name):
    return json.loads((FAB/(name+".json")).read_bytes())

def verify():
    d=read("compact-display")
    model=read("af-model")
    if model.get("variant")!="4195" or model["sha256"]!=d["model"]:
        raise ValueError("Wrong chassis")
    for key,field in (("wheels","wheelManifest"),("cards","cardManifest"),("pcb","pcbManifest")):
        data=read("compact-"+key)
        if (data["sha256"]!=d[key] or data.get("model",d["model"])!=d["model"]
            or stamp(FAB/("compact-"+key+".json"))!=d[field]):
            raise ValueError("Wrong installed "+key)
    return d

def studio_revision():
    return dict(display=stamp(DISPLAY),renderer=stamp(ROOT/"studio/compact.py"),
                cards=read("compact-cards")["sha256"],surfaces=stamp(ROOT/"studio/installed.py"))

def assets(reference):
    # Allow only common front-end dependencies and unchanged physical parts.
    common="""/ /lab.css /three.js /three.core.min.js /OrbitControls.js /compact_lab.js
       /compact.js /compact_wheels.js /compact_drive.js /compact_replay.js
       /post_stress.js /wheel_sequence.js /studio_light.js /compact_bearing.js
       /installed.js /compact_pcb.js /lead.js /studio.js /pan.js /b14.html
       /compact-sections.json /compact-rim-fit.json /compact-bearing.json
       /compact-clearance.json /compact-clearance.csv /compact-core.csv
       /post-Outer.json /post-Inner.json /post-Outer.csv /post-Inner.csv
       /am-motion.json /am-fit.json /am-sweep.csv
       /compact/Camera.md /compact/AM01.stl /compact/AM02.step /compact/AM03.stl
       /compact/O04.svg /compact/O03.step /compact/O04.step /compact/O04.stl
       /compact/O05.step /compact/MR52ZZ.step /compact/Compact-cap.step /compact/Compact-cap.stl"""
    paths={url:reference[url] for url in common.split()}
    paths.update({k:v for k,v in reference.items() if k.startswith('/compact/Rim-')})
    paths["/service4195.js"]=ROOT/"web/service4195.js"
    paths["/flex4195.js"]=ROOT/"web/flex4195.js"
    paths["/compact/service.bin"]=FAB/"service.bin"
    paths["/service.json"]=FAB/"service.json"
    for name in ("loom.csv","socket-order.csv","bend-review.csv"):
        paths["/"+name]=HERE/"checks"/name
    paths["/gravity.json"]=FAB/"gravity.json"
    for name in ("compact","pcb","wheels","cards"):
        paths["/compact/"+name+".bin"]=FAB/(name+".bin")
    for name in ("af-model","af-wires","compact-display","compact-wheels","compact-pcb","compact-cards","compact-demo","connections","studies"):
        paths["/"+name+".json"]=FAB/(name+".json")
    for name in ("buy.csv","make.csv"):
        paths["/compact/"+name]=HERE/name
    paths["/compact/DriveStud.step"]=HERE/"cad/DriveStud.step"
    for name in ("connections.csv","ports.svg"):
        paths["/"+name]=HERE/name
    for name in ("Monitor","Deck","Edge","Paired","Hub","Axle","AG01","Return"):
        paths["/"+name+".kicad_pcb"]=HERE/"boards"/name/(name+".kicad_pcb")
    paths["/Monitor-job.gbrjob"]=HERE/"cam/Monitor/Monitor-job.gbrjob"
    for url,src in (("converters.csv","converters.csv"),("monitor-load.json","power.json"),
                    ("monitor-load.csv","monitor.csv"),("monitor-pulse.csv","heat.csv"),("monitor-corners.csv","power.csv")):
        paths["/"+url]=HERE/"checks"/src
    for key in read("compact-studio"):
        paths["/studio/"+key+".png"]=FAB/"renders"/(key+".png")
    return paths

def digest(p):
    return sha256(p.read_bytes()).hexdigest() if p.suffix in (".bin",".png") else stamp(p)

def sources():
    # Check the authored design and the immutable reference components used
    # to build it. Hardware measurements remain a separate qualification.
    tracked={HERE/p for p in ("docks.csv","connections.csv","viewer_build.py","service_motion.py","dress.py","header.py","loom.py","local_ports.py","form.py",
        "buy.csv","make.csv","checks/converters.csv","checks/power.csv")}
    for name in ("compact-pcb","compact-cards"):
        for key,value in read(name)["sources"].items():
            path=ROOT/key
            if stamp(path)!=value:raise ValueError("Rebuild the PCB library for "+key)
            tracked.add(path)
    tracked.update((HERE/"cad").glob("*.step"))
    tracked.update(ROOT/p for p in ("compact_display.py","compact_wheel.py","compact_pcb.py","compact_cards.py",
        "results/af-model.json","results/af-wires.json","results/compact-wheels.json",
        "fabrication/compact/compact.bin","fabrication/compact/wheels.bin"))
    return tracked

def keyset(paths):
    return {p.relative_to(ROOT.parent).as_posix():digest(p) for p in sorted(paths)}

def vehicle_sources():
    files={ROOT/p for p in ("compact_demo.py","rig.py","lab.py","wheel_drive.py","regulated.py",
        "local_plant.py","verified_pwm.py","series_pack.py","imu_trials.py","meter.py","sonar.py",
        "compact4195/vehicle.py","compact4195/firmware/dual.h")}
    return keyset(files)

def check_links():
    import csv
    with (HERE/"connections.csv").open(encoding="utf-8-sig") as f:circuits=list(csv.DictReader(f))
    if read("connections")!=circuits:raise ValueError("Regenerate harness from connections.csv")
    leads=read("af-wires")
    names={p[0] for p in read("af-model")["parts"]}
    with (HERE/"docks.csv").open(encoding="utf-8-sig") as f:docks={d["port"] for d in csv.DictReader(f)}
    if not all(1<=seg["circuit"]<=len(circuits) for seg in leads):raise ValueError("Unknown lead")
    for index,r in enumerate(circuits,1):
        g,i=r["disconnect"],r["pin"]
        a,b=r["source"],r["destination"]
        tails=[w for w in leads if w["circuit"]==index]
        expected=[(a,b)]
        if g in docks:
            if f"Dock/{g}/crimp{int(i)-1}" not in names or "Probe/"+a.split()[-1]+"/fine" not in names:
                raise ValueError("Missing terminal for "+a)
        if r["awg"]=="post":
            expected=[]
            if f"Post/{g}/{i}/pin" not in names:raise ValueError("Missing "+a)
        if [(w["start"],w["end"]) for w in tails]!=expected:raise ValueError("Broken path "+a)
        if any((w["group"],w["net"],w["awg"])!=(g,r["net"],r["awg"]) for w in tails):
            raise ValueError("Contact mismatch "+a)
        if sum(w["mm"] for w in tails)>float(r["allowance_mm"])+.01:raise ValueError("Short allowance "+a)

def inventory(paths):
    tracked=set(paths.values())|{FAB/"compact-studio.json",FAB/"inputs.json",HERE/"viewer_release.py"}|sources()
    for folder,pattern in (("boards","*/*.kicad_pcb"),("cam","*/*"),("cad","*.step")):
        tracked.update(p for p in (HERE/folder).glob(pattern) if p.is_file())
    tracked.update(HERE/p for p in ("firmware/dual.h","firmware/axle.cpp","firmware/frame.h","vehicle.py","viewer_build.py","check_service.py","flex.py","service_check.cpp","wheel_clearance.py","dock_gravity.py","service_cad.py","docks.py","consolidation.py"))
    tracked.update(ROOT/p for p in ("studio/installed.py","studio/compact.py","compact_demo.py",
        "rig.py","compact_cards.py","compact_pcb.py","lab.py"))
    return keyset(tracked)

def validate(paths):
    d=verify()
    for artifact,key in (("compact","model"),("wheels","wheels"),("cards","cards"),("pcb","pcb")):
        if digest(FAB/(artifact+".bin"))!=d[key]:raise ValueError("Geometry mismatch "+key)
    demo=read("compact-demo")
    if demo["model"]!=d["model"] or demo["sources"]!=vehicle_sources():raise ValueError("Stale course")
    if read("inputs")!=keyset(sources()):raise ValueError("Rebuild the 4195 assembly")
    check_links()
    from .check_service import inputs
    from .dock_gravity import sources as support_inputs
    motion=read("service")
    if motion["inputs"]!=inputs() or motion["digest"]!=digest(FAB/"service.bin"):
        raise ValueError("Rebuild cable motion and rerun the assembly sweep")
    if read("gravity")["inputs"]!=support_inputs():
        raise ValueError("Rebuild local header gravity tests")
    stills=read("compact-studio")
    keys={"card"+n for n in read("compact-cards")["boards"]}
    keys.update("""pcbAF wheelRoot wheelDome wheelCompact motorAZ feedback service powerBA probeBE hostBD
        servoAZ compactAF cameraAM terminalsAM controlsAF wiringAF coaxAQ controllerB10 socketAQ
        cradleAH tapAK jointAK""".split())
    if stills.keys()!=keys:raise ValueError("Incomplete studio catalog")
    expected=dict(**studio_revision(),pcb=d["pcb"],wheels=d["wheels"],geometry=d["model"],
                  manifest=digest(FAB/"af-model.json"),harness=digest(FAB/"af-wires.json"))
    for key,item in stills.items():
        if item!=dict(**expected,image=digest(paths["/studio/"+key+".png"])):
            raise ValueError("Stale still "+key)

def checked(reference):
    paths=assets(reference)
    actual=inventory(paths)
    want=read("release")
    if actual!=want:
        bad=sorted(k for k in set(actual)|set(want) if actual.get(k)!=want.get(k))
        raise ValueError("4195 studio changed. Rebuild and verify before serving. "+str(bad))
    return paths

if __name__=="__main__":
    from lab import COMPACT_ASSETS
    paths=assets(COMPACT_ASSETS)
    validate(paths)
    (FAB/"release.json").write_text(json.dumps(inventory(paths),indent=2)+"\n",encoding="utf8",newline="\n")
