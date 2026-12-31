# Compact V2 · Five leads from AF01 to AA01

31 December 2026 · BD · Nominal CAD and simulated loads · No hardware results

[Try tool access](http://127.0.0.1:8790/#host-leads) · [Cut list](host-leads.csv) · [Suppliers](buy.csv) · [BD02 STEP](BD02.step) · [BD02 STL](BD02.stl) · [Complete CAD](TitanBot-AF.zip)

![J1 laps on AA01 with the servo harness removed](../../renders/hostBD.png)

**With power isolated, do this work on the loose deck after J3 and before the servo plugs.** The front-right cradle obstructs the underside and the pan return W044 passes directly over the last pad. Stop and inspect any suspect joint. Neither the ground connection nor an ordinary continuity beep proves that both returns work.

## What to make

The five wires stay in pin order at 2.54 mm pitch. Each tail enters a plated deck hole. Each opposite end lies flat along a separate 1.70 × 2.20 mm surface land. Dimensions are in mm.

| AF01 | AA01 | Net | Colour | Belden order code | AWG | Jacket length | Finished length |
|---|---|---|---|---|---:|---:|---:|
| AA1.1 | J1.1 | GND | Black | 39122 010100 | 22 | 16.388 | 22.608 |
| AA1.2 | J1.2 | PWM_OE | White | 39126 009100 | 26 | 16.166 | 22.386 |
| AA1.3 | J1.3 | SCL | Green | 39126 005100 | 26 | 16.166 | 22.386 |
| AA1.4 | J1.4 | SDA | Blue | 39126 013100 | 26 | 16.166 | 22.386 |
| AA1.5 | J1.5 | V33 | Yellow | 39126 004100 | 26 | 16.166 | 22.386 |

Use the [buy list](buy.csv) entries BD01 and BD03–BD06. Verify strip quality and actual OD on the supplied lot. Identify both ends if substituting the black AFW2 stock on the four 26 AWG runs. Check the printed pin numbers and net names even when using colour.

The former return shared servo current through 26 AWG and its bend left only about 1.53 mm on the inside. A 0.96 mm stripped bundle for an illustrative 20 AWG alternative would leave only 0.045 mm radial clearance in the nominal 1.05 hole. The selected 22 AWG bundle envelope is 0.80 mm, leaving 0.125 mm. On the four 0.50 mm signal cores the radial allowance is 0.275 mm. Reject splayed strands and oversize bundles. Do not remove strands to obtain a fit.

The two tangent bends use a 6.55 mm centre radius. With 1.44 and 1.18 mm jacket envelopes the inside radii are 5.83 and 5.96 mm. The design screens against 0.22 and 0.18 inch respectively, conservatively applied at the inner surface. Confirm minimum bend limits on the actual lot before forming. The [39122 catalogue sheet](https://catalog.belden.com/techdata/EN/39122_techdata.pdf) gives 0.22 inch. An earlier indexed version of [Belden’s 39126 page](https://www.belden.com/products/cable/electronic-wire-cable/lead-wire-hook-up-wire/39126) gave 0.18 inch. The live page omitted that field at review, so the latter is provisional.

## Preparation and installation

1. Disconnect battery, USB and other sources. Follow the [inspection procedure](../../bench/Harness.md). Prepare an unpowered loose deck and the [J3 power pair](PowerEntry.md). Verify AA2.2 to J3.2 separately while AA1.1 is completely out of its hole. A bare unsoldered tail can touch the barrel. Check each loose lead before joining common nets.
2. Print BD02 and finish curing per the resin instructions. Check the 40 × 23 × 3.50 plate and 10 mm witness spacing. With those marks at the bottom, one dot marks the 1.68 wide black-wire lane on the left, two dots the 1.42 wide signal lane on the right. Both are 1.30 deep. Check the channel width after curing. The bench gauge stays off the robot and away from the soldering iron.
3. Start each lead with 35 mm to hold. Form it with smooth support. Let it relax and check it against its groove without forcing it. Use the short ticks for conductor ends and long ticks for jacket cuts. Lift through the relief. Allow 2.72 bare at the deck and 3.50 bare at the pad. Inspect for cuts and springback. Lengths are CAD targets, with the deck end extending 2.02 beyond the route reference. The decimals do not specify a shop tolerance.
4. Support both boards square on their seats. Lower one preform at a time, keeping the bend in its lane. Confirm tail projection underneath, strand containment and zero preload at the pad. The model puts the tip 0.78 past the centre with 1.81 of solder footprint along the pad and a 0.11 bed. Dry-fit before soldering. Do not use a joint to pull a misaligned board into place.
5. Support the boards while soldering and inspecting both sides. Verify wetting, no lifted pads, no bridges and no exposed strands outside the intended area. Check isolated paths and adjacent pins, then both returns as in the [meter study](../../bench/Harness.md). Inspect the initial joint again after soldering its other end. Reject any wire that loads the land when released. Fit the deck on the chassis and connect the servo harness only after these checks. For rework disconnect power, clear the pan harness for J1 and take the deck off for underside access.

## What the geometry checks cover

- [Gauge exercise](../../results/bd-form.csv) uses the reimported STEP. Both jacket sizes clear the fixture at seven heights each. Offsetting either by ±0.25 causes interference. Actual springback, resin shrinkage and bare-end fit still need a sample.
- [Direct STEP measurements](../../host_access.py) confirm that the deck, tail, jacket, lap and J1 land meet at each intended interface. Intersecting each solder bed face with the land gives 2.2444 mm² on J1.1 and 1.7014 mm² on J1.2–J1.5. The closest other J1 pad or solder joint is 1.07 mm away. These are modeled contact areas. Actual solder coverage and electrical continuity require inspection.
- [Insertion](../../results/bd-seat.csv) checks each bare tail, jacket and unsoldered lap over a straight 12 mm drop. All 15 sweeps clear in the nominal model with the other four wires in place. Conservative swept boxes bound the jacket and lap. The tail uses a swept cylinder. The small 0.032 mm lower bound by a land is a box separation before adding solder.
- [Tool access](../../results/bd-tool.csv) checks five pins, five assembly states and three diameters against installed STEP solids. The 24 mm vertical cylinder touches the top of the selected lap or bottom of the tail. The intended joint is excluded. Diameters 2 and 3 clear both sides before installation. At 5.5 adjacent joints obstruct all five tails and four of five laps. After fitting the harness even the 2 mm approach to J1.5 intersects W044. The front-right cradle blocks all five underside approaches. The loose-deck model keeps other nearby wiring as obstacles. These results cover straight tool space only. Check actual tip shape, heat transfer, fixture, magnification and hand access.
- [Pad placement](../../results/bd-lap.csv) checks 625 offset and skew cases. All 135 combinations within ±0.10 across and along and ±2° stay on the pad, leaving at least 0.0589 mm. Only 345 of all 625 cases fit. [Tail entry](../../results/bd-bores.csv) checks 960 cases. Of those 885 fit, including 270 of 270 with bore ≥1.00, bundle error within ±0.03, tilt ≤1° and shift ≤0.05. The tightest of those leaves only 0.007 mm. Target the nominal 1.05 bore and ≤0.025 shift. These are sensitivity grids, with no assumed error distribution.

## Open AA2.2 and a hot joint

[Compare the returns](http://127.0.0.1:8790/#servo-returns) for the PCB network. At the equal split the change to AA1.1 increases its normal peak share from 0.925 to 1.137 A. The larger wire does not detect an open or make a failed joint acceptable. The DC model budgets a full 35 mm blank and terminal allowances. The separate [heat study](../../results/bd-heat.csv) uses finished copper lengths and independently varied joint resistances.

[Belden 39122](https://www.belden.com/products/cable/electronic-wire-cable/lead-wire-hook-up-wire/39122) and [39126](https://www.belden.com/products/cable/electronic-wire-cable/lead-wire-hook-up-wire/39126) specify 53.1 and 130 Ω/km respectively. The 11 and 6.5 A figures apply in free air at 30 °C. They cannot establish a current limit inside this assembly. The dry insulation rating is 105 °C.

[The solver](../../host_study.py) imposes the highest open-return load plus an assumed 50 mA logic draw, 3.079 A continuously. It solves 40 equal copper volumes with axial conduction and temperature-dependent wire resistance. It uses [C11000 properties](https://www.kanthal.com/products/datasheets/material-datasheets/wire/conductive-wire/c11000-etp/) as a proxy, effective areas 0.326 and 0.129 mm², and a resistance coefficient of 0.00393/K. It deposits all joint heat in the end cells. The deck joint is fixed at 1 mΩ. The land varies from 1 to 25 mΩ. Both ends see the same assumed thermal resistance to a fixed starting temperature. Zero in the end column denotes no heat escape. There is no credit for solder heat capacity or jacket cooling.

At 65 °C start, 160 K/W per end and a 1 mΩ land, the 60 s peak falls from 72.8 to 67.9 °C. The revised lead stays within 105 °C at 1 s in all 48 cases. At 60 s, 35 of 48 stay within the screen, up from 34. Eleven failures have no heat escape. Two have 400 K/W per end and a 25 mΩ land. The hottest of the 18 finite-cooling cases at ≤5 mΩ reaches 80.6 °C. A [mesh refinement check](../../test_bd.py) doubled the copper cells to 80 at 65 °C start and 25 mΩ. The largest change in predicted peak across the six time points and four cooling assumptions was 0.27 °C or less on 22 AWG and 0.83 °C or less on 26 AWG. This tests numerical resolution only. Values past 105 °C are extrapolations. Case fractions are not reliability estimates.

Measure finished bores and loose bundle diameters, rehearse the soldering sequence, and inspect a sacrificial build for pad adhesion and strain. Characterize contact resistance, temperature and vibration on controlled samples before considering operation. Real current profiles, heat sinking, solder fatigue and workmanship remain unknown.

Run `python host_form.py`, `python wire_solids.py --all`, `python compact_paths.py`, `python host_study.py` and `python -m unittest test_bd test_bc test_ba test_az` after regenerating the Compact model.
