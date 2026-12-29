# TitanBot V2 · Axle encoder · E

Review date 29 December 2026. Two identical vertical boards, four independent single-channel sensors. **Prototype only. No physical acceptance data.** The high stray-current simulation failed. Keep encoder feedback off the list of independently qualified safety functions.

[Board](Encoder.kicad_pcb) · [Schematic](../../exports/Encoder.pdf) · [Gerbers and Excellon](../../exports/cam/encoder/) · [Axle detail drawing](../../fabrication/axle.svg) · [Screws](../../exports/axle-fasteners.csv) · [CAD close-up](../../renders/encoder.png) · [Parts](../../sourcing/buy.csv)

## What changed

The old sensor tip was at |X| 53.30. Its centre line was at 50.10, 10.30 from the shaft at 60.40. The disk stopped at radius 9.60. In the central-ray approximation the rotor never occulted the beam. The previous controller simulation inferred pulses by rounding shaft position and could never see this fault. A real fork has a finite optical field, so this calculation alone cannot establish the physical signal.

The [Everlight ITR9608-F drawing](https://www.everlighteurope.com/custom/files/datasheets/DRX-0000076.pdf) dated 2019-07-20, issue DRX-0000076 rev 7, pp 3–6 gives a 13 × 6 × 6.8 body, 5 ±0.2 gap, axis 3.2 ±0.2 behind the tip, 2.0 floor, 0.8 source and 0.5 detector windows. Minimum lead length is 6. Download checked against SHA-256 `4e85af4baa4214e351824a94ac0388fb3d8db1063001ab090434a53343f1e17c`. The drawing does not specify the radial intensity distribution. A visible opening is an unreliable proxy for the beam footprint.

The new tip is at 55.25. The 1.20 web has radius 9.25 and the fork floor is at radius 9.95. Native beam centre R8.35 gives 0.90 overlap. Mask centre R8.05 adds 0.30 inward offset. With 0.10 foils plus 0.05 adhesive, nominal minimum side clearance is 0.95. The R4 shoulder clears the foil edge by 0.83. Those are nominal values before runout or tolerances.

## First articles

1. Use the [deck hole table](../../fabrication/deck-holes.csv) and [individual parts](../../fabrication/parts/). CNC D009 and D051 from unfilled PEEK. Target ±0.05 hole positions and ±0.03 spacer thickness after conditioning. D009 has four blind M2 × 0.4 threads. Use a coupon to check the actual thread, thread relief, strength, preload and creep. The modeled helices have clearance for geometric checking. Verify M2 × 8 screw length under head, bearing diameter and actual engagement against [B65](https://www.aspenfasteners.com/m2-0-4-x-8mm-din-912-iso-4762-metric-hex-socket-head-cap-screws-a4-stainless-steel/).
2. Turn D010 from black acetal. Check opacity at 940 nm before machining. Mill twenty radial slots using a tool small enough for R0.27 internal corners. Inspect edge burrs. The DXF is a section 0.60 into the web. Use the STEP for the integral boss. The manufactured bore is a trial Ø5.47 double D with 3.68 across flats. The installed representation is 3.70. The 0.02 interference is speculative. Measure each 3777 shaft, test on a coupon, and verify press force, pull-off, cracking, creep and runout. Do not force the gear train or assume a thread in the smooth OEM bore.
3. Quote bare boards against the KiCad project and the **encoder** CAM directory only. Two-layer 1.60 FR4, 35 µm copper target, 0.20 minimum clearance and 0.50 copper-to-edge rule. No vias. The combined drill file includes two Ø2.60 non-plated mounts. Check drill plating, layer orientation, mask expansion, finished lead clearance and stencil apertures with the fabricator. [PCBWay capabilities](https://www.pcbway.com/capabilities.html) are a quoting reference. No fabricator has reviewed this design.
4. Install B66 before tall parts. Pin 1 is at the upper left from the component side. Fit 100 Ω R1/R3, 47 kΩ R2/R4 and C1 100 nF. Fit D051 behind Q1/Q2. Check actual anode on the square pad with a diode tester. The component view reflects the manufacturer's lead-side drawing vertically. Pins 1, 2, 3, 4 are A, K, collector, emitter. Check lead seating, body-to-board height, solder heat exposure and 0.65 nominal minimum lead projection. Do not solder over mask adhesive.
5. [Photo-etch](https://www.precisionmicro.com/chemical-etching/technical-guidelines/) eight D052 stainless foils. Specify a matte black treatment and verify transmission and reflection with the actual fork. Kiss cut sixteen D053 strips from [3M 467MP](https://www.3m.com/3M/en_XW/p/dc/v000195285/), nominal 0.05 excluding liner. Use two on the back of each foil, outside the optical path. Reference the exposed short edge to the floor of the slot. Set opposing apertures using magnification. Check registration, cure, temperature, retention and obstruction. Do not let a loose conductive foil reach the wiring or rotor.
6. Attach D009 at each axle with two B65 from below the keel. Fit the board with two more B65 before installing the motors. Check the grip and thread depth from both faces. Fit each disk with its boss toward the gearbox and its web starting 7.40 from the chassis midplane. Set alignment using a gauge against the installed shafts. Confirm the 0.70 nominal floor clearance through a full turn. Reject any interference. The simulated gauging process assumes a reduction in placement error that must be measured on hardware.
7. Solder four labelled B67 [30 AWG tails](https://www.adafruit.com/product/3164) per board using the [cut list](../cut-list.csv). The selected 0.8 OD fits a tighter bend than the previously drawn 24 AWG harness was allocated. [Alpha Wire 3050](https://www.alphawire.com/products/wire/hook-up-wire/premium/3050?popup=pdf) calls for 10 diameters, about 14 mm nominal. B67 bend radius 2.75 is a routing assumption. Verify minimum radius, clear the protected deck slots, dress the service loop, and verify strain relief and the common ground breakout at J2.22. Wire lengths include trim allowance. Route centre lines are provisional. Check the rest of the harness separately.

| J1 on encoder | Function | Front carrier pin | Rear carrier pin |
|---|---|---|---|
| 1 | A from Q1 | J2.16 FR | J2.17 RL |
| 2 | Common logic return | J2.22 | J2.22 |
| 3 | 3.3 V logic | J2.1 | J2.2 |
| 4 | B from Q2 | J2.15 FL | J2.18 RR |

The rear board turns 180° about Z. Every collector feeds a local non-inverting [TI SN74LVC2G17DBVR](https://www.ti.com/lit/ds/symlink/sn74lvc2g17.pdf), SCES381O, figure 4-1 and §5.5. At the specified 3 V test point VT+ spans 1.3–2.0 V and VT− spans 0.8–1.3 V. The study uses assumed 1.90 / 1.10 switching points and screens below 0.70 V and above 2.40 V over the selected rail range. These are design targets. Verify the actual thresholds, switching currents, voltage at the cable end and pull-down behavior. A broken lead can still pick up interference.

## Evidence and limits

[KiCad ERC](../../results/encoder-erc.txt) and [DRC](../../results/encoder-drc.txt) report no violations. The [independent check](../../optical_study.py) compares all 28 pads and eight nets in the exported schematic XML with the routed board and pin table. The closed switch in [ngspice](encoder.cir) represents a logic threshold. The source model approximates a 1.2 V LED at 20 mA. The 0.5 mA collector rating was measured by Everlight at VCE 5 V and IF 20 mA, and the 15 µs typical transition test used 1 kΩ. Scaling those to 3.3 V, a masked fork and 47 kΩ is an unverified approximation. The 80 pF collector and 150 pF cable estimates need measurement. At 180 rpm, [three successive rising edges](../../results/encoder-scope.csv) are 16.67 ms apart, with up to 52 µs timing difference from the faster geometric controller model in this case. The scope plot uses 50 µs samples. The comparison uses the denser solver output.

The [live model](../../optics.py) integrates threshold crossings between MuJoCo steps in either direction. A receiver detects light in a slot, then the next tooth raises the GPIO. Hysteresis matters at reversal. The controller receives the same unsigned count convention as the rising-edge interrupts in firmware. The nominal simulation counts 20 edges per turn. It cannot infer travel direction, wheel slip or true chassis velocity from these pulses alone. A 1 s forward request on the installed supply returned 20 counts per channel. The old central ray and the open front-left signal both tripped the controller at 390 ms. This is time to a simulated trip, not time to a standstill.

### Repeated comparisons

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

Rebuild using `python project.py prepare`, `python project.py electronics` and `python project.py test` from the V2 directory. To rerun the new motion cohort independently, use the project environment's `python regulated.py --axle` followed by `python optical_study.py --read` with the ngspice output present. The packaged tests can replay the saved CSV records without Docker.
