# Compact V2 · 4195 engineering build

**[4195 / P60 design baseline](baseline/README.md)** · [Cost and mass report (PDF)](baseline/output/pdf/Compact-4195-baseline.pdf) · [Interactive breakdown](http://127.0.0.1:8790/baseline/report.html)

The report fixes the budget and specification at design commit `9816000`. It records the physical tests still required.

[Protected MJ1 battery and removable bay](Battery.md) · [Y22 CAD](Y22.step) | [Printable gate](cad/Y12.stl) | [85 × 77 mm hatch](cad/Y11.step) | [Plate study](studio/hatch.json) | [Keel](cad/Y01.step) · [Installation and removal](Y22.mp4). Use the current studio order lists. Charging is off-board only and pending hardware qualification.


1 January 2027 · **P60 studio prototype, powered drive inhibited**

The [P60 wheel kit and verification](print-wheel/README.md) includes both hands, the fit gauge, cast tread and stock hardware. Physical fit and load qualification remain open.

Use [supplier orders](studio/buy.csv), [custom parts](studio/make.csv) and [connections](connections.csv) as a set. The root buy and make tables supply inherited chassis rows to [the order generator](p60_orders.py). [Service order](Service.md) covers disassembly. The [4195 studio](Studio.md) uses the P60 solids for the gallery, interactive views, and drive simulation.

The [consolidated build](Harness.md) has eight PCB layouts and 13 custom boards. AF01 routes the ten temperature channels, the monitor and the [servo controller](Socket.md). The five local probe plugs and the four hub leads use the same contact family. Both axle decoders require the revised firmware. Front J2/J3 now serve FR and front J4/J5 serve FL. Rear J2/J3 serve RL and rear J4/J5 serve RR.

## Drive and backlash

[Lee’s 4195 listing](https://leeselectronic.com/en/product/4195-tt-motor-3-6vdc-metal-gearbox-w-quadrature-encoder.html) and [alternate storefront](https://leeselectronic.com/qc/product/4195-tt-motor-3-6vdc-metal-gearbox-w-quadrature-encoder.html) give incompatible voltage ranges in the title and description. The design uses 5 V at the motor, within both, and separate 3.3 V logic. Confirm the metal-shaft lot, cable orientation, phase voltage, gear ratio, speed and stall current before energizing the robot. The listing's pulse calculation is an example. Three cycles per motor turn × 48 × four edges gives 576 counts per output revolution. The prior [encoder study](../fabrication/compact/Encoder-options.md) explains the uncertainty.

- Each [axle card](boards/Axle) reads two motor A/B pairs and two independent hub I²C buses. An [ATtiny1616](https://www.microchip.com/en-us/product/attiny1616) sends a 14-byte, 115200 baud frame every 10 ms. The two identical cards read different ID levels. Boot, bad Gray transitions, CRC, wrong axle, sequence gaps and stale data block drive. A fault during motion latches until restart.
- Each [pickup](boards/Hub) uses a TI TMAG5273A1 to measure the field of one Radial Magnets 9042 inside the printed drive. The axle card unwraps 64 signed sectors per revolution, approximately 2.95 mm at the tread. See the [option study, pin mapping and calibration](Hub.md). Output feedback detects take-up upstream of the carrier. Rim slip beyond the hex and ground slip still require other references.
- [Firmware](firmware/dual.h) caps lash take-up at 30% duty, then resumes the 0.048 per tick ramp after forward load movement. No travel is credited for a turning motor alone. Progress is signed, including reverse and wrap. A stationary rotor receives 240 ms before timeout, a progressing rotor up to 280 ms. An excessive signed discrepancy or chatter triggers the link guard. The existing 300 ms stall rule remains independent. The limits depend on the measured ratio and lash.
- [ESP32-S3 target](../platformio.ini) `compact_4195` retains the packet interface. AP03 exposes unsigned 20-slot-equivalent wheel travel for old consumers. USB/UART diagnostic TX includes signed `motor576`, `hub64` and axle readiness. Signed hub deltas feed forward sonar progression. The stock [Pololu 2850](https://www.pololu.com/product/2850) replaces 2849. Four assumed 0.60 A stalls leave only 0.10 A below its typical 2.5 A figure. PWM ceilings and the pack monitor cannot guarantee a per-motor current limit. Verify VM droop, individual bridge currents and regenerative peaks with [2130 carriers](https://www.pololu.com/product/2130) before powered use.
- The ESP32 build intentionally fails its bus admission check without `LEE4195_BENCH_VALIDATED`. The supplied builds never set it. Keep it absent until there is signed-off physical evidence. The axle image assumes a 20 MHz oscillator fuse with divide-by-two enabled in software. UPDI header is GND, UPDI, 3V3. No fuses were written.

## What was tested

| Test | Result and limit |
| --- | --- |
| [Native firmware](checks/native.txt) | 90 phase, lash and direction combinations, 720 starts and reversals, plus CRC, lost frames, stall, chatter, boot and counter wrap injections. |
| [60 drive comparisons](checks/drive.csv) | Four virtual wheels with ±5% speed spread. 60 seconds each of repeated reversals, including straight, strafe, pivot and crawl. No tracking faults. Longest modeled 4195 stop to 5 rpm was 210 ms. |
| [Extraction checks](checks/access.json) and [docks](checks/docks.json) | 39 access checks and 12 probe and socket checks clear the selected obstacles. The separate full motion trial retains harness findings. See [service assumptions](Service.md). |
| [DC](checks/power.csv) | 360 grouped cases, four servo splits each. All 108 cases at 11.6 or 12.6 V open circuit with VM demand up to 2 A passed. Worst modeled servo 4.840 V, logic 4.828 V, pack 4.129 A in that set. |
| [Stress cases](checks/power.json) | Across all 360 cases, 174 allowed operation and 186 triggered supply or current protection. The full combined demand is unavailable at low state of charge. |
| [Servo transient](checks/steps.json) | 13,824 modeled load steps and releases stayed within 4.8–5.5 V, spanning 4.857–5.410 V. The loop inductance estimate needs scope verification on the new routing. |
| [Heat](checks/converters.csv) | 162 matched conditions per construction. Twin bonded sinks retain all 151 cyclic and 15 sustained passes of the heavier reference, with 26 sustained passes in total. Sustained simultaneous peak operation is outside the demonstrated envelope. |
| [PCB results](checks) | KiCad 9 ERC, DRC, unconnected pads and schematic parity clean on the eight custom layouts. Machine-readable copper and pin checks in [test_variant.py](test_variant.py). No fabricator review. |

### Point 4 acceptance

Use [first-article.csv](first-article.csv) for four distinct 4195 assemblies and four [Adafruit 3777](https://www.adafruit.com/product/3777) controls. Record the controls at 3.3 V and on the same 5 V bridge as the 4195. Use the same load fixture, wheel, travel pattern, duration and ambient for each comparison. Keep raw angle, supply, current and temperature traces. Compare loaded speed, starting duty, crawl ripple, backlash, braking and heat. Measure stop time from neutral command to below 5 rpm. Reject adverse fit, unplug access, power, thermal, phase or stopping results. Compare speed to the original 3.3 V build, with the 5 V run isolating the effect of the motors.

The [drive sensitivity calculation](drive.cpp) uses assumed 86, 129 and 155 rpm free speeds and 2°, 5° and 9° lash. It uses a first-order speed response, a dead zone and lumped heating. Example at 64% straight duty, modeled 4195 speed ranges from **47.3 to 85.2 rpm** against **73.1 rpm** on the old 3.3 V drive. A slow lot could lose performance. This calculation cannot determine real torque, cooling, stopping distance or manufacturing yield.

On an isolated, restrained test fixture, witness-mark the motor shaft and hub separately. Check ten revolutions both ways with a reference angle gauge. Record absolute decoded counts in each direction, opposite signed direction, repeatability and zero return. Quantify rotor travel before shaft motion and shaft motion before rim motion. Check both Hall axes through the worst runout and loaded flex, including PWM interference and magnetometer offset. Record the worse direction and flag discrepancies in `phase_ok`. Mark `temp_ok` only after the original protection thresholds, device limits and bond temperatures have been checked through the full duty cycle. Record worst-case results for each motion. The gate requires complete measurements, unique specimens, speed parity, ≤9° lash, 5760 rotor edges and 640 net hub counts per ten turns, and the stated current, voltage and stop limits. **No physical rows have been filled.** Running the screen on the blank template must return HOLD.

## Fabrication cost and power delivery

[PCBWay calculator](https://www.pcbway.com/orderonline.aspx) · [lot assumptions](lots.csv) · [earlier comparison](../fabrication/compact/PCBWay.md)

The five-robot bare board proxy is **US$360.90**, or $72.18 per robot. This assumes the enlarged 33.5 × 69.115 mm AA01 and 33.5 × 17 mm Q01 remain in the earlier price tiers and the 0.8 mm Hub uses a single-artwork panel. Require a new DFM check, panel drawing and quote. [System cost comparison and break-even inputs](Harness.md).

| Board | Release for this build |
| --- | --- |
| [Deck](boards/Deck) | Revised probe and socket routing on four layers. Use 35 µm finished copper per layer. Preserve the ground and power paths. X26, X51 and X52 have new functions. |
| [AG01](boards/AG01) | Ten identical four-layer PCBs, 35 µm per layer, 1.5748 mm total. Fill, planarize and cap the eight thermal vias in each exposed pad field. Fit one [L](boards/AG01/L.csv) and one [S](boards/AG01/S.csv) per robot. Mark the appropriate box and meter each rail before insertion. L uses 40.2k and 10k for 5.02 V. S uses 42.2k and 9.76k for 5.324 V. Mixing these builds can damage logic. |
| [N01](boards/Monitor) | Two 35 µm layers **only on this widened SW and RAW layout**. At 80% effective foil, [sheet solve](checks/monitor.csv) gives 6.410 mΩ at 70 °C and 6.455 at 85 °C against a 6.5 mΩ target including modeled package and terminations. [Pulse model](checks/heat.csv) gives up to 10.78 K rise in 200 ms at 4.5 A and full package coupling. Verify hot four-terminal loss on samples. The reference artwork still needs 70 µm. |
| [Z02](boards/Return) | Shorten the X extent by 3.5 mm and move the GND run inward. Retain both pillar centres and the original permit logic. |
| [Axle](boards/Axle) and [Hub](boards/Hub) | Two-layer 35 µm, 1.6 and 0.8 mm respectively. Use two identical axle cards and four pickups. |
| AA01 and Q01 | Use the [socketed four-layer servo board](cam/Edge) with [underside headers](Socket.md) and [paired ADC](cam/Paired). The three local capacitors are cable components. |

[Changed fabrication outputs](cam) contain Gerbers, drill files and stack metadata. Review coupon dimensions, plated holes and component rotations before ordering. The converter [thermal model](converter_heat.py) varies transfer coefficient, socket conductance, efficiency, package resistance and ambient. Cyclic means 1 second at peak in every 5 for 120 seconds. Continuous is a separate equilibrium screen. Criteria are below 125 °C modeled junction and 62 °C probes. The cheap stack on its own passed 147 cyclic cases versus 151 on heavier planes. The [twin tray](cad/CoolingPositions.step) needs a measured interface ≤4 K/W on each sink. The assumed 75 µm bond across 18 mm² with [8329TCS](https://mgchemicals.com/downloads/tds/tds-8329tcs-2parts.pdf) gives 2.98 K/W by bulk conduction. Contact resistance, coverage, aging, vibration and the narrow **0.09 °C** worst retained probe margin need measurement. If qualification misses, retain heavy internal planes and requote. Do not relax the thermal trip.

## Reproduce

Run from the V2 directory with its Python environment, KiCad 9, PlatformIO and a C++17 compiler. Regeneration overwrites generated engineering outputs. The STEP checks use the archived Compact assembly.

```sh
python compact4195/boards.py
sh compact4195/check.sh
python compact4195/modules.py
python compact4195/service_cad.py --refresh
python compact4195/access.py
python compact4195/power_review.py
python compact4195/steps.py
python compact4195/converter_heat.py
pio run -e compact_4195
pio run -d compact4195/firmware
c++ -std=c++17 -DLEE4195 -Wall -Werror compact4195/test_feedback.cpp -o /tmp/test4195
/tmp/test4195 > compact4195/checks/native.txt
c++ -std=c++17 -O2 -Wall -Werror compact4195/drive.cpp -o /tmp/drive4195
/tmp/drive4195 > compact4195/checks/drive.csv
python -m unittest test_encoder_review test_monitor_load test_feedback test_sonar test_compact_power test_at test_ag test_harness test_compact_pcb test_compact compact4195.test_variant
python compact4195/bench_gate.py compact4195/first-article.csv
```
