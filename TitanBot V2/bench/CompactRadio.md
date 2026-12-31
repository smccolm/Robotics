# AP · Drive feedback during camera traffic

30 December 2026 · ESP32-S3 image compiled · Simulation only

In the [lab](http://127.0.0.1:8790/) open **Radio → Camera traffic**. Choose 5 m, 8 m, timing stress or the schedule comparison. Point at a pair of bars or use **Inspect** to see why a run ended. **Data** downloads the individual attempts.

![Control held with adjacent video traffic](../renders/radioAP.png)

## What changed

In 400 previous 8 m attempts with a weak 1 Mbps camera link, 58 runs ended when the console lost current status, 18 when it lost the clock and two at the drive timeout. Updating only the clock recovered few runs. We compared five alternate schedules with the [previous video cases](../results/ao-holdout.csv), including the exact same 125 ms camera request limit and jitter.

| Clock / full status interval | Held 10 s | Lost status | Lost clock | Onboard timeout |
| --- | ---: | ---: | ---: | ---: |
| Earlier 20 / 50 ms, separate packets | 322 | 58 | 18 | 2 |
| 20 / 20 ms | 383 | 0 | 17 | 0 |
| 10 / 50 ms | 338 | 61 | 1 | 0 |
| 10 / 30 ms | 398 | 1 | 0 | 1 |
| **10 / 20 ms** | **399** | **0** | **0** | **1** |
| 10 / 10 ms | 399 | 0 | 0 | 1 |

[Comparison rows](../results/ap-compare.csv) · [Timing experiment](../radio_cadence.py) · [Event loop](../rf_holdout.py)

The last two schedules tie. The selected schedule alternates a 156-byte status with a 12-byte clock. Both carry a controller-issued time. At 100 Hz this uses 8,400 payload bytes/s instead of 15,600 for continuous status. It also raises the nominal return datagram count from 70 to 100 per second relative to the old schedule. Each report has one delivery event. Losing it also loses its clock. There is no second independent attempt in that tick. Radio and CPU cost need measurement. The loss model does not predict congestion from the change in packet sizes or frequency.

## Independent check

[All 15,200 attempts](../results/ap-holdout.csv) · [Paired gains, losses and confidence intervals](../results/ap-holdout.json)

Each row below has 400 pairs using seeds 8462000 through 8462399, held apart from the schedule comparison. The same seeds recur across conditions. A trial starts from idle, allows one arm request and requires ten seconds of uninterrupted commands after acknowledgement. Every failed arm counts. The last column is the lower end of a two-sided 95% Wilson interval within each simulated condition.

| Distance and video payload rate | Extra timing stress | Earlier | AP | Lower end |
| --- | --- | ---: | ---: | ---: |
| 5 m, 1 Mbps | None | 395 | 400 | 99.0% |
| 8 m, 1 Mbps | None | 314 | 400 | 99.0% |
| 8 m, 2 Mbps | None | 344 | 399 | 98.6% |
| 8 m, 2 Mbps, 30 dB overlap | None | 333 | 399 | 98.6% |
| 5 m, 1 Mbps | Variable tick, 5% busy | 273 | 387 | 94.5% |
| 8 m, 1 Mbps | Variable tick | 278 | 399 | 98.6% |
| 8 m, 2 Mbps | Variable tick, 5% busy | 220 | 389 | 95.1% |
| 10 m, 1 Mbps | Variable tick | 138 | 386 | 94.2% |
| 15 m, video off | Variable tick | 51 | 294 | 69.0% |

A variable tick adds an independent uniform 0, 1 or 2 ms to each 10 ms period. Busy intervals cover 100 ms, adding 6 dB loss and 22–38 ms per direction. The channel retains the existing [feedback assumptions](Feedback.md) and [camera schedule](Video.md). The 15 m sensitivity falls short even with video off. Of the original 51 successes there, four became failures. The field trial radius stays at 5 m.

The event study runs the native command receiver and Python pilot with ideal sensor status and a reduced telemetry dictionary. A [separate native test](../test_ap.py) uses the full C++ encoder, paired probe and fan inputs, Python decoder and recorder through inspection, arm, drive and stop. Neither study represents a physical link or proves that a usable picture arrived. The deterministic braking replay retains the earlier 20 ms sampling for direct comparison.

## Controller and console must match

The [AR front receiver](Sonar.md) keeps the AP03 layout. Its `cm` value now reports guarded forward clearance. Zero means clearance is unavailable. The pilot labels radio command age separately. Record the firmware hash with each log since earlier AP03 builds reported a single raw echo estimate.

Use the [current pilot](../pilot.py) with the new [compact_3v3 image](../results/firmware-compact.json). An older JSON-only station cannot use the new UDP status. The updated console also reads historical JSON. Camera B14 remains separate.

- The [encoder](../src/telemetry.h) and [decoder](../protocol.py) use little-endian `<4s11I3hH16B21f` with tag `AP03`. The complete status includes the session, sequence, time, drive age, rejection count, wheel and tach counters, compass and gyro, voltages, current, range, temperatures, response guard, jaw phase and return lock. Two reserved bytes must be zero. The [AF01 AV motion carrier](../fabrication/compact/Motion.md) retains a nominal 50 ms poll. Check the independent gyro and compass validity flags before using the raw counts. The field `sensor_ms` dates those samples independently of the status clock.
- The [controller](../src/main.cpp) sends one datagram per subscribed control tick. The small `AL03` clock, version 3 actuator commands, version 2 subscribe and STOP remain compatible. A JSON timestamp alone cannot authorize an echo. The 11-entry history covers the new sampling rate. The receiver still rejects drive ages at 100 ms, deliberate actions at 80 ms and stops drive at 160 ms from the echoed sample. Console status and clock deadlines remain 150 and 80 ms.
- The [Arduino ESP32 2.0.17 UDP implementation](https://github.com/espressif/arduino-esp32/blob/2.0.17/libraries/WiFi/src/WiFiUdp.cpp) checked on 30 December 2026 buffers 1,460 bytes before splitting a write. Both packets fit. See [RFC 8085 section 3.3](https://www.rfc-editor.org/rfc/rfc8085.html#section-3.3) on delayed, reordered and duplicated UDP datagrams. Session and time checks provide no authentication.

Run `python radio_cadence.py` and `python -m unittest test_ap test_feedback` on the V2 workstation. The full `python project.py feedback` command also reruns the earlier radio and braking studies. For the viewer run `node bench/radio.cjs` with Playwright and the local lab running.

Before any driving trial, follow the [bench plan](README.md) and [camera checks](Video.md). With the motor supply disconnected, measure loop period, over-the-air packet timing, station scheduling, sensor age, STOP and interlock response. Capture outages, reordered reports, a stalled operator UI, and simultaneous camera requests. Check braking separately on a supported fixture. Log the actual hardware, measured power, both radios, firmware fingerprints and failed attempts. The [physical ledger](units.csv) contains no qualification results.
