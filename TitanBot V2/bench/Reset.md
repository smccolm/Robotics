# Compact V2 · Clock loss and receiver release

31 December 2026 · BB · AF01 AV board · ESP32-S3 · Unbuilt

[Interactive comparison](http://127.0.0.1:8790/#clock-loss) · [First trial](../results/bb-initial.csv) · [Revised trial](../results/bb-watchdog.csv) · [Receiver voltages](../results/bb-receivers.csv) · [Firmware map](../results/bb-image.json)

**Keep actuator power isolated.** When both clocks stop or both output pins remain driven through reset, the motor and servo requests stay active in every simulated trial. An independent means of interrupting energy and physical support for a suspended load remain necessary. No firmware was uploaded and no reset, receiver voltage or stop time was measured on hardware.

## The fault

The [AY comparison](Pulse.md) uses the motor control PWM peripheral to expire a stale permission pulse without the CPU. That leaves a common failure if the CPU, interrupt handler and PWM timebase all stall. The optional `compact_rtc_3v3` build adds a second countdown on the S3 internal slow oscillator. It uses the same silicon, pads and signal paths as the main controller. The original `compact_3v3` target remains available.

In **Clock loss**, select **Freeze near command expiry**. At the default offset the command has 4.020 ms left. Both builds see the same last packet, startup calibration, slow-clock shift of −20% and 250 µs reset latency. The first watchdog releases the pads at 4.599 ms, 579 µs late. The revision requests reset at 3.540 ms and releases the pads at 3.790 ms, 230 µs early. Orange marks the deadline. The time origin is the end of the scan. Reset indicates the first reset event. EN and OE show the digital request states before the analog response. Select **Inspect reset voltages** for a separate simulation whose origin is pad release.

## Controller and assumptions

The [guard](../src/rtc_guard.h) checks reset cause, clock selection, calibration, eFuse delay, register ownership and readback. Only the power-on reason is accepted. A bootloader or application already using the watchdog prevents operation. The watchdog starts before a motion or brake request can reach the pad mux. Foreground updates cannot extend an active countdown. The 1 ms interrupt feeds it only while time advances, the registers match and service stays within 2 ms. A stop switches the muxes to their inactive latches. The countdown stays armed without further feeds until both input levels read inactive. A clean controller can enter its timed lost-link brake earlier when a command approaches the guard interval.

[Espressif documents](https://docs.espressif.com/projects/esp-idf/en/stable/esp32s3/api-reference/system/wdts.html) the default handoff from boot to application. For the installed Arduino-ESP32 2.0.17 and ESP-IDF 4.4.7, the [S3 low-level driver](https://raw.githubusercontent.com/espressif/esp-idf/v4.4.7/components/hal/esp32s3/include/hal/rwdt_ll.h) scales the stage-zero count by two at the supported delay setting. The [S3 clock header](https://raw.githubusercontent.com/espressif/esp-idf/v4.4.7/components/soc/esp32s3/include/soc/rtc.h) lists approximately 136 kHz. The printed register count is floor(interval in µs divided by twice the calibrated period in µs). Calibration uses 19 fractional bits and the build accepts periods from 5 to 10 µs. A digital plus RTC reset is requested with the analog chip reset bit clear. Confirm reset reason 16 and actual pin behavior on the selected module against the [ROM codes](https://raw.githubusercontent.com/espressif/esp-idf/v4.4.7/components/esp_rom/include/esp32s3/rom/rtc.h), [reset handling](https://raw.githubusercontent.com/espressif/esp-idf/v4.4.7/components/esp_system/port/soc/esp32s3/reset_reason.c) and [chip datasheet](https://www.espressif.com/sites/default/files/documentation/esp32-s3_datasheet_en.pdf).

| Setting | First trial | Revised |
|---|---:|---:|
| Target countdown | 3,500 µs | 2,850 µs |
| Raw count at nominal calibration | 237 | 193 |
| Maximum feed interval | 2,500 µs | 2,000 µs |
| Time reserved before permission ends | 0 µs | 3,900 µs |
| Late releases in 9,500 paired tests | 1,647 | 0 |
| Smallest margin before analog settling | −4,295 µs | +108 µs |

The revised interval at 80% frequency plus 250 µs for pad release is bounded in this model by 2,850 / 0.8 + 250 = 3,812.5 µs. That leaves 87.5 µs inside the reserve before rounding the count down. The assumed drift and delay bounds are test inputs. Real synchronization delays, scheduler jitter, clock failure modes, boot behavior, register access time and reset-to-pad latency need measurement. The smallest sampled margin is specific to this grid.

## Replay coverage

The [register fixture](../rtc_board.h) and [fault driver](../rtc_trials.h) compile the [controller loop](../src/main.cpp) twice. Both builds use a 136 kHz startup calibration. Wall time advances in whole microseconds with fractional oscillator phase. The budget is the earlier of live command expiry and 19 ms since the last publication. Negative event times mean absent events for reset and release. A negative last feed time means the feed preceded the scan end.

- 4,500 immediate freezes cover motion, approaching expiry and braking. Each uses 100 interrupt phases, five frequencies from 108.8 to 163.2 kHz and pad delays of 0, 40 and 250 µs. The first trial misses 139 deadlines near expiry.
- 5,000 delayed freezes advance service by 100 µs steps for up to 20 ms in motion or 5 ms near expiry. These use 20 phases, the slowest clock and longest delay. The first trial misses 1,508 deadlines. Of the revised cases, 1,800 had already released by the time service stopped and 3,200 reset. Across both freeze groups 7,700 releases follow a reset.
- 1,100 additional tests cover eleven fault and control cases at 100 offsets each. With both clocks stopped, or with pads held active through reset, all 200 cases remain enabled through observation. The other nine cases end inhibited, including a frozen system timestamp, register or source changes, bridge fault, failed output latches and operator STOP.
- Ten unsafe startup conditions reject inspection, ARM and drive traffic. [10,318 serviced scans](../results/bb-scans.csv) include 400 lost-link brakes with motor braking and servo inhibit, 5,600 late first or driving updates left disabled and no late PWM transfers. The [64 session records](../results/bb-healthy.csv) match the AY fixture, including eight early stops under deliberately high overhead. Additional watchdog instructions consume no CPU time in this host model.

The [linked image](../results/firmware-rtc.json) is 757,568 bytes, 1,264 more than the [comparison](../results/firmware-compact.json). The [image check](../rtc_image.py) confirms the binary digest, guard storage in internal DRAM and interrupt handlers and their direct calls in IRAM. It cannot bound execution time.

## From pads to loads

The [reset circuit](../electronics/return/Reset.cir) opens both simulated output switches. The [generator](../rtc_scope.py) checks deck pull values, and the [shared netlist reader](../pulse_scope.py) checks Deck, Return and Edge connectivity. GPIO8 feeds ENABLE, with 1 kΩ to ground on the deck. GPIO47 feeds SERVO_OE, with 4.7 kΩ to 3.3 V. Z02 drives SLEEP on the two motor carriers and PWM_OE to AA01. The latter also has a local pull-up. This models a high-impedance reset state. The actual pads may have pulls, transients or different behavior during boot.

| ngspice case | Both SLEEP inputs ≤0.500 V | AA01 inhibit ≥2.740 V |
|---|---:|---:|
| Both released | 170.25 ns | 180.25 ns |
| Fourfold external capacitance | 656.25 ns | 688.25 ns |
| Same load and opposing 30 kΩ pulls | 692.75 ns | 724.75 ns |
| GPIO8 held high | Miss | 273.25 ns |
| GPIO47 held low | 170.25 ns | 180.25 ns |
| Both held | Miss | Miss |
| Driver grounds −450 mV | Miss | 179.25 ns |
| Broken AA01 link | 170.25 ns | 1,097.25 ns |

The [TI DRV8833](https://www.ti.com/lit/ds/symlink/drv8833.pdf) guaranteed low limit is 0.500 V for nSLEEP. The offset case settles at 0.50256 V relative to each driver. The AA01 test uses the conservative [AY threshold and NAND assumptions](Pulse.md). The 2.740 V screen is a design choice. The [traces](../results/bb-scope.json) sample every 5 ns. Thresholds use the full transient. These lumped circuits omit internal logic delays, power switch turnoff, current decay and mechanical motion.

## Before a powered build

1. With energy isolated, verify continuity and polarity against the [wiring schedule](../fabrication/compact/terminations.csv), including both carrier resistors, the AA01 inhibit path and local grounds. Record an identifier for each specimen.
2. On isolated, current-limited logic power with motor and servo loads disconnected, capture GPIO8, GPIO47, both SLEEP inputs and the AA01 receiver against their respective grounds. Check for boot glitches, held levels and unintended re-enables through reset. Preserve failed captures.
3. Measure actual slow-clock error, feed intervals under load, reset delay and receiver crossings over the intended supply and temperature range. Confirm the reset cause survives, rearming is refused after a watchdog reset and external isolation still works when both pins remain active. Resolve outliers before testing any actuator or payload.

## Reproduce

From the V2 Python environment run `python rtc_study.py`, `python rtc_scope.py --spice` with the local tools image and `python -m unittest test_bb test_ay test_ax`. Build without uploading with `python -c "from project import firmware; firmware('compact_rtc_3v3')"`. The [browser replay](timing.cjs) needs the local lab and Playwright. The [physical ledger](units.csv) has no new observations. These deterministic tests provide no estimate of field reliability.
