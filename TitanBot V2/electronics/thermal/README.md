# TB-P01 · Local temperature sensing

**Engineering review, 30 December 2026. Unpowered prototype.** The O chassis and bearing wheels remain the default model. P replaces the single B18 temperature board with a five-channel sensor kit. It addresses the [remote probe problem](../cooling-o.md) by measuring the two drive bridges and the three regulators separately.

**A detached probe can defeat shutdown.** With the right driver probe sensing only a quarter of the actual temperature rise, **331 of 640** stressed simulations exceeded the 67 °C design screen. The indication stayed electrically plausible. The controller cannot identify this fault reliably from those five readings. Protect and inspect the bonds, qualify them on a fixture and provide an independently verified means of removing power during bench trials. No physical unit has been qualified.

## Try it

In the [local lab](http://127.0.0.1:8790/) select **Digital twin → Motor rail → 3.3 V · P local probes** with the drive disarmed. **Electronics → P · Temperature leads** isolates the ten added conductors and switches the three wire downloads to the P kit. Select a single wire to trace its endpoints. In the simulator, arm and inject a hot motor sensor, open left sensor, frozen ADC or fan fault. Reset between faults. **Power & cooling → P · Local probes** compares schedules and shows a separate blocked-inlet trace. **P · ADC scope** shows a simulated conversion transient and an open lead. Data downloads contain the source samples.

## Fabrication and assembly

- [Schematic](../../exports/Thermal.pdf) · [KiCad project](Thermal.kicad_pro) · [Board](Thermal.kicad_pcb) · [Copper](../../results/thermal-copper.svg) · [Gerbers and drill](../../exports/cam/thermal) · [Pad schedule](placement.csv)
- [Kit BOM and sources](../../fabrication/thermal/bom.csv) · [Installation overlay](../../fabrication/thermal/P01-sensors.step) · [Ten conductors](../../fabrication/thermal/leads.csv) · [Proximity list](../../results/p-gaps.csv) · [Geometry hashes](../../results/p-fit.json)

1. Remove the B18 TMP102 breakout from the [O base](../../fabrication/integrated/Titan-V2-O.step). The 92-solid kit is in installed coordinates. Import it without transforming the origin. The drawing uses the same 16 × 16 mm footprint on D002 with a 1.60 mm PCB. The bare board spans X 84–100, Y −8 to +8 and Z 47.40–49.00 mm. Allow space up to Z 50.22. Three proposed insulating feet are 1.40 mm high on the deck. Check trimmed tails, solder joints, isolation, adhesion, assembly access and carrier stiffness before bonding.
2. Populate U1 with pin 1 at the upper left on the marked face. Fit R1–R5 and C1–C7. Inspect for bridges, verify continuity and probe the reference before connecting the controller. J1.1 through J1.4 reuse W091 (3.3 V), W079 (ground), W104 (SCL), W098 (SDA) from the [existing loom](../circuit.csv). No additional pull-ups on SCL or SDA are assumed. Measure total bus loading and rise times.
3. Identify the actual hottest surface of each package and verify an insulated mounting site on the exact module revision. The [2130](https://www.pololu.com/product/2130), [2851](https://www.pololu.com/product/2851) and [2849](https://www.pololu.com/product/2849) models use simplified packages. In particular, the three underside regulator locations are provisional. Confirm the surface, dielectric strength, solder clearance and access before using the coordinates. Proposed bond lines are 0.095 mm at the bridge packages and 0.10 mm under the regulators. [MG 8349TFM](https://mgchemicals.com/downloads/tds/tds-8349TFM.pdf) is a coupon candidate. Neither the bond thickness nor the thermal response has been demonstrated.
4. Trial-fit the underside probes before installing the converters. Route each insulated pair to the left edge of the ADC board. The first hole of each pair is the signal and the second is the dedicated return. Provide strain relief independent of the bead. The [SEMITEC drawing](https://www.semitec-global.com/uploads/2022/01/P8-F-micro-Thermistor.pdf) specifies a maximum 0.5 × 2.3 mm head and bifilar AWG 38 for 223Fµ5183. The [manufacturer](https://www.semitec-global.com/products/thermistor_f%CE%BC/) must confirm custom lengths, allowable bend, insulation diameter, stripping and termination method. The list gives routed lengths to the board face. Add through-hole tail and process allowances after checking a sample. Direct termination in 0.40 mm finished holes is provisional. Follow the manufacturer's ESD precautions.
5. Check channel identity with the [individual fixture procedure](../../bench/README.md#p-five-probe-transfer-check). Retest after flexing and thermal cycling. Leave the drive unpowered if a location or a bond cannot be verified.

| ADC | Pair | Termination | Surface represented in CAD |
|---|---|---|---|
| 0 | P0A, P0B | J2 | Right bridge, negative Y |
| 1 | P1A, P1B | J3 | Left bridge, positive Y |
| 2 | P2A, P2B | J4 | Logic regulator |
| 3 | P3A, P3B | J5 | Servo regulator |
| 4 | P4A, P4B | J6 | Motor regulator |

The [route checker](../../thermal_route.py) samples at 0.025 mm against the retained O surfaces, distribution parts, 124 existing wires and added pairs. Each pair uses an assumed 0.185 mm radius envelope with separate tips and fan-outs. Two 0.16 mm insulated leads run on 0.18 mm centers. The closest unintended gap is 0.4913 mm at the motor pair and power star, or 0.4662 mm after a two-sided sampling allowance. The smallest centerline bend radius of an individual wire is 0.9916 mm. The carrier check includes its populated bounding box, stand-offs, surrounding wires and parts. Minimum component body spacing is 0.50 mm. These are static checks. Lead tolerances, fillets, retainers, wire dressing, motion, wear and real component profiles still require inspection. The STEP simplifies package leads, metal finishes and adhesive geometry.

## Conversion and protection

The [ADS7828 data sheet](https://www.ti.com/lit/ds/symlink/ads7828.pdf) gives the pinout, ADC timing and mux ordering. TB-P01 uses 0x48 with A0, A1 and COM grounded, external reference tied to VDD, single-ended mode and internal reference disabled. Each channel has a 22 kΩ pull-up and 100 nF capacitor. Ratiometric conversion uses the chip resistance table and log-resistance interpolation versus reciprocal absolute temperature. The nominal 37 °C resistance is 14,015 Ω. The specified range ends at 70 °C. Out-of-range codes invalidate the scan.

The [firmware](../../src/local.h) visits 0, 5, 1, 6, 2, 7, 3, 4 at one channel per 10 ms tick. Inputs 5 and 7 are grounded, 6 sees VDD. A stuck ADC word cannot satisfy both sentinel levels. All eight results must be valid and no more than 125 ms old. A failure clears scan validity. The blower must also pass the tachometer check. Admission and each 60 s boundary require at most 60 °C. A reading at or above 62 °C cuts drive. Recovery requires another neutral arm command. The five temperatures in `local_C` follow the table above. For this variant `rise_C` reports the highest local temperature in °C. Discard stale readings whenever `temp_ok` is false. A frozen single input at a plausible value can evade the sentinel tests.

The [ngspice circuit](input.cir) couples a 25 pF sampling capacitor initially at the opposite rail into a 60 nF input through an assumed 100 Ω switch for 2 µs. The [transient](../../results/p-analog.csv) gives 1.41 counts peak, rounded up to two counts. A separate hot open-circuit case with 120 nF passes code 3359 after 4.02 ms, or about 84.02 ms including a full scan. These timings exclude task jitter and actuator turn-off delay. The [480 controller trials](../../results/p-faults.csv) insert digital faults on tick boundaries and include healthy controls. Their longest open, short or hot-code delay was 70 ms. The frozen-word and missing-tach delays reached 30 ms. Validate I²C timing, supply noise, channel leakage and scope traces on hardware.

## Twenty-minute replay

The [model](../../thermal_local.py) repeats the 60 s drive cycle twenty times using the same 640 input sets as [O](../cooling-o.md). It imposes one-second heat states, interpolates ADC levels at 10 ms and runs the compiled controller until the first stop. The two driver nodes exchange heat with the deck. The three regulators share a rear node with an optional 4 or 10 K/W local gradient and a 6 s time constant. The live twin uses instantaneous simulated losses and the nominal network. The scheduled tests impose loads independently of the controller.

The electrical corners align 0.5% R37, 1% B, 0.25% pull-up allowance, up to 10 Ω lead resistance, 1 µA leakage, nine counts of static conversion error and two counts of switching error. The hot corner adds self-heating using 0.35 mW/K. The model uses 0.8 or 1.5 s lag. SEMITEC's approximately 52 ms value was measured in still water. Adhesive and package transfer are unknown.

| Case | Finished within screen | Stopped | Exceeded 67 °C | Peak through stop |
|---|---:|---:|---:|---:|
| Shared rear temperature, reads high | 640 | 0 | 0 | 58.58 °C |
| 4 K/W gradient, reads high | 636 | 4 | 0 | 59.70 °C |
| 4 K/W, 95% coupling, reads low | 640 | 0 | 0 | 61.32 °C |
| 10 K/W, reads high | 624 | 16 | 0 | 60.67 °C |
| Poor transfer to deck, reads low | 231 | 409 | 0 | 65.45 °C |
| Combined stress, 95% coupling | 219 | 421 | 0 | 65.48 °C |
| Same stress, right probe at 25% | 309 | 4 | 331 | 73.12 °C |
| Same stress, all probes at 25% | 309 | 0 | 331 | 73.12 °C |

[All ten variants](../../results/p-schedules.csv) · [Summary](../../results/p-local.json) · [Inlet traces](../../results/p-inlet.csv)

Columns can overlap when a late stop follows an excursion. O reached 0/640 uninterrupted at full response with its rise estimate, +1 °C sensor bias and 8 s lag. P reached 640/640 on the same thermal loads with local sensing and different response and error assumptions. The comparison changes both placement and control.

In a separate 36 °C blocked-inlet replay with 12% remaining free flow, the low-reading case at 95% coupling stopped at 150.38 s and 65.01 °C. At 75% it reached 72.62 °C. At 25% the model reached 88.13 °C while the probe indicated only 48.00 °C. This last case is a warning about unobserved heat. It cannot validate operation beyond component ratings. The simulations do not bound junction temperature, post-stop heat soak, manufacturing variation or the probability of field success.

## Reproduction

Use the V2 Python environment. Run `python project.py electronics` for the KiCad and ngspice toolchain. The [ERC](../../results/thermal-erc.txt) and [DRC](../../results/thermal-drc.txt) reports show zero violations and zero unrouted pads. [Tests](../../test_thermal.py) compare 54 pad assignments across the layout and exported schematic, then check installed terminal positions. Run `python thermal_route.py` and `python thermal_install.py` to check the stored paths and rebuild the overlay. Run `python project.py firmware` for all environments including `thermal_3v3`. This builds without uploading. Run `python project.py test` for the replays and regression suite. The [bench checker](../../probe_fit.py) processes independent measurements only when given a CSV and writes no qualification records.
