"""Local V2 design lab. WebSocket controls never reach a physical robot."""

import argparse
import csv
import asyncio
import json
import sys
import time
import webbrowser

from aiohttp import web

from design import OUT, ROOT
from wheel_drive import Drive,seated_drive,registered_drive,rolling_drive
from rig import Rig, base
from regulated import Supply
from grasp import plant, command as payload_command
from protocol import CHECK, NORMAL, HELD, WAIT, READY, OPENING, INSPECTED, OPEN_JAWS

THREE = ROOT.parent / "Simulation/node_modules/three"
CARD_IDS = ("AGL","AGS","AA01","AK01","N01","Q01","Z02","ENC","B09","AV02","B56","B10","AQ","B14","B14R","B15","B13")
COMPACT_ASSETS = {
    "/compact-cards.json": OUT/"compact-cards.json",
    **{"/"+n:OUT/n for n in ("monitor-load.json","monitor-load.csv","monitor-corners.csv","monitor-pulse.csv")},
    "/Monitor.pdf": ROOT/"exports/Monitor.pdf",
    "/Monitor.kicad_pcb": ROOT/"electronics/monitor/Monitor.kicad_pcb",
    "/Monitor-job.gbrjob": ROOT/"exports/cam/monitor/Monitor-job.gbrjob",
    "/compact/cards.bin": ROOT/"fabrication/compact/cards.bin",
    **{f"/studio/card{k}.png": ROOT/"renders"/f"card{k}.png" for k in CARD_IDS},
    "/": ROOT / "web/index.html",
    "/compact.js": ROOT/"web/compact.js",
    "/lead.js": ROOT/"web/lead.js",
    "/power_entry.js": ROOT/"web/power_entry.js",
    **{f"/ba-{n}": OUT/("ba-"+n) for n in
       ("entry.json","tools.json","seat.csv","jaws.csv","alignment.csv","solids.json","solids.csv","spacing.json","spacing.csv")},
    **{f"/compact/{n}": ROOT/"fabrication/compact"/n for n in
       ("power-entry.csv","BA04.step","BA04.stl","PowerEntry.md")},
    **{f"/{module}.js": ROOT/"web"/(module+".js") for module in
       ("compact_lab","compact_wheels","post_stress","compact_bearing","compact_replay","studio_light","wheel_sequence")},
    "/installed.js": ROOT/"web/installed.js",
    "/compact-display.json": OUT/"compact-display.json",
    "/compact_pcb.js": ROOT/"web/compact_pcb.js",
    "/compact-pcb.json": OUT/"compact-pcb.json",
    "/compact/pcb.bin": ROOT/"fabrication/compact/pcb.bin",
    "/compact-wheels.json": OUT/"compact-wheels.json",
    "/compact-explosion.json": OUT/"compact-explosion.json",
    "/compact-core.json": OUT/"compact-core.json",
    "/compact-roller.json": OUT/"compact-roller.json",
    "/compact-bearing.json": OUT/"compact-bearing.json",
    **{"/"+n: OUT/n for n in ("post-Inner.json","post-Outer.json","post-Inner.csv","post-Outer.csv",
                                "compact-clearance.json","compact-clearance.csv")},
    "/compact-keys.csv": OUT/"compact-keys.csv",
    "/compact-webs.csv": OUT/"compact-webs.csv",
    "/compact-core.csv": OUT/"compact-core.csv",
    **{"/compact/"+n: ROOT/"fabrication/compact"/n for n in ("Compact-cap.step","Compact-cap.stl","O03.step","O04.step","O04.stl","O04.svg","O05.step","MR52ZZ.step","Wheels.md")},
    "/compact-demo.json": OUT/"compact-demo.json",
    "/compact/wheels.bin": ROOT/"fabrication/compact/wheels.bin",
    "/be-fit.json": OUT/"be-fit.json",
    "/be-mounts.csv": OUT/"be-mounts.csv",
    **{f"/compact/{n}": ROOT/"fabrication/compact"/n for n in ("probes.csv","probe-links.csv")},
    "/host.js": ROOT/"web/host.js",
    **{f"/bd-{n}": OUT/("bd-"+n) for n in
       ("access.json","heat.csv","lap.csv","bores.csv","form.csv","seat.csv","tool.csv")},
    **{f"/compact/{n}": ROOT/"fabrication/compact"/n for n in
       ("host-leads.csv","BD02.step","BD02.stl","Host.md")},
    "/continuity.js": ROOT/"web/continuity.js",
    "/Harness.md": ROOT/"bench/Harness.md",
    **{f"/bc-{n}": OUT/("bc-"+n) for n in ("paths.json","worksheet.csv","current.csv","hidden.csv","kelvin.csv")},
    "/studio.js": ROOT/"web/studio.js",
    "/az-check.json": OUT/"az-check.json",
    "/compact/terminations.csv": ROOT/"fabrication/compact/terminations.csv",
    **{f"/studio/{n}.png": ROOT/"renders"/(n+".png") for n in
       ("compactAF","wiringAF","controlsAF","motorAZ","servoAZ","hostBD","wheelCompact","wheelRoot","wheelDome","probeBE","powerBA","tapAK","jointAK",
        "controllerB10","pcbAF","socketAQ","coaxAQ","cameraAM","terminalsAM")},
    "/compact_drive.js": ROOT/"web/compact_drive.js",
    "/pan.js": ROOT/"web/pan.js",
    "/b14.html": ROOT/"web/b14.html",
    "/an-sight.csv": OUT/"an-sight.csv",
    "/an-pitch.csv": OUT/"an-pitch.csv",
    "/am-motion.json": OUT/"am-motion.json",
    "/am-sweep.csv": OUT/"am-sweep.csv",
    "/am-fit.json": OUT/"am-fit.json",
    "/coax.js": ROOT/"web/coax.js",
    **{"/aq-"+n:OUT/("aq-"+n) for n in ("feed.json","length.csv","lift.csv")},
    "/cradle.js": ROOT/"web/cradle.js",
    "/cradle_motion.js": ROOT/"web/cradle_motion.js",
    "/aj_scope.js": ROOT/"web/aj_scope.js",
    **{"/ap-"+n:OUT/("ap-"+n) for n in ("compare.json","compare.csv","holdout.json","holdout.csv")},
    **{"/al-"+n:OUT/("al-"+n) for n in ("radio.json","replay.json","stop.csv","limits.csv","radio.csv","holdout.csv","holdout.json")},
    "/ak-scope.json": OUT/"ak-scope.json",
    "/ak-edges.csv": OUT/"ak-edges.csv",
    "/ak-spice.csv": OUT/"ak-spice.csv",
    "/AK.pdf": ROOT/"exports/AK.pdf",
    "/aj-scope.json": OUT/"aj-scope.json",
    "/aj-step.csv": OUT/"aj-step.csv",
    "/aj-spice.csv": OUT/"aj-spice.csv",
    "/ah-setter.csv": OUT/"ah-setter.csv",
    "/ah-setter-limits.csv": OUT/"ah-setter-limits.csv",
    "/ah-tools.csv": OUT/"ah-tools.csv",
    "/ah-start.csv": OUT/"ah-start.csv",
    "/heat.js": ROOT/"web/heat.js",
    "/au-section.json": OUT/"au-section.json",
    "/au-traces.json": OUT/"au-traces.json",
    "/au-notes.md": ROOT/"electronics/ag/Cooler.md",
    **{f"/au-{n}.csv": OUT/f"au-{n}.csv" for n in ("lift","limit","place","path","trips","bond","plugs")},
    "/at-traces.json": OUT/"at-traces.json",
    "/at-notes.md": ROOT/"electronics/ag/Heat.md",
    **{f"/at-{n}.csv": OUT/f"at-{n}.csv" for n in ("limit","logic","links","align","trips","grid")},
    "/xh.js": ROOT/"web/xh.js",
    "/as-fit.json": OUT/"as-fit.json",
    **{f"/as-{n}.csv": OUT/f"as-{n}.csv" for n in ("access","contact","relief","plugs","tolerance","copper","drills")},
    **{f"/ax-run-{n}.csv": OUT/f"ax-run-{n}.csv" for n in ("previous","compact")},
    "/timing.js": ROOT/"web/timing.js",
    "/Timing.md": ROOT/"bench/Timing.md",
    "/Pulse.md": ROOT/"bench/Pulse.md",
    "/Reset.md": ROOT/"bench/Reset.md",
    "/rtc.js": ROOT/"web/rtc.js",
    "/bb-scope.json": OUT/"bb-scope.json",
    **{f"/bb-{n}.csv": OUT/f"bb-{n}.csv" for n in ("watchdog","initial","receivers","healthy","scans")},
    "/ay-scope.json": OUT/"ay-scope.json",
    **{f"/ay-{n}.csv": OUT/f"ay-{n}.csv" for n in ("pulse","gate","resume","early")},
    **{f"/ax-{n}.{ext}": OUT/f"ax-{n}.{ext}" for n in ("compact","previous","software") for ext in ("json","csv")},
    "/drivers.js": ROOT/"web/drivers.js",
    "/aw-scope.json": OUT/"aw-scope.json",
    **{f"/aw-{n}.csv": OUT/f"aw-{n}.csv" for n in ("bias","links","pins","seats","form","phases")},
    "/imu.js": ROOT/"web/imu.js",
    **{f"/av-{n}.csv": OUT/f"av-{n}.csv" for n in ("i2c","pins")},
    **{f"/av-{n}.json": OUT/f"av-{n}.json" for n in ("fit","sensors")},
    "/ah-fork.csv": OUT/"ah-fork.csv",
    "/ah-register.csv": OUT/"ah-register.csv",
    "/ah-hand.csv": OUT/"ah-hand.csv",
    "/ah-sequence.csv": OUT/"ah-sequence.csv",
    "/AGL.pdf": ROOT/"exports/AGL.pdf",
    "/AGS.pdf": ROOT/"exports/AGS.pdf",
    **{f"/af-{n}.json": OUT/f"af-{n}.json" for n in ("wires","routes","model")},
    **{f"/af-{n}.csv": OUT/f"af-{n}.csv" for n in ("fit","fea")},
    **{f"/compact/{n}": ROOT/"fabrication/compact"/n for n in
       ("compact.bin","AV01.step","AV01.stl","Motion.md","Drivers.md","AU01.step","AU01.stl","harness.csv","migration.csv","AF02.stl","AF07.stl","AF07.step","Connectors.md","AF08.stl","Deck.step",
        "make.csv","buy.csv","service.csv","Pinout.pdf","TitanBot-AF.zip","README.md",
        "AH01-FL-G2.stl","AH06.stl","AH06.step","AH05-G2.stl","AH05-G6.stl","Cradle.md","AG01.step","Motor-fit.pdf","Motor-kit.zip","AK01.step","AM01.stl","AM03.stl","AM02.step","Camera.md","Antenna.md")},
    "/Deck.pdf": ROOT/"exports/Deck.pdf",
    "/Deck.kicad_pcb": ROOT/"electronics/deck/Deck.kicad_pcb",
    **{"/compact-"+n: OUT/("compact-"+n) for n in
        ("sections.json","rim-fit.json","roots.csv","register.csv","paths.csv","studio.json")},
    **{f"/compact/Rim-{side}-{pair}.step": ROOT/"fabrication/compact"/f"Rim-{side}-{pair}.step"
       for side in ("Inner","Outer") for pair in ("FL-RR","FR-RL")},
}
# Archived reports remain available to offline study scripts only.
ASSETS = {
    **COMPACT_ASSETS,
    "/roller-template.csv": ROOT/"bench/roller-template.csv",
    "/rolling-assembly.mp4": ROOT/"renders/rolling-assembly.mp4",
    "/rolling-chapters.json": ROOT/"web/rolling-chapters.json",
    "/rolling-study.md": ROOT/"fabrication/rolling/README.md",
    "/rolling-FL-RR.step": ROOT/"fabrication/rolling/Wheel-O-FL-RR.step",
    "/rolling-FR-RL.step": ROOT/"fabrication/rolling/Wheel-O-FR-RL.step",
    "/rolling-buy.csv": ROOT/"fabrication/rolling/buy.csv",
    "/rolling-make.csv": ROOT/"fabrication/rolling/make.csv",
    "/wheel-assembly.mp4": ROOT / "renders/wheel-assembly.mp4",
    "/wheel-chapters.json": ROOT / "web/wheel-chapters.json",
    "/wheel-study.md": ROOT / "fabrication/hub/registered.md",
    "/wheel-FL-RR.step": ROOT / "fabrication/hub/Wheel-N-FL-RR.step",
    "/wheel-FR-RL.step": ROOT / "fabrication/hub/Wheel-N-FR-RL.step",
    "/inspection.csv": ROOT / "sourcing/inspection.csv",
    "/fork-template.csv": ROOT / "bench/fork-template.csv",
    "/axle-template.csv": ROOT / "bench/axle-template.csv",
    "/devkit-drill.csv": ROOT / "sourcing/devkit-drill.csv",
    "/cut-list.csv": ROOT / "electronics/cut-list.csv",
    "/buy.csv": ROOT / "sourcing/buy.csv",
    "/acm.svg": ROOT / "fabrication/acm.svg",
    "/power.svg": ROOT / "fabrication/power.svg",
    "/decks.svg": ROOT / "fabrication/decks.svg",
    "/make.csv": ROOT / "fabrication/make.csv",
    "/D062-section.png": ROOT / "renders/D062-section.png",
    "/hub.png": ROOT / "renders/hub.png",
    "/harness-changes.csv": ROOT / "fabrication/harness/changes.csv",
    "/Harness-K.step": ROOT / "fabrication/harness/Harness-K.step",
    "/circuit.csv": ROOT / "electronics/circuit.csv",
    "/spring.png": ROOT / "renders/spring.png",
    "/seated.png": ROOT / "renders/seated.png",
    "/spring-template.csv": ROOT / "bench/spring-template.csv",
    "/retainer.png": ROOT / "renders/retainer.png",
    "/retainer.svg": ROOT / "fabrication/retainer.svg",
    "/retainer-template.csv": ROOT / "bench/retainer-template.csv",
    "/interface.png": ROOT / "renders/interface.png",
    "/hero.png": ROOT / "renders/hero.png",
    "/gauge.png": ROOT / "renders/gauge.png",
    "/encoder.png": ROOT / "renders/encoder.png",
    "/Encoder.pdf": ROOT / "exports/Encoder.pdf",
    "/gauge.svg": ROOT / "fabrication/gauge.svg",
    "/axle.svg": ROOT / "fabrication/axle.svg",
    "/cooling.png": ROOT / "renders/cooling.png",
    "/ACM-01.FCStd": ROOT / "fabrication/ACM-01.FCStd",
    "/acm-bores.csv": ROOT / "fabrication/acm-bores.csv",
    "/power.png": ROOT / "renders/power.png",
    "/board.png": ROOT / "renders/board.png",
    "/drive.png": ROOT / "renders/drive.png",
    "/lab.css": ROOT / "web/lab.css",
    "/lab.js": ROOT / "web/lab.js",
    "/scene.js": ROOT / "web/scene.js",
    "/three.js": THREE / "build/three.module.min.js",
    "/three.core.min.js": THREE / "build/three.core.min.js",
    "/STLLoader.js": THREE / "examples/jsm/loaders/STLLoader.js",
    "/OrbitControls.js": THREE / "examples/jsm/controls/OrbitControls.js",
    "/RoomEnvironment.js": THREE / "examples/jsm/environments/RoomEnvironment.js",
}
for name in [
    "journal-report.json","journal-motion.json","journal-screen.csv","journal-comparison.csv","journal-strafe.csv","journal-fea.csv",
    "rolling-paths.csv","o-register.csv","rolling-video.csv","rolling-axle-video.csv","rolling-drive.csv","rolling-stress.csv","rolling-refine.csv",
    "cooling-faults.csv","cooling-events.csv","cooling-obstruction.csv","cooling-watch.json",
    "o-bond.json","o-bond.csv","o-bond-trace.csv",
    "r-validation.csv", "r-validation.json",
    "y-leads.json","y-study.json","y-loads.csv","y-missions.csv","y-source.csv","y-duration.csv","y-jackets.csv","y-rigid.csv",
    "x-study.json","x-field.json","x-art.json","x-jackets.csv","x-loads.csv","x-heat.csv","x-pulse.csv","x-scope.csv","x-discharge.csv","x-missions.csv",
    "w-bias.json","w-field.json","w-heat.csv","w-heat-first.csv","w-study.json","w-impedance.json","w-spice.json","w-art.json","w-missions.csv","w-jackets.csv","w-decay.csv","w-rise.csv","w-protection.csv","w-loads.csv",
    "v-control.json","v-events.csv","v-missions.csv","v-prefix.csv","v-edge.csv",
    "u-window.json","u-spice.json","u-spice.csv","u-edge.csv","u-corners.csv","u-screen.csv","u-phase.csv","u-decay.csv","u-missions.csv",
    "s-missions.csv", "s-recovery.json", "s-broad.csv", "s-previous.csv",
    "s-decoder.csv", "s-phase.csv", "s-quiet.csv", "s-shutdown.json", "s-hold.csv", "s-cut100.csv",
    "r-pulse.json", "r-pulse.csv", "r-challenge.json", "r-challenge.csv", "r-matched.json", "r-schedules.csv", "r-inlet.csv",
    "p-art.json","q-art.json","q-interface.csv","q-paired.json","q-schedules.csv","q-kit.json","q-faults.csv","q-inlet.csv","q-gaps.csv",
    "p-local.json","p-analog.json","p-analog.csv","p-schedules.csv","p-inlet.csv","p-gaps.csv","p-kit.json","p-faults.csv",
    "o-clearance.json","o-installed.csv","o-cartridges.csv","o-jackets.csv","o-wire-fit.json","o-summary.json",
    "o-trial-check.json","o-drag-check.json","o-trial-system.csv","o-drag-system.csv","o-trial-gaps.csv","o-trial-cups.csv",
    "o-trial-heat.csv","o-trial-impacts.csv","o-refined.csv","o-scope.csv",
    "rolling-gauge.csv","journal-register.csv","journal-gauge.csv","journal-sliding.csv",
    "wheel-video.csv","wheel-axle-video.csv","keyed-jackets.csv","keyed-wire-fit.json","wheel-drivers.csv","wheel-paths.csv","keyed-joint-probes.csv","roller-options.csv",
    "keyed-gaps.csv","keyed-clearance.json","keyed-installed.csv","keyed-check.json","keyed-system.csv","keyed-damping.csv","keyed-registration.json",
    "meter-corners.csv","meter-refined.csv","meter-report.json",
    "preload.json",
    "buffered-check.json","buffered-system.csv","validation-check.json","validation-system.csv",
    "matched-check.json","matched-system.csv","screened-check.json","screened-system.csv",
    "prospective-check.json","prospective-system.csv","lot-comparison.json","lot-comparison.csv",
    "lot-turns.csv","lot-turn-traces.csv","prospective-lot.csv","prospective-impacts.csv",
    "prospective-gaps.csv","prospective-cups.csv","wheel-joint.csv","wheel-opening.csv",
    "recovery.csv","wheel-access.csv","process-FL-RR.csv","process-FR-RL.csv","servo-corners.csv",
    "buffered-cups.csv","buffered-impacts.csv","buffered-thermal.csv","buffered-refined.csv",
    "buffered-gaps.csv","servo-output.csv",
    "pulse.json",
    "pulse-joint.csv",
    "pulse-system.csv",
    "pulse-dimensions.csv",
    "pulse-gaps.csv",
    "pulse-impacts.csv",
    "spring-system.csv",
    "spring-impact-trace.csv",
    "spring-refined.csv",
    "spring-transitions.csv",
    "spring-clearance.json",
    "spring-stops.csv",
    "retained.json",
    "retained-joint.csv",
    "retained-gaps.csv",
    "retained-selection.csv",
    "retained-system.csv",
    "retained-dimensions.csv",
    "retained-broad.csv",
    "retained-narrow.csv",
    "retention.json",
    "retainer-step.csv",
    "retainer-trace.csv",
    "axle-impact.csv",
    "axle-stops.csv",
    "rotor.json",
    "rotor-stress.csv",
    "axle-mass.csv",
    "axle-play.csv",
    "sorted.json",
    "sorted-joint.csv",
    "sorted-wheels.csv",
    "sorted-gaps.csv",
    "sorted-screen.csv",
    "sorted-narrow.csv",
    "sorted-broad.csv",
    "fork-selection.json",
    "fork-selection.csv",
    "drive.json",
    "drive-joint.csv",
    "drive-gaps.csv",
    "drive-screen.csv",
    "drive-narrow.csv",
    "drive-broad.csv",
    "wheel.json",
    "wheel-paired.csv",
    "wheel-mass.csv",
    "wheel-contact.csv",
    "wheel-samples.csv",
    "wheel-play.csv",
    "traction.json",
    "pickup.json",
    "pickup-joint.csv",
    "pickup-gaps.csv",
    "pickup-screen.csv",
    "gauge.json",
    "encoder-light.csv",
    "encoder.json",
    "encoder-scope.csv",
    "encoder-copper.svg",
    "axle-fit.csv",
    "permit.json",
    "permit-scope.csv",
    "permit-truth.csv",
    "permit-isolation.json",
    "permit-isolation.svg",
    "permit-copper.svg",
    "mission.json",
    "acceptance.json",
    "motor-holdout.json",
    "motor-holdout.csv",
    "motor-hot.json",
    "motor-hot.csv",
    "motor-installed.json",
    "motor-installed.csv",
    "motor-wide.json",
    "motor-wide.csv",
    "opening.json",
    "opening.csv",
    "opening-trace.csv",
    "regulated.json",
    "regulated.csv",
    "vm-scope.json",
    "vm-scope.csv",
    "acceptance.csv",
    "grasp.json",
    "insert-fit.json",
    "payload-joint.csv",
    "grip-trim-trace.csv",
    "grip-flat-trace.csv",
    "grip-holdout.csv",
    "grip-final.csv",
    "grip-washer-trace.csv",
    "grip-release.csv",
    "mission.csv",
    "drilling.csv",
    "isolation.svg",
    "isolation.json",
    "fea.json",
    "logic.json",
    "scope.json",
    "spice.json",
    "rf.json",
    "harness.json",
    "pan-paths.json",
    "pack-sensitivity.csv",
    "cable-motion.csv",
    "harness-check.json",
    "load-flow.csv",
    "loom.json",
    "power.json",
    "power.csv",
    "acm-fit.csv",
    "acm-fit.json",
    "cooling.csv",
    "cooling.json",
    "tach.csv",
    "tach-edge.csv",
    "airflow.csv",
    "burst.json",
    "burst.csv",
    "service.json",
    "initial.json",
    "candidate.json",
    "holdout.json",
    "evidence.json",
    "build_mc.json",
    "clearance.json",
    "scope.csv",
    "copper.svg",
    "logic.csv",
    "rf.csv",
    "holdout.csv",
    "build_mc.csv",
]:
    ASSETS["/" + name] = OUT / name
for name in [
    "assembly.bin",
    "Titan-V2.step",
    "Carrier.pdf",
    "Permit.pdf",
    "fasteners.csv",
    "horn-fasteners.csv",
    "acm-fasteners.csv",
    "M4x25_PH2.step",
    "M4_nut.step",
    "M2_nut.step",
    "M2x12.step",
    "M2x8.step",
    "axle-fasteners.csv",
    "M3_nut.step",
    "M2x4.step",
    "M2x5.step",
    "M3x6.step",
    "M3x8.step",
]:
    ASSETS["/" + name] = ROOT / "exports" / name


# Only serve the explicitly indexed design files, never the workspace itself.
def read_list(path):
    with (ROOT / path).open(encoding="utf-8") as file:
        return list(csv.DictReader(file))


CATALOG = {"buy": read_list("sourcing/buy.csv"), "make": read_list("fabrication/make.csv")}
for record in CATALOG["make"]:
    for name in [record["solid"], *record["additional"].split()]:
        assert name.isascii() and name.replace(".", "").replace("_", "").isalnum()
        assert name.endswith((".step", ".stl", ".dxf"))
        ASSETS["/parts/" + name] = ROOT / "fabrication/parts" / name
for title, project, location in (
    ("Controller carrier", "Titan", "electronics"),
    ("Axle encoder", "Encoder", "electronics/encoder"),
    ("Actuator permit", "Permit", "electronics/permit"),
):
    for ext in (".kicad_pcb", ".kicad_sch"):
        ASSETS["/parts/" + project + ext] = ROOT / location / (project + ext)
    CATALOG["make"].append(
        dict(
            id=project,
            item=title,
            quantity=2 if project == "Encoder" else 1,
            material="FR4",
            x_mm=94 if project == "Titan" else 27.8 if project == "Encoder" else 23,
            y_mm=72 if project == "Titan" else 30 if project == "Encoder" else 58,
            z_mm=1.6,
            route="Two layers · plated drills and solder mask · fit D051 and D052"
            if project == "Encoder"
            else "Bottom copper · check drills and coupon before fabrication",
            solid=project + ".kicad_pcb",
            additional=project + ".kicad_sch",
        )
    )


PRELOAD=ROOT/"fabrication/preload"
for name in ["spring.svg","spring.bin","Titan-V2-I.step","Seated-wheel.step","buy.csv","make.csv","coverage.csv"]:
    ASSETS["/preload/"+name]=PRELOAD/name
for name in ("D059_Cup.step","D060_Drawbar.step","D061_Sleeve.step","D062_Cushion.step","D063_Short_cup.step"):
    ASSETS["/parts/"+name]=PRELOAD/name
CATALOG["seated"]={"buy":read_list("fabrication/preload/buy.csv"),
    "make":read_list("fabrication/preload/make.csv")+[r for r in CATALOG["make"] if r["solid"].endswith(".kicad_pcb")]}

for part in read_list("fabrication/hub/make.csv"):
    for name in (part["solid"],part["additional"]):
        assert name.startswith(("K","L")) and name.endswith((".step",".stl"))
        assert name.isascii() and name.replace("-","").replace(".","").isalnum()
        ASSETS["/parts/"+name]=ROOT/"fabrication/hub"/name
    for catalog in (CATALOG, CATALOG["seated"]):
        if catalog is CATALOG["seated"] and part["id"].startswith("K03-") and part["id"].endswith("-out"):
            continue
        if catalog is CATALOG and part["id"].startswith("L"):
            continue
        catalog["make"].append(part)


REGISTERED = ROOT / "fabrication/registered"
CATALOG["keyed"] = {kind:read_list(f"fabrication/registered/{kind}.csv") for kind in ("buy","make")}
for name in ("Titan-V2-N.step","integration.bin","buy.csv","make.csv","coverage.csv"):
    ASSETS["/registered/"+name] = REGISTERED / name
for name in ("registered","monitor","wheelN","powerN","boardN","driveN","registerN","journalN","bearingO"):
    ASSETS[f"/{name}.png"] = ROOT / "renders" / (name+".png")
for name in ("N03-axle","N04-mandrel","N01-FL-RR","N01-FR-RL","N02-FL-RR","N02-FR-RL"):
    ASSETS[f"/parts/{name}.step"] = ROOT / "fabrication/hub" / (name+".step")
for name in ("N01-support.step","N01-monitor.step"):
    ASSETS["/parts/"+name] = ROOT / "fabrication/monitor" / name
for name in ("Drive","Logic","Sonar","Power"):
    ASSETS[f"/parts/{name}.kicad_pcb"] = ROOT / "electronics/distribution" / (name+".kicad_pcb")
for ext in ("pcb","sch"):
    ASSETS[f"/parts/Monitor.kicad_{ext}"] = ROOT / f"electronics/monitor/Monitor.kicad_{ext}"
ASSETS["/monitor-sheet.csv"] = OUT / "monitor-sheet.csv"


INTEGRATED = ROOT / "fabrication/integrated"
CATALOG["rolling"]={kind:read_list(f"fabrication/integrated/{kind}.csv") for kind in ("buy","make")}
for name in ("Titan-V2-O.step","integration.bin","buy.csv","make.csv","coverage.csv"):
    ASSETS["/integrated/"+name]=INTEGRATED/name
for part in CATALOG["rolling"]["make"]:
    if part["id"].startswith("O"):
        ASSETS["/parts/"+part["solid"]]=ROOT/"fabrication/rolling"/part["solid"]
for name in ("guardAE","sideAE","robotAE","rearO","mountedO","integrated","wheelO","driveO","boardO","powerO","monitorO"):
    ASSETS["/"+name+".png"]=ROOT/"renders"/(name+".png")

JAW_RAILS = ("recovery","verified","bleed","drain","series","loop","edge")
O_RAILS = ("rolling","thick","thermal","paired","response","recovery","verified","bleed","drain","series","loop","edge")
ASSETS["/Q02.step"]=ROOT/"fabrication/paired/Q02.step"
ASSETS["/Q02.dxf"]=ROOT/"fabrication/paired/Q02.dxf"
ASSETS["/Q01-sensors.step"]=ROOT/"fabrication/paired/Q01-sensors.step"
ASSETS["/paired-leads.csv"]=ROOT/"fabrication/paired/leads.csv"
ASSETS["/paired-bom.csv"]=ROOT/"fabrication/paired/bom.csv"
ASSETS["/Paired.pdf"]=ROOT/"exports/Paired.pdf"
for yname in ("Series.step","Space.step","series.bin","space.bin","kit.csv","make.csv","leads.csv","Leads.step","plug.bin"):
    ASSETS["/series/"+yname]=ROOT/"fabrication/series"/yname
for file in ("aa-art.json","aa-loads.csv","aa-jackets.csv","aa-study.json","aa-payload.json","aa-payload.csv","aa-scope.csv","aa-phases.csv","aa-prefix.csv","aa-cut.csv","aa-loss.csv","aa-trips.csv","aa-missions.csv"):
    ASSETS["/"+file]=ROOT/"results"/file
for file in ("ac-gravity.json","ac-drop.csv","ac-jackets.csv","ac-fea.csv","ab-grip.json","ab-grip.csv",
             "ab-replay-cuts.csv"):
    ASSETS["/"+file]=ROOT/"results"/file
for kit,file in (("rear","rear.bin"),("rear","AC01.step"),("rear","Rear.step"),
                 ("jaw","jaw.bin"),("jaw","Jaws.step")):
    ASSETS["/"+file]=ROOT/"fabrication"/kit/file
ASSETS["/edge.bin"]=ROOT/"fabrication/edge/edge.bin"
ASSETS["/Edge.step"]=ROOT/"fabrication/edge/Edge.step"
ASSETS["/aa-kit.csv"]=ROOT/"fabrication/edge/kit.csv"
ASSETS["/ac-kit.csv"]=ROOT/"fabrication/rear/kit.csv"
ASSETS["/ab-kit.csv"]=ROOT/"fabrication/jaw/kit.csv"
ASSETS["/ac-study.csv"]=ROOT/"results/ac-study.csv"
for file in ("guard.bin","Guard.step","AE01.step","kit.csv"):
    ASSETS["/ae-kit.csv" if file=="kit.csv" else "/"+file]=ROOT/"fabrication/guard"/file
for file in ("ae-gravity.json","ae-drop.csv","ae-clearance.csv","ae-fea.csv","ae-seat.csv"):
    ASSETS["/"+file]=ROOT/"results"/file
for file in ("buy.csv","make.csv","wires.csv","TitanBot-AE.zip"):
    ASSETS["/current/"+file]=ROOT/"fabrication/current"/file
CATALOG["current"]={kind:read_list(f"fabrication/current/{kind}.csv") for kind in ("buy","make")}
for part in CATALOG["current"]["make"]:
    for name in (part["solid"],*part["additional"].split()):
        key="/parts/"+name
        if key in ASSETS:continue
        if not name or ROOT.joinpath(name).name!=name:raise ValueError(name)
        roots=("fabrication/series","fabrication/jaw","fabrication/window","fabrication/paired",
               "fabrication/saddle","fabrication/guard","electronics/edge","electronics/return","electronics/paired")
        ASSETS[key],=(ROOT/d/name for d in roots if (ROOT/d/name).is_file())
ASSETS["/saddle.js"]=ROOT/"web/saddle.js"
for file in ("saddle.bin","grades.csv","Mount.step","AD.step","AD03.step","AD03.dxf","kit.csv",
             *(f"AD0{k}-G{i}.step" for i in range(9) for k in (1,2))):
    ASSETS["/ad/"+file]=ROOT/"fabrication/saddle"/file
for file in ("ad-view.csv","ad-view.json","ad-ac-trace.csv","ad-fit-trace.csv","ad-refine.csv","ad-fea.csv","ad-paired.csv"):
    ASSETS["/"+file]=ROOT/"results"/file
ASSETS["/Edge.kicad_pcb"]=ROOT/"electronics/edge/Edge.kicad_pcb"
ASSETS["/Edge.pdf"]=ROOT/"exports/Edge.pdf"
for file in ("z-art.json","z-loop-motion.csv","z-series-motion.csv","z-leads.json","z-loads.csv","z-jackets.csv","z-loop.json","z-scope.csv","z-trip.csv","z-route.json"):
    ASSETS["/"+file]=ROOT/"results"/file
for file in ("loop.bin","return.bin","Loop.step","Return.step","ReturnLeads.step","leads.csv","kit.csv"):
    ASSETS["/"+("z-" if file.endswith(".csv") else "")+file]=ROOT/"fabrication/loop"/file
for board in ("Loop","Return"):
    ASSETS["/"+board+".kicad_pcb"]=ROOT/"electronics"/board.lower()/(board+".kicad_pcb")
    ASSETS["/"+board+".pdf"]=ROOT/"exports"/(board+".pdf")
ASSETS["/x-kit.csv"]=ROOT/"fabrication/drain/kit.csv"
ASSETS["/Drain.pdf"]=ROOT/"exports/Drain.pdf"
ASSETS["/Drain.kicad_pcb"]=ROOT/"electronics/drain/Drain.kicad_pcb"
ASSETS["/Drain.step"]=ROOT/"fabrication/drain/Drain.step"
ASSETS["/drain.bin"]=ROOT/"fabrication/drain/drain.bin"
ASSETS["/w-kit.csv"]=ROOT/"fabrication/bleed/kit.csv"
ASSETS["/Bleed.pdf"]=ROOT/"exports/Bleed.pdf"
ASSETS["/Bleed.kicad_pcb"]=ROOT/"electronics/bleed/Bleed.kicad_pcb"
ASSETS["/B31.step"]=ROOT/"fabrication/bleed/B31.step"
ASSETS["/Bleed.step"]=ROOT/"fabrication/bleed/Bleed.step"
ASSETS["/bleed.bin"]=ROOT/"fabrication/bleed/bleed.bin"
ASSETS["/v-kit.csv"]=ROOT/"fabrication/window/kit.csv"
ASSETS["/Window.pdf"]=ROOT/"exports/Window.pdf"
ASSETS["/Window.kicad_pcb"]=ROOT/"electronics/window/Window.kicad_pcb"
ASSETS["/Window.step"]=ROOT/"fabrication/window/Window.step"
ASSETS["/window.bin"]=ROOT/"fabrication/window/window.bin"
ASSETS["/u-art.json"]=OUT/"u-art.json"
ASSETS["/u-jackets.csv"]=OUT/"u-jackets.csv"
ASSETS["/servo.js"]=ROOT/"web/servo.js"
ASSETS["/P01-sensors.step"]=ROOT/"fabrication/thermal/P01-sensors.step"
ASSETS["/thermal-leads.csv"]=ROOT/"fabrication/thermal/leads.csv"
ASSETS["/thermal-bom.csv"]=ROOT/"fabrication/thermal/bom.csv"
ASSETS["/sonar.js"]=ROOT/"web/sonar.js"
for report in ("ar-drive.json","ar-stop.csv","ar-trials.csv","ar-window.csv","ar-holdout.csv"):
    ASSETS["/"+report]=OUT/report
ASSETS["/Thermal.pdf"]=ROOT/"exports/Thermal.pdf"


for resource in ("/lab.css","/three.js","/three.core.min.js","/OrbitControls.js","/STLLoader.js","/sonar.js",
                 "/ar-drive.json","/ar-stop.csv","/ar-trials.csv","/ar-window.csv","/ar-holdout.csv"):
    COMPACT_ASSETS[resource]=ASSETS[resource]
for resource in ("/ax-previous.json","/ax-previous.csv","/ax-software.json","/ax-software.csv",
                 "/ax-run-previous.csv","/bb-initial.csv","/compact/migration.csv","/at-traces.json",
                 "/aj-scope.json","/aj-step.csv","/aj-spice.csv"):
    COMPACT_ASSETS.pop(resource,None)


def verify_compact():
    """Reject mixed revisions before starting the local viewer."""
    from hashlib import sha256
    def digest(name):
        return sha256(COMPACT_ASSETS[name].read_bytes()).hexdigest()
    def data(name):
        return json.loads(COMPACT_ASSETS[name].read_bytes())
    def require(ok,name):
        if not ok:raise RuntimeError(f"Stale Compact asset {name}. Rebuild the installed geometry and Studio outputs.")
    model=digest("/compact/compact.bin")
    # Git checks out LF, while the native Windows generators emit CRLF.
    # Only the line ending may differ between a render and its two inputs.
    def text_hashes(name):
        lf=COMPACT_ASSETS[name].read_bytes().replace(b"\r\n",b"\n")
        return {sha256(s).hexdigest() for s in (lf,lf.replace(b"\n",b"\r\n"))}
    wires=text_hashes("/af-wires.json")
    installed=json.loads((OUT/"af-installed.json").read_bytes())
    require(digest("/compact/TitanBot-AF.zip")==installed["zip"],"STEP archive")
    require(data("/af-model.json")["sha256"]==model,"display mesh")
    pcb=data("/compact-pcb.json")
    require(pcb["sha256"]==digest("/compact/pcb.bin"),"PCB inspection mesh")
    for path,expected in pcb["sources"].items():
        require(sha256((ROOT/path).read_bytes().replace(b"\r\n", b"\n")).hexdigest()==expected,path)
    cards=data("/compact-cards.json")
    require(set(cards["boards"])==set(CARD_IDS),"Studio board inventory")
    monitor=data("/monitor-load.json")
    foil=[round(l["thickness"]*1000,4) for l in cards["boards"]["N01"]["layers"] if l["type"]=="Copper"]
    require(foil==[monitor["selected_um"]]*2,"N01 load study and installed copper")
    for path,expected in monitor["sources"].items():
        require(sha256((ROOT/path).read_bytes().replace(b"\r\n",b"\n")).hexdigest()==expected,path)
    require(cards["sha256"]==digest("/compact/cards.bin") and cards["model"]==model,"installed PCB library")
    for path,expected in cards["sources"].items():
        require(sha256((ROOT/path).read_bytes().replace(b"\r\n",b"\n")).hexdigest()==expected,path)
    wheel=data("/compact-wheels.json")
    require(wheel["sha256"]==digest("/compact/wheels.bin") and wheel["step"]==installed["step"] and
            wheel["model"]==model,"wheels")
    require(data("/compact-demo.json")["model"]==model,"drive demo")
    for name in ("/az-check.json","/ba-solids.json","/ba-spacing.json","/bc-paths.json","/bd-access.json","/be-fit.json"):
        require(data(name)["step"]==installed["step"],name)
    travel=data("/compact-explosion.json")
    require(travel["step"]==installed["step"] and travel["sequence"]==digest("/wheel_sequence.js"),"exploded motion")
    for n in ("Compact-cap.step","Compact-cap.stl"):
        require(travel["cap"][n]==digest("/compact/"+n),n)
    core=data("/compact-core.json")
    fit=data("/compact-rim-fit.json")
    require(core["step"]==installed["step"] and core["ends"]==72 and
            core["sha256"]==fit["core"]==digest("/compact/O04.step") and
            core["drawing"]==digest("/compact/O04.svg") and
            core["csv"]==digest("/compact-core.csv"),"roller cores and bearing seats")
    for n,expected in core["files"].items():
        require(digest("/compact/"+n)==expected,n)
    for n,expected in fit["roller"].items():
        require(digest("/compact/"+n)==expected,n)
    require(data("/compact-roller.json")["files"]=={**fit["roller"],**fit["rims"]},"keyways and post support")
    require(data("/compact-bearing.json")["source"]==fit["roller"]["MR52ZZ.step"],"bearing motion")
    rims=fit["rims"]
    gaps=data("/compact-clearance.json")
    require(gaps["files"]=={**rims,"O05.step":fit["roller"]["O05.step"]} and gaps["lower_bound_mm"]>=1 and
            gaps["count"]==44 and gaps["csv"]==digest("/compact-clearance.csv"),"tread gaps")
    for half in ("Inner","Outer"):
        field=data("/post-"+half+".json")
        require(field["sha256"]==rims[field["source"]] and field["csv"]==digest("/post-"+half+".csv"),"post FEA")
    for section in data("/compact-sections.json").values():
        name=section["file"]
        require(rims[name]==section["sha"]==digest("/compact/"+name),name)
    manifest=text_hashes("/af-model.json")
    from compact_display import verify, studio_revision
    display=verify()
    revision=studio_revision()
    gallery=data("/compact-studio.json")
    for url,path in COMPACT_ASSETS.items():
        if url.startswith("/studio/"):
            frame=gallery.get(path.stem,{})
            require(all(frame.get(k)==v for k,v in revision.items()) and
                    frame.get("pcb")==display["pcb"] and frame.get("wheels")==display["wheels"] and
                    frame.get("geometry")==model and frame.get("image")==digest(url) and
                    frame.get("manifest") in manifest and frame.get("harness") in wires,url)


class Bench:
    def __init__(self, *, compact=False, payload_seed=42004):
        self.compact=compact
        self.payload_seed=payload_seed
        self.rear="ag_live" if compact else "guard"
        self.mobile=self.levelled=compact
        self.rail = "edge" if compact else "rolling"
        self.r = self.unloaded()
        self.opening = None
        self.fit_supply(5)
        self.owner = None
        self.clients = set()
        self.fault = "clear"
        self.coast = 0
        self.last = 0
        self.demo = False
        self.range_demo = None

    def unloaded(self):
        from design import MASS
        drive=self.wheelset()
        return Rig(drive=drive,mass=MASS+drive.added_kg,rear=self.rear)

    def wheelset(self):
        if self.rail in O_RAILS:
            if self.levelled:
                from dataclasses import replace
                from buffered import drive
                from saddle import fit
                wheels=drive(1250165,"o-trial")
                lev,_,ok=fit(wheels.wheels,1250165)
                if self.compact:
                    from ag_profile import MOUNT_KG
                    lev=replace(lev,kg=MOUNT_KG)
                assert ok
                return replace(wheels,level=lev,three_series=True)
            if self.rail in ("series","loop","edge"):
                from dataclasses import replace
                return replace(rolling_drive(),three_series=True)
            return rolling_drive(case="thick" if self.rail=="thick" else "bearing")
        if self.rail == "keyed":
            return registered_drive()
        return seated_drive() if self.rail=="seated" else Drive()

    def fit_supply(self, seed):
        self.last_pan, self.last_jaw = 0.0, -32
        if self.rail in ("thermal","paired","response","recovery","verified","bleed","drain","series","loop","edge"):
            from local_plant import LocalPlant
            self.r.local=self.r.sensors=LocalPlant(self.r.ctrl,self.r.ambient,paired=self.rail!="thermal",compact=self.compact)
            if self.rail in JAW_RAILS:
                self.r.ctrl.use_recovery()
                self.r.local.watch=True
            if self.rail=="response":
                self.r.ctrl.use_response()
                self.r.local.watch=True
        if self.rail == "seated":
            self.r.ctrl.use_rl809()
        if self.rail != "pack":
            self.r.drive_supply = Supply(seed, "installed" if self.rail in ("seated","keyed",*O_RAILS) else self.rail)

        if self.rail in ("verified","bleed","drain","series","loop","edge"):
            from verified_pwm import install, Timing
            timing = Timing()
            if self.rail in ("bleed","drain","series","loop","edge"):
                if self.rail in ("drain","series","loop","edge"):
                    from drain_study import profile
                else:
                    from bleed_study import profile
                timing = profile()
            if self.compact:
                from ag_profile import timing_for
                timing=timing_for(timing)
            install(self.r, timing, edge=self.rail=="edge")
            if self.rail in ("series","loop","edge"):
                from series_pack import install as install_pack
                install_pack(self.r,loop=self.rail in ("loop","edge"))
                if self.mobile:
                    self.r.ctrl.use_mobile_panel()

        if self.compact:
            from feedback import Air
            from sonar import Ranging
            self.r.ranger=Ranging()
            self.r.range=0.
            self.r.radio=Air(self.r.ctrl)
            self.r.distance=5
            self.r.extra=2

    def command(self, socket, m):
        if not isinstance(m, dict):
            return
        action = m.get("op")
        if action == "stop":
            self.r.stop()
            self.demo = False
            self.owner = None
            return
        if self.owner is not None and socket != self.owner:
            return
        if action == "supply":
            if self.compact:
                return
            if self.r.armed or self.r.ctrl.brake or self.r.tool or self.fault != "clear":
                return
            if m.get("mode") not in ("pack", "fast", "slow", "low", "installed", "seated", "keyed", "mobile", "levelled", *O_RAILS):
                return
            self.levelled=m["mode"]=="levelled"
            self.mobile=m["mode"]=="mobile" or self.levelled
            self.rail = "edge" if self.mobile else m["mode"]
            action = "reset"
        if action == "reset":
            self.opening = None
            self.r = self.unloaded()
            self.fit_supply(5)
            self.coast = 0
            self.demo = False
            self.owner = None
            self.fault = "clear"
            self.range_demo = None
        if self.range_demo and action in ("inspect","arm","test","payload"):
            return
        if "sonar" in m:
            from sonar import MODES
            if (not self.compact or action!="test" or m["sonar"] not in MODES or m.get("queue")
                    or self.fault!="clear" or self.r.radio.freeze is not None):
                return
        if action in ("inspect","release","arm","test","payload") and self.r.gate and (self.r.gate.latched or self.r.gate.return_low or self.r.ctrl.loop_lock):
            return
        if action in ("inspect", "release"):
            if (self.rail not in JAW_RAILS or not self.r.signal or self.fault!="clear"
                    or type(m.get("session")) is not int or m["session"]!=self.r.ctrl.session):
                return
            if action=="inspect" and self.r.ctrl.jaw_phase==CHECK and not self.r.tool:
                if self.r.radio:self.r.radio.operator(self.r.now,INSPECTED)
                else:self.r.ctrl.send(self.r.now, INSPECTED)
            if action=="release" and socket==self.owner and not self.demo:
                if self.r.radio:self.r.radio.operator(self.r.now,OPEN_JAWS)
                else:self.r.ctrl.send(self.r.now, OPEN_JAWS)
            return
        if action in ("payload", "narrow", "wide"):
            if self.rail in JAW_RAILS and self.r.ctrl.jaw_phase!=NORMAL:
                return
            if self.r.armed or self.r.ctrl.brake or self.fault != "clear" or self.r.tool:
                return
            if action == "payload":
                self.opening = None
                from support_foot import AB
                self.r = plant(self.payload_seed, "washer", drive=self.wheelset(),foot=AB if self.mobile else None,rear=self.rear)
                self.fit_supply(self.payload_seed)
                if self.rail in JAW_RAILS:
                    # The support tray is in place and inspection was confirmed
                    # before loading this specimen. Repeat on its fresh controller.
                    self.r.tool.wide_open=True
                    inspected=(self.r.radio.operator(0,INSPECTED) if self.r.radio
                               else self.r.ctrl.send(0,INSPECTED))
                    if not inspected:
                        return
            else:
                if self.rail != "installed":
                    return
                # Use the exact fitted specimen from the paired experiment.
                from acceptance import specimens

                seed, _, _, torque, _, _ = specimens(320, 127000)[34]
                self.r = plant(seed, "washer", drag=torque * 0.001,rear='guard')
                self.r.tool.wide_open = action == "wide"
                self.opening = action
                self.fit_supply(seed)
            self.demo = self.r.arm()
            self.owner = socket
            self.last = time.monotonic()
            self.teststart = self.r.now
            return
        if action in ("arm", "test") and not self.r.armed:
            pending=self.r.ctrl.jaw_phase==HELD
            if self.r.tool and not pending:
                return
            if pending and (action!="arm" or self.fault!="clear"):
                return
            if not self.r.arm():
                return
            self.owner = socket
            self.demo = action == "test"
            self.teststart = self.r.now
            if self.compact and self.demo and "sonar" in m:
                self.range_demo=self.r.ranger.mode=m["sonar"]
                self.r.ranger.start_at=(self.teststart+1150)*1000
            if self.compact and self.demo and m.get("queue") is True:
                self.r.radio.freeze=self.teststart+1200
            self.last = time.monotonic()
        if action == "axes" and self.owner == socket:
            ax = m.get("axes")
            if (
                not isinstance(ax, list)
                or len(ax) != 5
                or not all(type(v) in (int, float) and -1 <= v <= 1 for v in ax)
                or ax[-1] < 0
            ):
                return
            if not self.demo and self.r.ctrl.jaw_phase<WAIT:
                self.r.axes = ax
            self.last = time.monotonic()
        if action == "fault":
            fault = m.get("name")
            if fault not in [
                "link",
                "run",
                "bus",
                "bridge",
                "fan",
                "tach",
                "probe",
                "open_ntc",
                "hot_ntc",
                "pair_split",
                "pair_alias",
                "pwm_stop",
                "pwm_flip",
                "contact",
                "wire",
                "both_lift",
                "inlet",
                "stall",
                "encoder",
                "bright",
                "blind",
                "clear",
                "near",
            ]:
                return
            if fault=="wire" and self.rail not in ("loop","edge"):
                return
            if self.rail in ("loop","edge"):
                self.r.gate.broken=fault=="wire"
            if fault == "contact" and self.rail not in ("drain","series","loop","edge"):
                return
            if self.rail in ("drain","series","loop","edge"):
                self.r.gate.contact_fault(fault == "contact")
            if fault in ("pwm_stop","pwm_flip"):
                if not self.r.gate or not self.r.armed or self.r.ctrl.jaw_phase in (WAIT,READY):
                    return
                self.r.gate.inject=(7,None) if fault=="pwm_stop" else (12,95)
            if fault in ("pair_split","pair_alias","both_lift") and self.rail not in ("paired","response","recovery","verified","bleed","drain","series","loop","edge"):
                return
            if fault in ("open_ntc","hot_ntc") and not self.r.local:
                return
            if self.r.local:
                self.r.local.unplugged=fault=="open_ntc"
                self.r.local.hot=fault=="hot_ntc"
                self.r.local.split=fault=="pair_split"
                self.r.local.alias=fault=="pair_alias"
                self.r.local.lift_ms=self.r.now if fault=="both_lift" else None
            if fault in ("tach","probe") and not self.r.sensors:
                return
            if self.r.sensors:
                self.r.sensors.edge_failure = fault=="tach"
                self.r.sensors.stuck = fault=="probe"
                self.coast = max(self.coast, 200)
            self.fault = fault
            self.r.flags = {"run": 6, "bus": 3, "bridge": 5}.get(fault, 7)
            if (fault != "fan") != self.r.fan or (fault == "inlet") != self.r.inlet_obstructed:
                self.coast = max(self.coast, 200)
            self.r.fan = fault != "fan"
            self.r.inlet_obstructed = fault == "inlet"
            self.r.signal = fault != "link"
            self.r.set_stray({"bright": 30, "blind": 80}.get(fault, 0))
            self.r.encoder_mask = 14 if fault == "encoder" else 15
            self.r.jammed = fault == "stall"
            self.r.override = 10 if fault == "near" else None

    def carry(self):
        payload_command(self.r)
        if self.compact:
            # Keep the token in sight throughout the 50 g fixture test.
            self.r.axes[3]=0.

    async def loop(self):
        deadline = time.monotonic()
        while True:
            if self.clients:
                if self.owner is not None and time.monotonic() - self.last > 0.36:
                    self.owner = None
                    self.r.stop()
                    self.demo = False
                if self.demo and self.r.tool:
                    if self.opening:
                        self.r.axes = [0, 0, 0, 0, 0.96 if self.r.now < 800 else 0]
                        if self.r.now >= 1550:
                            self.r.stop()
                            self.demo = False
                            self.owner = None
                            self.coast = 0
                    else:
                        self.carry()
                    if not self.r.signal:
                        self.fault = "link"
                elif self.demo:
                    n = (self.r.now - self.teststart) // 1000
                    if self.range_demo:
                        self.r.axes=[1.,0,0,0,0]
                        if n>=4:
                            self.r.stop()
                            self.demo=False
                            self.owner=None
                    elif self.r.radio and self.r.radio.freeze is not None:
                        self.r.axes=[.85,0,0,0,0]
                        if self.r.now>=self.r.radio.freeze-120:self.r.radio.delay=120
                    elif n < 3:
                        self.r.axes = [0.94 * (n == 0), 0.94 * (n == 1), 0.86 * (n == 2), 0.55, 0.6]
                    else:
                        self.r.signal = False
                        self.fault = "link"
                # Pause a settled idle rig. Leaving a browser open overnight
                # must not drain the simulated pack or busy-loop the solver.
                cooling = (self.r.sensors and self.r.fan and self.fault=="clear"
                           and self.r.ctrl.cooling_status(self.r.now)["rise_C"]>(60 if self.r.local else 58.5))
                if self.r.armed or self.r.ctrl.brake or self.r.now < 1500 or self.coast > 0 or cooling:
                    if self.r.armed:
                        self.coast = 350
                    else:
                        self.coast = max(0, self.coast - 1)
                    self.r.step()
                    if self.r.gate:
                        gate=self.r.gate
                        self.last_pan=gate.pan
                        if gate.drive:
                            self.last_jaw=round((gate.drive[0]-gate.drive[1])*10000/4096)
                    elif self.rail in JAW_RAILS and self.r.armed:
                        if self.r.ctrl.jaw_phase==NORMAL:
                            self.last_pan=self.r.out[4]
                        if self.r.ctrl.jaw_phase in (NORMAL,OPENING):
                            self.last_jaw=self.r.ctrl.jaw_width(True)
                    if self.r.tool:
                        self.r.tool.observe(self.r, False)
                    if not self.r.armed:
                        self.owner = None
                        self.demo = False
                    continue_after_step = bool(self.r.now % 40)
                else:
                    continue_after_step = False
                    # A command can replace a sleeping plant. The new fixture
                    # has no contact observation until its first solver step.
                    sleeping = self.r
                    await asyncio.sleep(0.11)
                    deadline = time.monotonic()
                    if sleeping is not self.r:
                        continue
                if not continue_after_step:
                    state = self.r.state()
                    state["compact"] = self.compact
                    state["range_demo"] = self.range_demo
                    state["rail"] = self.rail
                    state["mobile"] = self.mobile
                    state["level"] = None
                    if self.levelled:
                        fit=self.r.drive.level
                        state["level"]=dict(code=fit.code,offsets=fit.offsets,
                                             loads=self.r.plate_forces[:max(1,round(self.r.d.time/self.r.dt))].mean(axis=0).tolist())
                    state["session"] = self.r.ctrl.session
                    if self.r.radio:
                        air=self.r.radio
                        state["radio"]=dict(age=air.age,late=air.rx.rejected,accepted=air.accepted,
                                            queue=air.freeze is not None,delay=air.delay)
                    state["jaw_us"] = self.r.ctrl.jaw_width(self.rail in ("installed","seated","keyed",*O_RAILS))
                    if self.rail in JAW_RAILS:
                        state.update(pan_position=self.last_pan,jaw_us=self.last_jaw)
                    if self.r.gate:
                        state["gate"]=self.r.gate.state()
                        if self.r.gate.loop:
                            state["gate"].update(locked=self.r.ctrl.loop_lock,
                                gpio39=bool(self.r.flags & 1) and not self.r.gate.return_low)
                    if self.rail in O_RAILS:
                        p=self.r.wrench_probe
                        state["bearing"]=dict(peak_N=float(p.side_peak),drag_Nmm=float(p.max_torque),case=self.r.drive.drag_case)
                    source = self.r.drive_supply
                    state["VM"] = float(source.vm if source else self.r.volts)
                    state["fault"] = self.fault
                    if self.r.tool:
                        tool = self.r.tool
                        d = self.r.d
                        state["payload"] = dict(
                            opening=self.opening,
                            width=tool.g.width,
                            position=d.xpos[tool.body_id].tolist(),
                            rotation=d.xquat[tool.body_id].tolist(),
                            support=bool(d.mocap_pos[0, 2] > 0),
                            joints=d.qpos[tool.joints].tolist(),
                            z=float(tool.final_z),
                            max_shift=tool.max_shift.tolist(),
                            gap_ms=int(tool.longest),
                        )
                    if self.r.override is not None and not self.r.ranger:
                        state["cm"] = self.r.override
                    for sock in list(self.clients):
                        try:
                            await asyncio.wait_for(
                                sock.send_json(
                                    dict(
                                        **state,
                                        owner=self.owner == sock,
                                        busy=self.owner is not None,
                                        demo=self.demo,
                                    )
                                ),
                                0.075,
                            )
                        except (TimeoutError, ConnectionError, RuntimeError):
                            self.clients.discard(sock)
            deadline = max(deadline + 0.01, time.monotonic() - 0.03)
            await asyncio.sleep(max(0, deadline - time.monotonic()))

    async def stream(self, req):
        if req.headers.get("Origin") != "http://" + req.host:
            raise web.HTTPForbidden()
        ws = web.WebSocketResponse(max_msg_size=512, heartbeat=6)
        await ws.prepare(req)
        self.clients.add(ws)
        try:
            async for m in ws:
                if m.type != web.WSMsgType.TEXT:
                    break
                try:
                    self.command(ws, json.loads(m.data))
                except (ValueError, RecursionError):
                    break
        finally:
            self.clients.discard(ws)
            if self.owner is ws:
                self.r.stop()
                self.owner = None
                self.demo = False
        return ws


def app(port):
    from compact4195.viewer_release import checked
    from compact4195.vehicle import StudioBench
    resources=checked(COMPACT_ASSETS)
    return _bench_app(port, StudioBench(compact=True), resources, "/af-sim", pinned=True)


def _bench_app(port, bench, assets, endpoint, *, pinned=False):
    """Serve a single rig. Archived rig tests use their own loopback instance."""

    @web.middleware
    async def local(req, handler):
        if req.host not in [f"127.0.0.1:{port}", f"localhost:{port}"]:
            raise web.HTTPForbidden()
        return await handler(req)

    # A server already running during a rebuild must never mix a fresh
    # manifest with its previous geometry, replay, Javascript or stills.
    def identity(path):
        st=path.stat()
        return st.st_mtime_ns,st.st_size
    versions={url:identity(p) for url,p in assets.items()} if pinned else {}

    async def asset(req):
        if pinned and identity(assets[req.path])!=versions[req.path]:
            raise web.HTTPServiceUnavailable(text="Studio release changed. Restart the verified 4195 lab.")
        res = web.FileResponse(
            assets[req.path],
            headers={
                "Cache-Control": "no-store",
                "Content-Security-Policy": "frame-ancestors 'none'; object-src 'none'; base-uri 'none'",
            },
        )
        if req.path == "/b14.html":
            # Only this viewer may be framed, by this lab. It cannot fetch
            # video over the network. The parent supplies synthetic frames.
            res.headers["Content-Security-Policy"] = (
                "frame-ancestors 'self'; default-src 'none'; script-src 'unsafe-inline'; "
                "style-src 'unsafe-inline'; base-uri 'none'; connect-src 'none'")
        if req.path.endswith(".js"):
            res.content_type = "text/javascript"
        return res

    async def config(req):
        return web.json_response(dict(blocks=base.BLOCKS))

    async def context(_):
        tasks = [asyncio.create_task(bench.loop())]
        yield
        for task in tasks:
            task.cancel()
        await asyncio.gather(*tasks, return_exceptions=True)

    application = web.Application(middlewares=[local])
    for path in assets:
        application.router.add_get(path, asset)

    application.router.add_get("/world", config)
    application.router.add_get(endpoint, bench.stream)
    application.cleanup_ctx.append(context)
    return application


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--port", type=int, default=8790)
    parser.add_argument("--no-browser", action="store_true")
    args = parser.parse_args()
    def show(*_):
        url = f"http://127.0.0.1:{args.port}/"
        print(url, flush=True)
        if not args.no_browser:
            webbrowser.open(url)

    web.run_app(app(args.port), host="127.0.0.1", port=args.port, print=show, access_log=None)
