# Compact V2 power leads and servo board installation

Reviewed 31 December 2026 · BA · Unbuilt

[Servo input animation](http://127.0.0.1:8790/#servo-input) · [Lead dimensions](power-entry.csv) · [Parts and suppliers](buy.csv) · [Gauge STEP](BA04.step) · [Gauge STL](BA04.stl) · [Complete assembly](TitanBot-AF.zip)

![J3 cutaway with both supply leads fitted](../../renders/powerBA.png)

Fit AA01 before the tool bridge. AA2.1 (red) goes to J3.1 on VS. AA2.2 (black) goes to J3.2 on GND. The switched downstream supply is VOUT. The three output headers are J4 to J6. Check the [terminal schedule](terminations.csv) against board markings before stripping.

**Before closing both ground connections**, verify AA2.2 to J3.2 before inserting AA1.1 in the deck. Check the AA1.1 wire separately. See the [five host leads](Host.md). A continuity beep can remain after either lead fails. See the [inspection sequence and resistance model](../../bench/Harness.md) and [compare the two paths](http://127.0.0.1:8790/#servo-returns).

## What changed

[Belden 83008](https://www.belden.com/products/cable/electronic-wire-cable/lead-wire-hook-up-wire/83008) lists 1.5 mm nominal OD and 6.1 mm minimum bend radius. The design applies that limit conservatively at the inside surface using larger jacket envelopes. Dimensions below are in mm. The blanks include trimming allowance and stay in the same length bins used for the electrical calculations.

| Run | Old centre radius | New centre radius | Jacket OD used | Inside radius | Rough blank |
|---|---:|---:|---:|---:|---:|
| AA2.1 and AA2.2 | 2.94 | 7.32 | 1.64 | 6.50 | 35 each |
| BAT1 | 6.86 | 7.40 | 1.80 | 6.50 | 105 |
| BAT2 | 8.316 | 7.40 | 1.80 | 6.50 | 115 |

The first three paths were too tight under this interpretation. BAT2 now follows BAT1 more closely. Measure the actual XT30 solder cup depth before trimming either battery blank. The dimensions in [power-entry.csv](power-entry.csv) distinguish jacket length, bare ends and the routed length between reference points.

## Bench sequence

1. Disconnect all power. Check J3 orientation against the [Phoenix Contact 5442248 drawing, page 6](https://www.mouser.com/datasheet/3/507/3/phoenix-contact-5442248-en.pdf#page=6). Check the two pins at 3.5 pitch on a loose AA01 before populating a batch. The 0.9 × 0.5 rectangular post has only 0.035 mm nominal corner clearance in a 1.10 finished hole. Measure plating, corner radii and pin position. Stop on any binding.
2. Print and post-cure BA04. Check the 10 mm centre-to-centre witness marks, the 1.82 wide by 1.30 deep channel, and both 1.10 finished bores at 3.50 pitch. Gauge the holes after finishing. Reject an oversize or misaligned gauge. The tool stays on the bench.
3. Prepare one red and one black lead from J01 and J02. Form the two curves with smooth support and check springback against the open groove. Use the short ticks for conductor ends and long ticks for jacket cuts. The nominal finished length is 30.75 including 23.03 of insulation, 2.72 bare at the deck and 5.00 bare at J3. Lift each lead out using the relief under the bend. Inspect for nicks or stray strands.
4. Support the loose two-pole block as directed by [Phoenix Contact](https://www.phoenixcontact.com/en-us/products/printed-circuit-board-terminal-bc-350x9-2-gn-5442248). Insert the bare ends to the jacket, check polarity and secure each at 0.22–0.25 N·m. Verify the blade fits and check actual delivered torque at the bit. BA01 to BA03 are candidate bench tools. At 23.5 cN·m, the [Tohnichi RTD60CN](https://www.tohnichi.com/wp-content/uploads/specDim-RTD.pdf#page=1) nominal ±3% range alone gives 22.8 to 24.2 cN·m. Check calibration, adapter retention and wear before relying on this margin. Never set torque by counting the illustrated turns.
5. Check the two bare deck tails together in BA04. They should enter straight without forcing. Inspect any refusal for pitch error, splay or tilt. The tool screens the preform only. Dry-fit both leads into the actual deck, keeping the board square. Stop if the board rocks or a tail needs to be pulled sideways. Verify the film seats and both ends protrude before soldering. Solder and inspect [the five host leads](Host.md) while the deck is loose. Install remaining plugs, loom and tool bridge afterwards.
6. With power isolated, inspect solder wetting, insulation clearance, shorts between nets and correct polarity. Check each conductor separately for continuity from deck to corresponding input land. Test one sacrificial set for retention, contact resistance and heating under controlled loads before accepting a harness. Recheck after cycling and vibration. Record measurements and build identity. No physical readings are available yet.

## Evidence and limits

[Clamp motion](../../results/ba-jaws.csv) follows the [tension sleeve principle](https://www.phoenixcontact.com/en-us/technologies/connection-technologies/screw-connection). The housing envelope and strip length come from the catalogue. Internal bar, screw, sleeve, blade fit, clipped 0.96 conductor envelope, 0.50 travel and 0.40 thread pitch are estimates. The simulation couples 1¼ turns to sleeve lift and tests feed, clearance and contact with 538 solid comparisons. A single driver lifts to 8.01 mm above the highest modeled part before moving to the second screw. It assumes a rigid guided tool. It does not resolve threads inside the purchased block, strand deformation, clamp force, hand clearance or solder quality.

[Seating](../../results/ba-seat.csv) checks vertically swept bounding boxes on the installed STEP, then the two tails in their holes. The nominal radial gap is 0.17. The animation holds AA01 still and raises the deck for the same relative motion. **Bridge first** shows the rejected approach. J4.2 reaches the bridge after 5.02 mm of lift and overlaps it by 1.2288 mm³ at 12 mm. This is one demonstrated collision. The clear approach assumes the bridge and other loose wiring are absent.

[Alignment trials](../../results/ba-alignment.csv) sweep 540 combinations of finished hole, bundle diameter, offset, pitch error and tilt. The calculation puts errors in the same direction and projects each tilted bundle over the bore depth. A nominal 1.30 deck hole accepts 0.96 straight wire. Across all cases 172 clear the deck. The first 1.20 gauge admitted 48, of which five bound under an extra 0.05 lateral shift. The revised 1.10 gauge admitted 15 and all 15 cleared with that shift. It can reject viable leads. These are deliberately adverse combinations, with an ideal gauge and a bounded transfer error. They give no production yield or reliability estimate.

Run `python wire_solids.py --all` for installed wiring and assembly checks, or `python power_fit.py` for this study alone in the V2 environment after the installed assembly and wiring audit, then `python -m unittest test_ba test_az`. The [study](../../results/ba-entry.json) includes STEP and wiring hashes, the gauge, contacts and 1,001 animation positions.
