# AU · A retained heat sink for the logic supply

31 December 2026 · Unbuilt · All dimensions in mm

[Inspect the lift](http://127.0.0.1:8790/#cooler) · [Compare temperatures](http://127.0.0.1:8790/#heat) · [Print](../../fabrication/compact/AU01.stl) · [Dimensioned solid](../../fabrication/compact/AU01.step) · [Installed STEP](../../fabrication/compact/TitanBot-AF.zip)

The 5 V card remains connected to RAW when actuator demand ends. The controller can inhibit movement but has no independent way to disconnect this input. **Do not qualify sustained high logic load or a blocked inlet from this study.** No duty cycle, adhesive temperature rating, or real-world success probability has been established.

![Section through AU01 over the logic regulator](../../renders/coolerAU.png)

## What to build

- **AU01** replaces D027 in the compact build. Its four vented walls, upper tray and both guide rails form one PA12 print. Use the [make list](../../fabrication/compact/make.csv). The old mounting datum is unchanged. SLS or MJF is the proposed route. Check any home resin copy for fit only until its temperature, creep and impact performance are known. Clear trapped powder from all four windows. The addition is 540 mm³, about 0.54 g assuming 1 g/cm³.
- **AU02** is an unmodified [Fischer Elektronik ICK S 10 × 10 × 6,5](https://www.digikey.com/en/products/detail/fischer-elektronik/ICK-S-10-x-10-x-6-5/26281711). Its [data sheet](https://www.tme.eu/Document/60a4885e411d50664eb5de8d55f6c616/ICK%20S%2010%20X%2010%20X%206%2C5.pdf) gives the 10 square footprint, 6.5 height, 2 base and 1 g mass. The [catalogue drawing](https://media.distrelec.com/Web/Downloads/_t/ds/Fischer_6744747_eng_tds.pdf#page=19) shows a 3 × 3 array. The model estimates Ø2.3 pins on 3.4 centers. The modeled aluminum volume gives 0.994 g at 2.70 g/cm³. Check the supplied pin profile before using that area for heat transfer. The 10 × 10 × 6.5 full box is used for clearance as well.
- **AU03** is one 4 × 4.5 cut of [3M 8805-0.5-5](https://www.digikey.com/en/products/detail/3m-tc/8805-0-5-5/2649847). Align the longer edge with the longer edge of U1. Keep adhesive on the package. Check the [3M 88xx technical data](https://multimedia.3m.com/mws/media/122119O/3m-thermally-conductive-adhesive-transfer-tapes-8800-series.pdf?fn=TCATT+8805+8810+8815+8820+TDS_R2.pdf) and the actual lot. At 0.125 thickness the typical impedance of 3.2 K cm²/W corresponds to 17.78 K/W across 18 mm². Apply that impedance once.

The two stock items add roughly 1 g together. The drive replay retains its original mass allowance. It models the new thermal path. It does not resolve the added 1.54 g as an independent inertial load.

## Installation and service

1. Disconnect the pack and support the upper assembly. Identify the **L** board at Y −22.5 by the silk and 40.2 kΩ R1. Follow [the loose-link and sensor procedure](Heat.md) first. Confirm output voltage with sensitive loads disconnected and independent protection. Isolate all power again before handling the assembly. Do not add a second sink at S. Its simulated solid intersects the RF jacket by 8.80 mm³.
2. Dry fit before using adhesive. The mounting screws can be reached vertically with the tray removed. A Ø3 cylindrical tool path has at least 0.691 nominal clearance to the full heat sink box. Verify the actual driver shank, shoulder and handle. Check the [tray and fastener gaps](../../results/au-lift.csv) and that the assembly can lift without flexing the boards.
3. On a supported spare board, verify package-top flatness, cleanliness, permitted load and adhesion to the actual mold compound. The [TI RDL drawing](https://www.ti.com/lit/ds/symlink/tpsm63606.pdf#page=40) allows 3.9–4.1 height. The model uses the upper value with a flush index mark. The film is 0.45 inside even the minimum outline on each side when centered. Mask nearby components. Keep the film centered within 0.20 on each axis. A tape application pressure of 15 psi corresponds to 1.86 N on this patch. The 3M rigid-substrate guidance does not establish what the module or its solder joints can tolerate. Obtain that limit before pressing on a live-build board. Check adhesion after conditioning per supplier guidance.
4. With the sink centered on U1, lower AU01 vertically. Inspect through each window before tightening. The simulation sweeps a 10.2 × 10.2 × 6.7 gauge with a low tray, yaw up to 4° and selected diagonal errors. At 0.55 offset per axis the smallest modeled gap was 0.407. All 1.25 offsets jammed. Treat these as [fit challenges](../../results/au-place.csv). Use free movement and measured clearances as the assembly criterion. Never force the roof into position with its screws.
5. The tray drops 10.75 below the original mounting plane. Its closed lower band surrounds the sink base with 1.40 nominal clearance. The vent windows are 8 × 6.5. The wall overlaps the bottom of the sink by 0.605 and the pin tips clear the roof by 3.645. Lift vertically by at least 8 after supporting and freeing the appropriate cables. Follow the [antenna procedure](../../fabrication/compact/Antenna.md) and [plug checks](../../fabrication/compact/Connectors.md). The isolated lift view hides the rest of the tray. It shows the installed geometry of its lower walls only.
6. The guard limits sideways motion of an upright detached sink. A loose conductor remains hazardous. The installation sweeps cannot establish retention in a rollover or a drop. Reject a lifting edge, scrape, bent lead or a loose sink. Keep the pack disconnected until the fault has been corrected. Test a detached nonconductive dummy through the full motion range, then repeat drop, heat aging and vibration tests on a sacrificial unpowered assembly. Do not credit the adhesive or skirt as a safety interlock.

At 10 g sideways the 1 g sink places about 0.098 N on the bond. An ideal rigid rectangular patch sees 0.00545 MPa mean shear and 0.0203 MPa bending edge stress with the modeled center of mass. The [load sweep](../../results/au-bond.csv) also removes half the working width. These estimates omit edge concentration, flexible tape, solder fatigue and peel initiation. 3M’s 70 °C static shear test uses different substrates and a much larger area. A predicted sink temperature around 100 °C warrants a dedicated hot bond test and supplier acceptance.

## Same loads, two builds

![Fitted cooler under the imposed post-stop logic load](../../renders/heatAU.png)

Use **Heat → Stop · logic stays at 1.54 A** with 45 °C initial temperature, 85% efficiency, 10 W/m²K above the exposed surfaces, 12 K/W to the board and the [AT deck](Heat.md). Each controller test starts cold. The simulated overload ends at 4.27 s. The residual maximum logic demand in this test is imposed. It exceeds ordinary replay demand.

| Variant | Logic at 600 s | Steady estimate | Current at 125 °C |
| --- | ---: | ---: | ---: |
| AT bare | 122.4 °C | 123.0 °C | 1.579 A |
| AU fitted | 110.6 °C | 111.4 °C | 1.855 A |
| Poor bond and airflow | 119.5 °C | 121.1 °C | 1.618 A |
| Detached, still obstructed | 123.9 °C | 124.6 °C | 1.548 A |

The nominal fitted sensor surface reaches 62 °C by 34.5 s. The controller uses lagged, sampled sensors. The simulated 125 °C junction screen is separate from its more restrictive startup and running checks. With half deck area and 24 K/W to the pads, the first 125 °C sample moves from 75 s bare to 330 s fitted. Both traces end at that point. In steady extrapolation at the same corner the fitted estimate is about 132 °C. None of these calculations predicts operation beyond the rating.

The [3,888 steady cases](../../results/au-limit.csv) add 0, 0.10 or 0.25 W of residual heat at each unloaded actuator converter. The shared deck receives 35% of the motor converter loss. At 0.25 W each the fitted nominal example rises to 115.3 °C. The weak case reaches 125.6 °C. Current crossings at 115 °C include an exploratory 10 °C reserve. They are model outputs, not current ratings. The [72 controller cases](../../results/au-trips.csv) and [heat traces](../../results/au-traces.json) retain the AT zero-residual fixture for comparison.

- The [dynamic plant](../../ag_plant.py) adds a 0.90 J/K node in parallel with the existing ground-land path. It uses a nominal 30 K/W junction-to-top resistance and exposes 75% of 555 mm² to the local coefficient. Top convection from the logic PCB is reduced to 70% to approximate obstruction. The pin area comes from the modeled cylinders. The upper plate, tilt, air recirculation, film edge loss and radiation are unresolved.
- The [864 path comparisons](../../results/au-path.csv) vary package path, wet area, local airflow and obstruction independently. The weak preset uses 60 K/W, half wet area, 25% sink exposure and 35% residual board convection. A detached sink has zero conductance to U1. The published heatsink ratings and the [TI thermal characterization parameter](https://www.ti.com/lit/an/spra953d/spra953d.pdf) cannot be used directly for this installation.
- Verify steady input and output power and all four sensor sites against independent instruments under limited power. Measure the package and fin temperatures, actual logic load, local air speed and post-stop draw. An independent cutoff and test supervision are essential. Do not deliberately heat a functioning unit to a predicted limit. Log the results in the [bench record](../../bench/README.md).

## Independent steady solution

The [full-grid check](../../au_direct.py) eliminates each 73,660-cell board separately onto the heated pads and deck links. It solves for the heat entering each PCB and the shared deck temperature, independently of the smaller dynamic system. It then repeats with the same total convection penalty confined to the guard footprint. This compares boundary assumptions with the same copper geometry. Neither result measures the air speed.

Of [36 comparisons](../../results/au-grid.csv), the largest steady discrepancy between the reduced model and full grids under the same boundary assumptions was 0.54 °C across the two junctions and deck. Localizing the obstruction changed estimates by up to another 0.71 °C. With the nominal fitted assumptions above, the full calculation gives 111.58 °C or 111.64 °C with localized obstruction. In the lost-bond control the latter reaches 124.95 °C. Treat this as no useful margin.

After the compact build, repeat with `python au_fit.py`, `python au_study.py`, `python au_direct.py` and `python -m unittest test_au`. The fit check needs the manufactured solids, harness and original D027. The thermal comparison uses the reduced model from `ag_heat.py` and re-reads the AG01-L copper for the direct solve.
