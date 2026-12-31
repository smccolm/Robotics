# Compact V2 · End-to-end wire inspection

31 December 2026 · BD · AF01 AV and AA01 · Simulation only

[Studio](http://127.0.0.1:8790/#compact-studio) · [Wiring](http://127.0.0.1:8790/#compact-wiring) · [Compare servo returns](http://127.0.0.1:8790/#servo-returns) · [Blank inspection sheet](../results/bc-worksheet.csv) · [Mating order](../fabrication/compact/terminations.csv)

**Inspect the two servo returns separately before attaching both.** On the deck AA1.1 and AA2.2 share ground. On the servo board J1.1 and J3.2 share ground. Either wire can be broken and a meter can still find a connection between its pads. With AA2.2 open the modeled 22 AWG lead carries the full servo return. Current capacity, temperature rise and joint strength remain unverified. Do not operate a specimen with a missing or suspect return.

## Bench sequence

1. Isolate all power including the battery and USB. Verify the assembly is de-energized and stored charge is gone before resistance measurements. Never use a continuity meter on the live pack or open the factory battery. Use the markings, manufacturer's documentation and an isolated mating fixture for pack polarity checks. See the [Fluke meter precautions](https://assets.fluke.com/manuals/116_____umeng0100.pdf#page=4).
2. Start from the [pin schedule](../results/bc-worksheet.csv). Identify both ends by board reference and pin number. Preserve the specimen ID, method, units and actual readings. Only test isolated, accessible conductors with suitable instruments and adapters. Mark inaccessible factory ends as unverified. Keep short checks away from connected electronics. For disconnected RF cable use mating adapters, verify centre and shield separately and check centre-to-shield isolation. DC continuity cannot verify impedance or antenna match.
3. Inspect and measure the loose leads before connecting shared nets. Mark the 20 AWG black lead AA2.2 on AF01 to J3.2 on AA01. The 22 AWG logic return goes from AA1.1 to J1.1. See [five-lead gauge and tool access](../fabrication/compact/Host.md). Follow [the formed-pair sequence](../fabrication/compact/PowerEntry.md). Check the loose AA1.1 wire and then verify the J3.2 connection before inserting AA1.1. A bare tail in the deck hole may already conduct. Verify AA2.1 reaches J3.1 on VS. The three servo positive pins are downstream of U7 on VOUT.
4. Recheck after joining and dressing the harness. Record readings before and after gentle movement within the designed travel. A different result calls for inspection before use. Isolate other return paths, including attached instruments and cables, for comparison with the two-board model. Separate force and sense contacts at the actual pads are required for repeatable milliohm measurements. If inaccessible after assembly, arrange test access on the loose boards or record the limitation. Establish measured reference ranges on known-good samples before using any acceptance limits.

The inspection sequence draws on the continuity checks in [NASA-STD-8739.4A §18.3](https://standards.nasa.gov/sites/default/files/standards/NASA/A/2/nasa-std-87394a_w_change_2.pdf#page=65) and [Keithley's four-wire method](https://download.tek.com/document/2110_2Wire4WireKelvinResistanceAppNote.pdf). No qualification or dielectric testing is implied.

## Why the order matters

The [path study](../compact_paths.py) joins the [144 installed end records](../fabrication/compact/terminations.csv) to the harness, PCB contact map and exported KiCad nets. It treats factory internals and load terminals as boundaries. The single coax run contributes two paths. The resulting 73 paths have 73 individual opens, 2,628 possible pairs for a bridge and 2,628 for exchanging terminations. A swap at either end gives the same two electrical pairings.

The comparison checks the full partition of electrically connected terminals. With every conductor isolated and both ends accessible, every injected fault changes the partition. Joining PCB copper and the XT30 pair hides the following changes.

| Single fault | Cases | Electrically indistinguishable after joining |
|---|---:|---:|
| Open conductor | 73 | 2 |
| Bridge between conductors | 2,628 | 269 |
| Exchanged ends | 2,628 | 160 |

[Hidden cases](../results/bc-hidden.csv) include same-net bridges and exchanged ground leads. These counts describe circuit topology, including some physically distant pairs. They do not estimate assembly error rates. Motor windings, probe beads, active components, supply internals, incidental chassis bonds, coax termination inside the devices and finite contact resistance are excluded. The ideal isolated comparison assumes independent access, which some molded leads and factory assemblies lack.

## Current under load

The [60 DC runs](../results/bc-current.csv) use the existing AG load model at an 11.4 V source with four servo load splits and three regulator settings. The two wires are stamped into the AF01 and AA01 copper solution individually. Opening a wire removes its branch. The return currents sum to the modeled load within 0.1 µA before rounding. The comparison below is the equal split at a 5.22 V setting. Resistance rows add series resistance to AA2.2.

| Condition | 22 AWG AA1.1 | 20 AWG AA2.2 | Lowest servo voltage |
|---|---:|---:|---:|
| Intact | 1.137 A | 1.891 A | 5.020 V |
| AA1.1 open | 0 A | 3.028 A | 5.012 V |
| AA2.2 open | 3.028 A | 0 A | 4.999 V |
| AA2.2 +10 mΩ | 1.806 A | 1.222 A | 5.012 V |
| AA2.2 +50 mΩ | 2.522 A | 0.506 A | 5.004 V |

The lowest servo voltage across all AA2.2-open runs is 4.873 V. A voltage-only check against the earlier 4.8 V floor misses every one of those faults. The model uses a fixed peak load and assumed wire, terminal and converter impedances. It excludes temperature feedback, transient load sharing, an additional dedicated logic-board load and the behavior of a failing contact under vibration.

## Four-wire comparison

The separate [180 de-energized cases](../results/bc-kelvin.csv) use a two-board assembly with other ports open. One measurement spans AF01 AA1.1 to AA01 J1.1. The other spans AF01 AA2.2 to AA01 J3.2. Each reading is its own wire in parallel with the longer path through both ground planes and the other wire. The model reduces the [deck](../results/af-plane.json) and [servo board](../results/aa-impedance.json) ground matrices to a series path of 10.658 mΩ nominal including the two deck barrel allowances. See [the independent loop calculation](../test_bc.py).

| Condition | Across AA1.1 | Across AA2.2 |
|---|---:|---:|
| Intact | 3.150–4.652 mΩ | 2.703–4.216 mΩ |
| AA1.1 open | 12.443–18.467 mΩ | 3.395–5.395 mΩ |
| AA2.2 open | 4.218–6.218 mΩ | 13.266–19.290 mΩ |
| AA2.2 +10 mΩ | 3.551–5.103 mΩ | 6.665–8.562 mΩ |
| AA2.2 +50 mΩ | 3.951–5.700 mΩ | 10.626–14.308 mΩ |

Each board conductance scales independently by 0.8, 1 or 1.2. Each wire has 0 or 2 mΩ added to the existing estimate. On this grid a flag above 8 mΩ on AA1.1 or 6 mΩ on AA2.2 separates the intact samples from the four imposed faults even with ±0.5 mΩ assumed measurement error. The simulator uses these values solely to test separation. Actual resistance, contact placement, probe access, instrument error, temperature and repeatability have not been measured. Smaller defects can escape this screen.

Run `python compact_paths.py` and `python host_study.py` then `python -m unittest test_bd test_bc test_az test_ba test_compact_power` from the V2 environment. The [browser check](studio.cjs) exercises the inspection views. The worksheet has no hardware results.
