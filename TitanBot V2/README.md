# TitanBot V2 engineering lab

**Compact V2 · [4195 engineering build](compact4195/README.md)** · [Design baseline](compact4195/baseline/README.md) · [Report (PDF)](compact4195/baseline/output/pdf/Compact-4195-baseline.pdf)

[Service connections](compact4195/connections.csv) · [Hardware](compact4195/studio/buy.csv) · [Custom parts](compact4195/studio/make.csv) · [Validation](compact4195/checks) · [First-article record](compact4195/first-article.csv)

The 4195 build has two feedback channels per wheel, detachable modules and a separate PCB release. Use its build lists and firmware together. The [local studio](http://127.0.0.1:8790/) now serves the [4195 release](compact4195/Studio.md). It uses the same installed assemblies in the gallery, live simulator, drive replay and PCB inspector. Run `python lab.py` in this folder. The 4195 build is awaiting physical qualification.

## Archived 3777 engineering notes

The following sections record earlier experiments, figures and UI instructions. Use the 4195 links above for the current model and build lists.

**Compact V2 · Wheel assemblies and drive demo · 31 December 2026 · Unbuilt**

[Studio](http://127.0.0.1:8790/) · [Wheel assemblies](http://127.0.0.1:8790/#wheel-assembled) · [Drive demo](http://127.0.0.1:8790/#drive-demo) · [Live drive](http://127.0.0.1:8790/#live-drive) · [Complete STEP](fabrication/compact/TitanBot-AF.zip) · [Build and service notes](fabrication/compact/README.md) · [Buy](fabrication/compact/buy.csv) · [Make](fabrication/compact/make.csv) · [Wiring](fabrication/compact/harness.csv) · [KiCad](electronics/deck/Deck.kicad_pro)

[PCB](http://127.0.0.1:8790/#view-deck) opens the AF01 deck. The board selector covers 18 designs at 22 installed positions. Try the [logic buck](http://127.0.0.1:8790/#view-deck?board=AGL), [servo buck](http://127.0.0.1:8790/#view-deck?board=AGS), [motor buck](http://127.0.0.1:8790/#view-deck?board=B56) or [servo controller](http://127.0.0.1:8790/#view-deck?board=AA01). Use **Spread** or the slider, select **Copper only**, or click a layer to isolate it. The [Studio close-ups](http://127.0.0.1:8790/#compact-studio?board=AGS) follow the same selection.

Nine custom designs use the fabrication plots. Nine purchased designs show reconstructed external features. Their internal routing and stack thicknesses are unverified. The inspector opens vias through the masks to expose drill positions. The installed buck models include the specified thermal via fills. The fabrication files remain unchanged. The [N01 current monitor](http://127.0.0.1:8790/#view-deck?board=N01) uses 70 µm finished copper on both sides. Its peak-load panel compares both foil options. See the [board inventory and evidence](fabrication/compact/Boards.md#n01-current-path) for the hot-resistance budget and hardware checks.

[Assembly](http://127.0.0.1:8790/#view-built) has **Full build**, **PCB top** and **PCB bottom** camera positions. All three leave the chassis assembled. The drive demo moves that same assembly. The interactive views and Blender read the same drilled PCB contours and high-resolution wheel meshes. Spreading or hiding layers in the inspector leaves the installed stack seated. Studio includes a close-up of each board. Isolated views hide surrounding hardware.

After updating the board and its CAM outputs, rerun `python monitor_load.py` if the monitor or power model changed, then run `python project.py compact-display` in the V2 environment with Blender 5.x installed. It rebuilds the meshes from the KiCad tracks, pads, filled zones and stack, checks the Excellon drill file and Gerber job, and reads the masks and legends from the plotted Gerbers. It also rebuilds the daughterboards from the CAM jobs and installed components, checks the deck envelope and pad schedule, places the wheel parts, renders the gallery and runs the geometry checks. Regenerate the chassis and wheel exports first if their physical design has changed. The full `compact` build runs this step automatically.

Restart the viewer after a rebuild. It checks the source, mesh, placement, render script and image hashes before serving the gallery. With the lab running, `node bench/compact_display.cjs` checks shared geometry and board placement through tab changes and drive playback. `node bench/compact_pcb.cjs` checks the AF01 inspector. `node bench/compact_cards.cjs` checks all 18 sliders, Studio portraits, and shared geometry at all 22 installations.

The local viewer serves Compact V2 only. The [wheel review](fabrication/compact/Wheels.md) covers the integrated roller supports, both handed pairs, section measurements and animated installation. Older design studies below are archived engineering history.

[Compact V2 → Studio](http://127.0.0.1:8790/#compact-studio) opens 19 full-resolution renders. Select a view and choose **Trace in 3D** to inspect the matching lead. In [Wiring](http://127.0.0.1:8790/#compact-wiring), choose any of 72 leads and switch between **A**, **Full route** and **B**. The [144-end schedule](fabrication/compact/terminations.csv) records each mating sequence in the installed STEP. Choose **Closest jacket** to see the nearest other wire and their [surface separation](results/ba-spacing.csv). The [clearance ledger](results/ba-solids.csv) covers full wire jackets. See [test scope and first-article checks](fabrication/compact/README.md#installed-wire-inspection) before making a harness.

[Inspect the five servo leads](http://127.0.0.1:8790/#host-leads) shows where the pan harness and front-right motor cradle obstruct soldering. Select the pin, assembly stage and tool width. Compare the prior and fitted wire under **Heat if AA2.2 fails open**. [Gauge, cut list, studies and installation order](fabrication/compact/Host.md).

[Compare servo returns](http://127.0.0.1:8790/#servo-returns) shows why a continuity beep can hide a broken wire. Opening AA2.2 sends the full modeled peak return through the 22 AWG AA1.1 lead. Verify the two paths separately before joining the boards. The [73-path worksheet](results/bc-worksheet.csv) separates the coax centre and shield. [Inspection sequence and simulated faults](bench/Harness.md).

[Servo input](http://127.0.0.1:8790/#servo-input) shows the formed pair entering the loose terminal block, both screws turning and the deck seating. Try **Bridge first** to see the interference. See [the lead gauge, assembly sequence and limits](fabrication/compact/PowerEntry.md).

![Compact upper deck and printed switch guard](renders/compactAF.png)

[Clock loss](http://127.0.0.1:8790/#clock-loss) compares two settings for an optional slow-clock watchdog. The revised controller released its requests on time in all 9,500 paired stall tests. Stopping both clocks or holding both pins active through reset defeats it. **Keep actuator power isolated.** The [reset study](bench/Reset.md) includes simulated receiver voltages, failure cases and measurements needed before use. No firmware was uploaded.

[Control timing](http://127.0.0.1:8790/#control-timing) opens at **Freeze after update**. A hardware pulse now expires on the existing S3 controller even if the task and its interrupt stop. Compare the three firmware builds, then select **Receiver volts** for the [Z02 circuit and recovery study](bench/Pulse.md). If the MCPWM clock also stops, enable can remain high. Keep actuator power isolated during initial tests. [Earlier software timing study](bench/Timing.md).

[Motor drivers](http://127.0.0.1:8790/#motor-drivers) traces all 32 positions on the two Pololu #2130 carriers. Choose **Motor mount → Trace driver output** to follow a specific wheel. [Fit B34 on each carrier](fabrication/compact/Drivers.md) and **leave X36 and X41 empty** on the deck. Compare polling and interrupt response with the simulated fault slider. Motor and servo inhibition still needs hardware validation.

[Motion sensors](http://127.0.0.1:8790/#motion-sensors) shows the four links to a Pololu #2862, the one-piece spacer and both ends of the M2 fastener. Use **Layers** for a dry fit and compare eight simulated inputs on the packet display. [AF01 AV is required](fabrication/compact/Motion.md). Earlier X53 contacts are incompatible. [Firmware](src/motion.h) uses these readings for diagnostics only.

[Cooler](http://127.0.0.1:8790/#cooler) shows the guarded 5 V heat sink. Lift the tray section to see the two screw heads. [Heat](http://127.0.0.1:8790/#heat) compares the fitted build, weak or detached bonds and the previous bare boards. The [AU installation and test report](electronics/ag/Cooler.md) covers the assembly and cases that still exceed 125 °C. Try **First minute** to inspect the 4.27 s energy stop. In **Full run** compare leaving logic at 1.54 A with dropping to 0.944 A. A stop can leave the regulator hot. The [thermal and assembly study](electronics/ag/Heat.md) includes conditions that exceed the operating screen.

[Identify the motor holes](http://127.0.0.1:8790/#motor-holes). Each 3777 uses the two holes through the full gearbox. The small tab beyond the shaft stays free. [Play alignment](http://127.0.0.1:8790/#motor-center) to see the optional AH06 fork center the locating boss. Choose **Stuck** to see when to stop. **Check the printed fork** uses measured widths and their uncertainty to estimate play and the angle where a screw could catch. Compare **Test fork play** with **At slot edge** at the same screw position. [Print and check one bench tool for all four corners](fabrication/compact/Cradle.md#using-the-optional-centering-fork).

[Inspect the deck connectors](http://127.0.0.1:8790/#connectors) to trace each of 29 terminals or watch a plug withdraw. **Rear pockets** shows the clearance added for the rear motor pins. Check [pin order, housing access and solder height](fabrication/compact/Connectors.md) before fitting the carrier.

[Front sonar](http://127.0.0.1:8790/#sonar) compares the two receivers at marker 01. Select a pulse fault, scrub the approach or choose **Try in Drive → Jaws checked → Run sonar**. The guarded receiver passed [36 of 36 simulated approaches](results/ar-stop.csv). Extreme timing noise still caused nuisance stops and missed faults in [separate trials](bench/Sonar.md). The compiled S3 firmware has not been run on a board.

Open [Antenna](http://127.0.0.1:8790/#antenna) to inspect the U.FL connection on the 1U controller. Change cable length, lift the supported plug or check a tool against the shield. The [fit notes](fabrication/compact/Antenna.md) explain the [41 lengths](results/aq-length.csv) and [147 lift positions](results/aq-lift.csv). Verify the sleeve first. It ends only 0.05 mm before the modeled bend.

The [pan camera](http://127.0.0.1:8790/#pan) now looks 22.5° down. Enlarge the inset and vary jaw closure, lens field and focus. At the assumed 62° horizontal field, the centered camera sees both unloaded pads and the center of forward marker 01. A narrower lens can crop the scene. Verify the actual board before printing a batch.

In **Drive**, choose **Jaws checked → 50 g pickup**. Watch the tray withdraw and the two loaded fingers follow the independent simulated joints. The exercise ends with a radio timeout. Reset to repeat. For manual control, arm after the jaw check and use the pan and jaw sliders. The unloaded view follows simulated PWM. For a separate screen, use **Camera → Video link** to try the [B14 video viewer and link-loss tests](bench/Video.md). The [camera firmware](src/b14/main.cpp) compiled for the AI-Thinker ESP32-CAM. The local lab supplies synthetic frames. Physical streaming and RF coexistence remain untested.

![Camera view of the simulated 50 g token](renders/pickupAN.png)

[Camera fit and assembly](fabrication/compact/Camera.md) · [Carrier STL](fabrication/compact/AM01.stl) · [Spline gauge](fabrication/compact/AM03.stl) · [289-position sweep](results/am-sweep.csv) · [Field of view](results/am-view.csv)

![Camera and lens in the new carrier](renders/cameraAM.png)

Open **Compact V2 → Motor mount** to seat a 3777 gearbox in a printed AH01 cradle, run both cross-bolts through the factory holes and check the shim. Select any corner. [Check a loose cradle](http://127.0.0.1:8790/#loose-cradle) identifies an unmarked print from its overhang and flared slot. **Show key** turns the camera toward the locating boss. **Sight bores** shines light through the seated motor. Use **Try a bind** to see how a small tilt can stop both screws. Choose **Side slip** to see a screw catch the far printed wall even with the motor seated squarely. Choose **Second binds** to isolate a spacing error. A red upper hole means the second screw would catch while the lower one still clears. **Check both tips** shows both screws through the gearbox before the nuts go on. **Clear nut seats** shows how far to pull them back while keeping the holes aligned. **Tool access** shows the handle clearing the bench edge. All four wheel assemblies retain their original geometry. The AF deck keeps the rear extension at 21 mm and reduces the harness to 3.51 m including service loops.

**Start roof nut** and **Start foot nut** show the optional AH05 printed holder in its two orientations. Match the holes in the grip to the cradle grade and withdraw the tool after one turn. The [motor kit](fabrication/compact/Motor-kit.zip) contains the centering fork, two nut holders, print blanks and a five-page assembly guide with individual tray cards. The [fit study](fabrication/compact/Cradle.md#holding-the-nut-during-the-first-turn) includes misaligned and undersized cases.

| Front left · [Identify the two mounting holes](http://127.0.0.1:8790/#motor-holes) | Front right · [Withdraw the centering fork](http://127.0.0.1:8790/#motor-center) |
| --- | --- |
| ![The full-width pair and the unused end tab on a 3777 gearbox](renders/holesAH.png) | ![Both screws in before lifting out AH06, with a section through the 4 mm boss](renders/centerAH.png) |

[Motor assembly and individual STLs](fabrication/compact/Cradle.md) · [A4 bench sheet](fabrication/compact/Motor-fit.pdf) · [Insertion and driver checks](results/ah-fit.csv) · [Assembly order](results/ah-sequence.csv) · [Resin stress study](results/ah-fea.csv)

![Front left motor and keyed printed cradle](renders/cradleAH.png)

**Servo tap** shows the [AK cable boards](electronics/ak/README.md) on the compact build. **Servo scope** compares the [AJ deck](electronics/ag/AJ.md) alone and with one 22 µF bypass at each servo. With the routed wire model, 108 of 864 host-only cases leave the 4.8–5.5 V window. All 6,912 fitted cases stay inside. These are assumed electrical corners. The actual servo response, connector and joint durability, thermal performance and shutdown timing require measurements.

The live **Drive** simulation uses two [AG01 power boards](electronics/ag/README.md) and the routed deck and harness. [Motion results](results/ag.json) · [Peak loads](results/ag-dc.csv) · [Transient comparisons](results/ak-edges.csv). Motor fits, regulator cooling, transient response and actual loaded alignment remain open. The paired study retains the earlier [AF drive](fabrication/compact/Drive.md) as a baseline.

### Compact radio and stopping distance

**Radio → Camera traffic** compares the current [compact return schedule](bench/CompactRadio.md) with the earlier pilot. At 8 m with the modeled 1 Mbps camera, ten seconds of continuous control improved from 314 to 400 of 400 fresh trials. At 15 m with timing jitter and video off, 294 of 400 succeeded. Use the matching [pilot](pilot.py) with the [new S3 build](results/firmware-compact.json). The range and the physical build remain unverified.

Open **Compact V2 → Drive → Jaws checked → Test a 120 ms delay**. **Radio → Stopping** compares the same forward, lateral and turning commands at ten queue delays. In the 120 ms case the old receiver accepted six queued drive packets. The compact target accepted none after transmission ended. Modeled forward travel fell from 89.8 to 37.2 mm. **Radio → Pilot timing** includes a neutral arm and acknowledgements. In 500 new 5 m schedules at 10% busy intervals the AL pilot held control for ten seconds 474 times. At 15 m clear it managed 114 of 500. These are synthetic radio conditions. No field range or probability of physical success has been established.

[Radio experiment and wire protocol](bench/Feedback.md) · [Stop matrix](results/al-stop.csv) · [Pilot trials](results/al-holdout.csv) · [Compact firmware build](results/firmware-compact.json)

## AE rear switch guard and installed example


[Live lab](http://127.0.0.1:8790/) · [AE STEP, zipped](fabrication/current/TitanBot-AE.zip) · [Design and tests](fabrication/current/README.md) · [Buy](fabrication/current/buy.csv) · [Make](fabrication/current/make.csv) · [Wire schedule](fabrication/current/wires.csv)

![AE guard fitted between the decks of the O chassis](renders/guardAE.png)

The [one-piece guard](fabrication/guard/README.md) has two full-height posts, four M3 screws and braced side walls. In the **Rear switches** view, compare the previous and current designs under load or replay a supported withdrawal followed by gravity. The [15 N corner comparison](results/ae-fea.csv) predicts 0.026 mm peak movement, down from 0.953 mm with the previous mount. The switch fit and deck spacing still need physical checks. Select **AE guard + AD wheels** for the earlier catalog and drive example.

## O bearing drive baseline

[Open the engineering lab](http://127.0.0.1:8790/) · [Complete STEP](fabrication/integrated/Titan-V2-O.step) · [Harness STEP](fabrication/harness/Harness-K.step) · [Installed parts and verification](fabrication/integrated/README.md) · [Buy](fabrication/integrated/buy.csv) · [Make](fabrication/integrated/make.csv)

![Front right wheel with recessed screw axles, twin bearings per roller and a keyed white face](renders/wheelO.png)

**Wheel section** · [See where the gold D062 ring seats](renders/D062-section.png). In **Wheel assembly**, click **Show gold ring** to pause step 10 or **Ring section** to inspect the two contact faces. The spring compresses the silicone along the axle. The hex carries drive torque.

**AD · Motor mounts and wheel loading · 30 December 2026.** The three short sideways runs on AC passed with [height-matched motor mounts](fabrication/saddle/README.md). The same 320 simulated builds went from 317 to 320 successful missions. [A second set of 320](results/ad-new.csv) passed at both modeled assembly tolerances. One stressed build had no interval with all four loads above 0.25 N. A [second height check](fabrication/saddle/README.md#rechecking-after-tightening) recovered 737–738 ms of contact in that case, though reseating made some other builds worse. Check [physical load sharing](bench/README.md#ad-wheel-loads) before relying on the design.

In **Digital twin → Motor mounts**, enter the four loaded heights to select parts and slide **Separate** to inspect the screws and support faces. Select **3.3 V · AD levelled wheels** to see the live example and **Logic → AD · Wheel loads** for [paired force traces](renders/AD-loads.jpg). Use the [mounted G4 STEP](fabrication/saddle/Mount.step) and [AD kit](fabrication/saddle/kit.csv) with the AC changes. The O downloads above retain the baseline build.

**AC · Rear switches and AB gripper · 30 December 2026.** Open **Digital twin → Rear switches** to see the two rocker switches locked into a [bolted carrier](fabrication/rear/README.md). **Release carrier** replays an unplugged, unbolted assembly tipping onto the bench under gravity. **Refit** restores the mount. The live lab includes its mass and contact surfaces. The original O downloads above predate the carrier. Use the [rear kit](fabrication/rear/kit.csv) and [STEP](fabrication/rear/Rear.step) with them.

Choose **3.3 V · AC mounted switches + AB jaws** for the adjusted drive and [tapered fingers](fabrication/jaw/README.md). In **Logic → AB · Grip test**, compare 19 drops against zero across 640 matched simulated interruptions. Adding the carrier initially cost 23 missions. Revised drive settings passed all 704 planned missions and 317 of 320 further [tolerance trials](results/ab-check.csv). Three strafes fell short. [Physical tests](bench/README.md#ac-carrier-and-ab-fingers) remain outstanding.

**AA · Paired jaws · 30 December 2026.** Select **3.3 V · AA paired jaws** and open **Servo PCB**. Under **Logic**, compare **AA · Jaw pulses** and **AA · Power loss**. The [AA01 board](electronics/edge/README.md) uses a shared timing edge to update both jaws. In 32 interrupted release simulations, mixed pairs fell from 32 on Z to zero. All 704 intended missions passed. **Abrupt power loss can still drop a load.** Six of 144 longer residual torque cases dropped the simulated 50 g token. See the [cutoff study](results/aa-payload.csv), [kit changes](fabrication/edge/kit.csv) and [physical checks](bench/README.md#aa01-paired-jaws). AA remains unbuilt and optional. O remains the default.

**Z · Drive cutoff · 30 December 2026.** Select **3.3 V · Z drive return** in the digital twin. In **Servo PCB → Deck fit**, trace W087 and W118. Under **Logic**, inspect **Z · Drive cutoff** and **Z · Return voltage**. This [optional revision](electronics/loop/README.md) replaces X01 and the permit board on Y. All 27 simulated trips rejected a restart. With the AC carrier mass, coasting after the fault reached 27.99 mm or 14.88° in separate trials. All 704 intended missions passed. 32 interrupted writes still delivered a mixed jaw pair. **Unbuilt.** See the [bench checks](bench/README.md#z-drive-return) and [kit changes](fabrication/loop/kit.csv). O remains the default.

**Y · 3S battery bay · 30 December 2026.** In **Digital twin → Motor rail**, select **3.3 V · Y 3S pack** and open **3S bay**. Use **Inside pack** to inspect reserved space and **Withdraw** to slide the pack and unplug the connector. Under **Logic** see **Y · Pack** and **Y · Trip time**. The [3S proposal](fabrication/series/README.md) keeps X01 and the 4.5 A limit. With simultaneous 3 A servo and 2.30 A traction demand, 432/432 simulated 300 ms tests stayed armed. The separate sustained case tripped the energy limit after 4.34 s. All 704 intended short motion trials passed with the revised turn control. **Unbuilt and incompatible with 2S charging equipment.** O remains the default.

**X · Monitored servo discharge · 30 December 2026.** In **Digital twin → Motor rail**, select **3.3 V · X contact trip**. Open **Servo PCB** to inspect the mounted board. In **Logic**, compare **X · Cutoff**, **Decay**, **Load**, **Hot start** and **Heat**. The [design record](electronics/drain/README.md) shows how three normally closed discharge paths and a fault latch protect the servo rail. With two paths unavailable, the model reaches 0.5 V in 156.44 ms at 7 mA backfeed. All 704 intended simulated runs passed. The separate 3 A servo stress at full drive tripped 336 of 432 cases. The controller lacks a physical fault return and can keep driving after a servo trip. **Unbuilt.** Use the [fixture plan](bench/README.md#x01-contact-monitor) before making any claims about physical performance. O remains the default.

**W · Servo board · 30 December 2026.** In **Digital twin → Motor rail**, select **3.3 V · W discharge**. Open **Servo PCB** for the new board, mounted fit and downloads. In **Logic**, compare **W · Inrush**, **W · Decay**, **W · Load** and the interactive **W · Heat** map. The [redesign](electronics/bleed/README.md) covers a 470 µF load with a 564 µF challenge. The slow one-open case reaches 0.5 V in 165.35 ms. A second open path fails the 180 ms screen. The resistor bank adds up to 0.439 W in the model. All 704 intended trajectories passed on 320 reused modeled units. All 96 injected failures ended inhibited. **Unbuilt and unqualified.** The default O drive remains unchanged.

**V · 30 December 2026.** In **Digital twin → Motor rail**, select **3.3 V · V verified PWM** to drive the proposed U01 board in simulation. Run the **50 g payload trial** or interrupt a write under **Fault injection**. Compare the last jaw pulse in **Logic → V · Interrupted write**. The [V study](electronics/window/verified.md) covers interrupted I²C transfers, hardware timer expiry, power decay and all 800 trajectories, including 96 deliberately failed missions. No physical evidence yet.

**U servo shutdown study · 30 December 2026.** Under **Logic → U · Frame gate** compare two ways to stop a servo pulse. **U · Power off** shows how load capacitance changes discharge time. Choose **Digital twin → Servo PCB** to inspect the [four-layer board](electronics/window/Window.kicad_pcb). Click **Underside** for the supports or **Deck fit** to inspect the [replacement for B08](fabrication/window/README.md) with the harness. The [U study](electronics/window/README.md) retains the failures at the old converter setting. Its new 5.04–5.08 V selection range needs a physical check. Both encoder settings passed on the same 320 modeled builds under the revised assumptions. The O assembly and default live drive still use B08. No U hardware trials. Keep the actuators disconnected.

**S jaw recovery and T shutdown timing · 30 December 2026.** Under **Digital twin → Motor rail**, choose **3.3 V · S jaw recovery**. Click **Jaws checked**, then **Run 50 g payload trial**. After the timeout clear the radio fault, arm at neutral and explicitly release. **Logic → S · Recovery** compares the same token through rearm. All 320 simulated builds passed with clean pulse termination. **Logic → S · Last pulse** shows why this result is conditional. When one servo accepted a shortened pulse for 100 ms, 25 of 32 loads dropped early. The [T timing experiment](electronics/recovery/README.md) still has a failure case. Keep actuators disconnected pending [physical verification](bench/README.md#s-and-t-jaw-recovery).

**R power and temperature checks · 30 December 2026.** Try **Digital twin → Motor rail → 3.3 V · R power watch** with **Q/R/S · Both probes lift after 4 s**. Compare Q on the same fixture. Under **Power & cooling**, open **R · Dual loss**, **Heat pulse**, **Load trials** or **Deck finish**. The [R study](electronics/response/README.md) uses the Q hardware. R stopped all 160 adverse runs before the simulated surface exceeded 67 °C. It completed 141 of 160 normal runs. A proposed black anodized deck raised that count to 150 in the model. The O drawings and finish remain unchanged. Keep traction disconnected pending [physical verification](bench/README.md#r-power-and-contact-checks).

**Q paired temperature probes · 30 December 2026.** In **Digital twin → Motor rail**, select **3.3 V · Q paired probes**, then open **Sensor PCB** or **Electronics**. In **Power & cooling → Q · Paired probes**, watch a loose probe trigger a stop. The [Q design](electronics/paired/README.md) adds ten thermistors, a [dual ADC board](exports/Paired.pdf) and two ceramic inserts to the O chassis. The inserts raised uninterrupted completions from 219 to 607 on the same 640 simulated stress cases. When both probes lost contact and cooling was poor, 108 of 640 simulations exceeded 67 °C. Keep traction power disconnected. See the [test plan](bench/README.md#q-paired-probe-transfer-check) and [installed overlay](fabrication/paired/Q01-sensors.step).

**P thermal prototype · 30 December 2026.** Select **Digital twin → Motor rail → 3.3 V · P local probes** to try five independent readings on the O chassis. Trace the added conductors under **Electronics → P · Temperature leads**. **Power & cooling** includes the temperature and ADC traces. The [P design and test results](electronics/thermal/README.md) cover a [replacement board](exports/Thermal.pdf), [installed STEP overlay](fabrication/thermal/P01-sensors.step) and [kit BOM](fabrication/thermal/bom.csv). The O files remain the base design. In stress tests with a loose right driver probe, 331 of 640 simulated builds exceeded 67 °C before the controller could protect them. Verify the [physical attachment](bench/README.md#p-five-probe-transfer-check) before considering powered use.

**Cooling remains a release blocker.** The [O feedback study](electronics/cooling-o.md) includes 1,080 simulated faults and controls. A blocked inlet can leave the blower at full speed. With a probe seeing only 25% of the temperature rise, the modeled hot spot reached **84.3 °C**. Strong coupling can cause early shutdown. Use **Power & cooling → O · Sensor lag** to inspect both cases.

In **Wheel assembly → Show gold ring**, the gold [D062 silicone cushion](fabrication/preload/D062_Cushion.step) sits on the hex between the sleeve shoulder and wheel hub. The spring preloads the ring to absorb axial shocks. The hex transmits torque. Check the [specified stiffness](fabrication/integrated/make.csv) on the assembled joint.

The default live model has all four bearing wheels, 36 screw axles and 72 bearings. [320 additional simulated builds](results/o-trial-system.csv) passed the short motion and original scheduled checks under both assumed bearing drag levels after frame inspection and spring cup selection. The same 320 builds were reused for [higher drag](results/o-drag-system.csv) and for cup development. Five required replacement frames and nineteen used a second hinge pair. The smallest stop reserve in the [refined replays](results/o-refined.csv) was **0.103 mm**. The earlier cooling schedule without the rise cutoff required up to **42.4 minutes paused** for 20 minutes active on these builds. No physical builds have been qualified.

[Watch the wheel assembly](renders/rolling-assembly.mp4) · [Build sequence, CAD and tests](fabrication/rolling/README.md) · [Bearing section](renders/bearingO.png) · [Motion comparison](results/journal-comparison.csv)

The two rim halves interlock. A cross driver advances each rim screw through 13 turns. A hex driver seats each removable screw axle in five turns. The O prototype adds two shielded bearings per roller. The [original N result](results/keyed-system.csv) omits load-dependent sliding friction. Replaying with assumed sliding friction reduced loaded mission passes to **225/320**. The revised bearing wheel and metered drive reached **320/320** at both tested drag levels. The smallest margin across 80 finer replays was 0.574 mm of sideways travel. The roller fit, seat pressure and physical reliability remain open.

In the lab, choose **Wheel assembly** to switch films, **Studio → Bearing roller** for the section or **Structure → Roller drag** to compare the same builds. Use **Wheel** to inspect the fitted wheels, **Test results** for both load cases and **Oscilloscope → O · Loaded rails** for simulated measurements. Keep each matched rim pair together. Use the gauge for its revision before fitting rollers.

**Earlier revision N · plain journals**

[Open the lab](http://127.0.0.1:8790/) · [Watch the plain-journal assembly](renders/wheel-assembly.mp4) · [Assembly steps and collision evidence](fabrication/hub/registered.md) · [Power, controls and test report](electronics/revision-n.md)

Select **N registered** to repeat the earlier study. Use **Wheel** to orbit the front right assembly and **Monitor** to isolate the six current-monitor leads. **Studio → Rim joint** and **Plain roller** show the [cutaways](fabrication/hub/registered.md#read-the-sections). **Electronics** shows the complete loom. Earlier supply settings load their own geometry and purchase lists.

[Integrated build and limits](fabrication/registered/README.md) · [N assembly STEP](fabrication/registered/Titan-V2-N.step) · [K harness STEP](fabrication/harness/Harness-K.step) · [Purchases](fabrication/registered/buy.csv) · [Custom parts](fabrication/registered/make.csv) · [Model references](fabrication/registered/coverage.csv)

![Registered front right wheel and recessed screw axles](renders/wheelN.png)

The [N wheel](fabrication/hub/registered.md) has a keyed annular register, five cross screws and nine removable screw axles. The film shows every tool turn. [Both wheel hands](results/wheel-paths.csv) cleared the nominal assembly paths. [320 of 320 simulated builds](results/keyed-system.csv) passed with frame inspection under the original friction model. [One low-damping case](results/keyed-damping.csv) lifted with stiffer cushions. All passed at the sampled 44, 45 and 46 N/mm. **Zero physical builds have been qualified.**

[The corrected ground reference](electronics/revision-n.md) invalidates the previous 7.4 V peak admission. N reaches the 200 ms cutoff in all 144 peak simulations at 7.6 V open circuit. The battery, monitor and actuator assembly remain on hold for bench tests.

### Revision M baseline

[Revision M](electronics/revision-m.md) adds measured fork sorting and a shorter turn transition. It passed [all 320 L replay cases](results/screened-system.csv) and [319 of 320 new builds](results/prospective-system.csv). One new build fell 1.84 mm short on strafe. This is simulation evidence only. The [sectioned wheel](renders/retainer.png) now shows integral threaded posts. Check [joint continuity and the opening-load study](fabrication/hub/assembly.md#the-joint-through-the-screw-line) before machining.

### Revision L baseline

The redesigned wheel, gripper fitting process and cooling controls recovered [all eleven previous failures](results/recovery.csv). The [same 320 simulated builds](results/buffered-system.csv) passed. A [separate 320 builds](results/validation-system.csv) passed 316 times (98.75%). Four independent cases missed encoder contrast, clearance or motion limits. **Zero physical builds have been qualified.** The real-world 90% target remains open.

| In the lab | What to inspect |
|---|---|
| Wheel assembly | Fourteen chapters, step and frame controls, left and right path checks, access tools and actual CAD models. [Manufacturing records](fabrication/hub/registered-parts.csv) |
| Digital twin → Electronics | Follow each of 123 leads and the coax. The [K harness](fabrication/harness/Harness-K.step) retains 0.409 mm wire separation and at least 0.444 mm sampled clearance after allowance on the L chassis. |
| Power & cooling → N · Peak demand | [432 simulated cases](results/meter-corners.csv). The N monitor inhibits 96/144 at 7.4 V. At 7.6 V the worst modeled servo headroom is 0.714 V. |
| Test results → N | [Keyed wheel](results/keyed-check.json), [inspection](results/keyed-registration.csv) and [damping comparison](results/keyed-damping.csv). |
| Test results → M | New builds, both historical replays and the [comparison register](results/lot-comparison.csv). The longest cooling pause total reached 27 min 33 s in the new group. |
| Test results → L | Compare matched and validation runs. Each includes 20 minutes of work. Cooling can add up to 19 min 15 s. [Low-damping replays](results/buffered-refined.csv) include both guide cups. |

[Earlier assembly STEP](fabrication/preload/Titan-V2-I.step) · [Purchase list](fabrication/preload/buy.csv) · [Mechanical list](fabrication/preload/make.csv) · [Wheel parts](fabrication/hub/make.csv) · [Terminal schedule](electronics/circuit.csv) · [KiCad](electronics/Titan.kicad_pro) · [Physical qualification](bench/README.md)

The [nominal assembly](fabrication/preload/coverage.csv) contains 751 CAD instances in 217 groups. The filename keeps the original spring-platform identifier for compatibility. For N, substitute the [registered wheel parts](fabrication/hub/registered.md) and [new monitor](electronics/revision-n.md) for the earlier parts in the reference chassis. D063 replaces D059 on short springs. Confirm the custom B22 pack, screw retention, roller rotation, measured stiffness, hot cable clearances and regulator transients before any powered trial.

![TitanBot V2 with the compliant wheel assembly](renders/seated.png)

### Revision K archive

[Baseline power and wire study](electronics/revision-k.md) · [Baseline mission results](results/pulse-system.csv) · [Shoulder loads](results/pulse-impacts.csv)

The previous high-drain configuration passed 309 of 320 simulated builds. The earlier archived studies below retain their original assumptions. Shared drawings, models and worksheets are regenerated for the current design.

### Revision H archive

[Free-play assembly](exports/Titan-V2.step) · [Free-play purchase list](sourcing/buy.csv) · [Free-play shop list](fabrication/make.csv)

**306 of 320 simulated builds passed (95.63%)** in the free-play comparison after the insert change. Zero physical builds have been qualified. The 90% real-world target remains open. **Hold for rotor and hub inspection, bearing loads and impact testing.** A stiff joint could exceed the proposed proof load.

[Axle section](renders/retainer.png) · [A3 machining drawing](fabrication/retainer.svg) · [Geometry and assumptions](fabrication/retainer.md) · [Individual results](results/retained-system.csv) · [Inspection record](bench/retainer-template.csv) · [Bench procedure](bench/README.md#retained-axles)

Revision H replaces the loose wheel adapters with keyed sleeves, four through-drawbars, caps and locking nuts. This requires a supported bore through each **removed** output rotor. The supplier model omits the interior gear detail. Reject the design if the through path or structural wheel face is absent. The fitted 3.3 V controller, 36 independently rolling treads, selected forks, finished cooling parts and at most one spare washer pair carry forward. The two new experiments are paired within the same 320 sets of parts.

- A common nut position met the complete dimensional screen for **14/320** builds. Adjusting each end individually met it for **320/320**, conditional on the specified measurement and setting errors. Only adjusted assemblies ran missions.
- Depth selection used the fifth sensor on 115 builds. It improved [optical checks](results/retained-selection.csv) through 30 µA from 311 to 320. All missed the separate 50 µA voltage stress.

The [combined screen](results/retention.json) includes two loaded beam profiles, four-channel optical margins, 20 minutes of modeled cooling, end play and a provisional 20 N axial limit. Three chassis fits and two washer fits failed. Two strafes fell short of 75 mm and six builds missed the thermal reserve. Peak solver push was 15.03 N and peak pull was 11.33 N. On nine replays a finer step reduced the peak pull to 8.51 N. The [separate impact estimate](results/axle-impact.csv) reaches 53.58 N with a stiff joint. This uncertainty and the [shaft stress study](results/rotor.json) are outside the pass count.

### Earlier cohorts

The [selected G group](results/sorted-joint.csv) passed 303/320 (92.14% lower bound). The [first G group](results/drive-joint.csv) with four unselected forks passed 292/320 (88.20% lower bound). The [matched comparison](results/fork-selection.csv) isolates depth selection within each sensor cohort. The overall groups have different seeds, so the change in total passes cannot establish the effect of an individual design change. See [wheel and coupler study](fabrication/wheel.md), [component evidence](sourcing/README.md) and [physical gates](sourcing/inspection.csv).

**Revision F passed 305 of 320 simulated builds (95.31%).** Each build ran two loaded missions with different optical beam widths, finished cooling parts and at most one spare washer pair. Four encoders had to meet the specified margins across five modeled lighting conditions through 30 µA of stray detector current. Eleven builds missed mechanical clearance, three missed thermal reserve and one missed signal contrast. The one-sided 95% lower bound of **92.87%** describes this model population. At 50 µA all 320 missed the voltage margin. **Zero physical builds have been qualified.** The requested 90% real-world target remains open.

[Revision F study](electronics/encoder/README.md#revision-f-comparison) · [Individual results](results/pickup-joint.csv) · [Light sensitivity](results/encoder-light.csv) · [Gauge drawing](fabrication/gauge.svg) · [Dry fit](renders/gauge.png) · [First-article worksheet](bench/axle-template.csv) · [Measurement procedure](bench/README.md#mechanical-check-before-power)

[Encoder close-up](renders/encoder.png) · [A3 axle detail](fabrication/axle.svg) · [Schematic](exports/Encoder.pdf) · [Scope samples](results/encoder-scope.csv) · [Optical checks](results/pickup-screen.csv)

**In the previous cohort, 314 of 320 simulated builds passed the cooling and motion screen** when the cooling module’s bores and mating features were finished to ±0.08 mm. As-printed tolerances passed 55. The [paired comparison](fabrication/ACM-01.md#manufacturing-comparison-on-the-motion-cohort) adds a 20-minute thermal case with a 5 °C reserve to each saved motion trial. Three more builds failed that reserve. The one-sided 95% lower bound is 96.33% within this model. The requested process capability needs a supplier and first-article check.

**317 of 320 passed the original motion and fitting trial** with the [fitted 3.3 V motor supply](electronics/motor-supply.md), hot bridge, wiring loss, wide release and at most one spare washer pair during fitting. The one-sided 95% lower bound was 97.59% under these assumptions. With the first pair alone, 299 passed and the bound was 90.69%. Two chassis fits failed and one build rejected both washer pairs. **Zero physical units have been tested.** Real-world success above 90% has not been demonstrated. Review the [physical release gates](sourcing/inspection.csv) before ordering parts or energizing hardware.

[Supplier BOM](sourcing/buy.csv) · [Evidence and dimensions](sourcing/README.md) · [Fabrication package](fabrication/README.md) · [A3 deck drawing](fabrication/decks.svg) · [Fitted 3.3 V results](results/motor-wide.csv) · [Power carrier drawing](fabrication/power.svg) · [2S comparison](results/acceptance.csv)

![TitanBot V2 CAD studio render](renders/hero.png)

The [control deck](renders/board.png), [converter close-up](renders/power.png), [blower and BLE mount](renders/cooling.png) and [drive detail](renders/drive.png) are rendered from the same assembly. Use **Parts & fabrication** in the lab to search by part number, material or supplier and download individual design files. The [reconciliation](sourcing/coverage.csv) links 739 CAD instances in 214 groups to 70 purchase lines, 64 mechanical records including a shared axle gauge, two zero-quantity guide references and shim alternatives, and three PCB designs. Purchase lines include external harness and fixture items. Hardware provenance ranges from original supplier STEP data to provisional envelopes.

## Use the lab

On the prepared Windows workspace, launch from this folder with `python project.py lab`. If it is already running, follow the link above. The server binds to loopback only and controls a simulated robot. It never connects to a physical radio.

1. Open **Digital twin → Studio** for still images. Choose **Assembly** to orbit or **Arena → Run sequence** to exercise the controller. The robot drives forward, strafes, rotates and loses its radio signal. Wait for the brake to release, then reset. The lab opens on **3.3 V · I spring**. Switch to **3.3 V · H gap** for the archived comparison. Select **Original release**, reset and choose **Wide release** to compare the same 50 g token on specimen 127034. Changing the rail resets the arena. Use **Oscilloscope → Motor voltage** and **Test results → 3.3 V holdout** to review the comparison.
2. **Arm** grants one browser manual control. Hold W/S for forward/reverse, A/D for strafe and Q/E to turn. Use the pan and grip sliders. Esc stops. A second browser may stop the sim. Changing study tabs, closing the driving window or missing the client heartbeat ends control.
3. Try **Fault injection**. For a stall, hold a drive command. For the 10 cm obstacle, request forward motion. Clear the fault and arm again. Compare **Blower off** and **Inlet 88% blocked** while watching Blower and Outlet. The latter keeps rotating. The short simulation pauses at rest. In **Power & cooling** compare the operating points and discharge limits. Open **Test results → Cooling fit** to see how each fabrication route affects the same 320 trials. In **Oscilloscope** inspect **Fan tach** and **Tach rise**.
4. Inspect **Electronics** with the tool deck removed, **Exploded**, **Camera** and **M3 thread**. Drag to orbit and scroll to zoom. The camera view is synthetic. The presentation turntable stays centered while Arena tracks world position.
5. Choose **Run 50 g payload trial** to see the jaws close on a free body, the support withdraw, and the link fail. Check the final vertical shift and reset.
6. In the engineering tabs, move the probe or focus the plot and use arrow keys. **Data** downloads the corresponding study. Plots replay reproducible analyses. The bottom telemetry strip shows the current live simulation independently. See **Test results** for the fit and loaded campaigns.

7. Choose **Studio → Encoder** for the axle assembly. Select **FL encoder open** in fault injection, then **Run sequence**. Watch FL stay at zero as the other counters advance, followed by the stall trip. Reset before the next run. See **Carrier PCB → Axle encoder**, **Oscilloscope → Encoder** and **Oscilloscope → Stray light**. Try **Encoder light · 30 µA** and **Encoder light · 80 µA** on separate runs. Inspect **Test results → Optical margin** for the paired missions and **Studio → Gauge** for the temporary tool.

8. Open **Studio → Socket** to see the removed coupling. Compare **Test results → Wheel play** and **Roller contact**. Hover the shaft counters during motion for the four relative angles. **Optical margin** now shows the depth-selected group. **Unsorted forks** shows the earlier G trials. The release comparison on specimen 127034 uses the archived drivetrain. Normal arena and payload runs use the selected drive.

9. **Studio → H section** shows D055–58 in place. **Test results → H axial fit** compares the nut settings. **H stop force** shows signed wheel reactions and **Structure → Axle stress** sweeps shaft angle. The counter tooltip includes peak pull. In **Parts & fabrication → Custom** search for D055 and open **Retainer** for the drawing. The custom tab includes three PCB designs alongside the mechanical schedule.

10. **Studio → Spring** shows the revised hardware cut open. Compare **Test results → Spring fit**, **Impact** and **Resolution**. In **Parts & fabrication → Custom** use D059 or D060 to inspect the cup and bar. The motor rail selector changes the catalog, assembly STEP and full-build image. Earlier close-ups remain available for reference.

## Scope and provenance

There was no separately enumerated TitanBot wishlist in the workspace. The design uses the [pinned TitanBot BOM](https://github.com/TrueNorthMech/TitanBot/blob/811f1314258d096d35ee0950c2469369b3753ab2/Docs/BOM.md), [lesson and CAD audit](https://github.com/smccolm/Robotics/blob/main/docs/titanbot.md), upstream issues and [project roadmap](https://github.com/TrueNorthMech/.github/blob/cb6db8851628671acdbe26c82aed9630712f53ed/profile/README.md). The name V2 here identifies this proposal. The published v2.4 assembly and v2.5 parts are different designs.

| Source | Implemented in this folder | Remaining physical work |
|---|---|---|
| [Cooling and BLE mount, issue 1](https://github.com/TrueNorthMech/TitanBot/issues/1) | [Native FreeCAD](fabrication/ACM-01.FCStd), integral guides, retained 25 mm slide, 15 mm BLE bend, 5015 scroll, pressure curve and tach model | Measure the blower outlet, fit the cassette, check airflow and noise |
| [Power matrix, issue 2](https://github.com/TrueNorthMech/TitanBot/issues/2) | Protected 2S pack envelope, slide-out sled, shunt, power distribution, mismatch and protection models | Confirm pack revision, validate protection and measure sag |
| [Arduino integration, issue 3](https://github.com/TrueNorthMech/TitanBot/issues/3) | [Alternate Uno and shield stack](exports/Uno-stack.step), threaded inserts, pilot coupon, harness schedule and EMI checks | Verify clone geometry, inserts, crimp samples and magnetic interference |
| [Controller migration, issue 4](https://github.com/TrueNorthMech/TitanBot/issues/4) | ESP32-S3 N16R8 firmware, two external DRV8833s, external PCA9685, two routed single-sided boards for control and actuator gating, KiCad libraries, Gerbers and isolation check | Fabricate a coupon, validate external interfaces, populate and test |
| [Forward deck lesson](https://www.youtube.com/watch?v=sdpmSdS1Ohg&t=11s) | Panning camera, [isolated camera firmware and viewer](bench/Video.md), mirrored two-servo gripper, finger FEA, animated controls and loaded mission | Check camera and servo interfaces, calibrate endpoints, verify grasp and video transport |
| Roadmap ideas from SparkBot | Stiffer paired aluminium decks and tool-free side battery access, adapted to TitanBot | Check stiffness, wear and service time on the prototype |

This is a new 264 mm open frame that preserves the 60 mm wheel concept with axle centres at X ±60.4 and Y ±62 mm. Original shell compatibility is unverified. The rear, control and tool modules remain exposed for inspection. Physical assembly, recording tutorials, publishing, cell welding and firmware upload have not been performed.

## What the tests found

| Check | Earlier design or stress case | Revised result and evidence |
|---|---|---|
| [Drilling sensitivity](results/drilling.csv) | At 80 µm per-axis position deviation, 3.6 mm holes fit 9,508 of 12,000 builds | 3.8 mm holes fit 11,988. At 120 µm only 6,664 fit. Measure the process before ordering. |
| [Plate and finger FEA](results/fea.json) | At equal 3 mm mesh spacing, 1.5 mm deck peak deflection 35.64 µm | 3 mm deck gave 5.25 µm on the same mesh. Final 1.5 mm mesh gives 6.53 µm and 2.90 MPa. Jaw tip 0.670 mm at 6 N. |
| [Power transient](results/spice.json) | 22 µF, 110 mΩ harness, minimum 6.385 V | 940 µF, 42 mΩ harness, minimum 6.997 V. Modeled shutdown tail below 1.1 mA after 5.3 ms. |
| [Logic](results/logic.json) | 397 ns I²C rise exceeds the 400 kHz fast-mode budget | 100 kHz bus. Twelve fault cases pass. Radio watchdog trips 160 ms after last valid command. |
| [Earlier one-way radio](results/rf.csv) | Enclosed antenna loses the link in every modeled 10 s trial at 15 m | External antenna times out in 4.29% at 15 m and 33% at 20 m. Restrict first trials to 5 m. |
| [Discharge](results/power.json) | Under assumed duty at 31 °C, weaker cell hits pack protection at 64.6 min | Nominal first cutoff at 87.6 min. Blocked blower hits 72 °C at 22.7 min. A 4.2 A servo overload trips the input-current screen at 91 s. The servo rail falls to 3.207 V. |
| [KiCad](results/drc.txt) and [ERC](results/erc.txt) | Initial symbols and footprint references needed local libraries | Zero errors, warnings or unconnected pads. Cross-check matches 82 assigned pads on 27 nets. [Cutter screen](results/isolation.json) includes 114 holes. |
| [Permit board](electronics/permit/README.md) | The proposed driver module biases the sleep input high when detached. | Added two driver-end resistors and a four-gate circuit. All 8 logic cases passed. [Open-wire model](results/permit-corners.csv) peaks at 0.335 V. [KiCad routing](results/permit-drc.txt) and [schematic](results/permit-erc.txt) agree on 32 assigned pins across 10 nets. |
| [Permit isolation](results/permit-routing.csv) | 0.485 mm gap cleared the nominal cutter check but only 8,182 of 12,000 tolerance cases | Rerouted the ground return. Minimum spacing is now 0.640 mm. All 12,000 sampled cuts clear the 0.08 mm reserve on both boards. |
| [DevKit fit](results/devkit-fit.json) | Original controller outline offset 6.40 mm and male spacer missing | [All 44 holes](sourcing/devkit-drill.csv) register with the supplier drawing. Stack height 11.05 mm. Inspect contacts, module revision and USB reach. |
| [Wheel restraint](fabrication/retainer.md) | The original fit had no confirmed axial load path. | A through-bar and adjustable nut provide hard stops. Twenty-eight [axial and thread checks](results/axle-stops.csv) pass. Physical impact, bore feasibility and bearing loads remain open. |
| [Wheel and drive](fabrication/wheel.md) | An ideal coupling hid nearly 8° of possible free travel. With modeled clearance 57/64 passed the loaded sequence. | The 3.3 V controller permits more lateral duty. 63/64 passed at both contact resolutions. Two seeds exchanged outcomes. |
| [Spring seat](results/spring-clearance.json) | The 1 ms replay with free play reached 105.44 N net reaction at the stiff limit. | The preloaded joint reached 11.84 N net and 21.67 N internally at the shoulder. The static geometry check covers 747 instances. See the [model limits](fabrication/preload/README.md). |
| [H geometry](results/clearance.json) and [service](results/service.json) | Early axle, clamp, encoder and blower conflicts. Keeper could not exit downwards. | 739 instances, 739 checked, zero inter-assembly clashes in that screen. Three internal 815 model overlaps are reported separately. Two pin withdrawals, side egress, 49 tool poses and six exact M3 thread pairs checked. All eight M2 × 8 encoder screws, six M1.6 mounting pairs, four M1.6 drawbars, six cooling and slide screw pairs and the radio bulkhead enter the static assembly check. |
| [Cooling and cable fit](fabrication/ACM-01.md) | 4.5 mm tray bores accepted 10,919/12,000 sampled blower pairs. The original routing entered the wrong face of the antenna mount. | 5.2 mm accepted all sampled pairs. [Coax clearance](results/wire-fit.json) 0.55 mm in the mesh screen. Duct delivery drops from 2.19 to 0.84 CFM at 88% obstruction while the tach still reads 150 Hz. |

In **Carrier PCB** compare both boards and their cutter paths. In **Oscilloscope** inspect the interlock trace and open-wire edges. Opening the motor sleep wire alone leaves servo pulses enabled. A reconnected request can restore both outputs. Keep both actuator supply branches on a separate, manually reset disconnect. The gate study assumes stable rails and runs separately from the vehicle dynamics.

### Wheel feedback

Revision E allowed 30 µA of stray current to pull the collector below the switching point. Replacing the 47 kΩ resistor with 20 kΩ restored the high level, but a narrow or displaced aperture could still prevent a low. In [paired comparisons](results/pickup-comparison.csv), 200 of 320 builds passed with the resistor alone in both earlier cohorts. The larger aperture and a tip gauge raised those counts to 302 and 293. The new cohort above feeds the modeled pickups into the driving simulation. The 30 µA case is an engineering target. Its relation to illumination in a particular room is unknown.

### Control iterations

A final telemetry check also caught stale movement current after output inhibit and duplicate pan current in the payload calculation. The campaigns below use the corrected supply load. The [regression suite](results/regression.txt) checks that the idle draw returns to 0.48 A when the radio times out.

The first obstacle check was invalid because the V2 model had omitted the obstacle group used by sonar and contact classification. The corrected check exposed [49 contacts in 160 runs](results/failed-contact.json). A regression now deliberately recreates a collision with the previous controller and verifies the same seed clears it with the revised controller.

| Campaign | Passed | Design decision |
|---|---:|---|
| [Initial](results/initial.csv), seeds 100–147 | 28 / 48 | More wire resistance, antenna behind metal and coasting on changes |
| [Revised power and RF](results/coast.csv), same seeds | 40 / 48 | All 8 remaining failures include contact |
| [Revised control](results/candidate.csv), same seeds | 48 / 48 | 140 ms active braking on abrupt vector change, 250 ms on lost link or range trip |
| [New holdout](results/holdout.csv), seeds 23000–23159 | 160 / 160 | Independent constant-shadow runs with packet jitter |
| [Burst campaign](results/burst.csv), seeds 29000–29199 | 200 / 200 | 200 ms correlated shadowing during short drive trials |
| [Loaded mission](results/mission.csv), seeds 42000–42159 | 159 / 160 | 50 g token, 1–5 m link, fit sampling and servo load. Seed 42114 fails the build screen. |

The short drive gates are ≥100 mm forward, ≥75 mm strafe, ≥0.5 rad yaw, no obstacle contact, intentional timeout, ≤45 mm/s and ≤0.25 rad/s residual motion after 650 ms of radio loss, and ≤1.6 A modeled winding peak. [rig.py](rig.py) uses 1 ms MuJoCo steps, 10 ms native controller updates and 20 ms commands. It varies mass 1.45–1.95 kg, friction 0.62–0.98, charge 36–100%, resistance, back EMF, temperature and link conditions. A seven-ray front range guard covers forward requests only. It cannot protect reverse, sideways or overhead motion.

The [loaded validation](mission.py) draws a new build mask and plant parameters independently. It adds 50 g, varies a 14–18 mm token, calculates pad and finger compliance in series, limits force by derated servo torque, feeds estimated servo current back into supply sag and checks friction against sampled acceleration. The lowest holding ratio was 1.69, lowest servo rail 4.911 V, lowest pack bus 6.809 V. The model assumes a centered token initially positioned between the jaws and a functioning servo. There is no simulated pickup, dropping impact or vision tracking. Grip is required during travel only. A fault can release it.

The earlier [mission summary](results/mission.json) reports a **97.07% one-sided 95% exact lower bound within this sampled model**. The shorter drive sweeps use Wilson bounds. Neither method accounts for missing failure modes, correlated manufacturing errors, bad connectors, uncalibrated motor constants, unmodeled voltage spikes, heat flow or radio interference. Do not multiply campaign percentages or count simulations as physical evidence. The [real-unit ledger](bench/units.csv) starts empty.

### Contact, fitting and release

[grasp.py](grasp.py) adds two independent jaw axes and a free 50 g token in MuJoCo. A support retracts after 600 ms. Motion lasts 3 s and the radio stays off through 6.25 s. The controller cuts servo torque on timeout. A separate command trial checks actual downward travel after opening. The 14–18 mm token starts between the jaws. Floor pickup, vision and uncontrolled payloads are outside this study.

The centered analytical estimate missed a failure mode. On [unresisted hinges](results/grip-holdout.csv), all 160 tokens fell after shutdown despite meeting the motion gates. Adding two recessed drag washers held 160/160 in the [contact run](results/grip-final.csv). Increasing the release opening from nominal zero to −2.88° improved 147/160 earlier releases to [158/160](results/grip-release.csv) alongside the supplier-based drive revision. Both changes matter. The 24-case sensitivity study varies friction response and timestep. At the more compliant setting 23/24 passed. See [MuJoCo contact parameters](https://mujoco.readthedocs.io/en/3.3.7/modeling.html) and [trace data](results/grasp.json).

[Washer fitting](washer.py) samples friction, spring rate, axial play and insert thickness. At 0.025 mm shim increments, 11,330 of 12,000 pairs met the assumed torque and axial limits. The first [paired review](results/payload-joint.csv) passed 151/160. Its independent drag draw used the acceptance range. The subsequent [240-build run](acceptance.py) applies the actual calculated left and right drag to both tests. Its seeds 85000–85239 were separate from tuning. One optional replacement washer pair was allocated before motion to the 12 cases failing the first fit. No drive or release was retried.

| Fitting policy | Passed | One-sided exact 95% lower bound within this model |
|---|---:|---:|
| First pair only | 223 / 240 | 89.56% |
| One spare available | 235 / 240 | 95.67% |

The [raw cases](results/acceptance.csv) retain jams 85007 and 85121 and drops 85107, 85138 and 85160. The [summary](results/acceptance.json) describes simulated conditions only. Replacing a washer pair assumes an independent sample. A bad lot, inaccurate torque model or excessive shaft thrust can invalidate that assumption. The 20–30 mN·m drag model is sensitive to friction response. Measure breakaway, sliding drag, wear, release clearance and thrust with a catch fixture. Never rely on this mechanism to retain a load over people.

### Lower motor voltage

The [separate motor supply study](electronics/motor-supply.md) compares fast and slow decay on the same 240 builds. Both slow-decay cases passed 238 missions. In the simulated hard cutoff, the 5 V option reached −6.38 V at the motor terminals and the 3.3 V option reached −4.55 V. I selected the lower rail for a [new 320-build trial](results/motor-holdout.json). The [higher-resistance check](results/motor-hot.json) repeats those cases. The [new long-duration study](results/cooling.csv) includes a fitted motor buck and retains the [original 2S comparison](results/power.csv). The [combined screen](results/acm-fit.csv) reuses the saved motion results with new thermal and fit draws. Cable and rigid interference checks remain separate.

### Mounted power supply and release check

The [cassette study](electronics/cassette.md) adds B56 between the two logic and servo converters and includes the nominal harness in the twin. The first [wired cohort](results/motor-installed.json) passed 309/320. Contact traces showed a tilting token bridging both lower ledges during release. An extra 56 µs of opening offset phased in and back out increased [paired stationary releases](results/opening.csv) from 310 to 320 of the same 320 specimens. [Nominal and wide traces](results/opening-trace.csv) show the same specimen as the lab. The [fresh 320-build cohort](results/motor-wide.json) uses new seeds. A closed loop, guarded catch fixture and synchronized video, jaw encoders and rail measurements remain necessary to check the motion on hardware.

## Reproduce

Use Python 3.12, Node with npm, a 64-bit C++17 compiler (Visual Studio C++ Build Tools with vswhere on Windows, g++ on Linux) and WebGL 2. Keep the sibling Simulation folder with its dynamics.py and npm lock. From a clean checkout, run these commands in this folder.

```powershell
python project.py install
python project.py test
python project.py lab
```

The included lab assets support a fast launch. The installer creates a project-local environment and installs Three.js from the sibling lock if missing. The native simulator compiles the same [controller](src/control.h) used by the MCU. The optional [bench pilot](pilot.py) is isolated from the website. Its [trace inspector](capture.py) checks controller timestamps, sensor limits and missing samples offline. See the [recording procedure](bench/README.md).

| Command | Output |
|---|---|
| `python project.py prepare` | Regenerate CAD, individual STEP/STL parts, FEA, wiring, power studies and native library |
| `python project.py electronics` | Rebuild KiCad, ngspice and isolation outputs with the Docker toolchain |
| `python project.py freecad` | Generate the native [ACM assembly](fabrication/ACM-01.FCStd) in Docker after prepare. Compare all six shapes to shop STEP and test a parametric edit. |
| `python project.py render` | Rebuild the studio plates and wheel film after changing geometry or wiring. Requires Blender 5.x on PATH or the default Windows install. |
| `python project.py firmware` | Compile the PlatformIO targets including compact_3v3. No upload. |
| `python project.py feedback` | Replay delayed commands, radio timing and the paired stopping tests. |
| `python project.py test` | Recompute parity, logic, RF, tolerance and ledger summaries. Run the regression tests and JS syntax checks. |
| `python project.py rebuild` | Run all engineering stages, tuning, holdouts, integrated validation and tests |
| `python project.py pack` | Create a checksummed review ZIP in exports with sources, results and fabrication references |

Use a writable local checkout. The full build needs Blender 5.x, Docker, FFmpeg with libx264, an OpenGL-capable VTK runtime, and Segoe UI or DejaVu Sans and downloads packages on first use. The verification and FreeCAD containers run without networking. The reviewed build used KiCad CLI 9.0.2, ngspice 44.2, CadQuery 2.7, MuJoCo 3.3.7, scikit-fem 13.1, PlatformIO 6.2 and Espressif32 6.12. Registry snapshots and floating OS packages can change. Restart the lab after a firmware or physics change. Do not regenerate outputs during a bench session.
