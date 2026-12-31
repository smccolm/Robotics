# Compact V2 wheel feedback

Reviewed 31 December 2026 against Compact V2 at `8d36bfa`. Investigation only. No changes to the chassis, installed electronics, firmware or production parts list.

[Interactive replay](../../results/encoder-review.html) · [Error comparison](../../results/encoder-comparison.csv) · [Four-wheel clearance check](../../results/encoder-clearance.json)

## Decision

**Try one metal-shaft A/B motor on the bench alongside a reference on the hub. Keep the installed motors until a specimen passes the fit and drive tests.** Use motor feedback to control speed. For reversal accuracy measure the hub directly, or reduce shaft-to-wheel clearance and verify it against that reference. A motor-side count alone cannot establish that the wheel turned.

| Physical location | What the sensor sees | What it misses |
|---|---|---|
| Motor armature before gear reduction | Fine motor motion, including slack take-up | Gearbox lost motion, coupling play, disconnected wheel |
| Output shaft after gear reduction | Actual gearbox output motion | Movement of the hub relative to the shaft |
| Wheel hub downstream of the sleeve | Actual hub angle | Mecanum roller slip and chassis displacement |

A/B quadrature describes two signals offset in phase. Their order gives direction, and decoding both edges of both channels gives four counts per electrical cycle. Sensing position determines which clearances matter. See [maxon's explanation of dual feedback](https://support.maxongroup.com/hc/en-us/articles/360012314820-EPOS4-Dual-loop-control).

## What is fitted

Four [Adafruit 3777](https://www.adafruit.com/product/3777) motors drive 60 mm wheels. The [encoder assembly](../../electronics/encoder/README.md) has four D010 slotted disks, four Everlight ITR9608-F forks and two dual Schmitt buffers. Each disk sits on the inboard end of the gearbox output shaft. A and B on one board serve two different wheels. The [firmware](../../src/main.cpp) counts rising edges on GPIO9–12, giving 20 unsigned pulses per nominal turn. Each pulse spans 18° or 9.425 mm of rim travel. At 10 rpm pulses arrive 300 ms apart. An optical fork can miss motion smaller than a slot pitch or report oscillation as accumulated progress.

The [controller](../../src/control.h) uses missing pulses for a stall check. The [sonar guard](../../src/sonar.h) uses progress to reject implausibly constant echoes. [Drive demo](../../compact_demo.py) uses simulated position and inertial heading feedback. Its path closure cannot validate real wheel odometry.

## The pictured motor and purchasable alternatives

The screenshot shows YUXINJIE Store, “metal shaft Line”, C$5.85. The [listing archive](https://ro.pricearchive.org/aliexpress.com/item/1005010210787769) matches the title. [AliExpress item 1005010210787769](https://www.aliexpress.com/item/1005010210787769.html) is a likely match. The selected variant's drawing, gear ratio, sensor location, pulse definition, pinout, output levels and current curve remain unverified. The rear connector suggests a motor-end pickup. The product photo cannot establish its location. C$23.40 for four is screenshot arithmetic before delivery or tax.

The Canadian prices below are advertised single-unit snapshots. Stock, cables and shipping need checking. Count pitch describes sampling resolution, not accuracy.

| Candidate and supplier | Published data | Compact decision |
|---|---|---|
| [Lee's Electronic 4195](https://leeselectronic.com/en/product/4195-tt-motor-3-6vdc-metal-gearbox-w-quadrature-encoder.html) · C$15 | Metal shaft, PH2.0 six-way, 3.3–5 V feedback, three cycles × 48 × 4 = 576 counts per output turn | Close functional comparison only. Title says 3–6 V, description says 5–12 V. Verify voltage and count before buying a set. Its specifications cannot be transferred to the pictured item. |
| [DFRobot FIT0450](https://www.dfrobot.com/product-1457.html) · [RobotShop Canada](https://ca.robotshop.com/products/micro-6v-160rpm-1201-dc-geared-motor-encoder) C$11.75 | Straight TT, 120∶1, 60 rpm unloaded at 3 V, 160 at 6 V. Published 960 pulses per output turn. Encoder supply 4.5–7.5 V. Listed maximum stall current 2.8 A. | Useful documented TT comparison. Speed is a concern on the existing rail. Check A/B levels and level translation. The listed stall figure lacks a matching 3.3 V test point. Confirm the pulse convention before multiplying by four. |
| [Nulllab TT encoder motor](https://github.com/nulllaborg/tt-encoder-motor) · reference design | 90∶1, PH2.0, 3.3–5 V feedback, 12 PPR, calculated 4,320 counts at ×4 | Good wiring and decoding reference. A matching orderable variant and 3.3 V loaded speed are unconfirmed. |
| [Pololu 5135](https://www.pololu.com/product/5135) · [RobotShop Canada](https://ca.robotshop.com/products/pololu-501-micro-metal-gearmotor-mp-6v-w-12-cpr-encoder-side-connector) C$42.79 | 6 V MP, 420 rpm unloaded, 0.67 A extrapolated stall at 6 V. Shaft 3 mm D × 9 mm. Motor encoder 12 counts including ×4. Actual reduction 51.45∶1 gives 617.4 counts per output turn on average. | Well specified, but needs new mounts and wheel retention. Verify output bearing loads or use external wheel bearings. A different drive architecture. |

### Fit and power

The [motor cradle](Cradle.md) locates a specific 18.6 mm case with two Ø3 bores and a boss. The installed output is double-ended, Ø5.4 mm with 3.70 mm across flats. A custom D058 through-drill carries the long axial retainer. A metal or tapped stub may prevent that retention scheme even if a TT wheel slips on. Check both shaft ends, thread depth, gearbox internals, mounting datum, connector insertion, cable bend and withdrawal. No replacement is a verified mechanical fit.

The shared B56 [D24V25F3](https://www.pololu.com/product/2849) feeds the two [Pololu 2130](https://www.pololu.com/product/2130) dual bridges at 3.3 V. The regulator is nominally 2.5 A across the four motors. The bridge carrier lists 1.2 A continuous and 2 A peak per channel. Adafruit measured 120 rpm free and 1.1 A stalled at 3 V on its sample. The [replay](../../results/encoder-replay.json) reaches 96.67 rpm in magnitude. A replacement needs the loaded speed and torque on the actual PWM supply. Nominal 6 V figures cannot establish that. Four 1.1 A stalls would already exceed the shared regulator rating. Do not run that test on the bot.

## Same-course comparison

[3,717 frames](../../results/compact-demo.json) cover 37.16 seconds at 10 ms intervals. [Rig](../../rig.py) logs separate shaft and hub angles. The [relative rotation joint](../../wheel_drive.py) models fitted coupling play. Internal gear train backlash is absent. The observed peak-to-peak hub-minus-shaft angles were 8.714° FL, 10.021° FR, 7.117° RL and 7.670° RR. At 30 mm radius these span 3.73–5.25 mm. They are simulated excursions, not measured gearbox play.

At **22.74–22.84 s** the front-right shaft moved −5.686 mm at rim radius. The hub moved −1.221 mm. The optical counter stayed at 244. Even perfect shaft sensing would have misestimated the hub displacement by 4.465 mm in this window.

| Source | Rim pitch, mm | 100 ms RMS error, mm | 1 s RMS error, mm |
|---|---:|---:|---:|
| Existing optical with simulated direction | 9.425 | 4.095 | 4.694 |
| Two optical phases on the 20-slot disk, ideal ×4 | 2.356 | 1.025 | 1.759 |
| 576 counts at motor, output equivalent | 0.327 | 0.348 | 1.481 |
| 617.4 counts at motor, output equivalent | 0.305 | 0.345 | 1.480 |
| Hub A/B, 32 magnetic poles | 2.945 | 1.213 | 1.191 |
| Hub target, 256 counts | 0.736 | 0.297 | 0.302 |

The [calculation](../../encoder_review.py) compares signed displacement over all overlapping windows on each wheel against the hub. It lends the existing unsigned channel the simulated sign of net shaft motion. For proposed counters the ideal expected squared error is the squared difference between sensing location and hub travel plus `pitch² × f × (1 − f)`, where f is the fractional part of signed travel in counts. This averages over an unknown uniform starting phase. Motor candidates assume zero additional gearbox clearance and no lost edges. No candidate motor dynamics or controller improvements were simulated. The figures measure wheel rotation, not chassis distance.

A separate hypothetical reversal illustrates the limit. With 5° of gearbox play referred to the output, a 576-count motor sensor can report eight counts or 2.62 mm at the rim before the output engages. The real play needs measurement. Measure both the resting clearance and the error under load.

## A hub pickup that preserves the wheel

The [installed STEP screen](../../encoder_clearance.py) tested all four inboard hub faces. The proposed axially magnetized ring has 32 alternating pole sectors, 13 mm ID, 20.5 mm OD and 1.5 mm thickness on a 0.1 mm bond. The read track radius is 8.375 mm. Each pole occupies about 1.64 mm of arc. The annulus had full nominal support in a 0.01 mm witness section. The [custom ring supplier](https://mainrichmagnets.com/multipole-ring-magnets) is a quotation lead. No magnet strength or production tolerance has been validated.

A candidate is [TI TMAG5110B2AQDBVR](https://www.ti.com/product/TMAG5110/part-details/TMAG5110B2AQDBVR) with the Z axis normal to the ring and X tangent. Use the [data sheet](https://www.ti.com/lit/ds/symlink/tmag5110.pdf) for package axes and switching limits. Its open-drain outputs need two pull-ups to 3.3 V. Sixteen pole pairs give 64 decoded counts per turn. The **256-count target** requires another sensing or interpolation method.

The fixed pickup above the axle was modeled as a 3.2 × 3.2 × 1.5 mm envelope with a 6 × 4 × 0.8 mm PCB. The [results](../../results/encoder-clearance.json) show zero overlap through a full relative revolution, a 0.65 mm ring-to-envelope gap and a nominal 1.275 mm minimum clearance to existing solids at the sleeve. Actual Hall die distance will be larger than the envelope gap. The screen excludes cable, bracket, connector, runout, adhesive variation, flex, tolerances, service access and magnetic interference. Test field reversals on both axes with PWM running and check the compass before choosing a ring. Nothing in the build was changed.

## Wiring and firmware implications

- The [current harness](harness.csv) routes one signal per wheel plus power and return per pair. A/B feedback on four wheels needs eight inputs. Each axle trunk needs six conductors if power and ground are shared. Maintain separate motor-current paths, strain relief, polarity labels and a defined receiver state on disconnect.
- The [ESP32-S3 PCNT peripheral](https://docs.espressif.com/projects/esp-idf/en/latest/esp32s3/api-reference/peripherals/pcnt.html) has [four counter units](https://documentation.espressif.com/esp32-s3_technical_reference_manual_en.pdf#page=1440). Each can use both channels for one quadrature pair. The [board header map](../../electronics/population.csv) and [firmware](../../src/pins.h) leave no four uncomplicated inputs while preserving the current interfaces. On [DevKitC-1 v1.1](https://docs.espressif.com/projects/esp-dev-kits/en/latest/esp32s3/esp32-s3-devkitc-1/user_guide_v1.1.html), avoid octal memory GPIO35–37, USB 19/20, UART 43/44, RGB 38 and [boot straps](https://docs.espressif.com/projects/esp-hardware-design-guidelines/en/latest/esp32s3/schematic-checklist.html) 0/3/45/46. Confirm the board revision before assigning GPIO48. A separate [PIO quadrature fixture](https://github.com/raspberrypi/pico-examples/blob/master/pio/quadrature_encoder/quadrature_encoder.pio) can log both sensors during evaluation.
- Preserve signed position and separate motion validity. Check both phase orders, invalid transitions, chatter, wrap, cable faults and loss of communication. The existing stall guard expects a change within 300 ms above its PWM threshold. Motor-side counts can continue with failed gears or a loose hub. Keep an independent output-motion check.
- The sonar logic expects approximately 55 µs per 20-slot edge and a median advance of eleven edges. At 576 counts per output revolution the same progression is about 317 counts. Rework distance units, signed reversal handling and the slope test together. Feeding signed negative counts into unsigned progress arithmetic can create a false large advance. Update telemetry, replay and tests together.

## Smallest useful bench experiment

1. Buy one metal-shaft motor with the matching cable if available. Obtain the seller's wiring diagram. Establish the DC motor pair, sensor supply range, signal topology and high level before connecting any logic. Never assume wire colours or apply motor voltage to the encoder.
2. Use a restrained, current-limited fixture and independent witness marks on output and hub. Observe A and B during ten slow turns in each direction. Record A cycles and all valid transitions separately. Check the phase order, repeatability and return-to-zero error.
3. Record motor counts and video or an independent angle gauge simultaneously through repeated reversals at low speed, first unloaded and then under representative wheel load. With power removed, assess hub clearance while holding the output. Quantify how far motor counts advance before the shaft moves and how far the shaft moves before the rim follows.
4. Compare current, loaded speed, heat and low-speed control against a 3777 on the same drive electronics. Replay straight, strafe and pivot duty cycles. Reject any design that fails fit, rail, stop or thermal limits. Repeat on four specimens before changing the build.

To reproduce from the V2 Python environment run `python encoder_review.py`, `python encoder_clearance.py` and `python -m unittest test_encoder_review`. Open the generated [offline viewer](../../results/encoder-review.html) in a browser.
