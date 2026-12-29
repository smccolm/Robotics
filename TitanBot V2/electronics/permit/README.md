# Actuator permit board

**Revision C · 29 December 2026 · signal-level prototype**

[KiCad project](Permit.kicad_pro) · [Schematic](Permit.kicad_sch) · [Layout](Permit.kicad_pcb) · [Schematic PDF](../../exports/Permit.pdf) · [Pad map](placement.csv) · [Parent harness](../wiring.md)

The ESP32 requests motion on ENABLE. A separate dry contact indicates that the independent actuator supply disconnect is closed. A 5 V quad NAND gate checks both inputs before it wakes either motor bridge. The same circuit forces the servo controller's OE high whenever permission is absent. This circuit has no latch, independent health monitor, electrical isolation or power switching. **It cannot serve as an emergency stop.** Keep an independent, manually reset energy disconnect for both motor and servo branches. Leave actuator supplies isolated during initial tests.

## Build and connect

The PCB is 23 × 58 × 1.6 mm with through-hole parts, bottom copper only, two Ø3.8 mm post holes and 32 electrical pads. Place U1 SN74AHCT00N in the 14-pin DIP footprint, R1–R3 10 kΩ each, and C1 100 nF near pin 14. Confirm the resistor bodies fit the 5.08, 10.16 and 12.70 mm lead spacings, trim underside leads and insulate the reservoirs below. J1 and J2 are 2.54 mm pitch solder tails. Use keyed connectors beyond the board with strain relief. Identify pin 1 by the square pad. Fit the two 15 mm pillars under the board before installing the front tool deck.

| Permit pin | Signal | Far end |
|---|---|---|
| J1.1 | GND | Titan J2.22 logic ground |
| J1.2 | V33 | Titan J2.1, bias only |
| J1.3 | V5 | Titan J2.21, regulated 5 V logic |
| J1.4 | SERVO_OE | Titan J4.17, high inhibits |
| J1.5 | ENABLE | Titan J2.12, high requests |
| J1.6 | RUN_OK | Titan J4.9, auxiliary contact closes to V33 |
| J2.1 | SLEEP | Split to both DRV8833 nSLEEP pins, high wakes |
| J2.2 | GND | Signal return to both drivers |
| J2.3 | GND | PCA9685 signal return |
| J2.4 | PWM_OE | PCA9685 OE, high inhibits |

**Additional parts at the destinations** are essential. Fit a separate 1.8 kΩ ±1% pull-down at each driver nSLEEP input, on the module side of the connector. At the PWM board use 10 kΩ from OE to regulated 5 V logic. Verify the OE input accepts this voltage, remove any conflicting module pull-down or select a compatible board. Keep PCA VCC at 3.3 V and its servo supply separate. Never connect the two 5 V output signals back to ESP32 GPIO. Use the [rough cut list](../cut-list.csv) only for planning. Confirm each cable path, minimum bend, slack and connector clearance on the actual assembly. The flexible harness is excluded from the rigid-body interference calculation.

## Signals and limits

The NAND netlist implements `SLEEP = ENABLE AND RUN_OK` and `PWM_OE = SERVO_OE OR NOT SLEEP`. R1 and R2 hold detached inputs low. R3 pulls the MCU's servo inhibit request high. The [simulator](../../permit_sim.py) reads the [KiCad XML](../../results/Permit.xml), checks pad functions, evaluates [all eight input states](../../results/permit-truth.csv) and generates a [loaded ngspice circuit](permit.cir) from those gate connections.

| Modeled case | At the drivers | At PCA OE | Implication |
|---|---:|---:|---|
| Both requested at 1.60 ms | 4.305 V | 0.170 V | Motor and PWM outputs permitted |
| Contact opened at 2 ms with requests held | 0.159 V | 4.502 V | Both inhibited, even with stale MCU requests |
| Contact returns after MCU cleared ENABLE | Low | High | Remains inhibited |
| ENABLE wire reconnected with live requests at 4.5 ms | High | Low | Both may resume without re-arm |
| Common sleep lead opened at 5 ms | 0.335 V | 0.170 V | Motors inhibited, servo request persists |

A break on only one driver branch can leave the other pair driving. The common gate cannot detect this asymmetry. An independent maintained shutdown and neutral restart checks are necessary. A missing signal can also release the gripper. Keep test articles supported.

In the [corner calculation](../../results/permit-corners.csv) each module pulls up through an assumed 47 kΩ ±5% to a 6.4–8.55 V motor supply. The calculated maximum disconnected voltage is 0.335 V against a 0.5 V low threshold. The two local pull-downs and estimated input loads draw up to 5.92 mA from a 5.25 V source under these assumptions. Check the actual module bias and trace it to its rail. A different resistor value, a backfeed path or a different IC requires a fresh calculation.

[Waveforms](../../results/permit-scope.csv) include a 1.42 µs modeled contact-to-sleep delay and 1.27 µs to inhibit PWM. These are electrical threshold crossings with a behavioral gate, 42 Ω output resistance and assumed line capacitance. They exclude contact bounce, output propagation tolerances, motor coast, power removal, servo response and bridge wake-up. Logic rails remain valid during the simulation. Bench-check shorts, unpowered logic leakage, startup order, brownouts and disconnection with dummy loads and actuators isolated. Confirm an independent disconnection persists through restored logic and a stuck request. Do not infer a stop time from the gate trace.

## Reproduce and review

From the V2 root run `python project.py electronics`, then `python project.py test`. [Board generation](../../permit.py) overwrites the generated project. The [routing check](../../results/permit-drc.txt) and [schematic check](../../results/permit-erc.txt) found zero errors. [Isolation geometry](../../results/permit-isolation.json) gives 0.640 mm minimum spacing between nets, 0.565 mm to the board edge and 0.260 mm nominal residual for the assumed cutter and position allowance. Check the two J1 request pads and the GND route around J2 on a coupon under magnification and continuity-test before populating. Tool paths and drill alignment require shop verification.

The first routed design passed nominal KiCad and cutter checks but the 0.485 mm gap at J2.4 passed only 8,182 of 12,000 randomized isolation screens. Moving the 0.55 mm ground trace from X −10.60 to −10.71 mm and narrowing the return segment to 0.45 mm increases this gap to 0.645 mm. The closest pair is now SERVO_OE and ENABLE. The [same sample set](../../results/permit-routing.csv) with the revised layout passed all 12,000 isolation screens. [The combined study](../../results/build_mc.csv) still records 12 screw-fit failures.

For each draw both boards share a 0.17–0.27 mm cutter width, 0.02–0.08 mm extra kerf, 0.030–0.080 mm registration allowance per side and ±0.035 mm total copper growth. The model requires 0.08 mm spare space between nets and to the outline after sweeping. These uniform ranges are design assumptions. Validate them on a coupon. The long single-sided ground path can introduce ground bounce. A short jumper or different layout may be necessary after measurement.

### Component references reviewed 29 December 2026

- [Pololu #2130](https://www.pololu.com/product/2130) documents the default high sleep bias and disabled current limiting. The [support discussion](https://forum.pololu.com/t/drv8833-sleep-mode/6196) informed the 47 kΩ assumption. Verify the purchased revision.
- [TI DRV8833](https://www.ti.com/lit/ds/symlink/drv8833.pdf) specifies nSLEEP thresholds of 0.5 V low and 2.5 V high. Allow for bridge wake-up before expecting torque.
- [TI SN74AHCT00](https://www.ti.com/lit/ds/symlink/sn74ahct00.pdf) accepts 3.3 V commands at a valid 4.5–5.5 V supply. The input thresholds are 0.8 and 2 V. Check the selected temperature grade and loaded output limits at 8 mA.
- [NXP PCA9685](https://www.nxp.com/docs/en/data-sheet/PCA9685.pdf) specifies input tolerance and OE behavior. Verify actual module pin connections, output polarity and disabled state on the bench.
