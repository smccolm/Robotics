# Q paired temperature probes and ceramic inserts

**Design review · 30 December 2026 · unpowered prototype**

A loose probe can keep reporting room temperature while a motor driver heats up. On the [P design](../thermal/README.md), a loose right probe let 331 of 640 simulated stress cases exceed the 67 °C screening threshold. Q compares two probes at each of five locations and changes the heat path into the deck. The controller detected a single loose right probe in every stress run. **Two loose probes can still agree while the driver overheats. Keep traction power disconnected.**

[Board drawing](../../exports/Paired.pdf) · [KiCad schematic](Paired.kicad_sch) · [PCB](Paired.kicad_pcb) · [Copper](../../results/paired-copper.svg) · [Gerbers and drill](../../exports/cam/paired/) · [Installed STEP](../../fabrication/paired/Q01-sensors.step) · [Kit BOM and suppliers](../../fabrication/paired/bom.csv) · [Wire endpoints](../../fabrication/paired/leads.csv)

## Inspect the simulator

Select **Digital twin → Motor rail → 3.3 V · Q paired probes** in the [engineering lab](http://127.0.0.1:8790/). **Sensor PCB** isolates the populated board. Under **Electronics** choose the primary or backup probes to follow the conductors. The top-level assembly and purchasing downloads describe the O chassis. Use the separate kit downloads for Q.

Arm in the simulator and inject the loose probe on the 56 °C fixture. This imposes a pair of temperatures on the sensor model. Watch the invalid scan stop motion. Clear the fault, allow a full new scan and explicitly rearm at neutral. Try the duplicate address and open lead separately. **Power & cooling → Q · Paired probes** replays a different test in which the bond lifts at 100 s.

## What changes on the O chassis

1. Remove the B18 temperature board from [O](../../fabrication/integrated/README.md). Leave out the P kit. For the ceramic version, remove both D021 driver bond solids before inserting the Q overlay at the O origin. The STEP contains 185 solids including the populated board, six insulating feet, twenty conductors, ten thermistors with separate bonds, two tiles and four adhesive films. The individual [Q02 STEP](../../fabrication/paired/Q02.step) and [DXF](../../fabrication/paired/Q02.dxf) show one bare tile in millimetres.
2. The 32 × 16 × 1.60 mm two-layer FR4 board occupies X 84–116 and Y −8–8 mm. Six 1.40 mm feet on the Z 46 deck leave the PCB underside at Z 47.40 and the component face at Z 49.00. The top marking reaches Z 50.22. Check the real parts, lead tails, back-side fillets, deck insulation and tool access before bonding the feet. The [PCB rules check](../../results/paired-drc.txt) and [electrical check](../../results/paired-erc.txt) reported zero violations, zero unconnected pads and zero schematic errors or warnings.
3. Reuse W091, W079, W104 and W098 on J1 pins 1–4 respectively for 3.3 V, GND, SCL and SDA. J2–J11 each take two insulated wires directly into the plated holes. Pin 1 is the signal and pin 2 its separate return. Keep each return separate up to the board. The P and Q prefixes in the wire schedule distinguish the two sets of leads. The final A and B letters on each wire distinguish signal and return.
4. Each [Pololu driver board](https://www.pololu.com/product/2130) sits over a 14 × 7 mm stack centered at X 65, Y ±14. Two nominal 0.12 mm adhesive layers and one 0.76 mm alumina tile fill the original 1 mm gap from Z 46 to 47. Inspect the underside sense links and pads, solder tails, flatness, squeeze-out and electrical isolation on both sides. Check edge chipping, thermal expansion stress and bond retention on coupons. Verify the actual area available for adhesion.

| Surface | U1 primary, 0x48 | U2 backup, 0x4A | ADC channel on both |
| --- | --- | --- | --- |
| Right driver | T0 · J2 | T5 · J7 | 0 |
| Left driver | T1 · J3 | T6 · J8 | 1 |
| Logic converter | T2 · J4 | T7 · J9 | 2 |
| Servo converter | T3 · J5 | T8 · J10 | 3 |
| Motor converter | T4 · J6 | T9 · J11 | 4 |

The [fitted routes](../../results/q-gaps.csv) bring the left backup tip to 0.4555 mm from W035. Subtracting the 0.0251 mm sampling allowance leaves **0.4304 mm**. The smallest board-to-wire gap in the [fit report](../../results/q-fit.json) is 0.5880 mm. Minimum modeled bend radii are 0.992 mm on primary leads and 1.021 mm on backup leads. These static checks assume nominal wire diameters and simplified regulator surfaces. They omit assembly motion, solder shape, manufacturing scatter and strain relief. Dry-fit with the actual gauge, verify insulation after stripping and qualify retention and flex life. Recheck system mass, vibration, structural loads and airflow on the revised assembly.

## Component choices and trip logic

The [SEMITEC data](https://www.semitec-global.com/uploads/2022/01/P8-F-micro-Thermistor.pdf) give the same 14.015 kΩ nominal resistance at 37 °C for both parts. Eight 223Fµ5183 probes use a 0.5 mm body and ±0.5% tolerance. Only the two backup driver positions use 0.3 mm 223Fµ3122 probes to fit the available space, with a wider ±3% tolerance. The model allows 10 Ω and 24 Ω series resistance respectively, 0.16 and 0.12 mm insulated conductor diameters and the two dissipation constants. Obtain written confirmation of gauge, insulation, termination allowance and available lengths. The published water response cannot establish the lag of a bonded probe.

Each input uses a 22 kΩ pull-up and 100 nF capacitor. Both [TI ADS7828E converters](https://www.ti.com/lit/ds/symlink/ads7828.pdf) reference the divider supply. The board model includes all 32 formed leads, 28 vias and 24 terminal holes. The viewer uses copper and ground fills from the KiCad layout. Check the real reference settling, sensor self-heating, input acquisition, short lead insulation and supply impedance. The [P input study](../thermal/README.md) covers one channel. A second ADC adds bus traffic and loading that still need scope measurements.

The [firmware](../../src/local.h) reads both converters sequentially at 100 kHz on each 10 ms tick in channel order 0, 5, 1, 6, 2, 7, 3, 4. CH5 reads low on U1 and high on U2 so identical replies fail the diagnostic. CH6 reads high and CH7 reads low on both. The controller rejects a failed transaction, invalid conversion, failed strap check, stale sample over 125 ms or temperature difference of at least 8 °C. It inhibits motion until a full valid scan, cooling checks and a fresh neutral arm. The maximum of all ten samples sets a 60 °C entry ceiling and a 62 °C thermal cutoff. Telemetry lists T0–T4 then T5–T9 in `local_C`. Check `temp_ok` before using those values.

The channels share a supply, reference, bus, MCU, mounting environment and firmware. [TI's discussion of redundant converters](https://www.ti.com/lit/an/slyt792/slyt792.pdf) motivated the opposite test straps and explicit tests for common failures. Paired measurements cannot detect all shared errors.

## Matched simulation results

[Raw schedules](../../results/q-schedules.csv) · [Summary](../../results/q-paired.json) · [Scenario definitions](../../paired_heat.py) · [Heat paths](../../deck_heat.py)

Each of 18 scenarios reuses the same 640 sets of inputs over 20 minutes. A completion requires uninterrupted operation within the temperature screen. A shutdown counts separately from an excursion, including a shutdown after a threshold crossing. Peaks cover the simulated surfaces through the stop or end of the run.

| Q01 scenario | Finished within screen | Stopped | Above 67 °C | Peak °C |
| --- | ---: | ---: | ---: | ---: |
| Nominal, ceramic | 636 | 4 | 0 | 59.70 |
| Combined stress, epoxy alone | 219 | 421 | 0 | 65.48 |
| Same stress, ceramic | 607 | 33 | 0 | 65.11 |
| Same stress, ceramic, right A loose | 0 | 640 | 0 | 49.19 |
| Same stress, ceramic, right B loose | 0 | 640 | 0 | 46.83 |
| Same stress, epoxy alone, both right probes loose | 309 | 4 | 331 | 73.12 |
| Same stress, ceramic, both right probes loose | 636 | 4 | 0 | 65.74 |
| Poor deck heat transfer, ceramic | 436 | 204 | 0 | 65.25 |
| Poor deck heat transfer, ceramic, both right probes loose | 532 | 0 | 108 | 68.93 |

A loose probe sees 25% of the temperature rise. In the combined stress case the coupled probes see 95% with 1.5 s lag. The heat source uses one-second histories with interpolation and the compiled controller runs every 10 ms. Both loose probes can hide an excursion. The ceramic improves the passive heat path even while the controller misses this fault. The poor-path case assumes a 35 K/W board, half the effective deck heat capacity and 0.06 W/K deck conductance. These are sensitivity cases. The fraction 607/640 cannot establish 90% real-world reliability.

**Blocked inlet.** The [separate replay](../../results/q-inlet.csv) applies an obstruction trace at 36 °C ambient to each surface in turn with 12% remaining free flow. Across 140 attached and single-fault cases the highest pre-stop temperature was 65.91 °C. In the displayed case, primary contact drops at 100 s. At 101.34 s the two readings of 46.59 and 54.64 °C diverge by 8.05 °C and the controller stops. The simulated package is at 57.98 °C. When both right probes read low together, a separate case reaches **88.13 °C** without a trip. That value flags a hazardous extrapolation beyond the sensor range. This fixture does not model the ceramic path.

**ADC faults.** [384 injected cases](../../results/q-faults.csv) covered both banks, all eight scan phases and open, short, hot, frozen, stale, bus, mirrored and invalid replies. The longest simulated delay to disable was 70 ms for faults aligned with a control tick. Include analog settling, asynchronous arrival, transaction latency, software jitter and actuator turn-off in physical measurements. An invalid scan requires all eight channels to pass again. The firmware also checks the 60 °C limit at admission and every 60 s during sustained operation.

## Why a ceramic insert

[CERcuits](https://ceramic-pcb.com/product/laser-machined-alumina-al2o3-substrates/) lists 0.76 mm laser-cut alumina in its Standard size range. Confirm thickness tolerance, edge quality and warpage on a quote. [NIKKO NA-96](https://www.nikko-company.co.jp/en/functional-ceramics-product/ceramic-board/alumina/) lists typical conductivity of 21–23 W/(m·K) at 20 °C for a comparable material. The screen assumes 18 W/(m·K) and requires actual vendor data. [MG Chemicals 8349TFM](https://mgchemicals.com/downloads/tds/tds-8349TFM.pdf#page=2) lists 0.9 W/(m·K). Verify cure, voids and insulation at the intended bond thickness.

The [104 interface cases](../../results/q-interface.csv) vary layer thickness, thermal contact and the underlying heat path. For the combined stress case a 0.74 mm tile and 0.31 mm total adhesive at 0.75 W/(m·K) over 70% of 98 mm² give 6.62 K/W through the layers. With a 25 K/W board and 1 K/W extra contact resistance the total is 32.62 K/W. Raising contact resistance alone to 5 K/W pushes 58 of 640 unguarded cases above 67 °C. An independent reference on both sides of the joint is essential.

## Reproduce and validate

Use the V2 environment and the commands in the [project guide](../../README.md). Run `python project.py electronics` for copper, KiCad checks and fabrication files. Then run `python paired_route.py` and `python thermal_install.py --paired` to check the additional routes and export the overlay using the current P paths. Run `python project.py firmware` to compile all targets, including [paired_3v3](../../results/firmware-paired.json), without uploading. Run `python project.py test` for the simulations and [regression suite](../../results/regression.txt). The [paired checks](../../test_paired.py) include lead seating, matching STEP and DXF dimensions, disarm and recovery, transfer fits and missed common failures.

Complete the [physical transfer checks](../../bench/README.md#q-paired-probe-transfer-check) for each attachment and measure actual junction margin and post-stop soak under independent protection. A shared loss of thermal contact remains a release blocker. No hardware was tested or entered in the qualification ledger.
