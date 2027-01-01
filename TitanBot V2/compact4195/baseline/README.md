# TitanBot Compact V2 · 4195 / P60 baseline

**1 January 2027** · [Four-page report](output/pdf/Compact-4195-baseline.pdf) · [Interactive report in the local studio](http://127.0.0.1:8790/baseline/report.html) · [Full design specification][spec] · [Frozen engineering files][archive]

This is the comparison point for future changes to the robot. The report covers the 4195 dual-feedback drive, four black P60 wheels, consolidated electronics, protected MJ1 pack, side-mounted 85 × 77 mm hatch and revised crown pads. It preserves the design and budget together at [`9816000`][revision]. Physical qualification is still open.

Open [report.html](report.html) from a local checkout or select **Baseline** in the [studio](../Studio.md). Choose a subassembly for its price lines, mass assumptions and drawings. The price sheet accepts revised quotes. Scenario changes stay in the browser until reset or reload. The PDF and the figures below use the saved values.

## One robot

The installed estimate is **C$1,395.74 and 1,337.90 g** including the battery. Temperature sensing, conversion and wiring account for C$628.10, or 45% of the budget. Motors and mounts, wheels and the battery bay together account for 766.43 g, or 57% of the mass.

| Subassembly and design evidence | Cost, C$ | Mass, g | Extra for full lots, C$ |
| --- | ---: | ---: | ---: |
| [Temperature monitoring][temp] | 296.24 | 3.52 | 5.60 |
| [Power converters and current monitor][dc] | 170.48 | 27.10 | 175.73 |
| [Wiring and connectors][wire] | 161.38 | 47.80 | 0.00 |
| [Motors, mounts and feedback][drive] | 149.86 | 281.16 | 55.53 |
| [Gripper, pan servo and servo board][arms] | 140.64 | 90.37 | 36.06 |
| [Control deck, IMU and radios][cpu] | 129.08 | 125.20 | 125.69 |
| [Four P60 mecanum wheels][wheel] | 77.20 | 249.39 | 113.58 |
| [Keel and structural supports][frame] | 77.00 | 151.10 | 0.00 |
| [Battery, hatch and gate][batt] | 70.93 | 235.88 | 0.00 |
| [Rear switches and interlock][ctrl] | 61.70 | 36.54 | 5.60 |
| [Blower, tray and heat sinks][cool] | 32.22 | 65.40 | 0.00 |
| [Camera and sonar][cam] | 29.01 | 24.45 | 0.00 |
| **Total from unrounded figures** | **1,395.74** | **1,337.90** | **517.78** |

The ten Semitec probes account for **C$252** at a provisional US$18 each. The listing was out of stock. The robot estimate before these probes is C$1,143.74 plus the actual quote. Other costs include C$396 in grouped allowances divided by engineering judgment. The assumed exchange rate is C$1.40 per US dollar.

- **C$1,485.89** includes C$90.15 for the off-board charger, leads and adapter.
- **C$2,003.67** includes those accessories plus C$404.21 for four spare [PCB sets][lots] and C$113.58 for unused [wheel stock][cart]. The spare stock adds no installed mass.
- Both assume cut wire, a printer and shared consumables. Shipping, tax, labour, tools, casting moulds, rejects and further minimum buys are excluded.

## Design and performance

Use the frozen [purchase list][buy], [fabrication list][make] and [connection schedule][connections] together. The studio lists include the P60 and Y22 revisions. The root buy and make tables in the design folder are inputs to the order generator.

| Area | Baseline evidence |
| --- | --- |
| Mechanics | [Chassis and bay CAD][cad], [wheel kit][wheel], [hub encoder][hub], [battery service animation][movie] |
| Electronics | Eight [KiCad layouts and schematics][boards], 13 installed boards, [CAM outputs][camfiles] and 35 µm copper per layer. Page 2 of the report links every schematic, PCB, job and DRC record. |
| Service | [Module sequence][service], [assembly motion][motion], [bend review][bends] and [loom dimensions][loom] cover 93 flexible leads and 82 socket contacts. |
| Software | [Host and camera][host], [build targets][targets], [axle firmware][axle], [vehicle model][vehicle] and [studio manifest][manifest] |
| Evidence | [Simulation and board checks][checks], [energy study][energy], [first-article record][bench] and [studio guide][studio] |

The simulator uses **1,870.07 g**, 532.17 g above the independent parts estimate. Its lumped chassis includes earlier mass assumptions. The 60 g pack adjustment represents the change from the old pack. It is only part of the pack mass. The parts estimate uses 46 g per motor as a proxy. Weigh the built modules and complete robot before updating the dynamics.

Projected continuous forward operation is **about 247 minutes** from a repeated 3.04 s sample at 8.23 W. A sustained 1 A on the 5 V motor rail plus other loads projects **about 160 minutes**. Both use 3.35 Ah and the modeled cutoff. The stored drive loop projects 250.5 minutes, falling to 184.0 minutes with repeated gripper cycles. The 41.56 W design pulse and 48.00 W overload case last 300 ms each.

**Qualification remains on hold.** Fifteen leads miss provisional bend limits during service. The 200 mm drop study stops during initial impact. Motor data, pack, charger and thermal performance need physical checks. Keep the existing powered drive inhibit until the first-article checks are complete.

## Traceability

The [data file](data.js) contains the 12 groups, source links, simulation mass entries, PCB register and 59 price inputs. Cost entries contain the item, extended CAD, basis, reference, extra lot cost and price-sheet key. Mass entries contain the item, grams, basis and reference. The illustration preserves the original studio render. The report pins design links to the full Git revision, so later changes to main cannot silently redefine the baseline.

From `TitanBot V2`, run `python -m unittest compact4195.test_baseline` with the design commit available locally to verify the totals, register, source paths and original manifest. The [current specification](../README.md) links back here. Compare future revisions against this record and retain the original assumptions when reporting deltas.

[revision]: https://github.com/smccolm/Robotics/commit/98160007e6ff849e176addff0df504e497218430
[spec]: https://github.com/smccolm/Robotics/blob/98160007e6ff849e176addff0df504e497218430/TitanBot%20V2/compact4195/README.md
[archive]: https://github.com/smccolm/Robotics/tree/98160007e6ff849e176addff0df504e497218430/TitanBot%20V2/compact4195/
[temp]: https://github.com/smccolm/Robotics/tree/98160007e6ff849e176addff0df504e497218430/TitanBot%20V2/compact4195/boards/Paired/
[dc]: https://github.com/smccolm/Robotics/blob/98160007e6ff849e176addff0df504e497218430/TitanBot%20V2/compact4195/checks/converters.csv
[wire]: https://github.com/smccolm/Robotics/blob/98160007e6ff849e176addff0df504e497218430/TitanBot%20V2/compact4195/Harness.md
[drive]: https://github.com/smccolm/Robotics/blob/98160007e6ff849e176addff0df504e497218430/TitanBot%20V2/compact4195/Motor.md
[arms]: https://github.com/smccolm/Robotics/blob/98160007e6ff849e176addff0df504e497218430/TitanBot%20V2/compact4195/Socket.md
[cpu]: https://github.com/smccolm/Robotics/tree/98160007e6ff849e176addff0df504e497218430/TitanBot%20V2/compact4195/boards/Deck/
[wheel]: https://github.com/smccolm/Robotics/blob/98160007e6ff849e176addff0df504e497218430/TitanBot%20V2/compact4195/print-wheel/README.md
[frame]: https://github.com/smccolm/Robotics/blob/98160007e6ff849e176addff0df504e497218430/TitanBot%20V2/compact4195/cad/Y01.step
[batt]: https://github.com/smccolm/Robotics/blob/98160007e6ff849e176addff0df504e497218430/TitanBot%20V2/compact4195/Battery.md
[ctrl]: https://github.com/smccolm/Robotics/tree/98160007e6ff849e176addff0df504e497218430/TitanBot%20V2/compact4195/boards/Return/
[cool]: https://github.com/smccolm/Robotics/blob/98160007e6ff849e176addff0df504e497218430/TitanBot%20V2/compact4195/cad/CoolingTray.step
[cam]: https://github.com/smccolm/Robotics/blob/98160007e6ff849e176addff0df504e497218430/TitanBot%20V2/fabrication/compact/Camera.md
[lots]: https://github.com/smccolm/Robotics/blob/98160007e6ff849e176addff0df504e497218430/TitanBot%20V2/compact4195/lots.csv
[cart]: https://github.com/smccolm/Robotics/blob/98160007e6ff849e176addff0df504e497218430/TitanBot%20V2/compact4195/print-wheel/budget.json
[buy]: https://github.com/smccolm/Robotics/blob/98160007e6ff849e176addff0df504e497218430/TitanBot%20V2/compact4195/studio/buy.csv
[make]: https://github.com/smccolm/Robotics/blob/98160007e6ff849e176addff0df504e497218430/TitanBot%20V2/compact4195/studio/make.csv
[connections]: https://github.com/smccolm/Robotics/blob/98160007e6ff849e176addff0df504e497218430/TitanBot%20V2/compact4195/connections.csv
[cad]: https://github.com/smccolm/Robotics/tree/98160007e6ff849e176addff0df504e497218430/TitanBot%20V2/compact4195/cad/
[hub]: https://github.com/smccolm/Robotics/blob/98160007e6ff849e176addff0df504e497218430/TitanBot%20V2/compact4195/Hub.md
[movie]: https://github.com/smccolm/Robotics/blob/98160007e6ff849e176addff0df504e497218430/TitanBot%20V2/compact4195/Y22.mp4
[boards]: https://github.com/smccolm/Robotics/tree/98160007e6ff849e176addff0df504e497218430/TitanBot%20V2/compact4195/boards/
[camfiles]: https://github.com/smccolm/Robotics/tree/98160007e6ff849e176addff0df504e497218430/TitanBot%20V2/compact4195/cam/
[service]: https://github.com/smccolm/Robotics/blob/98160007e6ff849e176addff0df504e497218430/TitanBot%20V2/compact4195/Service.md
[motion]: https://github.com/smccolm/Robotics/blob/98160007e6ff849e176addff0df504e497218430/TitanBot%20V2/compact4195/Motion.md
[bends]: https://github.com/smccolm/Robotics/blob/98160007e6ff849e176addff0df504e497218430/TitanBot%20V2/compact4195/checks/bend-review.csv
[loom]: https://github.com/smccolm/Robotics/blob/98160007e6ff849e176addff0df504e497218430/TitanBot%20V2/compact4195/checks/loom.csv
[host]: https://github.com/smccolm/Robotics/tree/98160007e6ff849e176addff0df504e497218430/TitanBot%20V2/src/
[targets]: https://github.com/smccolm/Robotics/blob/98160007e6ff849e176addff0df504e497218430/TitanBot%20V2/platformio.ini
[axle]: https://github.com/smccolm/Robotics/tree/98160007e6ff849e176addff0df504e497218430/TitanBot%20V2/compact4195/firmware/
[vehicle]: https://github.com/smccolm/Robotics/blob/98160007e6ff849e176addff0df504e497218430/TitanBot%20V2/compact4195/vehicle.py
[manifest]: https://github.com/smccolm/Robotics/blob/98160007e6ff849e176addff0df504e497218430/TitanBot%20V2/compact4195/studio/release.json
[checks]: https://github.com/smccolm/Robotics/tree/98160007e6ff849e176addff0df504e497218430/TitanBot%20V2/compact4195/checks/
[energy]: https://github.com/smccolm/Robotics/blob/98160007e6ff849e176addff0df504e497218430/TitanBot%20V2/compact4195/studio/battery.json
[bench]: https://github.com/smccolm/Robotics/blob/98160007e6ff849e176addff0df504e497218430/TitanBot%20V2/compact4195/first-article.csv
[studio]: https://github.com/smccolm/Robotics/blob/98160007e6ff849e176addff0df504e497218430/TitanBot%20V2/compact4195/Studio.md
