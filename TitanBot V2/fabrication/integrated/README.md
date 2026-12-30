# TitanBot V2 O · Installed bearing drive

30 December 2026 · Simulation and inspection drawings · Zero physical trials

[Robot STEP](Titan-V2-O.step) · [Harness STEP](../harness/Harness-K.step) · [Purchases](buy.csv) · [Custom parts](make.csv) · [Installed references](coverage.csv) · [Wheel film](../../renders/rolling-assembly.mp4) · [Test summary](../../results/o-summary.json)

![Integrated robot at the assembly datum](../../renders/integrated.png)

## Inspect the installation

Open the two STEP files at the same origin in millimetres. The harness file includes the distribution boards. Use one set of the O schedules. The [N electrical design](../../electronics/revision-n.md) supplies the single TB-N01 monitor and metered rails. The [bearing drive](../rolling/README.md) uses mode 10. The lab defaults to O bearings. Select O higher drag for a second set of contact assumptions, or N registered for the plain journal comparison. **Wheel** orbits the front right corner. **Studio → Bearing roller** cuts along an O03. **Rim joint** shows the common pilot and key on the earlier N wheel.

| Installation check | Result |
|---|---|
| [STEP reimport](../../results/o-roundtrip.json) | 892 named items, 1,465 valid solids retained |
| [Axle orientation](../../results/o-installed.csv) and [roller placement](../../results/o-cartridges.csv) | All 36 socket heads face the service side. All 144 cores, treads and bearing envelopes agree with their local wheel datums within 0.00001 mm in generated geometry. |
| [Rigid fit](../../results/o-clearance.json) | Zero unclassified overlaps. Three internal PCA9685 supplier-model overlaps remain identified separately. The check uses simplified envelopes for some fasteners. |
| [Wire fit](../../results/o-wire-fit.json) and [per-route distances](../../results/o-jackets.csv) | 124 routes, minimum sampled separation 0.4568 mm at W026. Subtracting the sampling allowance leaves 0.44425 mm. This is a static mesh check. Ties, flex and real solder joints need separate inspection. |

### Rim and roller sequence

1. At 3 s the 1.10 mm annular pilot enters its mating recess. The single key prevents assembly one screw position out. The split line is intentional. The five boss faces should contact. The pilot and key have clearance and do not guarantee alignment of the inclined bearing seats.
2. At 7 s the cross driver enters each M2 screw recess in order 1, 3, 5, 2, 4. The bit and screw rotate together for 13 turns at 0.40 mm per turn. Check all nine empty paths with O06 in the matched pair before loading the rollers. The [gauge trial](../../results/rolling-gauge.csv) is separate from the film.
3. At 36 s load the first preassembled roller. At 39 s insert the smooth journal into the blind support. At 42 s the 1.30 mm hex bit drives the M2.5 × 0.45 section of O03 for five turns. Withdraw the driver before indexing the wheel. The recessed head holds the axle without squeezing the two bearings together. Check the 0.16 mm nominal end float in both directions.
4. The [decoded cross-driver marks](../../results/rolling-video.csv) and [axle marks](../../results/rolling-axle-video.csv) each tracked the commanded turn count within 0.003 turns. [Rim](../../results/rolling-video.json) and [axle](../../results/rolling-axle-video.json) records bind the measurements to the film and chapter files by SHA-256. The signs reflect the viewing direction. The first axle uses its head mark and the remaining eight use the hex handle mark. [Both hands](../../results/rolling-paths.csv) cleared 414 nominal checks and detected 16 deliberate faults. These include symmetric and sampled paths. Deformation, cross-threading and hand access still need bench checks.

The [exported O joint checks](../../results/o-register.csv) cover both wheel hands. At each boss the full 1.30–2.15 mm radius annulus contains material for 0.05 mm on each side right up to the split. This tests for an unintended gap as well as interference. All four wrong clockings produced 3.734 mm³ of key interference each. At all ten sockets, six screw poses taken from the film motion cleared the helix. Displacing a seated screw by 0.20 mm without rotation produced about 1.12 mm³ of interference. Overall, 120 nominal cases passed and all 22 injected faults were detected. Contact pressure and separation under real preload require measurements.

A separate plug has been eliminated. The original pocket lacks depth for a separate threaded stop. A double-ended stud needs a counterhold and clearance for two sockets. The [5 mm socket study](../hub/registered.md#alternative-axle-retention) found interference at both stems on the prior carrier. A different ear or tool could change that result. The [machining and inspection notes](../rolling/README.md#build-the-matched-parts) cover the EZO MR52ZZ, press fixtures, inspection mandrel, residual clearance, shaft and pocket selection. Never mix rim halves after finish machining.

### Select the guide on each drawbar

Measure the installed spring length after seating the cushion. Preserve the spring floor, drawbar, preload datum and nut position. Only the cup rim length varies. The nominal CAD and film show D063 with a 4.80 mm installed spring.

| Measured spring length (mm) | One guide | Pocket depth (mm) |
|---|---|---|
| Under 4.76 | [O08](../rolling/O08-Cup.step) | 4.29 ±0.02 |
| 4.76 to below 4.88 | D063 | 4.39 ±0.02 |
| 4.88 and above | D059 | 4.51 ±0.02 |

Use these limits only within the proposed spring and stack ranges in the [bench plan](../../bench/README.md). Reject excess force, inadequate projection or inadequate travel independently. The [trial selections](../../results/o-trial-cups.csv) include ±0.020 mm readout error. Check the shortest possible cup for force at the stop and the longest for travel. The worst calculated spring force at bottom was 17.933 N against the 18.799 N design limit.

[Original and revised margins](../../results/o-cup-comparison.csv) use the same axial force histories. The cup is stationary and neither version contacts the stop in these 1 ms histories. This allows comparison by subtracting the same excursion from each available travel. The previous rule gave a minimum of 0.01995 mm. The revised rule leaves at least 0.13213 mm across those histories. The main robot mass model retains the reference cup mass. The 53.461 g moving mass excludes the stationary guide.

## Verification and limits

**Thermal hold.** The short motions were repeated with feedback enabled. The temperature, pause and combined columns retain the original scheduled thermal calculation. For the new rise cutoff, blocked inlet failure and D021 bond study see [O cooling](../../electronics/cooling-o.md). The combined tally cannot predict uninterrupted operation with the revised control.

[View the loaded section and free ring](../../renders/D062-section.png). The gold ring in step 10 is [D062](../preload/D062_Cushion.step), one per wheel. Slide it over the D061 hex to the shoulder before fitting the hub. Axial loading from the opposite spring compresses the solid silicone from 2.00 to a nominal 1.80 mm. The hex transmits torque. The cushion reduces axial stiffness at the shoulder. The [CAD contact test](../../test_rolling.py) imports both O01 wheel hands and the D061 and D062 drawings. At first touch both flats cover the free ring face. In the volume-preserving installed model the hub contacts 26.13 mm² and the sleeve contacts 24.70 mm². The sleeve edge chamfer leaves the outermost 0.046 mm of the expanded ring unsupported. Both faces seat without solid overlap. The test also verifies a deliberate 0.05 mm opening. Actual rubber deformation, edge stress, damping, creep and preload require measurement.

**Does the cushion help?** On 30 December 2026 the [paired replay](../../cushion_compare.py) compared the 45 N/mm silicone target with a rigid spacer at the same installed position. Both models use identical spring preload, moving mass, damping ratio, cup travel and input history. Removing the ring and leaving a gap would change the stack and invalidate the comparison.

| Across [15,360 paired replays](../../results/o-cushion.csv) | Rigid spacer | D062 |
| --- | ---: | ---: |
| Median peak force on sleeve shoulder | 15.26 N | 13.13 N |
| Largest peak shoulder force | 23.36 N | 18.29 N |
| Median axial stroke | 0.009 mm | 0.164 mm |
| Cases touching the travel stop | 0 | 0 |

The cushion reduced peak force in 15,134 cases. It increased peak force in 226 cases by up to 2.61 N, including 157 increases at the lowest damping. The tradeoff is more axial motion. Check damping and available travel on the prototype before choosing the compound.

These are 1,280 wheel histories from 320 O broad-beam trials, each replayed at 100, 500, 1,500 and 4,762 N/mm support stiffness and damping ratios of 0.05, 0.10 and 0.15. The [axial model](../../src/axial.h) interpolates 1 ms input over 0.01 ms steps. Motion of the shoulder does not feed back into the robot trajectory. These counts characterize this input grid only. From the V2 folder run `python buffered.py o-trial` to cache force histories, then `python cushion_compare.py`. Use `python cushion_compare.py --check` to verify the archived D062 peaks, strokes and stop forces against [the existing O results](../../results/o-trial-impacts.csv) without the cache.

| Cohort | Combined | Minimum lateral travel | Minimum stop reserve at 1 ms | Hottest scheduled | Longest cumulative pause | Hottest load replay | Longest replay pause |
|---|---:|---:|---:|---:|---:|---:|---:|
| [Original seeds, O](../../results/o-match-system.csv) | 320/320 | 81.734 mm | 0.132 mm | 63.70 °C | 3,401 s | 61.77 °C | 2,531 s |
| [Additional seeds, O](../../results/o-trial-system.csv) | 320/320 | 89.430 mm | 0.155 mm | 63.63 °C | 2,544 s | 61.21 °C | 1,141 s |
| [Same additional seeds, higher drag](../../results/o-drag-system.csv) | 320/320 | 83.681 mm | 0.140 mm | 63.63 °C | 2,544 s | 61.24 °C | 1,161 s |

- The first group repeats 1250000–1250319. Its two beam profiles reproduce all 640 forward, sideways and turn results from the [component study](../../results/rolling-drive.csv) at CSV precision. The other rows use 1630000–1630319 twice. Both informed guide selection. Five of the additional builds required a [second frame](../../results/o-trial-registration.json) and nineteen required a second hinge pair. The results assume inspected bearing fits and fork selection. See [joint checks](../../results/o-trial-joint.csv) for the selected optical gates and failed alternatives.
- The 276,480 spring checks count two beam configurations, four wheel positions, four support stiffnesses, 44–46 N/mm pads and damping ratios 0.05, 0.10 and 0.15. Some loads repeat exactly. [360 selected replays](../../results/o-refined.csv) span 1, 0.5 and 0.25 ms and those three damping ratios. The tightest reserve was 0.10297 mm at seed 1630095, 0.5 ms and 0.05 damping. A 0.003 mm excess over the screening threshold gives little margin for modeling error.
- [Scheduled temperatures](../../results/o-trial-thermal.csv) include ±1 °C sensor bias and twenty active 60 s blocks. New blocks require an indicated temperature at or below 58.5 °C. The table uses separate extrema over biases. The per-build system CSV shows zero bias. Raising logic from 0.70 to 0.90 A changed the additional group's zero-bias peak from 62.287 to 62.852 °C. This is a thermal screen. It does not establish pack endurance or continuous operation.
- The [higher-drag replay](../../results/o-drag-heat.csv) uses 10 ms loss samples, a conservative bridge term, measured-in-simulation currents, a 9 J/K thermal mass and fan cooling. Each block repeats the 7.8 s profile from its beginning. The [scope](../../results/o-scope.csv) joins the 6.25 s driving trial and 1.55 s stationary opening trial with independent initial conditions. It omits switching ripple, actual contact transients and protection latency.
- [Bearing load and strength limits](../rolling/README.md#evidence-assumptions-and-outstanding-tests) still apply. The 35.5 MPa projected PA12 seat pressure needs creep and splitting tests. Verify capture, loosening, thrust capacity, assembled bearing clearance, drag, joint separation, stop travel, current protection and thermal shutdown before powered use. No field reliability estimate follows from these trials.

## Reproduction

From the V2 environment run `python project.py rebuild` to regenerate the simulation inputs, CAD and videos. For the integrated stages with prerequisites present, run the following commands in order.

```text
python rolling_register.py
python registered_build.py --rolling
python integrated_bom.py
python registered_fit.py --rolling
python buffered.py o-match o-trial o-drag
python seat_response.py o-match o-trial o-drag
python rolling_heat.py o-match o-trial o-drag
python validation.py o-match o-trial o-drag --o-refine
python integrated_report.py
python project.py test
```

The raw force and loss buffers are local caches. The reviewed CSVs, mesh hashes, scope samples and regression tests ship in the review archive. Use `python -m unittest test_journal test_rolling` for the focused tests.
