# AR · Forward sonar on the compact build

30 December 2026 · Compiled for the ESP32-S3 · Simulated only

Open [Compact V2 → Sonar](http://127.0.0.1:8790/#sonar). Select an input and drag across the chart. The upper trace shows an example pulse cycle. The lower plot compares two simulated drives at 20 °C. The dashed line marks the previous receiver. The dot at the end of each run marks the end of the recording. **Trip** marks the controller decision. The body still moves during braking.

![Double echo and the two simulated stopping paths](../renders/sonarAR.png)

Choose **Try in Drive**, check the simulated jaws and press **Run sonar** to start a new approach. The new run uses the active simulated radio and initial pose, which may differ from the recorded pair. **Stop** or Escape interrupts the test. Reset before repeating. All injection is local to the simulation. The [bench pilot](../pilot.py) sends no simulated faults.

## Sensor and wiring

The [Adafruit 3942](https://www.adafruit.com/product/3942) HC-SR04 uses 5 V. Adafruit lists roughly 2–400 cm and recommends 10–250 cm for better results. The [module timing sheet](https://cdn.sparkfun.com/datasheets/Sensors/Proximity/HCSR04.pdf) describes a 10 µs trigger, eight 40 kHz cycles and more than 60 ms between measurements. Actual module revisions may differ. The 12 µs nominal trigger and 65 ms minimum period are design choices.

Trace the [four PING wires](../fabrication/compact/harness.csv) through the [deck contacts](../electronics/deck/contacts.csv). Each nominal wire is 43.65 mm including the harness allowance. Use the board pin numbers with the connector key visible.

| X50 | Signal | Board path |
| --- | --- | --- |
| 1 | V5 | Logic supply to B15 |
| 2 | TRIG5 | GPIO42 → J3.6 → U5.2 to U5.3 → B15 |
| 3 | ECHO5 | B15 → R9 10 kΩ → ECHO3 at J3.7 → GPIO41, with R5 15 kΩ to ground |
| 4 | GND | Logic return |

B41 is the deck's U5. Count one [TI SN74AHCT125N](https://www.ti.com/lit/ds/symlink/sn74ahct125.pdf). Pin 1 enables the first channel at ground and the specified minimum high input is 2 V. The nominal divider produces 3 V at a 5 V echo. This arithmetic omits tolerances, source impedance, powered-off states and switching transients. Verify the actual pin levels before connecting B10. Do not connect ECHO5 directly to the controller.

## What the firmware checks

- The [S3 interrupt](../src/main.cpp) and [native rig](../native.cpp) use the same [C++ decoder](../src/sonar.h). A high line at trigger time prevents transmission. Expect one rising edge 50–2,000 µs after launch and a high interval of 100–24,000 µs. Reject unexpected edges, missing transitions and expired measurements. Check age from launch with unsigned arithmetic, including timer wrap.
- Require two consecutive valid samples, use the shorter width and revoke clearance after 95 ms without a fresh result. The provisional value in cm is 0.016 × (width in µs − 30), assuming 320 m/s and a 30 µs positive timing allowance. These assumptions need measurement. The [AP03](CompactRadio.md) field `cm` is this guarded value. Zero means the path could not be verified.
- On mostly straight forward commands, compare separate returns against the median advance of four wheel counters. Use at least five pings across at least 11 edges within the last 32 pings. A nominal 60 mm wheel and 20 encoder edges per turn give roughly 9.42 mm per edge. A fitted slope smaller than 24 µs per edge in magnitude blocks an apparently frozen distance. Two fresh widths differing by more than 300 µs from the rejected mean are required to clear the block. This does not rearm drive.
- A forward request with a reading of 21 cm or less, including zero, triggers the [controller range stop](../src/control.h). The controller expires the session and requests 250 ms of braking. Servo power and motor braking are distinct. The compiled compact image is [recorded here](../results/firmware-compact.json). No board was flashed.

## Comparisons

The [paired study](../sonar_study.py) uses the compact MuJoCo plant, a clean radio, the same marker 01 and four combinations of air temperature, trigger phase, period and timing bias. The [pulse model](../sonar.py) uses [TI equation 5](https://www.ti.com/lit/ug/tidudb2/tidudb2.pdf#page=18) for dry air. Six hundred milliseconds of settling precede the command. Injection begins on the first launch at or after 1.75 s. Seven horizontal rays span ±7.5° at the front cans. The sampled pose can differ from launch by one 10 ms tick. Collision is checked in physics and with a conservative projection of the gripper's bounding boxes over all opening angles.

A pass requires a range trip, no contact, positive clearance, the gate off and speed below 5 mm/s one second after the trip with the brake released. [72 individual runs](../results/ar-stop.csv) include nine inputs on four profiles per receiver.

| Receiver | Passed | Envelope crossings | Smallest gap on normal approaches |
| --- | ---: | ---: | ---: |
| Previous pulse-width and freshness check | 20/36 | 16 | 109.50 mm |
| Guarded receiver | 36/36 | 0 | 132.91 mm |

Late, duplicate, frozen and slightly varying frozen readings produced 16 projected gripper-envelope crossings in the comparison drives. The physics engine reported no contact before those runs ended. With the guard, injected faults took 3.2–206.4 ms to trip. The largest end speed was 1.84 mm/s. The servo gate was off within 30 ms of each trip. These results describe this marker and starting distance only.

### Which checks still fail

The [independent pulse study](../sonar_trials.py) synthesizes timing, slip and encoder phase outside the drive simulation. In [3,840 histories](../results/ar-trials.csv), the initial four-similar-pulse rule caught 19/160 frozen readings by 160 mm at ±150 µs noise. The fitted trend caught 160/160 in those same histories. [Six candidate spans](../results/ar-window.csv) used seeds 975000–975239. We chose the shortest span maximizing the lowest of six pass counts. At 11 edges the lowest was 226/240. Longer spans reduced some false stops and missed more slowly drifting readings.

[Separate evaluation](../results/ar-holdout.csv) used seeds 980000–980319, speeds from 60 to 300 mm/s, encoder scale factors of 0.75–1.25, and independent pulse errors. Each seed generates the six related cases below. A good approach must avoid a false trip throughout the sample. An injected fault must trip by 160 mm of simulated travel.

| Conditions | Correct approaches | Frozen detected | Drift detected |
| --- | ---: | ---: | ---: |
| ±21–150 µs noise and 5% drift | 320/320 | 320/320 | 320/320 |
| ±250 µs noise and 30% drift | 309/320 | 319/320 | 297/320 |

Under stress there were **11 false stops, one missed frozen value and 23 missed drift deadlines**. Slip, rotating targets, off-axis objects and legitimate constant range can defeat the comparison. Travel below the minimum in 32 pings gives no trend decision. A plausible wrong echo can still pass. The forward sensor cannot protect sideways or reverse motion. This design does not establish safe stopping distance or a physical reliability percentage.

## Bench work still needed

1. Disconnect drive power. Check continuity, connector orientation, grounding and the divider. With B10 isolated, scope trigger and both sides of the echo divider through startup and shutdown. Verify against the actual controller limits.
2. With wheels raised and restrained, capture GPIO42, TRIG5, ECHO5 and GPIO41. Check rise delay, pulse widths, extra edges and the line after a missing return. Record distance, module lot, temperature, firmware hash and scope traces. Include a flat target, fabric, an angled surface and no target.
3. Compare the pilot's guard reading to the measured pulse pair. Exercise the independent cut first. Verify new sessions are required after each trip and that no held command restarts motion. Record nuisance stops as failures.
4. Only after the stationary checks, test at reduced speed with a soft target and an independent stop operator in a clear area. Measure actual jaw clearance, wheel slip, brake time and final speed. Repeat at the limits of charge and payload. Record failed runs alongside passes in the [qualification ledger](README.md).

Run `python sonar_trials.py`, `python sonar_study.py` and `python -m unittest -v test_sonar` from the V2 environment. For the local viewer, use `node bench/sonar.cjs` with Playwright installed and the simulation running on port 8790.
