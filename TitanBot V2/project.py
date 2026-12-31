"""Reproduce the V2 lab, engineering checks and offline review archive."""

import argparse
import hashlib
import json
import os
import shutil
import subprocess
import sys
import venv
import zipfile
from pathlib import Path

BASE = Path(__file__).resolve().parent
ENV = BASE / ".venv"
PY = ENV / ("Scripts/python.exe" if os.name == "nt" else "bin/python")
SIM = BASE.parent / "Simulation"
EXPORT = BASE / "exports"
os.environ.update(
    XDG_CACHE_HOME=str(BASE / ".cache"),
    OPENBLAS_NUM_THREADS="1",
    PLATFORMIO_CORE_DIR=str(BASE / ".tools/pio"),
    PLATFORMIO_SETTING_ENABLE_TELEMETRY="no",
)


def call(*cmd, cwd=BASE):
    print("+", " ".join(map(str, cmd)), flush=True)
    subprocess.run(list(cmd), check=True, cwd=cwd)


def install():
    if not PY.is_file():
        venv.EnvBuilder(with_pip=True).create(ENV)
    call(PY, "-m", "pip", "install", "-r", "requirements.txt")
    if not (SIM / "node_modules/three/build/three.module.min.js").exists():
        call(
            shutil.which("npm") or "npm",
            "ci",
            "--ignore-scripts",
            "--no-fund",
            "--no-audit",
            cwd=SIM,
        )


def prepare():
    call(PY, "pcb.py")
    call(PY, "permit.py")
    call(PY, "encoder_board.py")
    call(PY, "monitor_board.py")
    call(PY, "wheel_study.py")
    call(PY, "wheel_access.py","--parts","--assembled","--check")
    call(PY, "wheel_process.py")
    call(PY, "wheel_register.py")
    call(PY, "wheel_paths.py")
    call(PY, "rotor_fea.py")
    call(PY, "retainer_print.py")
    call(PY, "optical_study.py")
    call(PY, "mechanics.py", "--step")
    call(PY, "service.py")
    call(PY, "fabricate.py")
    call(PY, "spring_cad.py")
    call(PY, "spring_package.py")
    call(PY, "gauge.py")
    call(PY, "loom.py")
    call(PY, "distribution.py")
    call(PY, "wire_fit.py")
    call(PY, "cable_motion.py")
    call(PY, "harness_step.py")
    call(PY, "monitor_mount.py")
    call(PY, "monitor_copper.py")
    call(PY, "registered_build.py")
    call(PY, "journal_gauge.py")
    call(PY, "registered_bom.py")
    call(PY, "journal_fea.py")
    call(PY, "rolling_cad.py")
    call(PY, "journal_gauge.py","--rolling")
    call(PY, "rolling_paths.py")
    call(PY, "rolling_register.py")
    call(PY, "registered_build.py", "--rolling")
    call(PY, "integrated_bom.py")
    call(PY, "registered_fit.py", "--rolling")
    call(PY, "thermal_route.py")
    call(PY, "thermal_install.py")
    call(PY, "paired_route.py")
    call(PY, "thermal_install.py","--paired")
    call(PY, "registered_fit.py")
    call(PY, "power_print.py")
    call(PY, "acm_print.py")
    call(PY, "power.py")
    call(PY, "airflow.py")
    call(PY, "fea.py")
    call(PY, "control.py")


def freecad():
    tag = "titan-v2-freecad:local"
    call("docker", "build", "-t", tag, "-f", "toolchain/freecad.Dockerfile", "toolchain")
    call(
        "docker",
        "run",
        "--rm",
        "--network",
        "none",
        "--mount",
        f"type=bind,source={BASE},target=/work",
        tag,
        "python3",
        "freecad_acm.py",
    )


def blender():
    exe = shutil.which("blender")
    if not exe and os.name == "nt":
        options = sorted(
            (Path(os.environ["ProgramFiles"]) / "Blender Foundation").glob(
                "Blender 5.*/blender.exe"
            )
        )
        if options:
            exe = options[-1]
    if not exe:
        raise SystemExit("Install Blender 5.x or put blender on PATH for studio rendering.")
    return exe


def compact_display():
    call(PY, "compact_pcb.py")
    call(PY, "compact_cards.py")
    call(PY, "compact_display.py")
    call(blender(), "--background", "--factory-startup", "--python-exit-code", "1",
         "--python", "studio/compact.py")
    call(PY, "-m", "unittest", "-v", "test_compact_pcb", "test_compact_cards", "test_compact_display", "test_monitor_load")


def render():
    call(PY, "rear_cad.py")
    call(PY, "axle_section.py")
    call(PY, "cushion_section.py")
    call(PY, "registered_sections.py")
    call(PY, "registered_sections.py","--rolling")
    call(PY, "spring_cad.py","--mesh")
    exe = blender()
    call(
        exe,
        "--background",
        "--factory-startup",
        "--python-exit-code",
        "1",
        "--python",
        "studio/render.py",
        "--",
        "hero",
        "board",
        "drive",
        "hub",
        "power",
        "cooling",
        "encoder",
        "gauge",
        "interface",
        "retainer",
    )
    for option in ("spring","seated"):
        call(exe,"--background","--factory-startup","--python-exit-code","1","--python","studio/render.py","--",option)
    call(exe,"--background","--factory-startup","--python-exit-code","1","--python","studio/render.py","--",
         "registered","monitor","wheelN","driveN","boardN","powerN","registerN","journalN","bearingO")
    call(exe,"--background","--factory-startup","--python-exit-code","1","--python","studio/render.py","--",
         "integrated","wheelO","driveO","boardO","powerO","monitorO")
    call(exe,"--background","--factory-startup","--python-exit-code","1","--python","studio/render.py","--",
         "rearO","mountedO")
    call(PY,"wheel_film.py")
    call(PY,"wheel_video_check.py")
    call(PY,"wheel_axle_video.py")
    for script in ("wheel_film","wheel_video_check","wheel_axle_video"):
        call(PY,script+".py","--rolling")


def electronics():
    call(PY, "permit.py")
    call(PY, "permit.py", "--loop")
    call(PY, "encoder_board.py")
    call(PY, "monitor_board.py")
    call(PY, "window_board.py")
    call(PY, "window_board.py", "--bleed")
    call(PY, "window_board.py", "--drain")
    call(PY, "window_board.py", "--loop")
    call(PY, "window_board.py", "--edge")
    call(PY, "thermal_board.py")
    call(PY, "thermal_board.py","--paired")
    call(PY, "optical_study.py")
    call(PY, "distribution.py")
    call(PY, "electrical.py")
    call(PY, "vm_scope.py")
    tag = "titan-v2-tools:local"
    call("docker", "build", "-t", tag, "toolchain")
    call(
        "docker",
        "run",
        "--rm",
        "--network",
        "none",
        "--mount",
        f"type=bind,source={BASE},target=/work",
        tag,
        "sh",
        "toolchain/check.sh",
    )
    call(PY, "permit_sim.py")
    call(PY, "window_copper.py")
    call(PY, "window_copper.py", "--bleed")
    call(PY, "bleed_study.py", "--spice")
    call(PY, "window_copper.py", "--drain")
    call(PY, "window_copper.py", "--loop")
    call(PY, "loop_study.py", "--spice")
    call(PY, "window_copper.py", "--edge")
    call(PY, "edge_study.py", "--spice")
    call(PY, "drain_study.py", "--spice")
    call(PY, "window_study.py", "--spice")
    call(
        "docker",
        "run",
        "--rm",
        "--network",
        "none",
        "--mount",
        f"type=bind,source={BASE},target=/work",
        tag,
        "ngspice",
        "-b",
        "electronics/permit/permit.cir",
    )
    call(PY, "permit_sim.py", "--read")
    call(PY, "optical_study.py", "--read")
    call(PY, "thermal_analog.py")
    call(PY, "response_pulse.py")
    call(PY, "thermal_board.py", "--art")
    # The installed board's drill pattern comes from the filled KiCad layout.
    # Refresh it if electronics changed after the mechanical preparation step.
    artwork = BASE / "results/q-art.json"
    fit = BASE / "results/q-fit.json"
    if not fit.exists() or (
        hashlib.sha256(artwork.read_bytes()).hexdigest()
        != json.loads(fit.read_bytes())["sha256"].get("results/q-art.json")
    ):
        call(PY, "thermal_install.py", "--paired")
    call(PY, "electrical.py", "--read")
    call(PY, "vm_scope.py", "--read")
    call(PY, "isolation.py")


def firmware(only=None):
    for target, report in (("titan", "firmware"), ("motor_3v3", "firmware-3v3"), ("seated_3v3","firmware-seated"), ("rl809_3v3","firmware-rl809"), ("buffered_3v3","firmware-buffered"), ("sorted_3v3","firmware-sorted"), ("metered_3v3","firmware-metered"), ("rolling_3v3","firmware-rolling"),("thermal_3v3","firmware-thermal"),("paired_3v3","firmware-paired"),("response_3v3","firmware-response"),("recovery_3v3","firmware-recovery"),("quiet_3v3","firmware-quiet"),("window_3v3","firmware-window"),("verified_3v3","firmware-verified"),("three_series_3v3","firmware-three-series"),("return_3v3","firmware-return"),("edge_3v3","firmware-edge"),("mobile_3v3","firmware-mobile"),("compact_3v3","firmware-compact"),("compact_rtc_3v3","firmware-rtc"),("camera_b14","firmware-camera")):
        if only and only!=target:
            continue
        call(PY, "-m", "platformio", "run", "-e", target, "-j", "6")
        binary = BASE / ".pio/build" / target / "firmware.bin"
        info = {
            "environment": target,
            "bytes": binary.stat().st_size,
            "sha256": hashlib.sha256(binary.read_bytes()).hexdigest(),
            "upload": False,
        }
        if target=="camera_b14":
            page=(BASE/"web/b14.html").read_bytes()
            if page not in binary.read_bytes():
                raise RuntimeError("B14 binary does not contain the current video viewer")
            info["viewer_sha256"]=hashlib.sha256(page).hexdigest()
        (BASE / f"results/{report}.json").write_text(json.dumps(info, indent=2) + "\n")
        if target=="compact_rtc_3v3":call(PY,"rtc_image.py")


def verify():
    call(PY, "harness_check.py")
    if (EXPORT / "permit.dat").exists():
        call(PY, "permit_sim.py", "--read")
    call(PY, "isolation.py")
    call(PY, "interfaces.py")
    call(PY, "qualify.py")
    call(PY, "washer.py")
    call(PY, "acm_fit.py")
    if (EXPORT / "encoder.dat").exists():
        call(PY, "optical_study.py", "--read")
    call(PY, "pickup.py")
    call(PY, "wheel_trials.py")
    call(PY, "fork_fit.py")
    call(PY, "retention_study.py")
    call(PY,"preload.py")
    call(PY,"validation.py","buffered","validation")
    call(PY,"validation.py","matched","screened","prospective")
    call(PY,"lot_study.py","--summary")
    call(PY,"meter.py")
    call(PY,"monitor_copper.py")
    call(PY,"validation.py","rerun","independent","registered","reserve","keyed")
    call(PY,"wheel_joint.py")
    call(PY,"journal_study.py")
    call(PY,"rolling_study.py")
    call(PY,"validation.py","o-match","o-trial","o-drag")
    call(PY,"integrated_report.py")
    call(PY,"cooling_watch.py")
    call(PY,"deck_heat.py")
    if (EXPORT / "thermal.dat").exists():
        call(PY, "thermal_analog.py")
    call(PY, "thermal_local.py")
    call(PY, "paired_heat.py")
    if (EXPORT / "r-pulse.dat").exists():
        call(PY, "response_pulse.py")
    call(PY, "response_study.py")
    call(PY, "response_trials.py")
    call(PY, "response_finish.py")
    call(PY, "response_validation.py")
    call(PY, "recovery_report.py")
    call(PY, "signal_loss.py")
    call(PY, "window_study.py")
    call(PY, "verified_study.py")
    call(PY, "permit_trial.py")
    call(PY, "bleed_heat.py")
    call(PY, "bleed_study.py")
    call(PY, "drain_heat.py")
    call(PY, "drain_study.py")
    call(PY, "drain_study.py", "--report")
    call(PY, "series_pack.py")
    call(PY, "series_pack.py", "--report")
    call(PY, "drain_heat.py", "--loop")
    call(PY, "loop_study.py")
    call(PY, "drain_heat.py", "--edge")
    call(PY, "edge_study.py")
    call(PY, "rear_study.py")
    call(PY, "mounted_report.py")
    call(PY, "saddle_fit.py")
    call(PY, "saddle_report.py")
    call(PY, "guard_study.py")
    call(PY, "-c", "import saddle_recheck as study; study.summarize()")
    regression()


def regression():
    """Replay the regression suite against the current simulation outputs."""
    tests = subprocess.run(
        [PY, "-m", "unittest", "-v"],
        cwd=BASE,
        text=True,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
    )
    print(tests.stdout, flush=True)
    (BASE / "results/regression.txt").write_text(tests.stdout, encoding="utf-8")
    tests.check_returncode()
    for js in ("lab", "scene", "studio", "continuity", "host", "probes", "power_entry", "lead", "servo", "saddle", "compact", "compact_drive", "compact_pcb", "compact_wheels", "installed", "xh","heat","sonar","coax","imu","drivers","timing","rtc","cradle","cradle_motion","pan","aj_scope"):
        # The viewer runs as an ES module. Force module parsing even when
        # Node would treat the .js path as a CommonJS script.
        source = BASE / "web" / f"{js}.js"
        print(f"+ checking browser module {source.name}", flush=True)
        subprocess.run(
            ["node", "--input-type=module", "--check"],
            input=source.read_bytes(), check=True, cwd=BASE,
        )


def pack():
    # Verify the record rather than accidentally packaging a stale video build.
    viewer=hashlib.sha256((BASE/"web/b14.html").read_bytes()).hexdigest()
    if viewer!=json.loads((BASE/"results/firmware-camera.json").read_bytes())["viewer_sha256"]:
        raise RuntimeError("Build camera_b14 again before packaging the updated viewer")
    # Pin the shared physics source and npm lock. Exclude environments,
    # device binaries, local toolchains, captures and live bench evidence.
    items = [
        p
        for p in BASE.iterdir()
        if p.is_file() and p.suffix in {".md", ".py", ".ini", ".txt", ".cpp", ".h"}
    ]
    for root in (
        "web",
        "toolchain",
        "src",
        "electronics",
        "results",
        "bench",
        "exports",
        "vendor",
        "fabrication",
        "sourcing",
        "studio",
        "renders",
    ):
        for p in (BASE / root).rglob("*"):
            if (
                not p.is_file()
                or "__pycache__" in p.parts
                or p.suffix in {".lck", ".log", ".kicad_prl", ".bak"}
                or (p.suffix == ".zip" and p not in (BASE/"fabrication/current/TitanBot-AE.zip",
                                                        BASE/"fabrication/compact/TitanBot-AF.zip",
                                                        BASE/"fabrication/compact/Motor-kit.zip"))
                or p.name.startswith("~")
                or p.name.endswith((".FCBak", ".FCStd1"))
            ):
                continue
            if (
                root == "exports"
                and p.suffix.lower()
                not in {
                    ".step",
                    ".stl",
                    ".pdf",
                    ".csv",
                    ".gbl",
                    ".gtl",
                    ".g1",
                    ".g2",
                    ".gtp",
                    ".gts",
                    ".gbs",
                    ".drl",
                    ".gm1",
                    ".gto",
                    ".gbo",
                    ".gbrjob",
                }
                and p.name != "assembly.bin"
            ):
                continue
            if root == "exports" and p.stem in {
                "Saddle_pillar23",
                "Bypass_100n",
                "Permit_C1",
                "ACM_plate",
                "BLE_rail_1",
                "BLE_rail_2",
            }:
                continue
            if root == "bench" and p.relative_to(BASE / "bench").as_posix() not in (
                "README.md",
                "Feedback.md",
                "studio.cjs","power_entry.cjs","camera.cjs","setter.cjs","centering.cjs","imu.cjs","drivers.cjs","timing.cjs","Timing.md","Pulse.md","Reset.md","Harness.md","video.cjs","Video.md","radio.cjs","antenna.cjs","xh.cjs","heat.cjs","sonar.cjs","Sonar.md","CompactRadio.md",
                "units.csv",
                "motor-template.csv",
                "axle-template.csv",
                "fork-template.csv",
                "lot-template.csv",
                "roller-template.csv",
                "retainer-template.csv",
                "spring-template.csv",
                "thermal-template.csv",
                "probes-template.csv",
                "pairs-template.csv",
                "jaw-template.csv",
                "verified-template.csv",
                "bleed-template.csv",
                "contact-template.csv",
            ):
                continue
            items.append(p)
    items.extend(SIM / n for n in ("dynamics.py", "package.json", "package-lock.json"))
    archive = EXPORT / "TitanBot-V2-review.zip"
    manifest = []
    with zipfile.ZipFile(archive, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=6) as z:
        for p in sorted(items):
            name = p.relative_to(BASE.parent).as_posix()
            z.write(p, name)
            manifest.append(hashlib.sha256(p.read_bytes()).hexdigest() + "  " + name)
        z.writestr("SHA256SUMS.txt", "\n".join(manifest) + "\n")
    with zipfile.ZipFile(archive) as z:
        assert z.testzip() is None
        for n in [
            "README.md",
            "exports/Titan-V2.step",
            "exports/horn-fasteners.csv",
            "results/devkit-fit.json",
            "electronics/Titan.kicad_sch",
            "electronics/permit/Permit.kicad_pcb",
            "results/grasp.json",
            "results/motor-holdout.json",
            "results/vm-scope.csv",
            "vendor/adafruit/1143.step",
            "sourcing/buy.csv",
            "fabrication/make.csv",
            "electronics/encoder/Encoder.kicad_sch",
            "electronics/encoder/Encoder.kicad_pcb",
            "exports/Encoder.pdf",
            "exports/cam/encoder/Encoder-F_Mask.gts",
            "exports/cam/encoder/Encoder-B_Mask.gbs",
            "exports/cam/encoder/Encoder-F_Cu.gtl",
            "exports/cam/encoder/Encoder-B_Cu.gbl",
            "exports/cam/encoder/Encoder-F_Paste.gtp",
            "exports/cam/encoder/Encoder.drl",
            "results/encoder.json",
            "results/encoder-light.csv",
            "results/sorted.json",
            "results/sorted-joint.csv",
            "results/fork-selection.csv",
            "bench/fork-template.csv",
            "bench/retainer-template.csv",
            "bench/spring-template.csv",
            "spring_inspect.py",
            "fabrication/integrated/integration.bin",
            "fabrication/integrated/Titan-V2-O.step",
            "fabrication/integrated/coverage.csv",
            "fabrication/integrated/buy.csv",
            "fabrication/integrated/make.csv",
            "fabrication/rolling/O08-Cup.step",
            "renders/integrated.png",
            "results/o-roundtrip.json",
            "results/o-summary.json",
            "results/cooling-watch.json",
            "results/cooling-faults.csv",
            "results/cooling-obstruction.csv",
            "results/cooling-events.csv",
            "src/local.h",
            "exports/Thermal.pdf",
            "electronics/thermal/Thermal.kicad_pcb",
            "electronics/thermal/Thermal.kicad_sch",
            "results/Thermal.xml",
            "src/response.h",
            "electronics/response/pulse.cir",
            "electronics/response/README.md",
            "results/r-matched.json",
            "results/r-schedules.csv",
            "results/r-inlet.csv",
            "results/r-view.csv",
            "results/r-view.json",
            "results/r-validation.csv",
            "results/r-validation.json",
            "results/r-challenge.csv",
            "results/r-challenge.json",
            "results/r-pulse.csv",
            "results/r-pulse.json",
            "results/firmware-response.json",
            "results/firmware-recovery.json",
            "results/s-missions.csv",
            "results/s-broad.csv",
            "results/s-previous.csv",
            "results/s-recovery.json",
            "results/s-decoder.csv",
            "results/s-quiet.csv",
            "results/s-phase.csv",
            "results/s-hold.csv",
            "results/s-cut100.csv",
            "results/s-cut_hold.csv",
            "results/s-late.csv",
            "results/s-async.csv",
            "results/s-shutdown.json",
            "results/firmware-quiet.json",
            "electronics/recovery/README.md",
            "electronics/window/README.md",
            "electronics/window/Window.kicad_sch",
            "electronics/window/Window.kicad_pcb",
            "fabrication/window/Window.step",
            "fabrication/window/window.bin",
            "results/u-art.json",
            "web/servo.js",
            "results/u-exits.csv",
            "results/u-screen.csv",
            "results/u-fit.json",
            "results/u-impedance.json",
            "results/window-drc.txt",
            "exports/cam/window/Window-In1_Cu.g1",
            "exports/cam/window/Window-In2_Cu.g2",
            "electronics/window/parts.csv",
            "electronics/window/ports.csv",
            "exports/Window.pdf",
            "renders/D062-section.png",
            "src/window.h",
            "src/verified.h",
            "results/firmware-verified.json",
            "results/v-control.json",
            "results/v-missions.csv",
            "results/v-edge.csv",
            "results/v-events.csv",
            "bench/verified-template.csv",
            "results/v-prefix.csv",
            "results/v-stall.json",
            "results/v-stall.csv",
            "edge_study.py",
            "rear_mount.py", "rear_cad.py", "rear_study.py", "balance_study.py",
            "foot_trials.py", "support_foot.py", "foot_cad.py", "mounted_fea.py", "mounted_report.py",
            "compact_probes.py","be_probe_fit.py","probe_study.py","renders/probeBE.png",
            "compact_demo.py","compact_wheel.py","compact_explosion.py","compact_rims.py","compact_post.py","compact_post_fea.py","compact_clearance.py","web/post_stress.js","results/post-Outer.json","results/post-Inner.json","results/post-Inner.csv","results/post-Outer.csv","results/compact-clearance.json","results/compact-clearance.csv","fabrication/compact/O03.step","compact_core.py","compact_roller.py","compact_roller_verify.py","compact_bearing_view.py","compact_core_fit.py","fabrication/compact/O04.step","fabrication/compact/O04.svg","fabrication/compact/O04.stl","fabrication/compact/O05.step","fabrication/compact/MR52ZZ.step","compact_cap.py","fabrication/compact/Compact-cap.step","fabrication/compact/Compact-cap.stl","compact_rim_fit.py","compact_root_sections.py",
            "web/compact_lab.js","web/compact_replay.js","web/compact_wheels.js","web/compact_bearing.js","web/wheel_sequence.js","web/studio_light.js",
            "compact_cards.py","test_compact_cards.py","bench/compact_cards.cjs","fabrication/compact/Boards.md",
            "results/compact-cards.json","fabrication/compact/cards.bin",
            *(f"renders/card{k}.png" for k in json.loads((BASE/"results/compact-cards.json").read_bytes())["boards"]),
            "compact_pcb.py","compact_display.py","test_compact_pcb.py","test_compact_display.py",
            "results/compact-pcb.json","results/compact-display.json","fabrication/compact/pcb.bin",
            "studio/compact.py","studio/installed.py","web/installed.js","web/compact_pcb.js",
            "bench/compact_pcb.cjs","bench/compact_display.cjs","renders/pcbAF.png",
            "bench/compact_wheels.cjs","test_compact_wheels.py","fabrication/compact/wheels.bin","fabrication/compact/Wheels.md",
            "renders/wheelCompact.png","renders/wheelRoot.png","renders/wheelDome.png",
            "devkit.py","servo_exits.py","sourcing/devkit-top.csv","sourcing/devkit-outline.csv","renders/controllerB10.png",
            *(f"results/compact-{n}.json" for n in ("wheels","demo","studio","sections","rim-fit","explosion","core","roller","bearing")),
            *(f"results/compact-{n}.csv" for n in ("paths","register","roots","core","keys","webs")),
            *(f"fabrication/compact/Rim-{side}-{pair}.step" for side in ("Inner","Outer") for pair in ("FL-RR","FR-RL")),
            "results/be-fit.json","results/be-mounts.csv","results/be-alignment.csv","results/be-exit.csv",
            "results/be-transfer.csv","results/be-ramp.csv","results/be-study.json",
            "fabrication/compact/probes.csv","fabrication/compact/probe-links.csv",
            "host_access.py","host_study.py","test_bd.py","web/host.js",
            "results/bd-access.json","results/bd-heat.csv","results/bd-lap.csv","results/bd-bores.csv","results/bd-form.csv","results/bd-seat.csv","results/bd-tool.csv",
            "host_form.py","host_leads.py","renders/hostBD.png","fabrication/compact/host-leads.csv","fabrication/compact/BD02.step","fabrication/compact/BD02.stl","fabrication/compact/Host.md",
            "compact_paths.py","test_bc.py","bench/Harness.md","web/continuity.js",
            "results/bc-paths.json","results/bc-worksheet.csv","results/bc-hidden.csv","results/bc-current.csv","results/bc-kelvin.csv",
            "wire_solids.py","wire_spacing.py","power_entry.py","power_form.py","power_fit.py","web/power_entry.js","bench/power_entry.cjs","test_ba.py",
            "compact_audit.py","compact_ends.py","test_az.py","web/studio.js","bench/studio.cjs",
            "results/ba-spacing.json","results/ba-spacing.csv","results/ba-solids.json","results/ba-solids.csv","results/ba-entry.json","results/ba-tools.json",
            "fabrication/compact/BA04.step","fabrication/compact/BA04.stl","fabrication/compact/PowerEntry.md","renders/powerBA.png",
            "results/az-check.json","fabrication/compact/terminations.csv","renders/motorAZ.png","renders/servoAZ.png",
            "compact_parts.py", "compact_fit.py", "deck.py", "deck_router.cpp", "web/compact.js",
            "compact_plane.py","compact_bus.py","compact_power.py","web/compact_drive.js","results/af-plane.json",
            "fabrication/compact/compact.bin", "fabrication/compact/TitanBot-AF.zip",
            "pan_cad.py","pan_route.py","pan_fit.py","pan_vision.py","pan_fea.py","pan_pickup.py","test_pan.py","web/pan.js",
            "results/an-focus.csv","results/an-pitch.csv","results/an-sight.csv","results/an-pickup.csv","results/an-token.csv","renders/pickupAN.png",
            "src/b14/main.cpp","src/b14/frame.h","bench/Video.md","bench/video.cjs","web/b14.html",
            "video_study.py","test_video.py","results/firmware-camera.json","renders/videoAO.png",
            "results/ao-power.csv","results/ao-frames.csv","results/ao-radio.csv","results/ao-radio.json","results/ao-holdout.csv",
            "bench/camera.cjs","bench/setter.cjs","renders/viewAM.png","renders/cameraAM.png","renders/terminalsAM.png","fabrication/compact/Camera.md",
            *(f"results/am-{n}.json" for n in ("fit","motion","parts")),
            *(f"results/am-{n}.csv" for n in ("contact","sweep","view","fea")),
            *(f"fabrication/compact/{n}" for n in ("AM01.step","AM01.stl","AM02.step","AM03.step","AM03.stl")),
            "ag_cooler.py","au_fit.py","au_study.py","au_direct.py","results/au-grid.csv","test_au.py","electronics/ag/Cooler.md",
            "fabrication/compact/AU01.step","fabrication/compact/AU01.stl",
            "results/au-fit.json","results/au-traces.json","results/au-section.json","renders/coolerAU.png","renders/heatAU.png",
            *(f"results/au-{n}.csv" for n in ("trips","limit","path","place","plugs","lift","bond")),
            "ag_heat.py","ag_links.py","ag_plant.py","ag_study.py","test_at.py","web/heat.js",
            "bench/heat.cjs","electronics/ag/Heat.md","renders/heatAT.png","results/at-7d90656.pcbdata",
            "results/at-model.json","results/at-traces.json",
            *(f"results/at-{n}.csv" for n in ("trips","logic","limit","grid","reduction","copper","align","links")),
            "xh.py","xh_fit.py","test_xh.py","as_copper.py","bench/xh.cjs","web/xh.js",
            "fabrication/compact/Connectors.md","results/as-fit.json","renders/contactsAS.png",
            *(f"results/as-{n}.csv" for n in ("relief","tolerance","contact","plugs","access","copper","drills","motors")),
            "exports/cam/Deck/Deck-job.gbrjob","exports/cam/Deck/Deck.drl",
            "src/sonar.h","sonar.py","sonar_trials.py","sonar_study.py","test_sonar.py","web/sonar.js",
            "bench/Sonar.md","bench/sonar.cjs","results/ar-stop.csv","results/ar-trials.csv","results/ar-window.csv",
            "results/ar-holdout.csv","results/ar-drive.json",
            "web/coax.js","coax.py","coax_fit.py","test_coax.py","results/aq-feed.json","results/aq-length.csv",
            "results/aq-lift.csv","renders/slotAH.png","renders/sonarAR.png","renders/coaxAQ.png","renders/socketAQ.png","bench/antenna.cjs","fabrication/compact/Antenna.md",
            "web/cradle.js","web/cradle_motion.js","ag_profile.py","ag_parts.py","ag_board.py","ag_power.py","motor_cradle.py",
            "renders/boresAH.png","renders/dryFitAH.png","renders/tipsAH.png","renders/parkAH.png","renders/toolAH.png","renders/servoAJ.png",
            "cradle_setter.py","results/ah-setter.csv","results/ah-setter-limits.csv","results/ah-setter-finish.csv",
            "fabrication/compact/AH05-G2.stl","fabrication/compact/AH05-G6.stl",
            "renders/holesAH.png","renders/centerAH.png",
            "rtc_board.h","rtc_trials.h","rtc_scope.py","rtc_study.py","rtc_image.py","src/rtc_guard.h","web/rtc.js","test_bb.py","bench/Reset.md",
            "results/bb-scope.json","results/bb-receivers.csv","results/bb-watchdog.csv","results/bb-initial.csv","results/bb-scans.csv","results/bb-healthy.csv","results/bb-image.json","results/firmware-rtc.json","electronics/return/Reset.cir",
            "pulse_board.h","pulse_scope.py","src/pulse_permit.h","test_ay.py","bench/Pulse.md",
            "results/ay-pulse.csv","results/ay-early.csv","results/ay-resume.csv","results/ay-scope.json",
            "results/ay-gate.csv","electronics/return/Pulse.cir","renders/pulseAY.png","renders/gateAY.png",
            "results/ax-software.json","results/ax-software.csv","results/ax-run-software.csv",
            "timing_study.py","timing_board.cpp","src/drive_window.h","test_ax.py","bench/Timing.md",
            "bench/timing.cjs","web/timing.js","renders/timingAX.png","results/ax-compact.json",
            "results/ax-previous.json","results/ax-compact.csv","results/ax-previous.csv",
            "results/ax-run-compact.csv","results/ax-run-previous.csv",
            "vendor/pololu/2130.step","src/bridge_cut.h","bridge_card.py","bridge_fit.py","bridge_trials.py",
            "test_aw.py","web/drivers.js","bench/drivers.cjs","renders/driversAW.png","fabrication/compact/Drivers.md",
            "results/aw-pins.csv","results/aw-seats.csv","results/aw-form.csv","results/aw-scope.json",
            "results/aw-bias.csv","results/aw-links.csv","results/aw-phases.csv",
            "vendor/pololu/2862.step","results/av-fit.json","results/av-sensors.json","results/av-pins.csv","results/av-i2c.csv",
            "src/motion.h","imu_mount.py","imu_fit.py","imu_trials.py","test_imu.py","web/imu.js","bench/imu.cjs","renders/sensorAV.png",
            "fabrication/compact/AV01.step","fabrication/compact/AV01.stl","fabrication/compact/Motion.md",
            "bench/centering.cjs","cradle_fork.py","results/ah-fork.csv","fabrication/compact/AH06.stl","fabrication/compact/AH06.step",
            "cradle_register.py","results/ah-register.csv","cradle_sequence.py","results/ah-pair.csv","results/ah-hand.csv","results/ah-sequence.csv","cradle_access.py","results/ah-tools.csv","results/ah-start.csv","aj_scope.py","aj_transient.py",
            "web/aj_scope.js","test_aj.py","results/aj-step.csv","results/aj-power.json","results/aj-spice.csv",
            "results/aj-fit.csv","results/aj-scope.json","electronics/ag/AJ.cir","electronics/ag/AJ.md",
            "ak_cad.py","ak_fit.py","ak_board.py","ak_step.py","ak_scope.py","ak_loops.py","test_ak.py",
            "results/AK-drc.txt","results/AK-erc.txt","results/AK.xml","electronics/ak/AK.cir",
            "electronics/ak/AK.kicad_pcb","electronics/ak/AK.kicad_sch","electronics/ak/README.md",
            "toolchain/ak.sh","exports/AK.pdf","exports/cam/AK/placement.csv","fabrication/compact/AK01.step",
            *(f"results/ak-{n}.csv" for n in ("contact","edges","spice","station","sweep")),
            *(f"results/ak-{n}.json" for n in ("fit","parts","loops","power","scope")),
            "cradle_fea.py","cradle_check.py","exports/AGL.pdf","exports/AGS.pdf","test_ag.py",
            "fabrication/compact/Cradle.md","fabrication/compact/AH01-FL-G2.stl","results/ag.json",
            "results/ah-fit.csv","results/ah-fea.csv","electronics/ag/L/AGL.kicad_pcb","electronics/ag/S/AGS.kicad_pcb",
            "fabrication/compact/Motor-fit.pdf","fabrication/compact/Motor-kit.zip","cradle_card.py","electronics/ag/README.md",
            "exports/cam/AGS/AGS.drl","exports/cam/AGL/AGL.drl",
            "exports/Deck.pdf", "electronics/deck/Deck.kicad_pcb", "electronics/deck/Deck.kicad_sch",
            "guard.py", "guard_cad.py", "guard_fea.py", "guard_study.py", "guard_trials.py",
            "current_assembly.py", "current_bom.py", "test_guard.py",
            "fabrication/guard/README.md", "fabrication/guard/kit.csv", "fabrication/guard/guard.bin",
            "fabrication/guard/AE01.step", "fabrication/guard/AE01-fe.step", "fabrication/guard/Guard.step",
            "fabrication/current/README.md", "fabrication/current/TitanBot-AE.zip",
            "fabrication/current/buy.csv", "fabrication/current/make.csv", "fabrication/current/wires.csv",
            "fabrication/current/superseded.csv", "fabrication/current/instances.csv",
            "renders/guardAE.png", "renders/sideAE.png", "renders/robotAE.png",
            *(f"results/ae-{stem}.csv" for stem in ("clearance","cuts","drop","fea","fit","joints",
                                                    "new","plan","reaction","seat")),
            "results/ae-installed.json", "results/ae-solid.json", "results/ae-gravity.json",
            "saddle.py", "saddle_cad.py", "saddle_fea.py", "saddle_fit.py", "saddle_station.py",
            "saddle_trials.py", "saddle_report.py", "saddle_load.py", "test_saddle.py", "web/saddle.js",
            "saddle_recheck.py", "results/ad-recheck.csv", "results/ad-gauge.csv", "results/ad-driver.csv",
            "fabrication/saddle/Mount.step", "fabrication/saddle/AD.step", "fabrication/saddle/AD03.dxf",
            "fabrication/saddle/kit.csv", "fabrication/saddle/grades.csv", "fabrication/saddle/saddle.bin",
            "fabrication/saddle/README.md", "results/ad-study.csv", "results/ad-station.json",
            "results/ad-reaction.csv", "results/ad-cuts.csv", "results/ad-paired.csv", "results/ad-new.csv",
            "results/ad-plan.csv", "results/ad-view.json", "results/ad-fea.csv", "results/ad-jackets.csv",
            "test_mount.py", "results/ac-study.csv", "results/ac-joints.csv", "results/ac-jackets.csv",
            "results/ac-fea.csv", "results/ac-gravity.json", "results/ac-solid.json", "results/ac-tails.csv",
            "results/ab-fit.csv", "results/ab-solid.json", "results/ab-grip.json", "results/ab-balanced.csv",
            "results/ab-check.csv", "results/firmware-mobile.json", "results/firmware-compact.json",
            "src/telemetry.h","radio_cadence.py","test_ap.py","bench/CompactRadio.md","bench/radio.cjs","renders/radioAP.png",
            "results/ap-compare.csv","results/ap-compare.json","results/ap-holdout.csv","results/ap-holdout.json",
            "src/feedback.h","feedback.py","test_feedback.py","rf_limits.py","rf_motion.py","rf_return.py",
            "results/al-radio.json","results/al-stop.csv","results/al-replay.json","results/al-radio.csv",
            "results/al-limits.csv","bench/Feedback.md","rf_holdout.py","results/al-holdout.csv","results/al-holdout.json",
            "fabrication/rear/README.md", "fabrication/rear/kit.csv", "fabrication/rear/AC01.step",
            "fabrication/rear/Rear.step", "fabrication/rear/rear.bin", "fabrication/jaw/README.md",
            "fabrication/jaw/kit.csv", "fabrication/jaw/Jaws.step", "fabrication/jaw/jaw.bin",
            "renders/rearO.png", "renders/mountedO.png",
            "edge_payload.py",
            "results/aa-payload.csv",
            "results/aa-payload.json",
            "edge_pwm.py",
            "src/edge.h",
            "test_edge.py",
            "toolchain/edge.sh",
            "electronics/edge/README.md",
            "electronics/edge/Edge.kicad_pcb",
            "electronics/edge/Edge.kicad_sch",
            "electronics/edge/parts.csv",
            "electronics/edge/edge.cir",
            "exports/Edge.pdf",
            "exports/cam/edge/Edge-job.gbrjob",
            "fabrication/edge/Edge.step",
            "fabrication/edge/edge.bin",
            "fabrication/edge/kit.csv",
            "results/aa-study.json",
            "results/aa-missions.csv",
            "results/aa-scope.csv",
            "results/aa-prefix.csv",
            "results/aa-trips.csv",
            "results/aa-cut.csv",
            "results/aa-fit.json",
            "results/firmware-edge.json",
            "loop_fit.py",
            "loop_study.py",
            "test_loop.py",
            "toolchain/loop.sh",
            "toolchain/return.sh",
            "electronics/loop/README.md",
            "electronics/loop/Loop.kicad_pcb",
            "electronics/loop/Loop.kicad_sch",
            "electronics/loop/parts.csv",
            "electronics/loop/loop.cir",
            "exports/cam/loop/Loop-job.gbrjob",
            "exports/cam/return/Return-job.gbrjob",
            "exports/Loop.pdf",
            "exports/Return.pdf",
            "fabrication/loop/leads.csv",
            "results/z-scope.csv",
            "results/z-trip.csv",
            "results/z-route.json",
            "results/z-fit.json",
            "results/z-spice.json",
            "electronics/return/Return.kicad_pcb",
            "electronics/return/Return.kicad_sch",
            "fabrication/loop/Loop.step",
            "fabrication/loop/Return.step",
            "fabrication/loop/ReturnLeads.step",
            "fabrication/loop/return.bin",
            "fabrication/loop/loop.bin",
            "fabrication/loop/kit.csv",
            "results/z-loop.json",
            "results/z-missions.csv",
            "results/firmware-return.json",
            "series_leads.py",
            "fabrication/series/Leads.step",
            "fabrication/series/plug.bin",
            "series_fit.py",
            "series_pack.py",
            "test_series.py",
            "fabrication/series/kit.csv",
            "fabrication/series/README.md",
            "fabrication/series/Series.step",
            "fabrication/series/series.bin",
            "fabrication/series/space.bin",
            "results/y-study.json",
            "results/y-missions.csv",
            "results/y-initial.csv",
            "results/y-fit.json",
            "results/firmware-three-series.json",
            "drain_study.py",
            "contact_capture.py",
            "bench/contact-template.csv",
            "drain_heat.py",
            "test_drain.py",
            "toolchain/drain.sh",
            "electronics/drain/README.md",
            "electronics/drain/Drain.kicad_pcb",
            "electronics/drain/Drain.kicad_sch",
            "electronics/drain/parts.csv",
            "electronics/drain/drain.cir",
            "fabrication/drain/Drain.step",
            "fabrication/drain/drain.bin",
            "fabrication/drain/kit.csv",
            "exports/cam/drain/Drain-job.gbrjob",
            "exports/Drain.pdf",
            "results/x-fit.json",
            "results/x-study.json",
            "results/x-field.json",
            "results/x-pulse-first.csv",
            "results/x-missions.csv",
            "results/x-scope.csv",
            "results/x-impedance.json",
            "bleed_study.py",
            "bleed_capture.py",
            "bench/bleed-template.csv",
            "bleed_heat.py",
            "bleed_bias.py",
            "results/w-bias.json",
            "fabrication/bleed/B31.step",
            "results/w-heat.csv",
            "results/w-field.json",
            "test_bleed.py",
            "electronics/bleed/README.md",
            "electronics/bleed/Bleed.kicad_sch",
            "electronics/bleed/Bleed.kicad_pcb",
            "electronics/bleed/bleed.cir",
            "electronics/bleed/parts.csv",
            "exports/Bleed.pdf",
            "exports/cam/bleed/Bleed-job.gbrjob",
            "fabrication/bleed/Bleed.step",
            "fabrication/bleed/bleed.bin",
            "fabrication/bleed/kit.csv",
            "results/w-missions.csv",
            "results/w-fit.json",
            "results/w-impedance.json",
            "results/w-study.json",
            "results/w-spice.json",
            "permit_trial.py",
            "verified_capture.py",
            "verified_pwm.py",
            "verified_trials.py",
            "verified_study.py",
            "test_verified.py",
            "electronics/window/verified.md",
            "results/firmware-window.json",
            "results/Window.xml",
            "results/window-erc.txt",
            "results/u-window.json",
            "results/u-missions.csv",
            "results/u-phase.csv",
            "results/u-spice.json",
            "results/u-spice.csv",
            "results/u-edge.csv",
            "results/u-decay.csv",
            "results/u-corners.csv",
            "electronics/paired/README.md",
            "electronics/paired/Paired.kicad_pcb",
            "electronics/paired/Paired.kicad_sch",
            "exports/Paired.pdf",
            "exports/cam/paired/Paired.drl",
            "results/Paired.xml",
            "results/q-inlet.csv",
            "results/q-faults.csv",
            "results/q-interface.csv",
            "results/q-paired.json",
            "results/q-schedules.csv",
            "results/q-kit.json",
            "results/q-art.json",
            "results/p-art.json",
            "results/q-fit.json",
            "results/q-gaps.csv",
            "results/q-knots.json",
            "results/firmware-paired.json",
            "results/paired-copper.svg",
            "results/paired-drc.txt",
            "results/paired-erc.txt",
            "fabrication/paired/Q01-sensors.step",
            "fabrication/paired/bom.csv",
            "fabrication/paired/leads.csv",
            "fabrication/paired/Q02.dxf",
            "fabrication/paired/Q02.step",
            "bench/pairs-template.csv",
            "bench/jaw-template.csv",
            "results/p-local.json",
            "results/p-analog.json",
            "results/p-analog.csv",
            "electronics/thermal/input.cir",
            "results/p-fit.json",
            "results/p-kit.json",
            "results/p-gaps.csv",
            "results/p-knots.json",
            "results/p-schedules.csv",
            "results/p-inlet.csv",
            "results/p-faults.csv",
            "results/thermal-drc.txt",
            "results/thermal-erc.txt",
            "results/thermal-copper.svg",
            "results/firmware-thermal.json",
            "fabrication/thermal/P01-sensors.step",
            "fabrication/thermal/bom.csv",
            "fabrication/thermal/leads.csv",
            "electronics/thermal/README.md",
            "bench/probes-template.csv",
            "probe_fit.py",
            "results/o-bond.json",
            "results/o-bond.csv",
            "results/o-bond-trace.csv",
            "src/cooling.h",
            "bench/thermal-template.csv",
            "thermal_fit.py",
            "electronics/cooling-o.md",
            "results/rolling-video.json",
            "results/rolling-axle-video.json",
            "results/wheel-video.json",
            "results/wheel-axle-video.json",
            "results/o-cup-comparison.csv",
            "results/o-scope.csv",
            "results/o-refined.csv",
            "results/o-register.csv",
            "fabrication/registered/integration.bin",
            "fabrication/registered/Titan-V2-N.step",
            "fabrication/registered/coverage.csv",
            "fabrication/registered/buy.csv",
            "fabrication/registered/make.csv",
            "results/monitor-sheet.csv","results/monitor-sheet.json","monitor_load.py","test_monitor_load.py",
            "results/monitor-load.json","results/monitor-load.csv","results/monitor-pulse.csv","results/monitor-corners.csv",
            "results/keyed-clearance.json",
            "results/keyed-installed.csv",
            "renders/registered.png",
            "renders/wheelN.png",
            "renders/registerN.png",
            "renders/journalN.png",
            "results/keyed-sections.json",
            "results/wheel-axle-video.csv",
            "results/keyed-wire-fit.json",
            "renders/monitor.png",
            "fabrication/preload/spring.bin",
            "fabrication/preload/spring.svg",
            "fabrication/preload/Titan-V2-I.step",
            "fabrication/preload/Seated-wheel.step",
            "fabrication/preload/D059_Cup.step",
            "fabrication/preload/D060_Drawbar.step",
            "fabrication/preload/buy.csv",
            "fabrication/preload/make.csv",
            "fabrication/preload/README.md",
            "renders/hub.png",
            "results/harness.json",
            "electronics/circuit.csv",
            "fabrication/harness/Harness-K.step",
            "fabrication/hub/K01-cap.step",
            "fabrication/hub/K02-inboard.step",
            "fabrication/hub/mesh-checks.csv",
            "fabrication/hub/make.csv",
            "fabrication/hub/K03-FL-RR-in.stl",
            "fabrication/hub/K03-FR-RL-out.stl",
            "results/wheel-resolution.json",
            "results/pan-paths.json",
            "results/cable-motion.csv",
            "results/firmware-rl809.json",
            "results/firmware-buffered.json",
            "results/firmware-sorted.json",
            "results/firmware-metered.json",
            "results/firmware-rolling.json",
            "results/journal-motion.json",
            "results/rolling-paths.csv",
            "fabrication/rolling/Wheel-O-FL-RR.step",
            "fabrication/rolling/Wheel-O-FR-RL.step",
            "renders/bearingO.png",
            "renders/rolling-assembly.mp4",
            "results/lot-turns.csv",
            "results/lot-turn-traces.csv",
            "results/lot-comparison.csv",
            "results/lot-refined.csv",
            "results/prospective-check.json",
            "results/prospective-system.csv",
            "results/wheel-joint.csv",
            "results/wheel-opening.csv",
            "bench/lot-template.csv",
            "electronics/revision-m.md",
            "results/recovery.csv",
            "results/servo-corners.csv",
            "results/validation-check.json",
            "results/buffered-check.json",
            "results/wheel-access.csv",
            "renders/wheel-assembly.mp4",
            "web/wheel-chapters.json",
            "fabrication/hub/assembly.md",
            "fabrication/hub/assembly-parts.csv",
            "fabrication/hub/Wheel-N-FL-RR.step",
            "fabrication/hub/Wheel-N-FR-RL.step",
            "fabrication/hub/registered-parts.csv",
            "fabrication/hub/registered.md",
            "results/wheel-drivers.csv",
            "results/wheel-video.csv",
            "results/wheel-paths.csv",
            "results/keyed-check.json",
            "results/keyed-joint-probes.csv",
            "results/meter-corners.csv",
            "results/meter-refined.csv",
            "electronics/revision-n.md",
            "fabrication/monitor/N01-monitor.step",
            "fabrication/monitor/N01-support.step",
            "electronics/monitor/Monitor.kicad_pcb",
            "electronics/monitor/Monitor.kicad_sch",
            "exports/Monitor.pdf",
            "exports/cam/monitor/Monitor.drl",
            "fabrication/hub/Wheel-L-FL-RR.step",
            "fabrication/hub/Wheel-L-FR-RL.step",
            "electronics/revision-l.md",
            "results/servo-output.csv",
            "fabrication/preload/D063_Short_cup.step",
            "renders/spring.png",
            "renders/seated.png",
            "results/preload.json",
            "results/pulse-impacts.csv",
            "results/spring-excitation.csv",
            "results/firmware-seated.json",
            "src/axial.h",
            "retainer_inspect.py",
            "renders/retainer.png",
            "fabrication/retainer.svg",
            "fabrication/retainer.md",
            "fabrication/parts/D055_Axle_sleeve.step",
            "fabrication/parts/D056_Axle_drawbar.step",
            "fabrication/parts/D057_Axle_cap.step",
            "fabrication/parts/D058_TT_shaft.step",
            "results/retention.json",
            "results/retained-system.csv",
            "results/retained-dimensions.csv",
            "results/retainer-trace.csv",
            "results/axle-stops.json",
            "results/rotor.json",
            "results/drive.json",
            "results/drive-joint.csv",
            "results/wheel.json",
            "results/wheel-paired.csv",
            "results/traction.json",
            "renders/interface.png",
            "fabrication/wheel.md",
            "results/pickup.json",
            "results/pickup-broad.csv",
            "results/pickup-narrow.csv",
            "results/pickup-joint.csv",
            "results/pickup-screen.csv",
            "results/gauge.json",
            "bench/axle-template.csv",
            "axle_inspect.py",
            "fabrication/gauge.svg",
            "fabrication/parts/D054_Axle_gauge.step",
            "results/axle-motion.csv",
            "fabrication/axle.svg",
            "renders/encoder.png",
            "renders/gauge.png",
            "renders/hero.png",
            "renders/power.png",
            "renders/cooling.png",
            "fabrication/ACM-01.FCStd",
            "fabrication/acm-bores.csv",
            "exports/acm-fasteners.csv",
            "exports/M4x25_PH2.step",
            "exports/M4_nut.step",
            "exports/M2_nut.step",
            "exports/M2x12.step",
            "exports/M3_nut.step",
            "results/cooling.json",
            "results/acm-fit.csv",
            "fabrication/acm.svg",
            "sourcing/cbm-curve.csv",
            "results/motor-wide.csv",
            "exports/converter-fasteners.csv",
            "electronics/power-pins.csv",
            "results/insert-fit.json",
            "exports/Friction_washer.step",
            "exports/Support_shoe_left.step",
            "exports/Support_shoe_right.step",
            "src/main.cpp",
            "web/lab.js",
        ]:
            assert BASE.name + "/" + n in z.namelist(), n
    print(archive, len(items), "files", archive.stat().st_size, "bytes")


def feedback_trials():
    for trial in ("rf_limits","rf_return","rf_holdout","rf_motion","radio_cadence"):
        call(PY,trial+".py")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "action",
        choices=[
            "install",
            "lab",
            "prepare",
            "freecad",
            "render",
            "electronics",
            "firmware",
            "camera",
            "test",
            "rebuild",
            "compact",
            "compact-display",
            "feedback",
            "pack",
        ],
        default="lab",
        nargs="?",
    )
    parser.add_argument("--no-browser", action="store_true")
    q = parser.parse_args()
    if q.action == "feedback":
        feedback_trials()
        return call(PY,"-m","unittest","-v","test_feedback","test_ap")
    if q.action == "install":
        return install()
    if q.action == "pack":
        return pack()
    if not PY.is_file():
        sys.exit("Run python project.py install first.")
    if q.action == "compact-display":
        return compact_display()
    if q.action == "lab":
        if not (EXPORT / "assembly.bin").is_file():
            prepare()
        call(PY, "lab.py", *(["--no-browser"] if q.no_browser else []))
    if q.action in ("prepare", "rebuild"):
        prepare()
    if q.action in ("freecad", "rebuild"):
        freecad()
    if q.action in ("render", "rebuild"):
        render()
    if q.action in ("electronics", "rebuild"):
        call(PY, "pcb.py")
        electronics()
    if q.action == "camera":
        firmware("camera_b14")
        call(PY,"video_study.py")
        return call(PY,"-m","unittest","-v","test_video")
    if q.action in ("firmware", "rebuild"):
        firmware()
    if q.action == "rebuild":
        call(PY, "sweep.py")
        call(PY, "sweep.py", "--holdout")
        call(PY, "sweep.py", "--burst")
        call(PY, "mission.py")
        call(PY, "grasp.py")
        call(PY, "acceptance.py")
        call(PY, "regulated.py")
        call(PY, "regulated.py", "--axle")
        call(PY, "pickup.py", "--mission")
        call(PY, "wheel_trials.py", "--compare", "--mission")
        call(PY, "fork_fit.py", "--mission")
        call(PY, "retention_study.py", "--mission", "--refine")
        call(PY,"spring_trials.py","--pilot","--sensitivity","--mission","--impact")
        call(PY,"transition_study.py")
        call(PY,"spring_trials.py","--final")
        call(PY,"preload.py","--trace","--refine")
        call(PY,"buffered.py","buffered","validation")
        call(PY,"seat_response.py","buffered","validation")
        call(PY,"validation.py","buffered","validation","--refine")
        call(PY,"lot_study.py","--pilot")
        call(PY,"buffered.py","matched","screened","prospective")
        call(PY,"seat_response.py","matched","screened","prospective")
        call(PY,"validation.py","matched","screened","prospective","--lot-refine")
        call(PY,"n_pilot.py")
        call(PY,"fit_station.py")
        for tag in ("rerun","independent","registered","reserve","keyed"):
            call(PY,"buffered.py",tag)
            call(PY,"seat_response.py",tag)
            call(PY,"validation.py",tag)
        call(PY,"validation.py","--n-refine")
        call(PY,"seat_damping.py")
        call(PY,"journal_loads.py")
        for flags in ([],["--slide"],["--bearing"],["--thick"],["--drive"],["--stress"],["--refine"]):
            call(PY,"journal_drag.py",*flags)
        variants=("o-match","o-trial","o-drag")
        for script in ("buffered.py","seat_response.py","rolling_heat.py"):
            call(PY,script,*variants)
        call(PY,"validation.py",*variants,"--o-refine")
        call(PY,"recovery_study.py")
        call(PY,"recovery_study.py","--memory")
        call(PY,"recovery_study.py","--quiet")
        call(PY,"window_install.py")
        call(PY,"window_fit.py")
        call(PY,"window_trials.py")
        call(PY,"verified_trials.py")
        call(PY,"window_install.py","--bleed")
        call(PY,"window_fit.py","--bleed")
        call(PY,"verified_trials.py","--bleed")
        call(PY,"window_install.py","--drain")
        call(PY,"window_fit.py","--drain")
        call(PY,"verified_trials.py","--drain")
        call(PY,"series_fit.py")
        call(PY,"verified_trials.py","--series")
        call(PY,"series_pack.py","--refine")
        call(PY,"window_install.py","--loop")
        call(PY,"loop_fit.py")
        call(PY,"window_fit.py","--loop")
        call(PY,"verified_trials.py","--loop")
        call(PY,"window_install.py","--edge")
        call(PY,"window_fit.py","--edge")
        call(PY,"verified_trials.py","--edge")
        call(PY,"edge_payload.py")
        call(PY,"foot_cad.py")
        call(PY,"mounted_fea.py")
        call(PY,"balance_study.py")
        for case in ("stock","all","replay","mobile","tuned","final","balanced","check"):
            call(PY,"foot_trials.py",case)
        call(PY,"saddle_cad.py")
        call(PY,"saddle_station.py")
        call(PY,"saddle_fea.py")
        call(PY,"saddle_trials.py")
        call(PY,"saddle_load.py")
        call(PY,"saddle_recheck.py")
        for name in ("guard_cad","guard_fea","guard_trials","current_bom","current_assembly"):
            call(PY, name+".py")
        call(PY, "release_check.py")
    if q.action in ("compact","rebuild"):
        if q.action=="compact":
            call(PY,"monitor_board.py")
            call("docker","run","--rm","--network","none","--mount",
                 f"type=bind,source={BASE},target=/work","titan-v2-tools:local","sh","toolchain/monitor.sh")
        call(PY,"deck.py")
        call(PY,"deck_board.py")
        call("docker","run","--rm","--network","none","--mount",
             f"type=bind,source={BASE},target=/work","titan-v2-tools:local","sh","toolchain/deck.sh")
        call(PY,"ag_board.py")
        call("docker","run","--rm","--network","none","--mount",
             f"type=bind,source={BASE},target=/work","titan-v2-tools:local","sh","toolchain/ag.sh")
        call(PY,"ak_board.py")
        call("docker","run","--rm","--network","none","--mount",
             f"type=bind,source={BASE},target=/work","titan-v2-tools:local","sh","toolchain/ak.sh")
        for part in ("compact_source","compact_controls","motor_cradle","cradle_setter","cradle_fork","cradle_check","cradle_access","cradle_sequence","cradle_register","cradle_fea","imu_mount","bridge_card","compact_parts","ak_cad","pan_cad","compact_wires","host_form","compact_rims","compact_cap","compact_core","compact_bearing_view","compact_roller_verify","compact_clearance","compact_post_fea","compact_rim_fit","compact_root_sections","compact_model","compact_demo",
                     "pan_fit","pan_vision","pan_fea","pan_pickup","ak_fit","ak_loops","compact_fit","coax_fit","xh_fit","compact_fea","deck_flex","compact_assembly","compact_wheel","compact_core_fit","compact_explosion","wire_solids","compact_report","cradle_card","ag_heat","ag_links","ag_study","au_fit","au_study","au_direct"):
            if part=="wire_solids":call(PY,"wire_solids.py","--all")
            else:call(PY,part+".py")
        call(PY,"guard_trials.py","compact")
        call(PY,"compact_mount.py")
        call(PY,"compact_plane.py")
        call(PY,"compact_paths.py")
        call(PY,"host_study.py")
        call(PY,"probe_study.py")
        call(PY,"imu_fit.py")
        call(PY,"imu_trials.py")
        call(PY,"bridge_fit.py")
        call(PY,"bridge_trials.py")
        call(PY,"timing_study.py")
        call(PY,"rtc_study.py")
        call(PY,"rtc_scope.py","--spice")
        call(PY,"pulse_scope.py","--spice")
        call(PY,"as_copper.py")
        call(PY,"guard_trials.py","live")
        call(PY,"compact_power.py","--report")
        call(PY,"video_study.py")
        call(PY,"guard_trials.py","ag")
        call(PY,"ag_power.py","--report")
        call(PY,"monitor_load.py")
        call(PY,"aj_transient.py")
        call(PY,"aj_scope.py","--spice")
        call(PY,"ak_step.py")
        call(PY,"ak_scope.py","--spice")
        feedback_trials()
        call(PY,"sonar_trials.py")
        call(PY,"sonar_study.py")
        compact_display()
        call(PY,"-m","unittest","-v","test_compact","test_aw","test_ax","test_ay","test_az","test_ba","test_bb","test_bc","test_bd","test_compact_wheels","test_imu","test_xh","test_at","test_sonar","test_coax","test_compact_power","test_ag","test_aj","test_ak","test_feedback","test_ap")
    if q.action in ("test", "rebuild"):
        verify()


if __name__ == "__main__":
    main()
