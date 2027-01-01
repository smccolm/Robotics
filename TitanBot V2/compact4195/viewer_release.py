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
       /wheel_sequence.js /studio_light.js
       /installed.js /compact_pcb.js /lead.js /studio.js /pan.js /b14.html
       /am-motion.json /am-fit.json /am-sweep.csv
       /compact/Camera.md /compact/AM01.stl /compact/AM02.step /compact/AM03.stl"""
    paths={url:reference[url] for url in common.split()}
    for name in ("report.html","report.css","report.js","data.js","compactAF.png",
                 "output/pdf/Compact-4195-baseline.pdf"):
        paths["/baseline/"+name]=HERE/"baseline"/name
    from .p60_studio import SHOP, PARTS
    for f in PARTS.iterdir():
        if f.suffix in (".stl",".step"):
            paths["/p60/parts/"+f.name]=f
    for hand in ("FL-RR","FR-RL"):
        for file in (f"P60-{hand}.step",hand+"-tread.csv"):
            paths["/p60/"+file]=SHOP/file
    for file in ("shopping.csv","pickup.csv","p60-outer.csv","p60-inner.csv","spin.json"):
        paths["/p60/"+file]=SHOP/file
    paths["/Y22.mp4"]=HERE/"Y22.mp4"
    paths["/Y22.step"]=HERE/"Y22.step"
    for name in ("Y01.step","Y11.step","Y12.step","Y12.stl"):
        paths["/"+name]=HERE/"cad"/name
    paths["/battery.js"]=ROOT/"web/battery.js"
    paths["/battery-study.md"]=HERE/"Battery.md"
    for name in ("hatch.json","battery.json","battery-service.json","battery-duty.csv","battery-screen.csv","battery-traces.csv","battery-sag.csv"):
        paths["/"+name]=FAB/name
    paths["/service4195.js"]=ROOT/"web/service4195.js"
    paths["/flex4195.js"]=ROOT/"web/flex4195.js"
    paths["/compact/service.bin"]=FAB/"service.bin"
    paths["/service.json"]=FAB/"service.json"
    for name in ("loom.csv","socket-order.csv","bend-review.csv"):
        paths["/"+name]=HERE/"checks"/name
    paths["/gravity.json"]=FAB/"gravity.json"
    paths["/drop.js"]=ROOT/"web/drop.js"
    for name in ("p60-fea.bin","p60-fea.json","p60-impact.csv"):
        paths["/"+name]=FAB/name
    for name in ("compact","pcb","wheels","cards"):
        paths["/compact/"+name+".bin"]=FAB/(name+".bin")
    for name in ("af-model","af-wires","compact-display","compact-wheels","compact-pcb","compact-cards","compact-demo","connections","studies"):
        paths["/"+name+".json"]=FAB/(name+".json")
    for name in ("buy.csv","make.csv"):
        paths["/compact/"+name]=FAB/name
    paths["/compact/FL-Cradle.step"]=HERE/"cad/FL-Cradle.step"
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
    return sha256(p.read_bytes()).hexdigest() if p.suffix in (".bin",".png",".stl",".mp4",".pdf") else stamp(p)

def sources():
    # Check the authored design and the immutable reference components used
    # to build it. Hardware measurements remain a separate qualification.
    tracked={HERE/p for p in ("battery_cad.py","docks.csv","connections.csv","viewer_build.py","service_motion.py","dress.py","header.py","loom.py","local_ports.py","form.py",
        "servo_tap.py","motor.py","service_cad.py","buy.csv","make.csv","checks/converters.csv","checks/power.csv")}
    for name in ("compact-pcb","compact-cards"):
        for key,value in read(name)["sources"].items():
            path=ROOT/key
            if stamp(path)!=value:raise ValueError("Rebuild the PCB library for "+key)
            tracked.add(path)
    from .p60_studio import sources as p60_sources
    tracked.update(p60_sources())
    tracked.update((HERE/"cad").glob("*.step"))
    tracked.update(ROOT/p for p in ("compact_display.py","compact_wheel.py","compact_pcb.py","compact_cards.py",
        "results/af-model.json","results/af-wires.json","fabrication/compact/compact.bin"))
    return tracked

def keyset(paths):
    return {p.relative_to(ROOT.parent).as_posix():digest(p) for p in sorted(paths)}

def vehicle_sources():
    return keyset(vehicle_files())

def vehicle_files():
    return {(ROOT/p).resolve() for p in ("../Simulation/dynamics.py","compact4195/print-wheel/working-load.csv","compact_demo.py","rig.py","lab.py","wheel_drive.py","mecanum.py","design.py","regulated.py",
        "local_plant.py","verified_pwm.py","series_pack.py","imu_trials.py","meter.py","compact_bus.py","sonar.py",
        "src/main.cpp","compact4195/vehicle.py","compact4195/hub.py","compact4195/print-wheel/pickup.csv",
        "compact4195/firmware/dual.h","compact4195/firmware/hub.h","compact4195/firmware/axle.cpp","compact4195/firmware/frame.h","journal_drag.py",
        "compact4195/p60_studio.py","compact4195/studio/compact-wheels.json")}

def drop_files():
    files={ROOT/p for p in ("compact4195/drop.py","compact_post_fea.py","mounted_fea.py",
        "compact4195/post.py","wheel_register.py","design.py","ag_profile.py","buffered.py",
        "results/rolling-inertia.json","results/wheel.json","compact4195/make.csv",
        "compact4195/studio/compact-wheels.json","../Simulation/dynamics.py")}
    files.update(ROOT/"fabrication/compact"/name for name in
                 ("O04.step","O05.step"))
    files.update((HERE/"cad/wheel").glob("*.step"))
    return {p.resolve() for p in files}|vehicle_files()

def drop_inputs():
    return keyset(drop_files())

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
    tracked=set(paths.values())|{FAB/"compact-studio.json",FAB/"inputs.json",HERE/"viewer_release.py"}|sources()|vehicle_files()
    tracked.update(HERE/p for p in ("p60_orders.py","p60_analysis.py","print_fea.py","print_spin.py",
        "landing.py","landing_fit.py","drop.py","print-wheel/working-load.csv","print-wheel/SHA256SUMS"))
    for folder,pattern in (("boards","*/*.kicad_pcb"),("cam","*/*"),("cad","*.step")):
        tracked.update(p for p in (HERE/folder).glob(pattern) if p.is_file())
    tracked.update(HERE/p for p in ("firmware/dual.h","firmware/axle.cpp","firmware/frame.h","vehicle.py","viewer_build.py","check_service.py","flex.py","service_check.cpp","wheel_clearance.py","dock_gravity.py","service_cad.py","docks.py","consolidation.py"))
    tracked.update(ROOT/p for p in ("studio/installed.py","studio/compact.py","compact_demo.py",
        "rig.py","compact_cards.py","compact_pcb.py","lab.py"))
    from .battery import inputs as battery_inputs
    tracked.update(ROOT.parent/name for name in battery_inputs())
    tracked.update((HERE/"battery_service.py",HERE/"hatch_fea.py",ROOT/"fabrication/series/Y01.step",HERE/"battery_cad.py",ROOT/"fabrication/series/Leads.step",
                    ROOT/"bench/battery_movie.cjs"))
    return keyset(tracked)

def validate(paths):
    d=verify()
    for artifact,key in (("compact","model"),("wheels","wheels"),("cards","cards"),("pcb","pcb")):
        if digest(FAB/(artifact+".bin"))!=d[key]:raise ValueError("Geometry mismatch "+key)
    demo=read("compact-demo")
    if demo["model"]!=d["model"] or demo["sources"]!=vehicle_sources():raise ValueError("Stale course")
    if read("inputs")!=keyset(sources()):raise ValueError("Rebuild the 4195 assembly")
    from .battery import inputs as battery_inputs
    if read("battery")["inputs"]!=battery_inputs():
        raise ValueError("Refresh the battery model and demand traces")
    check_links()
    from .check_service import inputs
    from .dock_gravity import sources as support_inputs
    motion=read("service")
    if motion["inputs"]!=inputs() or motion["digest"]!=digest(FAB/"service.bin"):
        raise ValueError("Rebuild cable motion and rerun the assembly sweep")
    from .hatch_fea import inputs as hatch_inputs
    if read("hatch")["inputs"]!=hatch_inputs():raise ValueError("Rebuild the hatch stiffness study")
    from .battery_service import inputs as bay_inputs
    if read("battery-service")["inputs"]!=bay_inputs():raise ValueError("Refresh battery service sweep")
    if read("gravity")["inputs"]!=support_inputs():
        raise ValueError("Rebuild local header gravity tests")
    from .p60_studio import revision, installed, HANDS, SHOP
    from .p60_analysis import inputs as fea_inputs
    from .p60_orders import orders
    w=read("compact-wheels")
    expected={name:[key,pose] for corner in HANDS for name,_,key,pose in installed(w,corner)}
    if (w["variant"]!="P60" or w["stations"]!=HANDS or w["cad"]!=revision() or
        demo["wheel"]!=w["sha256"] or d["instances"]!=expected):
        raise ValueError("Rebuild the P60 assemblies and drive demo")
    study=read("p60-fea")
    if (study["inputs"]!=fea_inputs() or study["wheel"]!=w["sha256"] or
        study["sha256"]!=digest(FAB/"p60-fea.bin")):
        raise ValueError("Rebuild the P60 stress and first-contact study")
    for name,content in orders():
        if (FAB/name).read_text(encoding="utf8")!=content:
            raise ValueError("Regenerate the P60 order lists")
    shop={path:checksum for checksum,path in (line.split("  ",1) for line in (SHOP/"SHA256SUMS").read_text().splitlines())}
    for url,path in paths.items():
        if url.startswith("/p60/") and sha256(path.read_bytes()).hexdigest()!=shop.get(url[5:]):
            raise ValueError("P60 print kit mismatch "+url)
    stills=read("compact-studio")
    keys={"card"+n for n in read("compact-cards")["boards"]}
    keys.update("""hatchY11 pcbAF wheelRoot wheelDome wheelCompact motorAZ feedback service powerBA probeBE hostBD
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
