# AL · Delayed commands and stopping distance

30 December 2026 · ESP32-S3 build and simulation · No radio or robot measurements

**Current compact build** · Use the [AP status format and updated pilot](CompactRadio.md). The AL timing experiments below are retained for comparison.

**The controller can no longer extend the 160 ms drive deadline by receiving an old command from a queue.** A sequence number alone only establishes ordering. A whole queue can arrive late in the correct order. The compact firmware gives the pilot a time sample to echo and measures elapsed time on one clock.

[Receiver](../src/feedback.h) · [ESP32 integration](../src/main.cpp) · [Compiled image fingerprint](../results/firmware-compact.json) · [Pilot](../pilot.py) · [Regression tests](../test_feedback.py)

## Try it in the lab

1. In **Compact V2 → Drive**, select **Jaws checked** and **Test a 120 ms delay**. The virtual station sends forward commands for 1.2 s. It delays the last 120 ms of commands by an additional 120 ms, then stops transmitting. Watch echo age, brake state and the rejected count. The separate **Run link-loss test** still simulates a complete outage after three moves.
2. Open **Radio → Stopping**. Choose forward, left or turn and a queue delay. Compare the two traces from the same starting fixture. Use the cursor or the arrow keys for sample values. **Servo shutdown** shows why brake onset, removal of servo power and the final voltage crossing must be checked separately.
3. **Return link** compares command delivery at fixed intervals. **Pilot timing** includes subscription, neutral arming, feedback, command updates and computer scheduling. The three rightmost views retain the earlier one-way link budget.

![Forward motion after a 120 ms queue](../renders/brakingAL.png)

## What stopped moving

[Full matrix](../results/al-stop.csv) · [10 ms traces](../results/al-replay.json) · [Motion experiment](../rf_motion.py)

We used the same compact chassis, payload-free gripper, 0.85 axis command, dynamics, nominal cables and three-cell pack model. There are 60 runs across three movements, ten added delays and two protocols. The downward and upward nominal travel times are each 10 ms. Transmission ends at t = 0. The last command is sampled at −10 ms. The controlled comparison disables random loss so both receivers see the same offered traffic.

| Added delay 120 ms | Previous | Compact |
| --- | ---: | ---: |
| Queued drive commands accepted from t = 0 | 6 | 0 |
| Dynamic braking begins | 280 ms | 20 ms |
| Forward path after transmission ends | 89.8 mm | 37.2 mm |
| Strafe path after transmission ends | 103.6 mm | 46.7 mm |
| Rotation after transmission ends | 34.2° | 10.0° |
| Servo gate opens, forward case | 308.5 ms | 48.5 ms |
| First sample at or below 0.5 V, forward case | 330 ms | 70 ms |

The 20 ms result occurs because the last usable feedback timestamp was already 140 ms old at t = 0. With no extra delay the corresponding braking times were 160 and 140 ms. A still longer queue can produce an earlier trip on the old receiver if no delayed packet arrives before timeout. The compact model starts braking within 160 ms of transmission ending in all 30 revised runs. The controller requests a 250 ms brake. The table integrates path through 1.1 s after the interruption and reports residual velocities separately in the CSV. The trace records controller decisions at the start of each step and motion and rail levels at step end.

These results cover a single modeled assembly. They exclude floor variation, contact wear, hardware scheduling stalls, incorrect torque constants, UI input outside the pilot, slipping payloads and an operator's reaction time. A deliberate STOP can coast. Test it separately from watchdog braking. The browser uses a direct local setup for inspection and arm, then schedules drive packets through the native receiver. Its operator WebSocket and the simulated onboard radio are different links. No browser control touches hardware.

## Wire contract

Build the **compact_3v3** target explicitly. The older **mobile_3v3** target is the comparison build. The lab links the same C++ receiver into [native.cpp](../native.cpp). The bench console accepts both protocol versions and fixes the version from the first valid report in each process. Restart the console when changing firmware.

* Subscribe with the earlier 20-byte little-endian frame, mode 3 and version 2. A disarmed controller binds its feedback to that endpoint. Subscription does not arm or refresh motion. The controller still accepts an exact version 2 STOP from any endpoint. STOP clears outstanding timestamps and changes session even when an arm request is still in flight.
* A 12-byte beacon uses `<4sII` with tag `AL03`, session and controller milliseconds. The earlier AL build targeted 20 ms intervals. Its JSON telemetry used nominal 50 ms intervals and carried `wire=3` and `late`. The latter counts missing, expired or regressing echoes reaching the age check. Wrong sessions, malformed lengths, duplicates and invalid operating modes have separate checks.
* Send motion, neutral arm, inspection confirmation and jaw release using `<II5hBBI`. The last two bytes of the original header are mode and version 3. The final word echoes a time actually received from this controller. Keep the sequence increasing, use the current session and send from the subscribed endpoint. The receiver admits drive echoes below 100 ms and deliberate actions below 80 ms. A new arm invalidates earlier beacons. The controller anchors the watchdog to the returned timestamp, including on successive commands with the same echo. Tests include timestamp rollover, pre-arm commands, stale sessions, STOP, wrong endpoint, bad length and loss of permission.
* The host polls after 5 ms plus actual callback time, with up to eight packets read per callback. It can transmit after 12 ms on a new beacon or after 20 ms on the ordinary schedule. STOP takes priority. The station stops requesting drive if received beacon updates lapse for 80 ms or telemetry expires. Never infer successful arming from the act of sending. Acknowledge a fresh neutral arm before driving.

The timestamp bounds the age of a compliant station's command path. It cannot establish the freshness of joystick data that an upstream application keeps repeating. It is not authentication. Keep the existing single-station isolated AP policy and an independent physical disconnect. [RFC 8085 §3.3](https://www.rfc-editor.org/rfc/rfc8085.html#section-3.3) describes delayed, reordered and duplicate datagrams. [Espressif's Wi-Fi guide](https://docs.espressif.com/projects/esp-idf/en/stable/esp32s3/api-guides/wifi-driver/wifi-performance-and-power-save.html) discusses station power-saving latency. TitanBot runs the AP. Measure the attached station's own settings and actual over-the-air timing.

## Why these intervals

The [paired channel screen](../results/al-radio.csv) retains the existing 2.437 GHz indoor loss model. It adds a separate return for telemetry and timestamps. Both directions share 200 ms shadow blocks. Independent packet fades, extra antenna losses of 2 dB outside or 16 dB inside, and the logistic packet error curve are assumptions. The 10 ms grid adds nominal one-way delay of 10, 20, 30 or 50 ms with probabilities 93%, 5%, 1.5% and 0.5%. Busy 100 ms intervals add 6 dB of attenuation and 30 ms each way. These are sensitivities, not measured interference from the camera.

The [admission study](../results/al-limits.csv) used 320 matched seeds per condition, starting after arm. The 80, 100 and 120 ms drive limits retained 214, 317 and 319 links for 10 s at 5 m and 5% busy intervals. At 10% busy they retained 89, 313 and 318. The 100 ms setting keeps at least 60 ms before the hard deadline while recovering most interruptions. Holding this setting fixed, a 50 ms beacon retained 115 of 320 at 5% busy compared with 317 for the 20 ms beacon. These counts guided design choices. They are separate from the confirmation below.

![Pilot timing at 5 m](../renders/pilotAL.png)

## New schedules from idle

[Detailed holdout](../results/al-holdout.csv) · [Summary](../results/al-holdout.json) · [Experiment](../rf_holdout.py)

The holdout uses 500 further seeds per condition (3854000–3854499), one explicit neutral arm request and ten seconds of continuous control after acknowledgement. A pilot stop, failed acknowledgement or drive timeout fails the run. We pair conditions by seed, time and packet type. The simulation samples each millisecond. It uses a uniformly distributed 3–12 ms one-way base plus a floored exponential tail of mean 3 ms before flooring. Busy intervals add a uniform 22–38 ms per direction and 6 dB loss. Host callbacks add 0–5 ms. The earlier timer and revised scheduling use identical receiver thresholds. The experiment uses the actual Python pilot and native command handling with idealized sensor inputs, increasing encoder counts and synthetic status values. The MuJoCo motion comparison is a separate experiment.

| External antenna | Timer | Faster polling | Lower end of two-sided 95% Wilson interval |
| --- | ---: | ---: | ---: |
| 5 m clear | 500/500 | 500/500 | 99.24% |
| 5 m, 5% busy | 481/500 | 489/500 | 96.10% |
| 5 m, 10% busy | 452/500 | 474/500 | 92.49% |
| 8 m clear | 481/500 | 485/500 | 95.11% |
| 15 m clear | 94/500 | 114/500 | 19.34% |

At 5 m with 10% busy intervals the revised schedule still had 12 unconfirmed arms, four pilot stops and ten timeouts. **No 15 m capability is established.** The 5 m limit remains a proposed range for first tests with a restrained prototype. These intervals describe simulated schedules only. They cannot establish physical success rates or predict the complete robot's reliability.

## Measurement and reproduction

Use `python project.py feedback` to reproduce the channel studies, camera traffic comparison, stop matrix and receiver tests. The existing `python project.py firmware` includes the compact target. For that target alone use `python -m platformio run -e compact_3v3` with the project core directory. Neither command uploads. Do not energize a prototype on the basis of this calculation.

Follow the [bench procedure](README.md) after the hardware checks. The [offline reader](../capture.py) recognizes wire 3 as the guarded 3S build, reports peak armed echo age and the change in rejection counter, and checks armed bus readings against 10.10–12.775 V. The legacy capture format cannot reliably identify cell count. Its existing two-cell check must not be used to qualify a three-cell pack. Capture the actual AP, camera-on and camera-off behavior, feedback intervals, operator station stalls and both disconnect paths. Use a separate time base for button contact, bridge outputs, wheel motion, servo supply and final standstill. The 50 ms telemetry samples alone cannot resolve the claimed timing.
