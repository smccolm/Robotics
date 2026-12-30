# R power and temperature response study

Reviewed 30 December 2026. **Simulation only. Keep traction disconnected.** This controller option uses the [Q01 paired probe board and Q02 ceramic inserts](../paired/README.md), the existing INA260 pack monitor and the [O drive](../../fabrication/integrated/README.md). Firmware target [response_3v3](../../results/firmware-response.json) was compiled without upload. O remains the base drawing set.

## What changed

Two nearby thermistors can both come loose and agree on the wrong temperature. Q compares them with each other. R retains that check and also compares heating and cooling with recent measured input power. In the matched poor-deck simulation with both right probes loose, Q allowed 108 of 640 cases to cross 67 °C. R stopped all 640 at 20 s. This intervention has a cost in normal use.

Open **Digital twin → Motor rail → 3.3 V · R power watch** in the [local lab](http://127.0.0.1:8790/). Arm the simulation and select **Q/R/S · Both probes lift after 4 s** under **Fault injection**. Repeat on **3.3 V · Q paired probes** after resetting the fixture. Compare the stop, probe readings and rearm state. The live fixture imposes a hot site and a contact change on sensor inputs. Use **Power & cooling → R · Dual loss** for an independent replay of a thermal trajectory. In that example contact falls from 95% to 25% over 239–240 s and R trips at 240.20 s.

## Completion and temperature

The screen tracks the hottest of five simulated package surfaces through the last active tick. An uninterrupted completion requires the full 1,200 s schedule and no surface above 67 °C. A stop interrupts the mission even if it prevents overheating. The surface screen cannot establish junction temperature, battery condition or mechanical reliability.

| Fresh set of 160 schedules | Q completed | Q above 67 °C | R completed | R above 67 °C |
| --- | ---: | ---: | ---: | ---: |
| Normal, current deck | 156 | 0 | 141 | 0 |
| Normal, proposed finish with installed geometry | 158 | 0 | 150 | 0 |
| Adverse, current deck | 19 | 18 | 0 | 0 |
| Adverse, proposed finish with installed geometry | 24 | 16 | 0 | 0 |

On the current deck, 12 normal R runs stopped on the filtered cooler driver, three on insufficient driver response and four on the existing temperature check. The proposed finish kept all 141 original completions and added nine. Its ten interruptions comprised five cooler-driver warnings, three insufficient responses and two temperature trips. **150/160 is a simulation result for one assumed finish. No real-world success probability follows from it.**

In the current-deck adverse set, 87 runs would have crossed the screen without cutoff. The duty limit tripped first in 127 runs including cases where a contact fault had yet to occur. Zero excursions cannot be interpreted as detection of every fault. After each R stop the model continues the load to the next whole second, then simulates five minutes with logic and fan operating, idle servo demand and 0.175 W at each bridge. The highest adverse post-stop surface was 63.47 °C on the current deck. This omits a stalled fan, retained motor load and unmodelled internal hot spots.

[Variable-load histories](../../results/r-validation.csv) · [Summary and 10 s traces](../../results/r-validation.json) · [Generator](../../response_validation.py)

### How the cases were selected

- [Matched replays](../../results/r-schedules.csv) reuse 18 Q sets of 640 histories. Both controllers completed 636/640 nominal and 607/640 stress runs with ceramic inserts. The [older inlet fixture](../../results/r-inlet.csv) holds other sites at ambient. All 180 R runs stopped on insufficient warm-up at 20 s, too early to credit the later blockage.
- [Development cases](../../results/r-challenge.csv) vary coupling, loading, meter and ADC error, warm starts and abrupt or gradual faults. Q exceeded 67 °C in 100 of 544 cases. Two earlier R checks allowed 48 and two excursions respectively. The current R implementation allowed zero, completing only 100 cases versus 306 on Q. All 64 warm starts were interrupted. These cases informed tuning.
- [Variable-load validation](../../response_validation.py) first used 160 normal and 160 adverse histories for development, then separate seeds 2300000–2300159 and 2400000–2400159 for the table. The earlier fixed-side rule completed 61 of 160 fresh normal schedules. The current rule follows load changes between drivers. Cooling alternatives reuse each fresh schedule and its errors. The 1,920 rows include repeated scenarios and do not represent independent robots.
- Normal air spans 25–36 °C with rear cooling of 0.055–0.14 W/K and 9–16 s rest intervals. Adverse air spans 32–36 °C with 0.028–0.052 W/K and 3–13 s rests. The load sequence, side changes, heat paths, coupling, meter bias and sensor lag vary. Adverse cases include intact sensors and both probes losing contact on one side, at the rear or everywhere. Pack voltage is prescribed from 8.25 to 7.15 V. These replays exercise the thermal and power logic with synthesized inputs. The complete vehicle dynamics and battery chemistry are outside this experiment.

## What the controller measures

The [watch](../../src/response.h) runs in the [10 ms loop](../../src/control.h) after arming. It consumes the pack voltage and shunt current readings and two banks of five temperatures. The simulated true hot spot is available to the evaluator only. The normal Q scan, blower and drive interlocks remain active.

Each elapsed interval uses the meter reading at its end. R adds 50 mV and 50 mA for the upper estimate, subtracts them for the lower estimate, clips negative current to zero and rounds power outward to whole milliwatts. It accumulates integer microjoules in 100 ms buckets. The long window retains 60–60.1 s and the short window 19.9–20 s after warm-up. Regeneration does not cancel past demand. The ±50 mV and ±50 mA total errors are assumptions including the [TI INA260](https://www.ti.com/lit/ds/symlink/ina260.pdf#page=17) register steps of 1.25 mV and 1.25 mA. These estimates cannot bound an unseen transient between samples.

| Cause in telemetry | Stop rule |
| --- | --- |
| 1 · Input energy | Upper energy reaches 660 J, or accumulated excess over 10.4 W reaches 120 J. Below 10.4 W the excess falls toward zero. |
| 2 · Driver response | With at least 170 J of lower-estimate demand over the short window after 20 s, the sum of the two driver pair means has risen less than 6 °C from startup. |
| 3 · Sudden loss | At one site both readings fall at least 4 °C over two seconds. Compare every 200 ms. |
| 4 · Missing evidence | Invalid meter or paired scan, implausible power or interval above 30 ms. A bus or probe trip can also be reported. |
| 5 · Logic response | Under the same short-window load test, the logic pair mean has risen less than 3 °C. |
| 6 · Cooler driver | After the load test has activated, the 60 s filtered minimum of the two driver means reaches 49 °C and climbs at least 15 °C from its baseline. |
| 7 · Rest time | Upper power exceeds 7 W for more than 55 s in the long window. The nominal minute has 47 s of work and 13 s of rest. |
| 8 · Gradual loss | Under the short-window load test, the sum of the two 30 s filtered driver readings falls at least 4 °C from its peak. The peak resets when long-window energy falls below 450 J. |

The [telemetry packet](../../src/main.cpp) carries `guard` in this order — cause (0 means clear), upper energy in J, lower energy in J, summed driver rise, shared drop, logic rise (all °C), cooler side (0 right, 1 left, 2 pending) and seconds above 7 W. Trip 14 indicates energy or duty. Trip 15 indicates a response fault. The [capture parser](../../capture.py) preserves the raw fields.

A trip commands zero PWM and releases braking. Monitoring continues through idle and STOP. STOP and ARM cannot clear a latched cause. Power loss or controller reset erases the history, including any trip. Inspect and cool the system before reset. Restart requires a valid scan and a new neutral ARM command. This is a software inhibit. It leaves the battery connected and depends on shared power, the controller and its bus.

## Why the pulse circuit stayed on the bench

The [BIPM thermistor guide, §4.2](https://www.bipm.org/documents/20126/41773843/Guide-SecTh-Thermistor-Thermometry.pdf/87e2fdc8-14fc-e977-918e-b801752d06a0#page=8) discusses self-heating. [EP4492023B1](https://patents.google.com/patent/EP4492023B1/en) describes a related contact test. The [ngspice model](pulse.cir) adds 4.7 kΩ across the 22 kΩ pull-up for 2 s with 3.3 V excitation and 100 nF filtering. The approximation uses 14.015 kΩ at 37 °C and β = 3454 K from the [SEMITEC series data](https://www.semitec-global.com/uploads/2022/01/P8-F-micro-Thermistor.pdf), and an assumed 0.15 mJ/K thermal capacity.

Two beads at 30 °C each have 0.88 mW/K total conductance. One sends 95% of its heat to the intended package. The other sends only 25% there and the rest to nearby cold metal. Both rise 0.33 °C with less than 0.00000001 ADC count difference during the pulse. A bead with only 0.22 mW/K rises 1.30 °C. Once the target reaches 50 °C the bonded and misplaced beads read 49.67 and 35.53 °C at the end. A pulse can reveal some changes in thermal coupling while missing contact with the wrong object. No heater switch was added to Q.

[Waveforms](../../results/r-pulse.csv) · [Pulse summary](../../results/r-pulse.json)

## Candidate D002 finish

The [D002 bridge](../../fabrication/parts/D002_Bridge.step) is CNC-machined 6061-T6, 264 × 86 × 3 mm. [Zhang et al., Journal of Heat Transfer (2020), Fig. 7](https://www.sfu.ca/~mbahrami/pdf/2020/Z.%20Zhang%2C%20M.%20Collins%2C%20E.%20Lau%2C%20C.%20Botting%2C%20M.%20Bahrami%20-%20The%20Role%20of%20Anodization.pdf#page=6) report emissivities of about 0.03 for machined aluminum and 0.89 for black Type II anodized 6061 in their experiment. Treat both as test inputs. [Xometry](https://www.xometry.com/finishes/) offers dyed Type II anodizing. Request a quote for a matched pair with the finish and dimensional tolerances specified after treatment. Identify all bonding pads, electrical contacts, datums, threads and precision fits to mask on a marked drawing. Finish selection awaits a physical comparison. The current model files, BOM and render still show the original D002.

The [visibility calculation](../../response_finish.py) samples each broad face at z = 43 and 46 mm. Its mesh area of 21,794.50 mm² per face agrees with the drawing area of 21,794.24 mm². Four scrambled Sobol sets of 8,192 cosine-weighted rays per face give 65,536 paths. The installed pass traces 6,087,297 retained O triangles, with envelopes for 165 Q components and segments of 144 routed leads. Exclude the bridge itself and superseded sensor and bond parts. The partial pass omits the kit, leads and many complex parts. The box pass encloses the installed parts and cable segments in 34,253 boxes.

| Occlusion model | Top clear | Bottom clear | Effective area | Added W/K | R normal completions |
| --- | ---: | ---: | ---: | ---: | ---: |
| Boxes | 15.78% | 12.14% | 60.85 cm² | 0.03508 | 148/160 |
| Installed | 17.51% | 16.98% | 75.18 cm² | 0.04334 | 150/160 |
| Partial | 43.97% | 28.58% | 158.13 cm² | 0.09116 | 153/160 |

At 41 °C facing a 31 °C room, the linearized blackbody coefficient is 6.703 W/(m²·K). Multiply by the effective area and the emissivity change of 0.86. This estimates direct heat exchange with a uniform room. Internal reflections, other component temperatures, edge faces and masking are omitted. The original heat path might already include radiation. The three calculations are sensitivity cases, with no guarantee of a physical bound.

Doubling the assumed plate conductance gave 154 completions. Halving the board thermal resistance gave only 129, with 29 insufficient warm-up trips. Better heat transfer can invalidate the warm-up thresholds. Validate them again after any material change.

[Ray counts](../../results/r-view.csv) · [Areas and replicate variation](../../results/r-view.json) · [Physical verification plan](../../bench/README.md#r-power-and-contact-checks)

## Reproduce

Use the [V2 environment](../../README.md). Run `python project.py electronics` to regenerate the ngspice trace and `python project.py firmware` to compile the targets. Run `python project.py test` for all models and regressions. To replay the R studies alone with the existing Q geometry and electronics exports, run the following in the V2 folder.

```text
python response_pulse.py
python response_study.py
python response_trials.py
python response_finish.py
python response_validation.py
python -m unittest -v test_response
```

The [tests](../../test_response.py) check timer wrap, power history, telemetry, fault latching, the live double-lift fixture, ray accounting and the replay counts. The [full regression record](../../results/regression.txt) is software evidence. No firmware was installed and no physical qualification entry was created.
