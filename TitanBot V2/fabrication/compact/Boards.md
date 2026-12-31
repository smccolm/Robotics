# Compact V2 circuit boards

Reviewed 31 December 2026 against the installed Compact V2 geometry. The viewer has one stack per design. Repeated parts share their geometry, including both encoder boards, both motor drivers and all three servo taps.

## Fabrication plots

| ID | Qty | Function | Copper layers | Source under [exports/cam](../../exports/cam) |
| --- | ---: | --- | ---: | --- |
| AF01 | 1 | Control deck | 4 | Deck |
| AGL | 1 | Logic supply | 4 | AGL |
| AGS | 1 | Servo supply | 4 | AGS |
| AA01 | 1 | Servo distribution and control | 4 | edge |
| AK01 | 3 | Local servo bypass | 2 | AK |
| N01 | 1 | Current monitor | 2 | monitor |
| Q01 | 1 | Temperature probe connections | 2 | paired |
| Z02 | 1 | Interlock return | 2 | return |
| ENC | 2 | Axle encoders | 2 | encoder |

The deck uses its KiCad tracks and filled zones. The other routed boards use the copper contours and net attributes plotted by KiCad, including the inner planes. The Gerber jobs supply the stack thicknesses. Excellon locations cut every displayed layer. The inspector exposes drilled holes through mask and print for inspection. AGL and AGS each have 33 vias. The installed view fills the eight in the exposed thermal pad on each board. AA01 has 127 vias. The slider exaggerates gaps between layers. Surface color, finish, solder height and zero-thickness legend graphics are visualization choices.

## N01 current path

**Specify 70 µm finished copper on each face.** The [board](../../electronics/monitor/Monitor.kicad_pcb), [CAM job](../../exports/cam/monitor/Monitor-job.gbrjob), [schematic](../../exports/Monitor.pdf), [build list](make.csv) and [installed layers](http://127.0.0.1:8790/#view-deck?board=N01) agree. Two 10 µm masks, two 70 µm foils and a 1.44 mm FR4 core retain the 1.60 mm stack. The load flows on top from J1.1 through pins 1–3 of U1 and back through pins 14–16 to J1.2. The underside tap to pin 12 senses RAW. It supplies no parallel load path.

The highest sampled pack current across the [640 drive trials](../../results/ag-new.csv) and [800 planned cases](../../results/ag-plan.csv), including fault injection, was 1.648 A. These simulations do not resolve startup inrush.

The inherited mechanical STEP represents the 70 µm foils on the outside of a 1.60 mm carrier. The Compact inspector, assembly, drive views and Studio replace those simplified surfaces and barrels with the CAM stack. The finished board spans Z = 52.30 to 53.90 mm. Solder on exposed top pads reaches the 16 modeled lead feet at Z = 53.97 mm. Use the KiCad stack and CAM job for fabrication thickness.

The [Compact power sweep](../../results/ag-dc.csv) uses a 6.5 mΩ acceptance ceiling at the monitor. The highest current among its 106 passing combinations was 3.741 A. The largest demanded current, 4.026 A, occurred at a supply voltage that inhibited operation. Each of the 144 combinations tests four servo load distributions. The [3S controller](../../src/control.h) adds 50 mA to a positive reading before applying its 4.5 A limit. A 4.450 A input stayed armed and the next 1.25 mA count tripped immediately in the native test. The 5.65 A rows in the [load table](../../results/monitor-load.csv) are overload comparisons only.

### Sizing at the 4.5 A ceiling

The [sheet solve](../../monitor_copper.py) maps drilled pads, actual trace widths and the six current feet to a resistor grid. The finest 12.5 µm grid gives 1.8473 squares across SW and RAW together. Refining from 25 µm changed the sum by 0.29%. The most heavily loaded foot carries 48.9% on its side in the equipotential-foot model. [Copper Wire Tables](https://nvlpubs.nist.gov/nistpubs/Legacy/circ/nbscircular31e2.pdf#page=18) supplies 58 MS/m at 20 °C and a 0.00393/K temperature coefficient.

The comparison uses the [deck model](../../compact_plane.py) temperature of 70 °C and the [AG adverse case](../../ag_power.py) of 80% effective foil. This sensitivity is separate from the specified finished thickness. The [TI INA260 data sheet](https://www.ti.com/lit/ds/symlink/ina260.pdf#page=12) gives approximately 4.5 mΩ through the package, including its shunt. Allow 1.0 mΩ for both J1 terminations together as a sensitivity, borrowing the deck's 0.5 mΩ per port. This is an estimate pending measurements.

| Finished copper | Copper resistance | Copper drop | Copper loss | Complete path estimate | Margin to 6.5 mΩ |
| --- | ---: | ---: | ---: | ---: | ---: |
| 35 µm | 1.361 mΩ | 6.12 mV | 27.56 mW | 6.861 mΩ | −0.361 mΩ |
| 70 µm | 0.680 mΩ | 3.06 mV | 13.78 mW | 6.180 mΩ | +0.320 mΩ |

At full finished thickness, the same 70 °C estimate gives 6.589 mΩ for 35 µm and 6.044 mΩ for 70 µm. The selection holds even without reducing the effective foil to 80%. The [temperature sweep](../../results/monitor-load.csv) also covers 60 °C and 85 °C.

The assumptions leave 1.0 mΩ for copper and imply a nominal minimum of 47.6 µm. Of the two choices, only 70 µm meets that budget. With 35 µm the joints and package variation would have to fit within 0.639 mΩ. With 70 µm they can consume 1.320 mΩ. The current alone does not rule out 35 µm. The acceptance model still charges the full 6.5 mΩ.

In the [paired comparison](../../results/monitor-corners.csv), 35 µm passed 105 cases and 70 µm passed 106. The difference was a single adverse 11.1 V case with the servo setting high and logic setting low. A modeled change from 10.1480 to 10.1508 V crossed the guarded input threshold. Both foils passed all 72 cases from 11.2 V up. No supply limits were relaxed.

### Installed system checks

The [drive campaign](../../results/ag.json) retained the full 6.5 mΩ allowance. All 1,344 normal missions passed, all 96 injected faults stopped, and all 320 support reactions passed. The 38 rejected DC cases were supply trips below 11.2 V open circuit. The [servo step screen](../../results/ag-step.csv) stayed in band for 28 of 54 simplified conditions. With the installed AK bypass network, the [detailed transient model](../../results/ak-power.json) stayed between 4.877 and 5.319 V in all 6,912 cases. These models exercise different circuits. The [sonar stress misses](../../bench/Sonar.md) remain open.

### Thermal sensitivity and acceptance

The [transient solver](../../monitor_load.py) spreads heat across the same copper mesh with fixed current sharing and temperature-dependent resistance. It uses 391 W/(m·K), 8,890 kg/m³ and 385 J/(kg·K) from the [Copper Development Association](https://www.copper.org/publications/pub_list/pdf/A4039-ArchitecturalApplications.pdf#page=27), Copper Wire Tables and the [Royal Society of Chemistry](https://periodic-table.rsc.org/element/29/copper). The 200 ms window is a comparison interval. With insulated boundaries and copper heating only, the largest local rise at 80% foil was 3.17 K for 35 µm and 0.79 K for 70 µm. Directing all typical package loss equally into the two groups of feet gave 15.85 K and 7.12 K. See the [grid, timestep and energy checks](../../results/monitor-pulse.csv).

Neither case predicts continuous temperature. The model omits solder heating, actual package thermal coupling, conduction into the substrate, leads and enclosure, and airflow. The 0.320 mΩ margin can be consumed by real package or termination variation. Confirm finished thickness and measure hot four-wire resistance across the assembled J1 connections including U1. Reject above 6.5 mΩ. Verify temperatures at the pins and terminations under controlled load before accepting the assembly. No powered qualification has been performed.

## Purchased boards

The slider separates the reconstructed contact surfaces, solder masks, markings and board body where present. The contact films are illustrative. The source material does not establish internal copper, unexposed traces, manufacturing tolerances or dielectric schedules for these modules.

| ID | Qty | Visible evidence and limits |
| --- | ---: | --- |
| B09 | 2 | [Pololu 2130](https://www.pololu.com/product/2130/resources) carrier outline, header positions and component feet from the installed STEP model. Passive end bands are estimated. |
| AV02 | 1 | [Pololu 2862](https://www.pololu.com/product/2862/resources) six header positions, mounting hole and package placement. Surface lands are reconstructed. |
| B56 | 1 | [Pololu 2849](https://www.pololu.com/product/2849/resources) installed motor converter with five header holes, two small bores and two mounting holes. Contact faces come from the model. |
| B10 | 1 | [Espressif DevKitC-1 v1.1 DXF](https://dl.espressif.com/dl/schematics/esp_idf/DXF_ESP32-S3-DevKitC-1_V1.1_20220429.dxf) via the project drill and pad tables. The installed variant uses the N16R8 external antenna module. |
| AQ | 1 | Controller radio with 40 castellations reconstructed from the fitted WROOM-1U footprint. |
| B14 | 1 | Installed camera carrier with 16 header positions, 0.90 mm plated bores and the tilted camera datum. |
| B14R | 1 | Camera radio on the back of B14. Antenna outline follows the installed illustration. |
| B15 | 1 | [HC-SR04](https://www.adafruit.com/product/3942) can locations and four fitted leads. Pad dimensions and print are estimated. |
| B13 | 1 | HM-10 assembly envelope and four fitted harness lands. The antenna is illustrative. [Module versions vary](https://www.martyncurrey.com/hm-10-bluetooth-4-0-ble-module-introduction/). Check pin order against the delivered unit. |

## Rebuild and verify

Run `python project.py compact` for the full Compact build. For a monitor-only update, run `python monitor_board.py`, the offline KiCad `toolchain/monitor.sh` export, `python monitor_load.py` and `python project.py compact-display` from the V2 environment. Regenerate the build list if its specification changes. The exporter packs drilled contours in `pcb.bin` and `cards.bin`. Blender and the browser apply the same installed transforms. The fixture tests compare both sides of the laminate against installed bounds, sample triangles around each drill, and check the plating bore separately on B14.

Start the lab again after rendering. It checks source files, geometry, transforms and Studio image hashes together. Run `node bench/compact_cards.cjs` against the local lab to check the sliders, links, images and seated meshes through the drive views. These are model checks. Electrical acceptance and incoming inspection still require hardware.
