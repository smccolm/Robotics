# AJ01 · Servo rail reservoir and scope

30 December 2026 · Layout and simulated limits · No hardware readings

Open **Compact V2 → C4 + C5** to inspect the underside and **Servo scope → Bare deck vs. AJ pair** to compare the same deck with and without the pair. The scope displays precomputed stress cases at the PAN cable end. The live drive uses the updated DC solver at 10 ms intervals. It cannot resolve these microsecond events.

The [AK cable study](../ak/README.md) retains this comparison and updates the inductances using the routed geometry. Select it for the installed bypass boards.

## What changed

Two [Panasonic 6SEPC560MW](https://na.industrial.panasonic.com/products/capacitors/polymer-capacitors/lineup/os-con-aluminum-polymer/series/91222/model/91423) radial polymer capacitors connect from VS to GND beside AA2 on AF01. [DigiKey listing](https://www.digikey.com/en/products/detail/panasonic-industry/6SEPC560MW/4204202) · [Package drawing](https://industrial.panasonic.com/cdbs/www-data/pdf/AAB8000/AAB8000C247.pdf) · [BOM](../../fabrication/compact/buy.csv) · [Deck drawing](../../exports/Deck.pdf). These designators belong to the host board. AG01's own C4 and C5 have different functions.

* Each is 560 µF ±20%, 6.3 V. The sensitivity uses the 7 mΩ ESR figure at 100 kHz as a constant and 705 µA maximum leakage per part at rated voltage. Confirm the frequency and temperature behavior and the regulator's allowed output network. No loop stability margin has been measured.
* Fit from below, positive to pad 1 at X 47.25, negative to pad 2 at X 49.75. The two Y positions are ±4.25. Silver denotes negative in the viewer. Verify the actual markings against the bottom silkscreen before soldering. Dry fit the pair before installing the servo board. Check lead pitch, protrusion, clearance to the encoder and solder access. Keep the installed envelope within 10 mm below the board and trim the lead projections to the modeled 0.75 mm above it if the joint allows.
* [Clearance calculation](../../results/aj-fit.csv) uses Ø6.8 mm envelopes, nominal centers and other parts' axis-aligned bounds. The nearest encoder board has 0.40 mm radial and 0.60 mm axial separation, 0.72 mm diagonally. The two worst-size cans have 1.70 mm between them. Centering, lead bends, board flex, encoder tolerance and vibration can use up this margin. The [wire check](../../results/af-fit.csv) uses nominal geometry.
* C4 and C5 charge on the input side of U7. Keep their energy upstream of the servo cutoff. The [TPS22990](https://www.ti.com/lit/ds/symlink/tps22990.pdf) input, reverse current during supply loss and shutdown timing need physical instrument checks. The 470 µF in the older gate calculation is an estimate for the combined downstream loads. It is unrelated to the two motor driver capacitors.

## Paired experiment

The first capacitor layout left 7.328 mΩ in the hot servo plane from S.5 to AA2.1. Favoring the inner signal layer and keeping VS and V5 tracks in their respective outer pours reduced this to 4.195 mΩ on the earlier routing. The AF01 AV reroute gives 3.900 mΩ on its finest VS mesh. An intermediate routing split the back plane into separate regions. The [connectivity check](../../compact_plane.py) rejected it. The revised [KiCad DRC](../../results/af-drc.txt) and [ERC](../../results/af-erc.txt) are clean. All modeled ports are connected in every retained mesh. The maximum change between the two finest VS meshes is 0.094 mΩ. This is a numerical convergence measure.

[AJ sweep](../../results/aj-step.csv) · [Grouped results](../../results/aj-power.json) · [Solver](../../aj_transient.py) · [Pulse circuit](AJ.cir) · [ngspice samples](../../results/aj-spice.csv)

The model solves five current paths together using the routed hot resistance matrix. The two additional paths end at the actual capacitor pads. It removes the common 14 mΩ steady regulator term for incremental dynamics and sets initial voltages from the complete hot DC solution. The assumed source current follows the load change after a dead time. There is no active voltage recovery within the 50 µs trace. The input currents and unrelated loads are frozen over each edge. Negative and positive excursions use separate DC bias solutions.

| Assumption | Cases |
| --- | --- |
| Current step | 0.5, 1.5, 3 A total in 1 µs, equal shares or half at one servo and one quarter at each other servo |
| Response | 0, 0.5, 1, 2, 4 or 8 µs latency, 2 µs linear current ramp |
| Effective source ceramics | 25, 50 or 75 µF, 10 mΩ |
| Host pair | Absent, 896 µF or 1,344 µF combined |
| Servo capacitance | 3, 30, 141 or 470 µF combined, divided equally, 40 mΩ per branch |
| Inductance | 30 nH common, 22 nH switched pair, 12 nH per can, 105/85/115 nH at PAN/right/left. Repeat with all doubled. |

The 1,296 rows each take the worst of four splits. The low limit is 4.8 V at the servo terminals. The conservative high screen is 5.5 V across the sampled endpoints. No separate prediction is made for the transistor die, switching ripple, sub-sample spikes or internal servo loads. The [TI TPSM63606 data sheet](https://www.ti.com/lit/ds/symlink/tpsm63606.pdf) does not establish the modeled response for this board.

| Per servo | Inductance | Bare board | Minimum pair | Minimum pair voltage range across screened extremes |
| --- | --- | ---: | ---: | --- |
| 1 µF | Doubled | 18/54 | 18/54 | 4.341–5.827 V |
| 10 µF | Doubled | 45/54 | 54/54 | 4.830–5.338 V |
| 47 µF | Doubled | 54/54 | 54/54 | 4.918–5.311 V |

**The 1 µF cases fail even with both parts.** The pair improves loaded margin for the 10 µF assumption. With 47 µF per servo the bare board also passes these sampled cases. Treat C4/C5 as a population option pending tests with the actual servos. A cable-end voltage collapse calls for local bypass or changes to the cable and load dynamics. Simply increasing host capacitance did not fix it. There is no measured probability of success.

For the 3 A PAN-heavy case with doubled inductances, 8 µs delay, 25 µF at the source, 896 µF on AF01 and 10 µF per servo, the state transition and independent ngspice integrations differ by less than 1 µV across six nodes. They use the same assumptions. The CSV contains incremental volts and the viewer adds the initial DC bias. The earlier [charge-only model](../../results/ag-step.csv) is a separate diagnostic.

## Startup and cutoff

The [screen](../../results/aj-power.json) gives 1.99 A charging the maximum pair and source ceramics with a linear 3.5 ms rise to 90% of the high setpoint and U7 off. Nonlinear startup, cold capacitance, combined pack demand, output short recovery, saturation, reverse energy and compensation are unverified. With a single 52 Ω discharge path, 7 mA injected, 564 µF downstream, the existing hold interval and 1.25 ms closure allowance, voltage crosses 0.5 V in 158 ms. Moving the maximum pair downstream would extend this estimate to 409 ms, beyond the 180 ms screen. This comparison assumes that U7 actually isolates the input.

Use the bench to measure the terminal extremes on all three branches, the regulator output, U7 input and output, startup current, load release, loop response and both disconnect paths. Confirm the thermal and voltage limits before evaluating a robot with moving actuators. Treat the remaining low-pack protection trips as real operating restrictions.

Rebuild the current study with `python project.py compact`. To replay the electrical edge study after the plane solve, run `python aj_transient.py`, `python aj_scope.py --spice` and `python -m unittest test_aj` with the local project tools installed.
