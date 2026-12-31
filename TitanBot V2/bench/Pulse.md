# AY · Hardware expiry of motor and servo permission

31 December 2026 · AF01 AV · Simulation and ESP32-S3 build · Unbuilt

[Timing lab](http://127.0.0.1:8790/#control-timing) · [Host trials](../results/ay-pulse.csv) · [Recovery](../results/ay-resume.csv) · [Electrical results](../results/ay-gate.csv)

**Keep the actuators disconnected during initial checks.** The motor pulse uses the existing ESP32-S3 and Z02. A loss of the peripheral clock together with control and interrupt service leaves both outputs active in the model. An independent energy disconnect and a catch under suspended loads remain necessary. There is no physical stop-time result.

The [BB reset study](Reset.md) tests an optional second countdown against this common failure and follows the output voltages to the motor and servo receivers.

## What drives the pins

[The compact firmware](../src/main.cpp) reserves MCPWM group 0, timer 0, operator 0 and generator A. Wheel duties stay on LEDC. The [register setup](../src/pulse_permit.h) divides 160 MHz by 16 and 10 for nominal 1 µs ticks. The up counter repeats every 20,016 ticks. Only a software sync can raise the output. It reloads the counter to 20,000 minus the requested pulse length. Compare A at 20,000 and peak at 20,015 both force low. Counter rollover has no action. No outside or periodic source is selected for sync.

GPIO8 routes this output to Z02 ENABLE. GPIO47 routes its inverse to SERVO_OE during motion. During braking GPIO47 stays on its static high latch. On STOP or a fault the controller immediately selects the static low and high GPIO latches, independently of the state of the generator. A hardware pulse ending removes logic permission. Mechanical motion and the AA01 power switch have their own dynamics.

## Boot and recovery

Both pins remain on the static latches for two startup reloads. The checks read actual count, raw compare status, input levels and elapsed time. Startup fails closed on a missing sync, missing compare, stopped counter, half rate, twice rate and both 1% rate errors in the fixture. These checks cannot prove the output waveforms. Each publication also checks the new counter phase and pin levels after a nominal 2 µs delay.

The 1 ms interrupt records its service time. A gap over 2.5 ms while permission is armed latches a failure on return. The task checks before renewing and before disarming. The interrupt checks before updating its timestamp. A subsequent ARM cannot clear the latch. Isolate power, investigate the cause and reset before a fresh inspection. STOP still inhibits the outputs.

## What changed under identical commands

![Permission drops during a simultaneous task and interrupt stall](../renders/pulseAY.png)

[AW](../results/ax-previous.json) used the 19 ms software watchdog. [AX](../results/ax-software.json) added command and scan deadlines. [AY](../results/ax-compact.json) also bounds the output with a hardware pulse. The [host fixture](../timing_board.cpp) compiles each actual control loop. [The peripheral model](../pulse_board.h) interprets writes to the relevant registers. The model advances the hardware counter even when the control task and 1 ms service routine are suspended. Time advances in integer microseconds with fractional counter carry. Analog propagation is a separate study below.

In **Freeze after update**, the last command is 150.404 ms old as the scan starts. Both processors in the comparison publish at 5.474 ms. The CPU and interrupt service then stop. AX still drives both requests at the end of the 40 ms trace. AY cuts them at 9.340 ms, before command expiry at 9.596 ms. **Timer blocked before update** starts the interrupt failure one scan earlier. AY detects a service gap during that final scan and refuses to renew.

| Test | AX software | AY hardware |
|---|---:|---:|
| Still enabled after interrupt loss before the update | 400 / 400 | 0 / 400 |
| Still enabled after the post-update freeze | 400 / 400 | 0 / 400 |
| Timely loss-of-link brakes with servos inhibited | 400 / 400 | 400 / 400 |
| Late drive renewals after a delayed transfer | 0 / 2,800 | 0 / 2,800 |
| Updates accepted near the scan deadline | 88 / 402 | 88 / 402 |
| Cases with late powered nonzero writes in that sweep | 0 / 402 | 0 / 402 |

Each build ran 10,818 single-scan checks plus 40 bus-cost cases, 300 display traces and 64 continuous runs. [AY continuous results](../results/ax-run-compact.csv) include 5,994 control scans per minute at 30 µs synthetic overhead per transfer and 5,328 at 650 µs in the zero-offset case. At 800 µs all eight sessions inhibited the first update. These costs do not reproduce the Wi-Fi scheduler. The eight sequential duty writes retain the provisional 100 µs allowance from [AX](Timing.md).

## Timing margin and counter failures

Each pulse ends nominally **256 µs before the earlier of command expiry and 19 ms from publication**. A responsive link-loss or range brake uses its own 250 ms expiry and the same 19 ms refresh limit. The shorter pulse can reduce available actuation time, especially near a deadline. The firmware checks at least 32 µs remain beyond the advance and reserves half that guard for preparing the sync. That check cannot exclude all preemption between the last clock read and the peripheral write.

We changed the modeled peripheral rate after issue to 990, 999, 1,000, 1,001 and 1,010 kHz. Each rate used 100 fractional counter positions in each of three states. These are deliberately injected errors. No board drift distribution was assumed.

| Margin study | Cases late | Worst lateness | Smallest positive lead in final design |
|---|---:|---:|---:|
| [32 µs advance](../results/ay-early.csv) | 300 / 1,500 | 159 µs | — |
| [256 µs advance](../results/ay-pulse.csv) | 0 / 1,500 | 0 µs | 67 µs |

- With compare suppressed, the peak event still cut the pulse in all 100 tests. No wrap renewed permission during the subsequent 250 ms.
- With the counter stopped and interrupt service still running, the software watchdog acted up to 996 µs after its 19 ms target. A separate bridge fault forced an immediate mux change in all 100 stopped-clock trials. A missed sync or a frozen counter during renewal tripped the readback check.
- With the peripheral frozen **and** software unable to run, the model stayed enabled in all 100 cases. Both pins depend on one clock and one output. No claim of an independent safety channel is made.
- During development we observed that the resumed task could wake the stopped bridges for braking. After adding the service check, [96 recovery cases](../results/ay-resume.csv) kept the output low following recovery and latched the fault. The trials vary pause, command age, STOP arrival and which context resumes first. In 76 cases the hardware had already cut the output before service resumed. The remainder exercised earlier recovery.

## Local receiver voltages

![Simulated edge with four times the wiring capacitance](../renders/gateAY.png)

Open **Timing → Receiver volts**. The top traces are the Z02 inputs. Below, L and R are the two [B34-equipped SLP inputs](../fabrication/compact/Drivers.md) relative to their own ground. The third trace is the active-high inhibit at AA01 U2. The vertical dashed line indicates the start of the modeled pin transition.

[The circuit generator](../pulse_scope.py) reads the [Deck](../results/Deck.xml), [Z02](../results/Return.xml) and [AA01](../results/Edge.xml) netlists, checks the harness endpoints and connects the four NANDs from the U1 pin assignments. The [ngspice 44.2 deck](../electronics/return/Pulse.cir) starts in steady drive. A nominal 2 ns pin transition starts at 100 ns. We plot time relative to that transition. Each case includes two separate 1.818 kΩ local pull-downs, 44.65 kΩ carrier pull-ups to 3.432 V, a 10 kΩ inhibit pull-up and the controller-side biases. The driver internal pull-down is omitted. We assume 35 Ω pin source resistance, 65 Ω gate output resistance, unloaded levels 0.08 and 4.4 V, 40 pF per NAND node and 80–120 pF external loads. The high-capacitance case multiplies only external loads by four.

[TI SN74AHCT132](https://www.ti.com/lit/ds/symlink/sn74ahct132.pdf) informs the 0.5 V falling and 2.1 V rising input screens. [TI DRV8833](https://www.ti.com/lit/ds/symlink/drv8833.pdf) specifies 0.5 V maximum for a guaranteed low on nSLEEP. We use 2.74 V from the 4.5 V DBV row of [TI SN74LVC1G14](https://www.ti.com/lit/ds/symlink/sn74lvc1g14.pdf) as a conservative test level for the rising edge at the 3.3 V receiver. This is a chosen screening threshold. The actual switch point must be measured.

| Modeled electrical case | Both SLP inputs ≤0.500 V | AA01 input ≥2.740 V |
|---|---:|---:|
| Nominal transition | 40.9 ns | 19.6 ns |
| Four times external capacitance | 138.4 ns | 50.1 ns |
| GPIO47 stuck low | 40.9 ns | 50.6 ns |
| GPIO8 stuck high | Missed | 19.6 ns |
| Both pins stuck active | Missed | Missed |
| AA01 inhibit lead opens at transition | 40.9 ns | 1,097.4 ns |
| Driver ground 450 mV below Z02 | Missed | 19.6 ns |

The last case settles to 0.5026 V at both drivers. This challenges the available low-level margin and does not predict a 450 mV shift in the robot. The [sampled traces](../results/ay-scope.json) use lumped capacitance and behavioral NANDs with no internal propagation delay. Crossings come from the full transient. They cannot specify actual gate delay, physical stopping distance, servo rail decay or payload retention.

## Measurements before operation

1. With the pack disconnected, check the physical [driver assembly](../fabrication/compact/Drivers.md) and continuity through Z02. Verify the two local B34 resistors and AA01 inhibit pull-up. Keep all motors, servos and payloads disconnected. Use current-limited logic power with a separate manual disconnect for instrumented trials.
2. Record GPIO8, GPIO47, Z02 J1.6, each local SLP and AA01 U2 pin 2 with suitable isolated measurement channels. Check all levels against local ground. Verify that the disconnected startup test emits no pulses at the pins and the first approved neutral request generates the expected complementary pair. Check the brake case with OE held high.
3. Measure timer reload timing, the eight duty updates and shutdown under Wi-Fi, camera and I²C activity. Capture the 1 ms interrupt gaps and check the 2.5 ms assumption. Verify no unwanted low or high transition at a refresh or a wrap. Preserve raw traces including any failed trials. The simulator can suppress interrupts and the peripheral clock. No hardware fault-injection build has been flashed.
4. Complete the [AX checks](Timing.md#measure-before-driving) including receiver levels through reset. Check the actual system under controlled load only after resolving independent energy isolation. A high inhibit request alone does not remove stored energy.

## Sources and reproduction

Reviewed 31 December 2026 against the installed Arduino-ESP32 2.0.17 / ESP-IDF 4.4.7 toolchain. See Espressif's [S3 register definitions](https://raw.githubusercontent.com/espressif/esp-idf/v4.4.7/components/soc/esp32s3/include/soc/mcpwm_struct.h), [low-level timer and generator operations](https://raw.githubusercontent.com/espressif/esp-idf/v4.4.7/components/hal/esp32s3/include/hal/mcpwm_ll.h), [matrix signal numbers](https://raw.githubusercontent.com/espressif/esp-idf/v4.4.7/components/soc/esp32s3/include/soc/gpio_sig_map.h), [GPIO routing fields](https://raw.githubusercontent.com/espressif/esp-idf/v4.4.7/components/soc/esp32s3/include/soc/gpio_struct.h) and [MCPWM timing description](https://docs.espressif.com/projects/esp-idf/en/v4.4.7/esp32s3/api-reference/peripherals/mcpwm.html). The implementation targets this S3 register layout and reserves the entire group. Recheck addresses and clock configuration after changing chip or toolchain. In the original 756,240-byte AY build, checkPermit resides at 0x403755c0. Its three calls target the critical-section entry, clock reader and critical-section exit in IRAM. The shared window begins at 0x3fc9c098. MCPWM0 resolves to 0x6001e000. Internal RAM placement alone provides no timing bound.

From the V2 environment, run `python timing_study.py` for AY, then `python pulse_scope.py --spice` with the project Docker image and `python -m unittest test_ax test_ay`. For the previous builds use `python timing_study.py --software` and `python timing_study.py --previous` with both commits available in Git. The [browser tests](timing.cjs) use Playwright and Chromium. The packaged results include both historical runs. All results here are simulated or compiled. The [physical test ledger](units.csv) has no measurements from this work.
