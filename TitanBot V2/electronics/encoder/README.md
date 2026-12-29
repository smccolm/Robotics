# TitanBot V2 · Axle encoder · F

Review date 29 December 2026. Two identical vertical boards, four independent single-channel sensors. **Prototype only. No physical acceptance data.** The 30 µA model screen improved. At 50 µA the collector fails the design margin. Keep encoder feedback off the list of independently qualified safety functions.

[Board](Encoder.kicad_pcb) · [Schematic](../../exports/Encoder.pdf) · [Gerbers and Excellon](../../exports/cam/encoder/) · [Axle detail drawing](../../fabrication/axle.svg) · [Screws](../../exports/axle-fasteners.csv) · [CAD close-up](../../renders/encoder.png) · [Parts](../../sourcing/buy.csv)

## What changed

The old sensor tip was at |X| 53.30. Its centre line was at 50.10, 10.30 from the shaft at 60.40. The disk stopped at radius 9.60. In the central-ray approximation the rotor never occulted the beam. The previous controller simulation inferred pulses by rounding shaft position and could never see this fault. A real fork has a finite optical field, so this calculation alone cannot establish the physical signal.

The [Everlight ITR9608-F drawing](https://www.everlighteurope.com/custom/files/datasheets/DRX-0000076.pdf) dated 2019-07-20, issue DRX-0000076 rev 7, pp 3–6 gives a 13 × 6 × 6.8 body, 5 ±0.2 gap, axis 3.2 ±0.2 behind the tip, 2.0 floor, 0.8 source and 0.5 detector windows. Minimum lead length is 6. Download checked against SHA-256 `4e85af4baa4214e351824a94ac0388fb3d8db1063001ab090434a53343f1e17c`. The drawing does not specify the radial intensity distribution. A visible opening is an unreliable proxy for the beam footprint.

The new tip is at 55.25. The 1.20 web has radius 9.25 and the fork floor is at radius 9.95. Native beam centre R8.35 gives 0.90 overlap. Mask centre R8.00 adds 0.35 inward offset. The outer edge of the clear aperture is 0.35 inside the nominal rim. The opposite edge is 0.43 beyond the root fillet. With 0.10 foils plus 0.05 adhesive, nominal minimum side clearance is 0.95. The R4 shoulder clears the foil edge by 0.83. Those are nominal values before runout or tolerances.

## First articles

1. Use the [deck hole table](../../fabrication/deck-holes.csv) and [individual parts](../../fabrication/parts/). CNC D009 and D051 from unfilled PEEK. Target ±0.05 hole positions and ±0.03 spacer thickness after conditioning. D009 has four blind M2 × 0.4 threads. Use a coupon to check the actual thread, thread relief, strength, preload and creep. The modeled helices have clearance for geometric checking. Verify M2 × 8 screw length under head, bearing diameter and actual engagement against [B65](https://www.aspenfasteners.com/m2-0-4-x-8mm-din-912-iso-4762-metric-hex-socket-head-cap-screws-a4-stainless-steel/).
2. Turn D010 from black acetal. Check opacity at 940 nm before machining. Mill twenty radial slots using a tool small enough for R0.27 internal corners. Inspect edge burrs. The DXF is a section 0.60 into the web. Use the STEP for the integral boss. The manufactured bore is a trial Ø5.47 double D with 3.68 across flats. The installed representation is 3.70. The 0.02 interference is speculative. Measure each 3777 shaft, test on a coupon, and verify press force, pull-off, cracking, creep and runout. Do not force the gear train or assume a thread in the smooth OEM bore.
3. Quote bare boards against the KiCad project and the **encoder** CAM directory only. Two-layer 1.60 FR4, 35 µm copper target, 0.20 minimum clearance and 0.50 copper-to-edge rule. No vias. The combined drill file includes two Ø2.60 non-plated mounts. Check drill plating, layer orientation, mask expansion, finished lead clearance and stencil apertures with the fabricator. [PCBWay capabilities](https://www.pcbway.com/capabilities.html) are a quoting reference. No fabricator has reviewed this design.
4. Install B66 before tall parts. Pin 1 is at the upper left from the component side. Fit 100 Ω R1/R3, [Yageo 20 kΩ](https://www.digikey.com/en/products/detail/yageo/MFR-12FTF52-20K/9133972) R2/R4 and C1 100 nF. Fit D051 behind Q1/Q2. Check actual anode on the square pad with a diode tester. The component view reflects the manufacturer's lead-side drawing vertically. Pins 1, 2, 3, 4 are A, K, collector, emitter. Check lead seating, body-to-board height, solder heat exposure and 0.65 nominal minimum lead projection. Do not solder over mask adhesive.
5. [Photo-etch](https://www.precisionmicro.com/chemical-etching/technical-guidelines/) eight D052 stainless foils. Specify a matte black treatment and verify transmission and reflection with the actual fork. Kiss cut sixteen D053 strips from [3M 467MP](https://www.3m.com/3M/en_XW/p/dc/v000195285/), nominal 0.05 excluding liner. Use two on the back of each foil, outside the optical path. The 5.92 × 5.50 × 0.10 blank has an opening 1.80 × 1.40, internal R0.12 and outside R0.08. The nominal etch tolerance of ±0.025 for this stock thickness supports asking for ±0.03 on the window. Check after finishing. Measure 3.17 ±0.08 to the window centre from the end you keep. Trim **only the opposite edge** for a total length of measured slot depth plus 0.32. Restore corner breaks. Use the [D054 drawing](../../fabrication/gauge.svg) for the 3.80 × 1.55 film strips and fork-tip setting. Check registration, cure, temperature, retention and obstruction. Do not let a loose conductive foil reach the wiring or rotor.
6. Attach D009 at each axle with two B65 from below the keel. Fit the board with two more B65 before installing the motors. Check the grip and thread depth from both faces. Use the [dry setup](../../renders/gauge.png) with the D054 lands against both tips, the two recesses touching four foil edges and the back against the round sides of both shafts. Record alignment. Lift the gauge 24, then withdraw both motors 24. Fit each disk with its boss toward the gearbox and its web starting 7.40 from the chassis midplane. Slide back, clamp and remeasure. Confirm the 0.70 nominal floor clearance through a full turn. Reject any interference. The simulated gauging process assumes a reduction in placement error that must be measured on hardware.
7. Solder four labelled B67 [30 AWG tails](https://www.adafruit.com/product/3164) per board using the [cut list](../cut-list.csv). The selected 0.8 OD fits a tighter bend than the previously drawn 24 AWG harness was allocated. [Alpha Wire 3050](https://www.alphawire.com/products/wire/hook-up-wire/premium/3050?popup=pdf) calls for 10 diameters, about 14 mm nominal. B67 bend radius 2.75 is a routing assumption. Verify minimum radius, clear the protected deck slots, dress the service loop, and verify strain relief and the common ground breakout at J2.22. Wire lengths include trim allowance. Route centre lines are provisional. Check the rest of the harness separately.

| J1 on encoder | Function | Front carrier pin | Rear carrier pin |
|---|---|---|---|
| 1 | A from Q1 | J2.16 FR | J2.17 RL |
| 2 | Common logic return | J2.22 | J2.22 |
| 3 | 3.3 V logic | J2.1 | J2.2 |
| 4 | B from Q2 | J2.15 FL | J2.18 RR |

The rear board turns 180° about Z. Every collector feeds a local non-inverting [TI SN74LVC2G17DBVR](https://www.ti.com/lit/ds/symlink/sn74lvc2g17.pdf), SCES381O, figure 4-1 and §5.5. At the specified 3 V test point VT+ spans 1.3–2.0 V and VT− spans 0.8–1.3 V. The study uses assumed 1.90 / 1.10 switching points and screens below 0.70 V and above 2.40 V over the selected rail range. These are design targets. Verify the actual thresholds, switching currents, voltage at the cable end and pull-down behavior. A broken lead can still pick up interference.

## Evidence and limits

[KiCad ERC](../../results/encoder-erc.txt) and [DRC](../../results/encoder-drc.txt) report no violations. The [independent check](../../optical_study.py) compares all 28 pads and eight nets in the exported schematic XML with the routed board and pin table. The closed switch in [ngspice](encoder.cir) represents a logic threshold. The source model approximates a 1.2 V LED at 20 mA. The 0.5 mA collector rating was measured by Everlight at VCE 5 V and IF 20 mA, and the 15 µs typical transition test used 1 kΩ. Scaling those to 3.3 V, a masked fork and 20 kΩ is an unverified approximation. The 80 pF collector and 150 pF cable estimates need measurement. At 180 rpm, [three successive rising edges](../../results/encoder-scope.csv) are 16.67 ms apart, with up to 65 µs timing difference from the faster geometric controller model in this case. The scope plot uses 50 µs samples. The comparison uses the denser solver output.

The [live model](../../optics.py) integrates threshold crossings between MuJoCo steps in either direction. A receiver detects light in a slot, then the next tooth raises the GPIO. Hysteresis matters at reversal. The controller receives the same unsigned count convention as the rising-edge interrupts in firmware. The nominal simulation counts 20 edges per turn. It cannot infer travel direction, wheel slip or true chassis velocity from these pulses alone. A 1 s forward request on the installed supply returned 20 counts per channel on F and 19 on G with the revised mass, contact and lost motion. The old central ray and the open front-left signal both tripped the controller at 390 ms. This is time to a simulated trip, not time to a standstill.

## Revision F comparison

Review on 29 December 2026 used the [Everlight drawing](https://www.everlighteurope.com/custom/files/datasheets/DRX-0000076.pdf), [TI electrical limits](https://www.ti.com/lit/ds/symlink/sn74lvc2g17.pdf), [Omron’s guidance on load selection](https://omronfs.omron.com/en_US/ecb/products/pdf/en-ph_technical.pdf) and [Yageo’s listed resistor](https://www.digikey.com/en/products/detail/yageo/MFR-12FTF52-20K/9133972). Omron describes the tradeoff. The numbers below belong to this design. Reduce the pull-up resistance and the same leakage current drops less voltage. The illuminated detector must then sink more current. Opening both windows helps preserve the low level.

The [paired screen](../../results/pickup-comparison.csv) checks eight resistances, three window widths and two previous groups. Each column uses identical builds for the three illustrated options. The original mission and cooling records are reused here. The old options receive the same residual location error and leakage test as F, so this comparison differs from the archived E test below.

| Design | 320 development cases | 320 earlier holdout cases |
|---|---:|---:|
| E, 47 kΩ, width 1.15, floor reference | 0 | 0 |
| 20 kΩ only | 200 | 200 |
| F, 20 kΩ, width 1.80, tip reference | 302 | 293 |

The [new screen](../../results/pickup.json) uses 320 separate builds starting at seed 260000 and optical stream 470003. The [broad](../../results/pickup-broad.csv) and [narrow](../../results/pickup-narrow.csv) missions receive four individual threshold pairs from the same build, under 30 µA stray current. Wheel feedback gates the controller’s stall detector. Trajectories can match exactly while all counters stay healthy. Both profiles reuse the same chassis, grasp and thermal draws. These are 320 paired comparisons, not 640 independent builds. One extra pair of washers is allowed. Seventeen builds used it. Both mission runs passed on all 320. With finished cooling parts, 317 passed the thermal screen.

[Per-channel worst cases for each build](../../results/pickup-screen.csv) check the clear field shared by two opposing foils. Each has an independent ±0.08 centre and ±0.03 width error. The two source distributions are uniform 0.8 and 3.6 mm wide. R0.12 corners leave a straight 1.16 mm height around the 0.5 mm strip at nominal vertical alignment. The screen does not model vertical misalignment or angled rays. It adds a radial excursion up to 0.10, a ±0.01 tool and relief error, ±1% on resistance, 3.15–3.45 V supply and 70–95% transmission. Thresholds are varied about 1.90 and 1.05 V by ±0.25 V for sensitivity. The ±5 µA adverse input term is a stress allowance inspired by the TI input-current test at the rails. It is not a specification at the intermediate collector voltages. The simulator uses independent bounded draws for four channels even though actual tool, rail and part-lot errors may correlate.

The [joint record](../../results/pickup-joint.csv) requires clearance above 0.10 mm, open voltage below 0.70 V and blocked above 2.40 V on all four channels. It combines darkness, both beam profiles at 0.1–5 µA, both at 30 µA and both mission and cooling results. All 11 clearance failures occurred at the fork floor. The [individual gap records](../../results/pickup-gaps.csv) give minima of 0.003805 at the floor, 0.365771 at the side and 0.613703 at the boss. See the [pre-power measurement procedure](../../bench/README.md#mechanical-check-before-power). There were three thermal failures and one contrast failure. **305/320 passed, 95.31%, one-sided exact 95% lower bound 92.87% conditional on the model.** The trials do not include every manufacturing, electrical or control failure. The 50 µA stress case is reported separately and fails the margin on all 320 builds.

| [ngspice comparison](../../results/encoder-light.csv) | Peak collector | Rising edges per 50 ms | Voltage gate |
|---|---:|---:|---|
| E at 30 µA | 1.8853 V | 0 | Fail |
| F at 30 µA | 2.6980 V | 3 | Pass |
| F at 50 µA | 2.2980 V | 3 | Fail |
| F at 80 µA | 1.6980 V | 0 | Fail |

The [D054 STEP check](../../gauge.py) imports the [machined part](../../fabrication/parts/D054_Axle_gauge.step) and two Adafruit 3777 STEP models. It verifies all eight nominal contacts and the full 24 mm vertical extraction prism. Conservative 24 mm inward translation boxes leave [0.30 mm to the nearest motor solid, 0.70 mm at the web and 0.83 mm at the boss](../../results/gauge.json). This check excludes bridge, clamps, tie posts and cabling. It assumes a loose station and nominal alignment. [Precision grinding capabilities](https://www.petersenprecision.com/capabilities/precision-grinding) suggest quoting the 2.450 ±0.010 ground lands and 0.320 ±0.010 profile. Require actual shop confirmation of form, internal radii and parallelism.

### Archived revision E

The [development set](../../results/encoder-fit.csv) uses the preceding 320 builds. The [new set](../../results/axle-fit.csv) starts at 204000, with fresh [motion](../../results/axle-motion.csv), [cooling](../../results/axle-acm.csv) and fork variation. All four channels must clear the mechanical and contrast gates. These are paired simulations, with the same base build across columns. One spare washer pair is allowed. The controller uses nominal thresholds during motion. Optical tolerances are evaluated separately on the same seeds after motion.

| Assumption | Development combined | Fresh combined |
|---|---:|---:|
| Narrow beam, loose fit, 10 kΩ, no foils | 261 | 256 |
| Narrow beam, gauged, 10 kΩ, no foils | 313 | 304 |
| Broad beam, gauged, 10 kΩ, no foils | 0 | 0 |
| Broad, 47 kΩ, foil centre 1.65 from floor | 261 | 245 |
| Broad, 47 kΩ, revised 1.90 | 313 | 304 |
| Narrow, 47 kΩ, revised 1.90 | 307 | 292 |
| Broad, revised, 30 µA stray photocurrent | 0 | 0 |

At 1.90, the fresh results give **95.0%** in the broad case and **91.25%** in the narrow case. One-sided exact 95% lower bounds are 92.50% and 88.20% within this model. The broad result is limited by two washer rejections and 14 heat failures. The narrow distribution can miss a displaced aperture. A 30 µA stray photocurrent consumes 1.41 V across 47 kΩ and breaks the specified high level. No measured lux threshold follows from it. Do not claim outdoor operation. The failed sensitivity test matters even though the nominal result exceeds 90%.

The two uniform optical fields span 0.8 and 3.6 mm radially. The 0.5 mm detector strip controls angular response. The fit model uses independent uniform errors for location, thickness, axis and runout, a common effective aperture for both foils and a 70–95% transmission multiplier. Registration error is ±0.08. The gauged case reduces the residual shaft and placement errors to one quarter and removes the common stack offset. These are assumed screening distributions. They omit correlations, assembly mistakes, aging, foil lift, reflections, frequency-dependent gain, actual current derating and shaft retention. The fixed mass budget and idle-current allowance have not been measured on this assembly.

### Bench release

Measure the actual light profile by moving an opaque edge across each channel at known displacements. Sweep intended ambient conditions with motors off, PWM running and the installed cabling in place. Log anode current, temperature, collector levels, both pulse widths and the GPIO against an independent optical reference through the full speed range and reversals. Check the emitter derating curve in the Everlight sheet. Reject low margin, missing or additional counts, excessive heating and mechanical movement. Record the results in the [inspection register](../../sourcing/inspection.csv) and use the [bench protocol](../../bench/README.md). Keep the independent hard disconnect. No physical run or supplier acceptance is recorded.

Rebuild using `python project.py prepare`, `python project.py electronics` and `python project.py test` from the V2 directory. To rerun both F missions independently use the project environment’s `python pickup.py --mission`. Use `python pickup.py` to recompute the combined screen from the saved motion and cooling records. The old E screen uses `python optical_study.py --read` with ngspice output present. The packaged tests can replay the saved CSV records without Docker.

## Revision G incoming inspection

Order five of B04 and populate four. The [selection tool](../../fork_fit.py) uses only pre-solder slot-depth readings, with an assumed uniform ±0.020 mm measurement error in the simulation. The 4.48 mm target follows from the swept rim and location budget in the [bench procedure](../../bench/README.md#incoming-encoder-forks). No PCB layout or fork footprint changes. The [same optical inputs](../../pickup.py) include independent ±0.30 mm errors on tip and bottom, independent of the four locations. On a substitution, the candidate's tip, bottom, optical centre and effective photocurrent change together. It inherits the station's board, pull-up, masks and assembly errors. Photocurrent is a lumped sample including emitter variation. Actual light spread, alignment, current dependence and error correlations need bench data.

| Four-channel optical check through 30 µA | Original | Depth selected | Substitutions |
|---|---:|---:|---:|
| Earlier optical population, stream 470003 | 308/320 | 318/320 | 115 |
| First wheel population, stream 610031 | 312/320 | 320/320 | 123 |
| Fresh wheel population, stream 830077 | 311/320 | 320/320 | 114 |

See [paired readings](../../results/fork-selection.csv) and [all three comparisons](../../results/fork-selection.json). Each row compares the same 320 sets across the five light cases, excluding the deliberate 50 µA stress. For the fresh population only, the selected sensors also drive [broad](../../results/sorted-broad.csv) and [narrow](../../results/sorted-narrow.csv) MuJoCo missions with the same build assigned both times. The [combined record](../../results/sorted-joint.csv) yields 303/320. The worst selected gaps are 0.137 mm floor, 0.316 mm side and 0.616 mm boss. There is no extra optical credit for repeat runs. That minimum floor gap is only 0.037 mm above the nominal gate and could fail the more conservative as-built inspection. Validate process capability on first articles before trusting this result.

## Revision H optical repeat

The [new 320 sets](../../results/retained-selection.csv) use optical stream 1367011. The spare was installed in 115 sets. The same optical screening improved from 311 to 320 passing sets. [Predicted minima](../../results/retained.json) are 0.160 floor, 0.380 side and 0.625 boss in mm. The drawbar head sits adjacent to D010. Verify the disk does not rub during a complete revolution under load. Gearbox axial float, rework runout and shaft bending need measurement. See [retained assembly](../../fabrication/retainer.md).
