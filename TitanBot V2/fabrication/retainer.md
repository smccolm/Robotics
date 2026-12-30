# Axial wheel retention · revision H

For the current [spring option](preload/README.md), keep the D055, D057 and D058 instructions. D060 replaces D056, D059 holds B71, and [DR-02](preload/spring.svg) replaces the free-play setting.

Engineering review, 29 December 2026. **Hold before machining the rotor.** Reject this solution if the actual gear contains a pin, a retained steel shaft or an unsupported web, or if the outboard wheel face cannot transmit axial force. Zero hardware tests. Dimensions in mm.

[A3 axial section and dimensions](retainer.svg) · [Assembly STEP](../exports/Titan-V2.step) · [Stop and thread checks](../results/axle-stops.csv) · [Load trace](../results/retainer-trace.csv) · [Physical worksheet](../bench/retainer-template.csv)

![Section of the retained wheel, looking along the paired flats](../renders/retainer.png)

The cut opens one half of the shaft, encoder disk, wheel core, sleeve, thrust cap and locknut. The drawbar is intact. The motor housing, bearings, roller cage and wheel assembly screws are omitted for clarity. [All four stations](../renders/hero.png) share this construction. The outboard insert geometry remains an estimate from photographs.

## Why change the coupling

The [revision G fit](wheel.md) transmits torque but provides no established axial stop. A screw driven into a plastic pilot would rely on unknown thread engagement and creep. Here a smooth bar passes through the output rotor. On an inward push the wheel bears on the sleeve shoulder and the sleeve on the shaft end. Outward pull passes through a cap, nylon-insert locknut, drawbar and inboard head to the other end of the shaft. **Both paths still load the gearbox bearings.** A passing drawbar stress calculation says nothing about those bearings. The wheel can move axially a small distance and turn through the modeled key clearance. The nut position sets clearance without preload.

### Evidence reviewed

- [Adafruit 3777](https://www.adafruit.com/product/3777) and the [supplier STEP](https://github.com/adafruit/Adafruit_CAD_Parts/blob/main/3777%20TT%20Motor/3777%20TT%20Motor.step) provide the outside interface. In the [stored solid](../vendor/adafruit/3777.step) the two Ø5.40 ends have 3.70 flats and separate Ø1.95 recesses, each 7.80 deep, leaving 21.00 of modeled material between them. The drawing simplifies the interior. A [teardown of a similar unit](https://newscrewdriver.com/tag/tt-gearmotor/) illustrates the output arrangement. A [seller discussion](https://forum.core-electronics.com.au/t/dc-gearbox-motor-tt-motor-200rpm-3-to-6vdc-ada3777/10065) offers no qualified pilot thread or pull rating. Disassemble and inspect a sample of the exact lot.
- [DFRobot FIT0765](https://www.dfrobot.com/product-2268.html) and [FIT0766](https://www.dfrobot.com/product-2269.html) supply the outer dimensions, handing, photos and nominal adapter size. The interpreted 6.90 AF hub, internal bore, 23.80 span between bearing faces, annular seat, material and closure are design assumptions. Confirm that the face actually transfers load to the wheel structure. If it is only trim, stop and redesign. Store the factory adapters as spares.
- [Accu HNN-M1.6-A2](https://www.accu.co.uk/hexagon-nylon-locking-nuts/429108-HNN-M1-6-A2) is B70, four fitted, one per station. The dimensions used are M1.6 × 0.35, 2.70 AF, 1.70 total height and 1.20 metal height. The rolled lip and formed polyamide thread are schematic. No minimum prevailing torque is inferred from [ISO 7040](https://www.iso.org/standard/86033.html), whose size range starts above M1.6. Verify supplier lot, insert drag and resistance to loosening. Use new nuts after removal and include extras for destructive sampling.
- [17-4 PH H1150 data](https://www.intoco.co.uk/_webedit/uploaded-files/All%20Files/17-4PH%20H1150%20Data%20Sheet.pdf) provide a 725 MPa yield reference. [Hydro's alloy notes](https://www.hydro.com/en/global/aluminium/products/extruded-profiles/aluminium-extrusions-in-use/components-for-bicycles-and-cargobikes/) give background on 6061. Require a material certificate and qualified micro-machining process. The [acetal data](https://www.mcam.com/mam/datasheets/GEP-Ertacetal%C2%AE%20C%20POM-C%20FG_en_US.pdf) are a proxy for an unidentified output polymer.

## Fabrication and fit

Quote one matched trial set before a batch. The section drawing gives individual dimensions and proposed tolerances. The [shop schedule](make.csv) counts four copies per item. All four STEP files use mm and are [checked after reimport](../results/print-check.json).

| ID | Process and critical features | Inspection |
|---|---|---|
| [D055 sleeve](parts/D055_Axle_sleeve.step) | Turn 6061-T6, sinker EDM the double-D socket, mill the male key. OD 10.20 with 2.30 through hole. Seat depth 7.75, seat to shoulder 7.40, 6.71 AF × 12.13 key with relieved root. | Inspect the blind corners, flat parallelism, shoulder squareness and seating. Measure bottom clearance ≥0.25 in actual wheel at inward stop. |
| [D056 drawbar](parts/D056_Axle_drawbar.step) | Swiss turn from certified 17-4 PH H1150. Leave a 5.50 AF head × 1.60. Under-head 72.40, shank Ø1.52 × 66.60, relief Ø1.08 × 0.20, 16 helical turns. Finish M1.6 × 0.35-6g. | Specify the thread by gauge. Nominal CAD helical flats do not encode all form limits. Check straightness, first full thread, relief blend, tip burrs and actual under-head contact. |
| [D057 thrust cap](parts/D057_Axle_cap.step) | Turn 6061-T6 from one setup. Ø3.02 × 9.60 pilot, Ø6.00 flange × 1.60, through bore Ø2.12. | Check the pilot clears the wheel recess across full travel. Check flat annular seating and local flex. |
| [D058 rotor operation](parts/D058_TT_shaft.step) | Rework the **removed** B01 output only. Preserve existing gear teeth, journals, thrust faces and original drive flats. The STEP locates the bore in the supplier envelope and omits the actual internal gear. | Indicate both ends. If construction permits, fixture with support, jig bore and finish Ø2.00 ±0.02 through. Verify ≤0.06 radial center error, ≥0.75 remaining wall at both flats, and absence of cracks and debris. Verify mesh and no-load drag after reassembly. |

1. Dry-locate both motors on the [D054 gauge](gauge.svg) before fitting the disks. Record the positions and remove the gauge and motors. Confirm the end of the original rotor projects 0.20 past the inner disk in the proposed installation.
2. On the bench fit the shutter first. Insert the rod from the inboard side, then add sleeve, correct hand of wheel, cap and new B70 from outboard. The nominal gap between opposed heads is only 11.20. It is too short to insert a bar after both motors are in place. Hold the flats of the head during adjustment and avoid applying torque through the gear train.
3. Measure free travel relative to the rotor, excluding its gearbox float. Set 0.20 with an indicator. One full turn advances 0.35. Confirm 0.10–0.30 at both thermal limits, ≥0.35 projecting beyond B70 and ≥0.70 of full thread between the relief and nut entry. Mark the nut against the rod. The 20 mN·m ceiling is an unverified **rejection screen for prevailing torque**, never a tightening target.
4. Reinstall the complete drives at their recorded positions. Confirm the head can rotate with no shutter, fork or bracket contact. Confirm ballasted ground clearance, free rotation, wheel handing, clamp shift and encoder pulse quality. Repeat after cycling. The installation path and fixture access still need a physical trial.

## Numerical checks

[Solid checks](../axle_section.py) intersect all 45 pairs in the ten-body section, then apply 28 targeted perturbations. All nominal pairs have less than 0.000001 mm³ common volume. A 0.025 displacement past each tested stop gives positive interference. Thread advance by quarter turns and a full turn clears both metal and formed insert. A half-pitch translation without rotation deliberately collides. A Ø1.60 rigid passage gauge and Ø5.00 socket envelope clear the nominal geometry. These tests exclude deformation during thread formation. The [angular checks](../results/axle-play.csv) still give 7.895° total reversal. The [estimated rotating assembly](../results/axle-mass.csv) is 54.127 g including the retention hardware, up 4.158 g per wheel. The payload trials include the 16.632 g increment. The interactive reference vehicle retains a fixed 1.65 kg total.

### Fit method on identical parts

[Full input table](../results/retained-dimensions.csv) · [Model code](../retention_study.py) · [Combined gates](../results/retained-system.csv)

The nominal stack under the head is 36.60 + 7.40 + 23.80 + 1.60 = 69.40. A nominal nut position of 69.60 leaves 0.20 play with 1.10 projection. The calculation uses independent uniform errors unless shared in the code. Shaft length has two ±0.10 end terms, seat span ±0.035, hub ±0.20, cap ±0.03, bar ±0.06 and nut ±0.06. Radial error sums absolute bow, bore and alignment errors. The passage test uses the larger of shank and thread major diameter. It does not establish the geometry of incoming hubs.

| Method | Four stations meeting dimensional gates |
|---|---:|
| Repeat 69.60 ±0.05 at every wheel | 14 / 320 |
| Indicate each wheel individually to 0.20 with ±0.020 readout and ±0.025 setting error | 320 / 320 |

The second method **assumes** the operator can set and maintain this accuracy. Those bounds already guarantee the nominal play window. Other gates check available thread, clearance and passage. Only the adjusted configuration ran missions.

### Shaft strength and displacement

[Three-dimensional elasticity solve](../rotor_fea.py) · [Mesh results](../results/rotor.json) · [5° angular sweep](../results/rotor-stress.csv)

The exposed 7.80 double-D end uses conforming linear hexahedra, a fixed root, distributed end loads, an 18.20 rigid extension to wheel center and a 30 ground radius. Isotropic acetal proxy E = 3000 MPa, ν = 0.35. Loads include the eccentric ground moment. The static, turning and bump cases apply respectively (4.782, 0, 0), (5, 1, 1) and (10, 2, 2) N in vertical, rolling and lateral directions. They are separate imposed cases. The shaft is rigid in the mission simulation.

| Bore and cells | Peak bump stress | Interior 99th percentile | Wheel-center displacement |
|---|---:|---:|---:|
| Ø2.00 · 864 | 40.47 MPa | 29.57 MPa | 0.882 mm |
| Ø2.00 · 4,000 | 45.03 MPa | 29.99 MPa | 0.892 mm |
| Ø1.95 · 4,000 original interface | 44.59 MPa | 29.75 MPa | 0.888 mm |

The interior statistic excludes 1 mm at each end. Peak stress **has not converged**. The 66 MPa proxy tensile strength is unsuitable as a fatigue limit. Identify the polymer, measure actual support conditions and validate bending and creep. At the 1.08 relief diameter a proposed 30 N proof force gives 32.75 MPa tension. Combining it with 20 mN·m torsion and an assumed factor of two for local concentration gives 287.66 MPa equivalent stress. This arithmetic excludes the actual root form, fatigue and residual stresses. No bearing rating or proof load is established.

### Loaded motion and an unresolved impact

Each fresh build 520000–520319 ran the same fitted controller and fork selection as G. Each valid fit faced two beam profiles, the 30 µA optical screen, cooling duty and a provisional 20 N axial limit, derived from a proposed 30 N proof divided by 1.5. Two rejected washer sets skipped motion. Zero load entries for these are placeholders. [Broad](../results/retained-broad.csv) and [narrow](../results/retained-narrow.csv) rows include per-wheel travels and signed-stop extrema. [Overall](../results/retention.json) 307/320 passed. Failures were three chassis fits, two washer fits, two short strafes and six hot builds. The one-sided exact 95% lower bound of 93.62% is conditional on the simulated population. Zero physical trials. No causal inference from the difference between H and G cohorts.

The rig models four separate axial slides with compliant solver limits. It reports forces from the joint-limit constraint rows. At a 1 ms step the largest numerical overtravel beyond a limit is 0.0955 mm, considerable against a 0.20 gap. The [nine selected replays](../results/retainer-step.csv) include extreme forces and marginal lateral motion.

| Step | Largest push | Largest pull | Short strafes |
|---|---:|---:|---:|
| 1 ms | 15.03 N | 11.33 N | 2 |
| 0.5 ms | 12.81 N | 9.22 N | 2 |
| 0.25 ms | 12.50 N | 8.51 N | 2 |

The [trace of seed 520275](../results/retainer-trace.csv) gives 0.10553 m/s from successive 1 ms positions. An independent undamped spring estimate uses the full 54.127 g and energy 0.3014 mJ. With stiffness k in N/mm and energy U in mJ, peak force is √(2 k U). [The stiffness sweep](../results/axle-impact.csv) spans 7.76–53.58 N. It crosses 30 N around 1,493 N/mm. The high endpoint uses the rod alone as a spring. Actual joint flexibility, speed and participating mass are unknown. **This unresolved sensitivity is outside the 307 count.** Before accepting the design, measure dynamic response in both directions with a guarded fixture, confirm the bearing and insert load paths and repeat the [qualification procedure](../bench/README.md#retained-axles).
