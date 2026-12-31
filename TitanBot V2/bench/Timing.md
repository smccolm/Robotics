# AX · Control timing on AF01 AV

31 December 2026 · Historical AX software comparison · No board tested

The current build adds [AY hardware expiry](Pulse.md). The timing lab defaults to AX versus AY. This page preserves the earlier AW versus AX results.

[Interactive comparison](http://127.0.0.1:8790/#control-timing) · [AX traces](../results/ax-software.json) · [Previous traces](../results/ax-previous.json)

![The command expires inside a stalled control task](../renders/timingAX.png)

The AX control task stall trace starts with a command that is already 150.404 ms old. Move the cursor between 9.820 and 24.820 ms. The revised path has dropped motor enable and raised servo inhibit. The earlier path still permits both. Choose **Timer blocked before update** and inspect AX for the counterexample. The software has no way to change a pin during this simultaneous stall. The trace ends at 40 ms with permission still asserted. It cannot establish a maximum stop time.

## What changed

The previous 19 ms watchdog started at the last output update. Nothing had armed it during the first sensor read on a fresh ARM. A delayed yet successful transaction could enable neutral outputs 31.486 ms after starting the scan. The same watchdog could extend past the end of a drive command. These are separate deadlines.

- The [compact loop](../src/main.cpp) timestamps packet receipt after the read. A delayed STOP still passes the version and length checks. A motion frame cannot take effect from a receive path that has already consumed the scan budget.
- The [time checks](../src/drive_window.h) use the start of the control invocation, including radio processing. A 10 ms limit applies to issuing outputs. The code checks the time before preparing the outputs, again after the servo transaction and finally inside the lock when asserting permission. It reserves 100 µs before the pin updates. An overrun rejects the update and drops permission. Check for BUS (7) during diagnosis.
- The timer checks unfinished scans as well as the absolute expiry of the currently published command. The 160 ms period begins at the echoed controller millisecond. A new packet cannot extend the old outputs until the next accepted update. A responsive controller can still publish a fresh servo-inhibited brake for up to 250 ms on link loss or an unsafe forward range. The 19 ms watchdog remains active after the scan finishes.
- The ISR uses a 64-bit monotonic timestamp for its absolute limits. The foreground maps the echoed 32-bit milliseconds to that clock using unsigned elapsed time. This keeps millisecond rounding from extending the command. The 19 ms watchdog still uses unsigned microsecond differences.

## Evidence from the installed toolchain

The build pins Arduino-ESP32 2.0.17 and ESP-IDF 4.4.7. [Wire](https://github.com/espressif/arduino-esp32/blob/2.0.17/libraries/Wire/src/Wire.cpp#L474) passes its timeout to the [I²C adapter](https://github.com/espressif/arduino-esp32/blob/2.0.17/cores/esp32/esp32-hal-i2c.c#L233). The [driver event loop](https://github.com/espressif/esp-idf/blob/v4.4.7/components/driver/i2c.c#L1378-L1396) allows a wait of at least its one-second alive interval for completion events. An interrupt can return much earlier. A 2 ms Wire setting alone cannot bound this path. The fixture injects delays directly and makes no prediction of hardware fault duration.

[Arduino timekeeping](https://github.com/espressif/arduino-esp32/blob/2.0.17/cores/esp32/esp32-hal-misc.c#L154-L162) derives milliseconds from the microsecond timer. The [timer API](https://docs.espressif.com/projects/esp-idf/en/v4.4.7/esp32s3/api-reference/peripherals/timer.html) informs the interrupt setup. In the [AX ESP32-S3 image](https://github.com/smccolm/Robotics/blob/019657dd53bfcb0296a7aabfaad250ce67a91283/TitanBot%20V2/results/firmware-compact.json) the timer callback at 0x403755cc calls the clock reader and critical-section entry and exit. State starts at 0x3fc9c0a8. Addresses depend on this exact build. RAM placement cannot bound interrupt latency. The [LEDC writes](https://github.com/espressif/arduino-esp32/blob/2.0.17/cores/esp32/esp32-hal-ledc.c#L82-L98) are sequential. The chosen 100 µs reserve is two 20 kHz periods and requires measurement.

## Same inputs on two firmware builds

[Earlier source](https://github.com/smccolm/Robotics/tree/e76c1f5e6f699d66478e31318a8d11734dbfe696/TitanBot%20V2/src) · [Host board](../timing_board.cpp) · [Cases](../timing_study.py) · [Regression checks](../test_ax.py)

Both runs compile the actual compact setup, loop, command receiver, sensor code, frame encoder, readback and timer callback into a native executable. The host provides synthetic peripherals, a single-threaded event clock and deterministic interrupt delivery. It boots with outputs inhibited, warms the temperature and fan checks, subscribes, acknowledges inspection and arms through the packet path. The moving cases request reverse motion after the warm-up. The fixture provides a fixed 11.4 V, 0.4 A, nominal probes, simulated tach and wheel ticks, and no sonar echo.

Five two-byte reads, a 12-byte servo update and 16 bytes of verification consume 58 bytes including addressing and registers, or 522 clocks including acknowledgments. At 100 kHz, 30 µs overhead per transfer, 20 µs to check the packet and 3 µs per motor pin, the ordinary output update finishes at 5.474 ms. The trigger costs an additional 12 µs when due. Feedback and inertial reads can follow. The diagrams show synthetic bus occupancy and pin state. They exclude analog transitions, converter dynamics, actual duty latch phase and mechanical coast.

| Condition | Earlier | AX |
|---|---:|---:|
| Late first permissions after a 26 ms pause | 2,800 | 0 |
| Late drive renewals after a 7.5 ms pause | 2,800 | 0 |
| Late brake renewals after a 9.2 ms pause | 400 | 0 |
| Timely link-loss brakes with servos inhibited | 400 | 400 |
| Maximum extra time beyond command expiry with timer service | 16.170 ms | 0.994 ms |
| Still enabled at trace end with both task and timer blocked | 400 / 400 | 400 / 400 |
| Boundary cases with powered nonzero writes at or beyond 10 ms | 72 / 402 | 0 / 402 |

The delayed arm and drive sets each use seven transfer positions, 100 timer phases and four starting clocks including microsecond and millisecond wraps. The boundary set uses 201 pauses at 1 µs intervals on each of two paths. Checking only the final permission still left 21 late-write cases in an intermediate simulation. Reserving time before writing eliminated these in that sweep and accepted 88 of 402 updates. Interrupt masking during individual pin writes remains a risk. The timer can notice a deadline only when it executes. A high EN indicates permission and is also used for active braking. It does not identify shaft torque.

The original 10,418 checks per build include adverse controls. AY adds 400 cases frozen after the update. The expanded interface uses 15 examples at 20 timer offsets. The additional offsets sample the same simulation model.

## Continuous operation

[AX runs](../results/ax-run-software.csv) · [Earlier runs](../results/ax-run-previous.csv) · [Single scans](../results/ax-software.csv)

The fixture invokes the outer loop consecutively, including its short waits. The actual code determines when to begin the next scan. Each run returns the newest clock echo on the next invocation. It requests a constant drive, then sends STOP. There are eight overhead levels, four timer offsets and two starting epochs including the millisecond wrap. Runs end at 60 seconds or when the controller leaves active drive. A long diagnostic transaction can lower the scan rate even when that scan issued the outputs on time.

| Added cost per transfer | Completed scans in first nominal minute | Longest active loop | Latest successful update |
|---:|---:|---:|---:|
| 0 µs | 5,973 | 7.464 ms | 5.276 ms |
| 30 µs | 5,993 | 7.764 ms | 5.486 ms |
| 70 µs | 5,992 | 8.164 ms | 5.766 ms |
| 150 µs | 5,984 | 8.964 ms | 6.326 ms |
| 250 µs | 5,989 | 9.964 ms | 7.026 ms |
| 400 µs | 5,804 | 11.464 ms | 8.076 ms |
| 650 µs | 5,323 | 13.976 ms | 9.826 ms |
| 800 µs | Interrupted on scan 1 | 10.964 ms | None |

Timer offset zero and start epoch zero are shown. The explicit 1 ms task waits and integer millisecond scheduling account for non-monotonic scan counts at low cost. At 800 µs the previous build kept renewing beyond the nominal scan time. AX inhibited the outputs in all eight runs. The final column in the CSV measures the full invocation containing the final STOP, including any later housekeeping. Use the GPIO events in the single-scan test to study the simulated pin response.

## Measure before driving

1. With the pack and mechanical loads disconnected, check the [driver installation](../fabrication/compact/Drivers.md). Identify GPIO8, GPIO47, SCL, SDA, both SLP pads and the PWM gate. Keep a power cut independent of the controller. Use an isolated, current-limited fixture with inert loads for powered tests.
2. Record board and firmware revisions, bit rate, analyzer clock uncertainty, ambient temperature and actual pull-ups. Capture motor pins in pairs and both sides of the gate. Measure the interval from the first duty update through all eight writes, including a full radio and camera workload. The 100 µs allowance is provisional. A missed pin update or a write beyond the measured budget requires investigation.
3. Compare ordinary ARM, motion, link loss, a simulated open-drain FAULT_N pulse and an interrupted readback. Measure at the local motor and servo receivers. Record any drive pulse after expiry, time to drop EN, time to inhibit OE, and whether both remain off during reset. If the independent disconnect is unavailable, keep the motor supply disconnected.
4. Match controller clock echoes and packet capture with the analyzer timeline before inferring command age. Include the measurement uncertainty. Preserve raw traces, even for failed attempts. Controller timestamps and command acknowledgements alone cannot prove that the physical gate moved.

A single-threaded fixture cannot bound Wi-Fi scheduling, actual ISR latency or peripheral malfunction. This study omits an independent hardware timeout for a frozen CPU. The simulated timer-masked failure remains open. The [physical ledger](units.csv) contains no qualification claim from these runs.

## Reproduce

From the V2 Python environment run `python timing_study.py --software` to reproduce AX from Git and `python -m unittest test_ax` to check the live revision. Use `python timing_study.py --previous` in the Git checkout with the pinned commit available to rebuild the comparison. The package carries its results. Windows uses the Visual Studio C++ tools. Other hosts need a C++17 compiler. The [browser check](timing.cjs) runs against the local lab with Playwright and Chromium. No build or test in this study uploads firmware.
