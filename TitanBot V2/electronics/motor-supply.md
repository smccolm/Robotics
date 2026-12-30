# Motor supply review

Revision I uses the same 3.3 V hardware with a dedicated [seated_3v3 target](../platformio.ini). On a qualifying direction change, the [controller](../src/control.h) brakes for 80 ms before a pure lateral command of at least 75%. On entry to pure yaw it alternates 10 ms of braking with 10 ms of coasting three times, then brakes for 80 ms. Other transitions retain 140 ms. Link loss and range trips retain full braking for 250 ms. See [DRV8833 table 1](https://www.ti.com/lit/ds/symlink/drv8833.pdf) for high/high shorted and low/low coast. Verify actual pin transitions, switching transients, current and winding temperature on a protected fixture. Separate pin writes can expose intermediate states. [Compiled only](../results/firmware-seated.json). See [matched trials](../results/spring-transitions.csv) and [holdout](../results/pulse-system.csv).

Revision G adds [lateral compensation](../fabrication/wheel.md#matched-motion-comparison) only in the fitted 3.3 V configuration. Full-scale strafe can reach 75% duty. The original forward and turn limits, standalone scope fixtures and older comparison populations retain their earlier settings. See [new motion trials](../results/sorted-broad.csv) and [first-article gates](../bench/README.md). The selected population's largest modeled winding current was 0.598 A. This short-run peak does not bound stalls, locked rollers or long thermal duty.

**29 December 2026 · mounted candidate · physical release on hold**

The [3777 motor](https://www.adafruit.com/product/3777) has a published 3–6 V operating range. Limiting the duty command leaves the bridge's full voltage on each driven pulse. This review uses |6 V| as a conservative terminal pulse screen including negative excursions. The manufacturer has not specified a reverse transient limit here. Passing this screen cannot qualify a motor.

## Proposed bench configuration

The candidate uses one [Pololu D24V25F3, #2849](https://www.pololu.com/product/2849), line B56, as a **separate 3.3 V motor supply** upstream of both DRV8833 VM inputs and their local reservoirs. The controller's 3.3 V bus remains dedicated to logic. Keep the independent servo and logic converters on B21. Preserve the source protection and actuator disconnect in the [wiring study](wiring.md). B56 is now installed on [D048](cassette.md). B57 is an external 5 V comparison only. Keep all three converter outputs separate.

```mermaid
flowchart LR
  A[Protected source and master] --> B[Shunt]
  B --> L[Logic converter]
  B --> C[Independent actuator cutoff]
  C --> D[5 V servo converter]
  C --> E[Motor regulator B56 on D048]
  E --> F[Dual bridge A and reservoir]
  E --> G[Dual bridge B and reservoir]
```

[TI DRV8833 Table 2](https://www.ti.com/lit/ds/symlink/drv8833.pdf) defines the PWM states. The slow-decay proposal shorts the winding through the low-side FETs between drive intervals. The [firmware mapping](../src/bridge.h) drives forward as 1 and inverted duty, reverse as inverted duty and 1. Zero coasts, dedicated timed braking drives both high, inhibit deasserts the driver request. [PlatformIO](../platformio.ini) builds the original [titan](../results/firmware.json) and separate [motor_3v3](../results/firmware-3v3.json) images. No upload. Verify actual memory configuration, switching polarity, dead time and paired non-atomic LEDC writes against synchronized scope traces. The compiled variant has no motor rail sensor and cannot identify the connected supply.

## Comparing the same 240 sampled builds

[Paired data](../results/regulated.csv) · [Summary](../results/regulated.json) · [Original](../results/acceptance.csv) · [Scope CSV](../results/vm-scope.csv)

| Motor supply | PWM | Fit, motion, stop, retention and release | Highest positive driven voltage | Lowest recurring off voltage | Hard cutoff minimum |
|---|---|---:|---:|---:|---:|
| Direct 2S reference | Fast | 235 / 240 | 8.63 V | −9.57 V | −9.55 V |
| [5 V B57](https://www.pololu.com/product/2851) | Fast | 230 / 240 | 5.63 V | −6.37 V | −6.35 V |
| 5 V B57 | Slow | 238 / 240 | 4.94 V | −0.30 V | −6.38 V |
| 3.3 V B56 | Slow | 238 / 240 | 3.26 V | −0.20 V | −4.55 V |

The motion count and switching measurements come from separate simulations. Voltage screening is a design-level check, outside the mission count. Five-volt fast decay missed eight motion sequences. Slow decay cleared them. Both slow variants missed two releases. Only the 3.3 V option met the chosen terminal pulse screen, so it advanced to a fresh holdout. Select **Motor rail** while the twin is idle to repeat the motion with the selected model. Changing the rail resets the plant. **Oscilloscope → Motor voltage** compares all four traces.

[vm_scope.py](../vm_scope.py) generates [pack](vm-pack.cir), [5 V fast](vm-fast.cir), [5 V slow](vm-slow.cir) and [3.3 V slow](vm-low.cir) ngspice netlists. Four aligned 20 kHz bridges switch at 59% duty into 4 Ω and 190 µH stationary windings. Voltage sources are at 8.4, 5.2 and 3.432 V. The regulator ports cannot sink current. Assumptions include 42 mΩ effective output path, 940 µF reservoir, 28 mΩ combined ESR, two 180 mΩ switches and ideal commutation. All gates open at 1.325 ms while the source remains present. Extrema use the adaptive solver samples. The shared trace uses 0.1 µs interpolation. This omits converter control dynamics, real switching delays, lead resonances, spinning motor regeneration and the physical cutoff opening the supply itself.

## Independent 3.3 V trial

[320 new builds](../results/motor-holdout.csv) · [Statistics](../results/motor-holdout.json) · [High-resistance replay](../results/motor-hot.csv)

Seeds 93000–93319 were separate from tuning. Of 320, **293 passed on the first pair** of drag washers. Twenty required a replacement attempt during fitting. **311 passed with one spare allowed**. Four failed release, three failed the chassis check and two rejected both washer sets. Neither motion nor release was retried. The one-sided 95% exact binomial lower bounds are 88.55% and 95.14% **inside this model**. Peak simulated winding current was 0.537 A. Minimum motor rail was 3.129 V. Peak time-averaged regulator load was 0.814 A. The lowest forward and strafe distances among simulated motions were 137 and 100 mm.

[regulated.py](../regulated.py) uses the periodic RL solution with signed back EMF and integrates charge returned to an assumed non-sinking output reservoir. Input power includes the converter loss. Supply accuracy ±4% and typical efficiency 85–95% are from Pololu. The assumed 32–60 mΩ path, 0.8–1.3 V dropout, capacitance variation ±20%, grip, load and friction priors require measurement. Each mode uses the same modeled chassis, torque pair and controller sequence. A failed insert screen counts against the cohort even without running a motion. The electrical model is averaged over each 1 ms mechanical interval. Long-duration power and thermal results in the lab describe the original pack case.

TI warns of increased on-resistance below 5 V. The [sensitivity run](../results/motor-hot.json) repeats the **same 320** using TI's 2.7 V, 85 °C resistance values of 350 mΩ high side and 300 mΩ low side. The combined drive path increases from 360 to 650 mΩ and the recirculation path to 600 mΩ. The minimum strafe falls from 100.1 to 98.0 mm. The pass count stays at 311. This is a resistance sensitivity test. It cannot demonstrate thermal survival or add independent trials.

## Installed wiring and revised release

The first cohorts above are historical controls. The mounted [power cassette](cassette.md) adds the measured route lengths and contact allowance in the twin. With the hot bridge and the same stationary release, [309/320](../results/motor-installed.json) passed on new draws. After the [paired release study](../results/opening.json), [317/320](../results/motor-wide.json) passed in a second, independent cohort. The corresponding [case data](../results/motor-wide.csv) include two failed chassis fits and one rejected washer set. The observed 3.107 V minimum at VM is a time-step mean. Transient, thermal and long-duration results above still use their original test circuits. Real converter instability, connector heating and contact bounce could change the outcome.

## Release conditions

Keep the prototype isolated. Check the motor manufacturer’s pulse limits, inrush into both reservoirs, protection coordination, actual driver bias and power sequencing at lower VM, independent manual restart inhibition and absence of backfeed. Establish braking, rail overshoot and switching phase on instrumented dummy loads. Measure real converter dropout, thermal response, capacitance stability, rotor inertia, gearbox friction, shaft loads, winding parameters and stopping distance before evaluating a powered prototype. Follow the [bench plan](../bench/README.md). No orders, fabricator acceptance or physical evidence are recorded.
