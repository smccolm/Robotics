# N · Registered mecanum wheel

30 December 2026 · Custom replacement · All dimensions in millimetres · Unpowered prototype

[Front left and rear right STEP](Wheel-N-FL-RR.step) · [Front right and rear left STEP](Wheel-N-FR-RL.step) · [99-second assembly film](../../renders/wheel-assembly.mp4) · [Parts and checksums](registered-parts.csv)

**Follow-up** · With estimated load-dependent sliding friction, [225/320 loaded missions passed](../../results/journal-sliding.csv). The [O prototype](../rolling/README.md) retains the keyed interface and screw retention and adds shielded bearings. This film shows N. The [default integrated model and its film](../integrated/README.md) use O.

Each exchange wheel contains **26 solids**. An annular register centres the two rims. A single key prevents a 72° assembly error even though the five screws would line up. Every roller has one removable screw axle with a smooth journal and an internal hex at its accessible end. No adhesive cap is fitted. This is a proposed replacement for the L wheel. Do not mix halves or mirror a threaded solid.

## Read the sections

![Tangential section of the key above a separate section through one cross screw](../../renders/registerN.png)

**Top** · A tangential cut 16.90 mm from the wheel axis crosses the single key. The teal N01 tongue enters the blue N02 pocket. Clearance at the key end and flanks is intentional. **Bottom** · A separate radial cut passes through a cross screw. The narrow step above the screw is the register. The bosses meet at the split. The two cuts are spaced apart on the page and share the same axial datum.

![Longitudinal section of a screw axle through the roller](../../renders/journalN.png)

**Roller** · The blind seat is on the left. The smooth journal passes through the barrel. The right-hand thread ends at the shoulder, with the recessed hex accessible from outside. Both figures use inspection colours. [Section inputs](../../results/keyed-sections.json) identify the component STEP files.

## Parts for one robot

| Quantity | Part | Proposed process |
|---|---|---|
| 2 per hand | N01 inner · [FL/RR](N01-FL-RR.step) · [FR/RL](N01-FR-RL.step) | PA12 preform, finish machine register, blind seats and mating faces |
| 2 per hand | N02 outer · [FL/RR](N02-FL-RR.step) · [FR/RL](N02-FR-RL.step) | PA12 preform, finish matching rebate, tapped bosses and roller seats |
| 36 | [N03 screw axle](N03-axle.step) | Turn 17-4 PH H900 stock, grind Ø1.795 to 1.800, cut external thread and form hex |
| 36 | [L07 roller](L07-roller.step) | Mould TPU and finish the Ø2.04 bore |
| 20 | [L08 cross screw](L08-screw.step) | Custom turned stainless, M2 × 0.4, matching cross recess |
| 4 | [K01 face insert](K01-cap.step) | Finish the white PA12 mounting land |

Request process review from [PCBWay CNC](https://www.pcbway.com/rapid-prototyping/manufacture/?type=1). The STEP files define nominal finished geometry. Quote gauge access, thread runout, undercuts, shrinkage and post-machining separately. A supplier has yet to approve the small internal thread and the wall at the counterbore. Use the existing [axle hardware and cup selection](assembly.md) for the rotor mount. N01, N02 and N03 replace K03, L04, L05 and L06 in that schedule.

## Follow the film on a removed wheel

1. **3 s · Register the rims.** The highlighted N01 pilot projects 1.10 with a 0.12 lead chamfer. Its inside radius is 17.60. N02 has a 17.48 mating radius, 1.25 depth and a 3.20 pocket for the single 3.00 key at 36° from the first boss. Allow 0.12 radially, 0.10 per key flank and 0.15 at the pilot end. The five bosses bear at the original split. Support the faces on a jig and verify seating before fitting screws. The 0.10 radial screw clearance is tighter than the pilot clearance. Centre the pattern with gauges. Never use screw torque to force registration.
2. **7 s · Cross driver.** Start on the inboard face and use order 1, 3, 5, 2, 4. Bring each captive screw to thread entry, engage the cross bit, drive clockwise through 13 turns for 5.20 travel and pull the bit clear. The dark marks are on the rotating head and tool. The custom cruciform tip spans 2.24 with 0.36 blades. The film shows thread travel to first seating. It does not prescribe torque, a preload sequence or power-tool settings.
3. **36 s · Roller.** Insert radially. Hold centred with 0.20 end clearance at each side. The pin never crosses either blind seat during rim closure.
4. **39–46 s · Screw axle.** At 45° guide the Ø1.80 smooth section from the outboard end through the roller into the blind seat. The tip ends 0.34 short of the bottom. Engage a 1.30 AF hex in the 1.36 socket. Five right-hand turns at 0.45 pitch advance 2.25. The M2.5 thread occupies axial stations 14.55 to 16.80 from the roller centre. The Ø3.20 head bears in a Ø3.46 recess and ends 0.14 below the end plane. The roller turns on the journal. The shoulder bears on the ear, keeping the threads out of the roller bore. Reverse with the same tool for service. The [Wiha 42431](https://digicat.wiha.com/int/en/tools/screwdrivers/precision-screwdrivers/picofinish/hexagon-socket/picofinish-fine-screwdriver/42431) is a candidate for the drive size. The film uses a custom short tool envelope. Check the actual driver before use.
5. **46 s · Repeat** at 40° increments after extracting the driver. Check each roller independently for binding, float and runout. **78 s onward** fit the insert, shutter, drawbar, keyed sleeve, cushion, cap, spring, measured guide and fresh locknut. Use [the spring and axle gauges](../../bench/README.md#spring-loaded-axles).

## Registration, loads and fit

Before loading rollers, fixture both conditioned halves and finish the seats on the same axis. Keep each pair matched. The [register study](../../results/journal-register.csv) finds 0.040 of lateral shift or 0.10° of twist can admit the rim joint and obstruct every roller seat. Check each station with the [N04 mandrel](N04-mandrel.step), Ø1.820 with 33.55 from stop to tip. Constrain the tool to the tapped axis, check that it slides freely and independently inspect both threads and depth. The [54 nominal swept checks](../../results/journal-gauge.csv) across two wheel hands cleared. Four deliberate faults collided. Use the larger O06 only with [O bearing wheels](../rolling/README.md), including the [installed O build](../integrated/README.md).

[Loads](../../results/journal-loads.csv) come from the [MuJoCo post-constraint wrench](https://mujoco.readthedocs.io/en/stable/APIreference/APIfunctions.html#mj-rnepostconstraint) shifted to each of 36 roller centres. Resolve transverse loads and moments onto journal supports at −15.275 and +14.325. Carry axial load at the compressed end. The 640 original replays use two beam variants of the same 320 builds, with 24 additional time-step checks at six extrema. The 1 ms peak radial force was 28.07 N. Loads varied with step size, so the [report](../../results/journal-report.json) retains the largest value rather than treating impact as converged. The split-rim contribution reaches 13.23 N at one screw for the sampled pad stiffness ratios. The assumed 15 N retained load leaves only 1.77 N in this reduced model. This comparison cannot prescribe tightening torque.

The [3D steel journal solve](../../results/journal-fea.csv) uses equilibrated force and couple cases. At 16,000 linear hexahedra the force compliance differs from the shear-flexible beam by 0.083%. The Gauss-point stress misses the extreme fibre. The analytical screen combines separate maxima and uses the greater of the centre-load and shifted-load moment estimates. The resulting 511.39 MPa shank demand at Ø1.795 leaves a 2.29 proof ratio for the proposed H900 lot. [Two softer conditions](../../results/journal-material.csv) fell below the design target of 2. Require a material certificate for at least 1170 MPa proof. [Carpenter Custom 630](https://www.carpentertechnology.com/hubfs/7407324/Material%20Saftey%20Data%20Sheets/Custom%20630%20%2817-4%20PH%29.pdf) gives the elastic inputs. [Tennant](https://www.tennant-metall.de/de/gueten/14548-17-4ph) lists condition-dependent proof values. Neither figure qualifies the thread or the recessed head.

With free parallel translation of the barrel, estimated bow consumes up to 0.1055 of 0.120 radial clearance, leaving about 0.0145 for other effects. Projected pressure at the short entry seat reaches 22.22 MPa. Check local creep, runout, moisture, wear and shaft bending against measured limits. The reaction and strength estimates above use the original viscous model. See the [paired drag comparison](../rolling/README.md) for the revised assumptions.

## Alternative axle retention

The [L design](assembly.md) used a plug to close an inclined access hole. Only 1.15 remains beyond the old pin, including its end float. A separate 2.25-long threaded retainer would run into the pin by 1.10 before allowing any end clearance. N03 integrates the thread and journal so the wheel retains the full blind-end support.

For two nuts, the [Accu HNN-M1.6-A2](https://www.accu.co.uk/hexagon-nylon-locking-nuts/429108-HNN-M1-6-A2) used on the drawbar would need 72 more nuts per robot. The [rotating envelope](../../results/roller-options.csv) leaves about 0.36 to the tread cylinder for the steel portion, compared with 0.75 for N03. With two threads past the nut the width margin is 0.53 per side. Neither calculation covers tread compression. The nut option also needs two through holes, two bearing lands, controlled end float and room to counterhold. The [left](../../results/roller-nuts-FL-RR.csv) and [right](../../results/roller-nuts-FR-RL.csv) studies check a 5 mm OD socket. Even after removing a Ø3.22 cavity for the full tool length, the tool wall intersects both current support stems. Smaller tooling or relieved ears could change that result. The alternate axle itself has not been qualified.

## Evidence and release conditions

- [668 CAD comparisons](../../results/wheel-paths.csv) cover both hands. Continuous geometric envelopes cover barrel feed, journal insertion and tools. The moving threads use matched leads and selected solid intersections. Other stations repeat by symmetry. Ten deliberate faults include key misindexing, eccentricity, half-pitch error and incorrect bit orientation. [Existing rim screw, drawbar and socket checks](../../results/wheel-access.csv) complement these sweeps.
- [Driver timing](../../results/wheel-drivers.csv) uses the same poses as the film. Driver and fastener share the same unwrapped phase and axis while engaged. Check frame by frame or at quarter speed. The counter reads turns from first engagement. The model does not simulate tooth contact, elastic thread deformation, cam-out or tool retention.
- [Playback verification](../../wheel_video_check.py) decodes the finished MP4 and tracks the dark radial mark on the cross driver. The projected camera and handle centre define a search area. The angle comes from the pixels. [All five observed rotations](../../results/wheel-video.csv) are within 0.001 turn of 13, including a stationary frame on either side of the drive. This check is specific to the current camera and paint scheme.
- [Axle playback](../../results/wheel-axle-video.csv) tracks the witness on the first screw head in 80 of 94 frames. The hex bit hides it for up to three consecutive frames. For stations 2–9 the [decoder](../../wheel_axle_video.py) tracks the exposed end of the hex handle in all 52 frames per installation. The measured magnitudes range from 4.9982 to 5.00212 turns. The local sign is negative because the hex tool enters from the opposite side to the rim screws. These checks cannot establish bit engagement or delivered torque in hardware.
- [All 36 installed screw axles](../../results/keyed-installed.csv) match their corresponding wheel STEP datums. The right-hand mounts require a 180° journal reversal so the socket stays outside. [The integrated assembly](../registered/README.md) checks both the STEP geometry and the installed display mesh.
- [Joint probes](../../results/keyed-joint-probes.csv) check the integral posts and deliberately opened split. These verify local nominal continuity. The [opening calculation](../../results/wheel-opening.csv) still requires measured retained preload. The 0.02 radial journal clearance requires finishing and paired inspection after conditioning. Check both hands with a gauge and verify the actual tolerance stack, including angular error and eccentricity.
- [320 simulated builds](../../results/keyed-system.csv) use the new CAD inertia and the N controller. Five needed a replacement frame set. The [damping sweep](../../results/keyed-damping.csv) found one lifting axle shoulder at 5% damping with 50 and 55 N/mm cushions. Screen D062 for an effective 45 ± 1 N/mm under the actual preload, frequency and temperature. All three sampled stiffnesses in that band passed at 5%, 10% and 15% damping. Qualify stiffness and damping experimentally. This is a proposed selection range.
- Before powered use, test sacrificial tapped ears for cracking, strip torque, pull-out, loosening in both rotation directions, creep, repeated service and moisture effects. Test tool reaction, plug-free axle retention and joint preload after cycling. Inspect runout, dynamic balance, free rotation, actual floor clearance and the guard. No safe working torque, lifetime or field reliability has been established.

Reproduce with `wheel_register.py`, `wheel_paths.py`, `wheel_joint.py`, `wheel_film.py`, `wheel_video_check.py` and `wheel_axle_video.py` from the V2 environment. [Power and joint simulation protocol](../../electronics/revision-n.md).
