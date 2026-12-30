# AD · Levelling the four Mecanum drives

30 December 2026 · Unbuilt prototype option for the [AC carrier](../rear/README.md) and [AB fingers](../jaw/README.md)

[Mounted assembly](Mount.step) · [Parts and suppliers](kit.csv) · [Height table](grades.csv) · [Separated parts](../../renders/AD-separated.jpg) · [Hex drivers](../../renders/AD-drivers.jpg) · [Physical checks](../../bench/README.md#ad-wheel-loads)

![Front left drive on the four original pillars](../../renders/AD-mounted.jpg)

## Why the previous robot sometimes fell short

The heavier rear assembly passed the planned missions but missed the sideways travel target three times in a further 320 simulations. With rigid axles, small roller and wheel height differences let one diagonal carry most of the weight. The [experimental Mecanum slip study](https://www.jkspe.or.kr/journal/view.php?number=6426) motivated checking contact loads. All forces below come from the TitanBot model.

In the worst of the three replays, the front right and rear left wheels carried about 20 N between them. The other two together averaged just 0.50 N. Changing the height of each axle by 0.050 mm in opposing directions brought that second pair up to 5.30 N. The same robot then cleared the 75 mm threshold. The simulated AC controls, drive limits and acceptance tests stayed the same.

## Select the parts

1. Start with G4 at all corners. On a height fixture, measure each loaded projection from the keel underside to the roller tangent in millimetres. Support each corner independently at a repeatable load near 5 N. Average over complete wheel rotations and record runout. A common flat floor with a free chassis cannot yield four independent readings. Check parallelism, datum repeatability and temperature.
2. In **Digital twin → Motor mounts** enter FL, FR, RL, RR. Compute (FL − FR − RL + RR) / 4. Divide by 0.025 mm and round to the nearest integer, halves away from zero. If any reading is outside 13.5–16.5 mm or the code is outside −4 through +4, reseat or rematch and measure again. The viewer disables grade downloads for invalid input.
3. For FL and RR use G(4 + code). For FR and RL use G(4 − code). Keep AD01 and AD02 at each corner on the same grade. A thicker shoe raises the axle and reduces projection. For example, 14.755, 14.848, 14.916 and 14.762 give G2 and G6. Download the [G2 bridge](AD01-G2.step) with its [0.900 mm shoe](AD02-G2.step), and the [G6 bridge](AD01-G6.step) with its [1.000 mm shoe](AD02-G6.step).
4. Recheck after seating and conditioning. Verify actual load sharing on four force plates. The simulated readings use the mean radius offset as a proxy for a fixture measurement. The micron-level seating accuracy is an assumption that needs testing.

The selector previews nominal geometry and downloads. Select **3.3 V · AD levelled wheels** for the live example. It uses the wheels and selected heights from build 1250165 with the lab's other initial settings. Changing preview fields leaves this run intact. **Logic → AD · Wheel loads** shows the recorded paired trial. Live gauges average up to 100 ms of roller force.

## Assembly and service

[Mount.step](Mount.step) has 25 solids including a 76 × 35 mm section of D001, the motor envelope and through shaft, four D004 posts and eight screws. It shows a front corner at G4. Translate local Y by +25.5 mm for left or −25.5 for right. Reflect X for rear locations. Z starts at the underside of D001. The [smaller reference](AD.step) omits the mounting hardware. The original O robot STEP predates this kit.

With power disconnected and the deck accessible, retain the four D004 posts and their lower screws. Remove both D005 ties and D006–D008 at each motor. Seat AD02 between the posts, locating the half-round cutouts around the forward pair on the front drive. Support the [3777 gearbox](https://www.adafruit.com/product/3777) on the shoe. Fit two AD03 pads into the bridge pockets over the flat part of the case at X 61 and 78 mm. The old X 96 pad bore against a curved surface. Seat AD01 on all four pillars. Start all four B06 M3×8 screws by hand and tighten progressively in a cross pattern. Verify post threads, seating torque, case distortion, shaft freedom, encoder clearance and lead strain relief before closing the deck.

**Separate** shows four 2.48 mm across-flats hex pilots following the screws through 5 mm of nominal engagement at 0.5 mm per turn. Use the slider to inspect insertion and separation. This is an access illustration. It does not establish torque, thread start or a production tooling sequence. The [axial path checks](../../results/ad-station.json) for G0, G4 and G8 give at least 0.30 mm shoe to post, 0.45 mm case to post and 0.20 mm screw shank to hole. For one G4 upper joint, [nine sampled positions](../../results/ad-driver.csv) include fractional turns, last thread engagement and free withdrawal. At these positions the threaded screw has no common volume with the pillar, bridge or hex bit above the numerical tolerance. The centered pilot gap is 0.010 mm per flat. This local check excludes the upper deck, handle reach, tool misalignment and the very small rotation needed to take up the gap under load.

Machine AD01 and AD02 in 6061-T6. [PCBWay CNC](https://www.pcbway.com/rapid-prototyping/CNC-Machining/) is a candidate supplier. Quote the thin shoe, lapping and final inspection separately. The opposed anti-roll lands have only 0.005 mm nominal clearance to the case before loading. Gauge each housing and adjust the lands to actual stock. Any unintended bearing, preload loss or crushed housing rejects the assembly. The calculated net addition per motor ranges from 6.82 to 6.98 g. Simulations allow 8 g per motor.

Die cut the [AD03 pad](AD03.dxf) from unbacked firm PORON 4701-50-30045-04, Rogers 2304466, as listed on [page 4 of the manufacturer catalogue](https://www.rogerscorp.com/-/media/project/rogerscorp/documents/elastomeric-material-solutions/poron/english/product-availability/17-082-poron-polyurethanes-product-availability-brochure.pdf). Request samples and a cutting quote from [Stockwell](https://www.stockwell.com/poron-data-sheets/). The [free pad](AD03.step) is 8 × 12 × 1.14 mm with R0.65 corners. The ideal installed thickness is 0.855 mm. Select 1.12–1.16 mm stock and measure force after conditioning. The model's thickness window is much narrower than the manufacturer's tolerance. The [thin 480 kg/m³ data](https://tools.rogerscorp.com/documents/956/ems/poron/PORON-4701-50-Firm.pdf) give 207–415 kPa at 25% deflection with 269 kPa typical. Availability, process yield and long-term compression set remain open.

## Clearance and structure

The [90 part pairs](../../results/ad-seat.csv) across nine grades gave 45 intended contacts and no positive volume over the numerical tolerance. A 24 mm window and 1.1 mm reinforcing rib leave [W035](../../results/ad-jackets.csv) closest at 0.466 mm across 144 harness paths. The check deducts the jacket radius, half the 0.05 mm sampling step, 0.001 mm for curve approximation and 0.120 mm for motion at motor leads. The last 16 mm near each terminal follow the moving endpoint in the preview. The closest [other rigid envelope](../../results/ad-adjacent.csv) is the encoder at 1.848 mm. The encoder board stays fixed. Only the phase correction is modeled for the new height. Repeat the optical test across the entire shifted path. Check real cable slack, vibration and connector bodies.

The [108 linear static solutions](../../results/ad-fea.csv) use G0, G4 and G8, 1.55, 1.1 and 0.8 mm mesh targets, clamped post seats, E = 69 GPa and ν = 0.33. Two pressure patches share load through plate compliance and a linear foam approximation at 25% squeeze. On the finest mesh, pads alone supply 35.04–86.17 N, maximum displacement is 0.0163 mm and peak von Mises stress is 32.64 MPa. An additional 125 N on the outboard land near the axle gives up to 0.0856 mm displacement and a volume-weighted 99th percentile of 49.30 MPa. The local peak of 151.44 MPa is mesh sensitive.

Across [320 simulated load histories](../../results/ad-reaction.csv) peak vertical axle force was 23.64 N and peak in-plane force 14.55 N. The maximum estimated stop reaction was 53.60 N assuming 34 N centered pad load, an 8.4 mm supporting half-width and a 15.1 mm reaction arm. This estimate excludes separate case inertia and sliding. The rigid drive solver does not feed plate deflection, foam creep, friction or stop contact compliance back into wheel height. An overload calculation cannot certify this joint. Measure these effects under alternating loads.

## Sideways motion and interruptions

![Paired roller forces during the one second strafe](../../renders/AD-loads.jpg)

[Trial summary](../../results/ad-study.csv) · [Paired raw data](../../results/ad-paired.csv) · [Refinement](../../results/ad-refine.csv) · [Force traces](../../results/ad-view.csv)

| Simulated build | AC travel at 1 ms | AD travel at 1 ms | FL / RR | FR / RL |
|---|---:|---:|---|---|
| 1250165 | 67.562 mm | 160.592 mm | G2 | G6 |
| 1250233 | 74.802 mm | 159.145 mm | G2 | G6 |
| 1250305 | 71.220 mm | 153.774 mm | G2 | G6 |

* In the original 320 paired cases, missions improved from 317 to 320. Minimum sideways travel increased from 67.562 to 135.802 mm. Mean time with all four wheels above 0.25 N in the one-second strafe rose from 346.6 to 618.5 ms. Minimum stand gap was 0.425 mm.
* Across the three problem cases at 1, 0.5 and 0.25 ms, AC missed 8 of 9, extra mass alone missed 7 and reversing the correction missed all 9. The selected and stressed fits each cleared all 9. At 0.25 ms build 1250165 went from 57.553 to 160.920 mm. Simultaneous loading went from 0 to 709.5 ms. Traces average forces over 10 ms. The count uses individual solver samples.
* The [planned runs](../../results/ad-plan.csv) passed 704 intended missions and latched off on all 96 fault injections. The [fresh builds](../../results/ad-new.csv) used seeds 1930000–1930319 and a separate [incoming lot](../../results/ad-lot.csv). Simulated uniform reading and seating errors of ±10 and ±8 µm gave 320 passes. Repeating those builds at ±25 and ±20 µm gave 320 passes. Worst travel was 115.465 and 112.728 mm respectively. **Stress build 1930046 still had zero simultaneous four-wheel loading** despite 151.026 mm sideways travel.
* [960 simulated interruptions](../../results/ad-cuts.csv) branch from the same 320 fresh builds at 2.00 s. They cover 1001 and 2660 µs cuts with the modeled tail plus a 1001 µs cut with a 9 ms tail, at 0.5 ms resolution. Maximum downward token movement was 2.616 mm, below the 25 mm drop threshold. Longer decay, temperature and actual grip conditions still require tests.

## Rechecking after tightening

A second measurement is useful as a **flag for inspection**. [Replays](../../results/ad-recheck.csv) start with the same 320 builds at each of the two error settings, including their realized mounting errors. They add independent ±10 µm reading errors to the installed projections. The calculated correction adds to the current signed code. The [two rules](../../results/ad-gauge.csv) compare rounding at half a grade (12.5 µm) with leaving the assembly alone unless the diagonal residual exceeds 20 µm in magnitude. Each changed assembly is rerun twice, once preserving the mounting errors and once redrawing all four seating errors. Unchanged results are carried forward. No rule uses mission outcomes to choose a grade.

* The 20 µm rule flagged 5 of 320 ordinary builds and 34 of 320 stressed ones. The half-grade rule changed 61 and 104 respectively. All groups still met the movement criteria. For ordinary builds the 20 µm rule retained 207 ms minimum simultaneous loading. With fresh seating errors the half-grade rule reduced that minimum to 108 ms.
* Stressed build 1930046 measured +24.97 µm residual. Returning from G3/G5 to G4/G4 increased simultaneous loading from zero to 737 ms with fixed offsets and 738 ms with fresh seating errors. Sideways travel rose from 151.0 to 173.1 or 169.2 mm.
* Six of the 34 flagged stressed builds lost simultaneous contact time when reseated. Build 1930213 fell from 312 to 13 ms. For this reason, verify actual roller loading after every adjustment. The 20 µm threshold is exploratory. The lab selector assumes the initial G4 reference. Do not use a second reading as an absolute grade.

These are conditional simulations on shared models. There are zero measured AD builds. No physical success probability follows from these counts.

## Reproduction

After the O and AC inputs are prepared, run these commands with the project environment from TitanBot V2. The full rebuild includes this sequence.

```text
python saddle_cad.py
python saddle_station.py
python saddle_fit.py
python saddle_fea.py
python saddle_trials.py
python saddle_load.py
python saddle_recheck.py
python saddle_report.py
python -m unittest test_saddle
```
