# V · What reaches the jaws when a write stops early?

Reviewed 30 December 2026. **Simulation and an unflashed ESP32-S3 build. Keep actuators disconnected.** V uses the [TB-U01 board](README.md), [kit changes](../../fabrication/window/kit.csv), screened B21 setting and O bearing chassis. The complete O STEP and default live drive still specify B08. V changes the controller and plant model. No claim of physical yield follows from these runs.

[Controller](../../src/verified.h) · [Firmware integration](../../src/main.cpp) · [Binary fingerprint](../../results/firmware-verified.json) · [Timing model](../../verified_pwm.py) · [Mission results](../../results/v-control.json) · [Bench procedure](../../bench/README.md#v-scope-capture)

## Reproduce the fault

In the [lab](http://127.0.0.1:8790/) open **Logic → V · Interrupted write**. The plot aligns the rising edges so the widths are easy to compare. The original U right jaw starts at count 224. Moving the offset from +96 to +100 µs moves its falling edge from count 512 to 511. A STOP after data byte 11 leaves the new low byte FF and old high byte 02, giving 767. The resulting 543-count pulse lasts 2,651.37 µs. The intended pulse lasts 1,401.37 µs.

The [NXP PCA9685 data sheet](https://www.nxp.com/docs/en/data-sheet/PCA9685.pdf), pages 16 and 25, permits a STOP after writing a subset of channel registers with OCH clear. The model assumes each channel takes its new values at the end of its LOW interval. Verify this timing, address increments and bus recovery with a scope on the actual board. This experiment covers complete acknowledged bytes and a STOP. It excludes malformed bits, a stuck clock, unintended addressing, silicon faults and analog glitches.

V keeps LED3 at counts 32–48 and pan at 96. Both jaws now start at 160. Every active falling edge lies between 256 and 511, so replacing a low byte alone cannot mix two different high bytes. Pan retains its last verified low byte when entering FULL_OFF. V limits the jaw offset change to 8 µs per verified 10 ms update while enabled. It checks mode and prescale at setup, writes LED0–2 in one burst, then compares all 16 bytes including LED3. A transfer error or mismatched bank drops permission and latches a fault until restart. Inspect the cause before resetting. In the simulator, clearing the injection alone leaves the trip latched.

| [Register sweep](../../results/v-prefix.csv) | U | V |
| --- | ---: | ---: |
| Pan widths outside either requested endpoint | 641,601 | 0 |
| Jaw widths outside either requested endpoint | 12,580 | 0 |
| Pairs with one jaw updated and the other unchanged | 185,536 | 185,536 |
| Largest pair sum deviation from 614 counts | 257 | 3 |

The [search](../../verified_study.py) uses the compiled encoders. It checks 1,602² pan state pairs at the one prefix that can tear OFF and all 219² jaw requests at 13 possible prefix lengths. Each row counts cases, with repeated widths across commands. A separate comparator test detected 128 single-bit flips in one readback bank.

**One mixed pair can still reach the servos.** After byte 7 the left jaw may have updated while the right jaw retains its old value. For the +96 to +100 µs example, 128 of 4,096 clock origins delivered that pair, with up to 7.8125 µs error relative to 3,000 µs. Readback cannot undo a pulse already delivered. See the [aligned widths](../../results/v-edge.csv) and [event times](../../results/v-events.csv). Check simultaneous jaw current steps on the bench.

## A control loop that stops responding

At 100 kHz the ideal wire time for five sensor reads followed by the PWM write is 3.51 ms. Readback raises that to 5.22 ms, or 6.57 ms with three telemetry reads. These figures omit CPU, scheduling, clock stretch, driver waits and extra start/stop time. The [Arduino ESP32 2.0.17 HAL](https://github.com/espressif/arduino-esp32/blob/2.0.17/cores/esp32/esp32-hal-i2c.c#L165) passes a timeout to the [ESP-IDF 4.4.7 driver](https://github.com/espressif/esp-idf/blob/v4.4.7/components/driver/i2c.c#L1376-L1392). That driver applies a [one-second minimum](https://github.com/espressif/esp-idf/blob/v4.4.7/components/driver/i2c.c#L64) to the event queue wait. An event may arrive earlier. The 2 ms Wire request cannot guarantee a 2 ms actuator shutdown.

V reserves [timer group 0, timer 0](https://docs.espressif.com/projects/esp-idf/en/v4.4.7/esp32s3/api-reference/peripherals/timer.html) for a 1 ms poll assuming 80 MHz APB and divider 80. Drive and braking permission expire 19 ms after the last accepted publication. The interrupt clears GPIO8 and raises GPIO47. A late publication also tests the deadline, so it cannot re-enable outputs while an interrupt is pending. An intentional inhibit cancels the timer's armed state. The compiled V ELF places the callback, driver handler, clock reader and critical section functions in instruction RAM and the state in internal data RAM. This inspection cannot bound interrupt latency.

The [stall test](../../permit_trial.py) exercises the shared C++ expiry logic across 1,000 poll phases, two starting times including unsigned rollover, and assumed service delays of 0, 50, 500 and 2,000 µs. All 8,000 expired and rejected renewal. The separate gate simulation freezes the task after 300 ms of commands while the PCA keeps clocking. With renewal supervision absent, 50 more pairs pass in the next second. With supervision, up to two more pairs pass.

| From last valid publication | Worst simulated delay |
| --- | ---: |
| MCU revokes permission | 21.999 ms |
| RUN low, 80 sample phases | 41.937 ms |
| Power switch command low | 72.597 ms |
| VOUT below 0.5 V at 220 µF, full charge bound | 201.643 ms |

[Stall traces](../../results/v-stall.csv) · [Summary](../../results/v-stall.json). The last row adds the slowest RC release and a 253 Ω discharge from 5.08 V to the assumed interrupt delay and expiry time. All 320 challenges at 470 µF exceeded 250 ms **from publication**, and also exceeded the 250 ms dwell measured from inhibit. Measure total capacitance, decay, backfeed, command gaps and ISR latency. This timer shares the MCU, clocks and power supply. A masked interrupt or failed MCU can defeat it. Retain the independent, manually reset energy disconnect. Never delay that disconnect to finish a pulse.

## Loaded motion

Under **Digital twin → Motor rail**, choose **3.3 V · V verified PWM** and run the **50 g payload trial**. The live model passes the compiled controller's requests through the same encoder, clock, RC, sample gate and power model as the trials. The mechanics consume a complete pulse pair at the next 10 ms boundary. Telemetry displays the sampled gate and latest decoded pair. The reported voltage is an estimate. See **Logic → V · Payload timing** for the stored trajectory.

In a separate run use **Jaws checked**, **Arm at neutral** and the byte 7 or readback injection. Observe the trip and allow time for discharge. Reset to start a new simulation. Use **Servo PCB → Deck fit** to inspect the U01 installation.

| [Trajectory set](../../results/v-missions.csv) | Outcome |
| --- | --- |
| Broad and narrow encoder beams on the same O specimens | 320/320 each |
| Slow and fast gate assumptions on reused specimens | 32/32 each |
| Byte 7 interruption during motion and readback corruption | 64 failed missions, 64 latched trips |
| Byte 7 interruption during opening | 32 failed missions, 32 mixed pairs and latched trips |

Across the 704 intended trajectories the simulated 50 g token stayed in the jaws after radio loss at 3.6 s and neutral rearm. It fell 25 mm between 230 and 480 ms after the release request at 7.1 s. The lowest active servo terminal was 4.951 V and peak modeled pack current was 2.267 A. All 96 injected failures ended with servo power and modeled torque disabled. Retention during a short simulation does not establish that a suspended load will stay put. The 800 rows reuse the same 320 modeled units. The interrupt study is separate from the trajectories.

The [trial inputs](../../verified_trials.py) vary clock phase, ±50 ppm, B21 settings of 5.04, 5.06 and 5.08 V, gate thresholds, capacitance and bus delay. Nominal assumptions include 750 µs supply rise, a 4.8 V decoder cutoff, 200 ms command memory and lumped capacitor charge averaged over 10 ms. Measure peak current, real decoder behavior, load drift, brownout, rail separation and simultaneous motor and servo stress. The previous continuous pack limit still applies. The [qualification ledger](../../bench/units.csv) remains separate.

## Replay

Use the V2 Python environment and the existing O trial inputs. The first command runs all 800 trajectories. The two studies rebuild the timing evidence. The final commands check the results and compile all bench images without uploading.

```text
python verified_trials.py
python verified_study.py
python permit_trial.py
python -m unittest -v test_verified
python project.py firmware
```
