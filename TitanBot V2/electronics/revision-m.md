# Revision M · encoder inspection and turn entry

30 December 2026 · simulation only · [Wheel joint study](../fabrication/hub/assembly.md#the-joint-through-the-screw-line) · [L power and cooling](revision-l.md)

## Decision and evidence

Keep L's regulated motor rail, 200 ms pulse ceiling, cooling schedule, 300 ms encoder stall threshold, 160 ms radio timeout, cup selection and gripper fitting limits. Change the incoming fork inspection and the duration of braking on entry to a pure turn. The [M firmware](../results/firmware-sorted.json) builds as `sorted_3v3`. It is opt-in. No upload or physical qualification has taken place.

| 320-build population | L | M | Smallest optical clearance | Peak shoulder | Longest cooling delay |
|---|---:|---:|---:|---:|---:|
| [K cases, first seed 720000](../results/matched-system.csv) | 320 | 320 | 0.268 mm | 18.33 N | 1,155 s |
| [L validation, first seed 810000](../results/screened-system.csv) | 316 | 320 | 0.302 mm | 16.64 N | 721 s |
| [Independent, first seed 920000](../results/prospective-system.csv) | — | 319 | 0.243 mm | 17.05 N | 1,653 s |

[All 15 previous misses](../results/lot-comparison.csv) cleared. The first two sets are development replays. Only the third set estimates performance on unseen inputs. The exact one-sided 95% lower bound on 319/320 is 98.53% for the modeled population. It excludes actual component qualification, sensor lots with correlated failures, assembly errors beyond these draws, battery impedance acceptance, cable wear and physical reliability. No evidence supports a real-world 90% claim yet.

The one new failure was 920035. Both beam profiles produced 73.157 mm of strafe at 1 ms against a 75 mm minimum. Reducing the dynamics step to 0.5 and 0.25 ms produced 73.115 and 73.486 mm. The miss persists. The [refinement study](../results/lot-refined.csv) covers previous failures and selected extremes, two beams, three time steps and three damping values. All 558 axial checks passed. These are repeated calculations on 31 builds. Cooling for the same 1,200 s of active work added a mean 51.5 s and up to 27 min 33 s on the new builds.

## Incoming B04 inspection

Use the existing [Everlight ITR9608-F](https://www.digikey.com/en/products/detail/everlight-electronics-co-ltd/ITR9608-F/2693865) and PCB. Two earlier channels were too weak behind the masks. One had 0.096825 mm of floor clearance. Depth alone missed those cases. Before soldering, tag up to 12 parts in a fixed order. Measure both slot depths from the tip datum using the shallower side and measure the net open collector current on a dark fixture at 20 mA LED drive and 3.3 V collector voltage. Subtract the emitter-off reading. Include fixture repeatability, calibration and temperature in the absolute uncertainties. Keep the first four qualifying serials in FL, FR, RL, RR order. Stop and hold if four have not qualified by the twelfth. Retain unused pieces in inventory.

| Check | Maximum measurement error | Required lower bound after subtracting error |
|---|---:|---:|
| Slot depth | 0.020 mm | 4.520 mm |
| Net collector current | 0.010 mA | 0.600 mA |

Use [the blank register](../bench/lot-template.csv) and run `python fork_lot.py path/to/readings.csv`. The tool only assigns incoming parts. Repeat final installed gap, threshold, thermal and count checks per the [encoder procedure](encoder/README.md). The [lot model](../fork_lot.py) transfers tip, floor, optical centre, LED forward drop and effective gain together. The 3.3 V supply, resistor, disk and masks remain with each station. The first four and first spare originate from the L streams. New spare draws use increments of 104729. A stock shortage fails the combined build. The [new cohort](../results/prospective-lot.csv) screened 1,727 parts, an average of 5.40 per build, with no shortages. That yield relies on independent samples and provisional gain distributions.

The tip and runout budget gives 5.15 − 0.1475 + 4.52 − 9.38 = 0.1425 mm minimum modeled floor gap at the depth limit. For a broad source, opposite 1.80 mm openings with ±0.03 mm width error and ±0.08 mm placement can leave 1.61 mm of common aperture. A 0.600 mA part at 20 mA, scaled to (3.15 − 1.50) V / 101 Ω LED current with 70% remaining transmission, gives about 153 µA under the uniform 3.6 mm beam assumption. The low gate needs up to 144 µA including leakage. This estimate assumes linear optical scaling and successful registration. The [installed sweep](../results/prospective-screen.csv) includes rim leakage, both beam widths, zero stray through 30 µA and a 50 µA overload control. The worst blocked level in the 30 µA cases was 2.446 V, only 46 mV above the project threshold. Verify actual light, ageing and electrical noise with the harness installed.

The [Everlight sheet, rev 7 p. 3](https://www.everlighteurope.com/custom/files/datasheets/DRX-0000076.pdf#page=3) gives its 0.5 mA minimum at 5 V collector voltage. The stricter 3.3 V sorting criterion here requires measurement. [TI SCES381O, p. 5](https://www.ti.com/lit/ds/symlink/sn74lvc2g17.pdf#page=5) lists rising and falling thresholds at discrete supply values. The existing 0.70 V and 2.40 V screens are engineering targets. Verify switching on each installed board across its actual rail range. See also [Omron's photomicrosensor design guidance](https://omronfs.omron.com/en_US/ecb/products/pdf/en-ph_technical.pdf).

## Controlled transition comparison

The [10 ms controller log](../results/lot-turn-traces.csv) reproduces the stall in L build 810111. The front-right rotor nearly stopped while the other three kept turning. At 3,130 ms its last encoder count was 310 ms old. The controller shut down. With the same brake profile and M sensors the trip persisted. Additional lateral drive helped this case but produced other failures.

Six profiles were compared on fixed development extrema under the broad beam at 1, 0.5 and 0.25 ms dynamics steps. [The records](../results/lot-turns.csv) include three separate L reference runs. Profiles 4 and 5 passed all 18 selected cases each. The longest no-count intervals at drive duty were 300 ms and 220 ms respectively. Profile 5 retains the first 60 ms of brake modulation and shortens the total pure-turn transition from 140 to 100 ms. The original stall case's front-right maximum fell to 130 ms at the 1 ms step. No extra PWM or extended stall timeout is used. The brake changes apply only to a fitted 3.3 V drive with the L supply and thermal guards. Verify stop distance, current, counts and fault shutdown with the actual load before any mobile trial.

## Reproduction

Use the V2 environment and run `python project.py rebuild` for the full workflow. The M-only sequence after generating L and the manufacturing models is

```sh
python wheel_joint.py
python lot_study.py --pilot
python buffered.py matched screened prospective
python seat_response.py matched screened prospective
python validation.py matched screened prospective --lot-refine
python lot_study.py --summary
python project.py firmware
python project.py test
```

The [controller](../src/control.h), [inspection code](../fork_lot.py), [thermal checks](../thermal_guard.py), [force solver](../seat_response.py) and [joint gate](../validation.py) are shared across the named cohorts. Each M cohort contains 640 loaded missions plus release trials, 20,480 impact cases and three temperature-bias checks per build. The two beam simulations and repeated sensitivities do not multiply the number of independent builds.
