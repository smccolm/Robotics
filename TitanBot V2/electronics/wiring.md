# Control carrier and harness

The [S recovery and T early shutdown options](recovery/README.md) use the Q board, INA260 and existing PCA9685 channels. The permit board shares ENABLE with traction. Inhibit both functions during the recovery wait. During a release the bridges can be awake with zero wheel commands. Verify both signal and power removal independently.

The [R power and response monitor](response/README.md) reads the Q board and existing pack monitor on the same bus. Select `response_3v3` for the simulated trial. R adds no wires, heater switch or second shunt.

The [Q paired temperature option](paired/README.md) replaces B18 with Q01 on the existing four-wire TEMP branch. It also replaces the two D021 bonds with ceramic and adhesive stacks. Use its [separate wiring table](../fabrication/paired/leads.csv) for all 20 new conductors. Fit only one temperature board. The O, P and Q firmware targets use different sensor checks.

For the [P sensor variant](thermal/README.md), remove B18 and terminate the existing TEMP harness at TB-P01. The [ten dedicated sensor leads](../fabrication/thermal/leads.csv) are additional to the K harness.

**Revision K supersedes the old cable estimates.** Use the [terminal assignment and load study](revision-k.md), [wire schedule](circuit.csv) and [distribution boards](distribution). The earlier cut list and disconnected loom below are archival comparisons only.

**Review revision D • 29 December 2026 • unpowered prototype design**

The carrier is a single-sided 94 × 72 × 1.6 mm breakout for an ESP32-S3-DevKitC-1 with WROOM-1U-N16R8. It contains logic connections, bias resistors, input bypass and the sonar divider. Two separate DRV8833 modules and a PCA9685 board sit on the front shelf. The [permit board](permit/README.md) gates the two sleep inputs and the PWM inhibit signal. The power disconnect, regulators and protection circuitry are separate from the logic PCB. The [rear carrier](cassette.md) now holds all three regulators. They require an electrical review before energizing hardware. The carrier alone cannot run a robot.

Open [the project](Titan.kicad_pro), [schematic](Titan.kicad_sch), [routing](Titan.kicad_pcb) or [schematic PDF](../exports/Carrier.pdf). Use the local TB libraries. Regeneration from [design.py](../design.py) and [pcb.py](../pcb.py) replaces generated board and netlist edits. The same source emits [firmware pins](../src/pins.h), [cavities](harness.csv), [component pad positions](placement.csv) and [CAD drill locations](population.csv).

## Power domains

The diagram shows the fitted [3.3 V motor variant](motor-supply.md) with a dedicated B56 after the actuator disconnect and before the two bridge supplies. Its low-voltage winding model and new scope traces are separate. Both configurations remain unqualified.

```mermaid
flowchart LR
    pack["Protected 2S pack"] --> fuse["Fuse and master disconnect"]
    fuse --> shunt["INA226 high-side shunt"]
    shunt --> logic["Logic buck 5 V"]
    shunt --> kill["Independent actuator disconnect"]
    logic --> esp["J2 • controller"]
    logic --> camera["Pan camera and blower"]
    esp --> sensors["3.3 V I²C and sensors"]
    kill --> motorbuck["B56 motor converter on D048"]
    motorbuck --> bridges["DRV8833 pair and local capacitors"]
    kill --> servo["Servo buck 5 V"]
    servo --> tools["Pan and two jaws"]
    esp --> gates["Permit board • logic gating"]
    logic --> gates
    kill -. dry status contact .-> gates
    gates --> bridges
    gates --> pca["PCA9685 logic"]
    pca --> tools
    bridges --> motors["FL FR RL RR"]
```

- Use a current-limited bench supply for bring-up. The installed source envelope assumes a purchased protected [RL809 factory variant](revision-k.md) 2S pack, modeled at 2.5 Ah, with matched external charger, keyed disconnect and documented limits. No loose cells or in-chassis charging. The [CPSC warning](https://www.cpsc.gov/Newsroom/News-Releases/2021/CPSC-Issues-Consumer-Safety-Warning-Serious-Injury-or-Death-Can-Occur-if-Lithium-Ion-Battery-Cells-Are-Separated-from-Battery-Packs-and-Used-to-Power-Devices) informed this choice.
- At the source, size the DC fuse and disconnect from actual pack, fault current, wire, connector and inrush data. The firmware's 4.5 A threshold cannot replace overcurrent protection. Use a separate, accessible, latching actuator cutoff that disconnects both motor and servo energy even with the CPU hung. Prevent power returning via logic pins. Require deliberate manual reset and neutral re-arm. Prove the independent circuit with dummy loads first.
- The shunt assumption is 10 mΩ with Kelvin connections. The [INA226](https://www.ti.com/lit/ds/symlink/ina226.pdf) input conversion uses 1.25 mV per bus count and 2.5 µV per shunt count. Verify shunt value, direction, power and common mode. Use a star return at the supply distribution point. Motor and servo return currents stay outside the PCB, USB and signal harness.
- The two 5 V converters are independent. Start with a design target of 2 A logic and 3 A servo continuous at the **actual** minimum pack voltage and enclosure temperature. The servo overload model fails at 4.2 A. Select regulated modules and a monitored cutoff for a real stall. Confirm 4.75–5.25 V under load at each endpoint. Use a single controller power source. Disconnect external 5 V before USB programming and keep actuators isolated.
- Place one 470 µF low-ESR capacitor at each driver VM pair and local ceramics per module requirements. The model lumps these as 940 µF, 28 mΩ ESR and 1 µF bypass. Target 42 mΩ total harness loop including connectors. Measure it. Suppress motor noise at the motor terminals and verify the rail on braking with a scope. The [ngspice model](buffered.cir) covers winding switching and decay at rest. It excludes spinning rotor regeneration, BMS opening and parasitic wiring resonances beyond the lumped values.

## Connector schedule

From the component side with the DevKit USB sockets to the right, J1 is the lower module row, J3 the upper. Each outer row fans out the adjacent inner row. Cavity 1 is the square pad on the left. Use keyed, marked mating housings and block unused positions. Confirm the orientation with a paper template and continuity checks. The [official v1.1 drawing](https://dl.espressif.com/dl/schematics/esp_idf/DXF_ESP32-S3-DevKitC-1_V1.1_20220429.pdf) gives a 25.4 mm width, two 1.27 mm edge offsets and 2.54 mm pitch. The modeled row spacing is 22.86 mm. All [44 centres](../sourcing/devkit-drill.csv) agree with the extracted DXF. Measure the [socket stack](../results/devkit-fit.json) before populating the full boards. For C2 the drawing's 10 V is a minimum rating. Fit B27 at 16 V after checking polarity and the formed leads. Verify the actual 1U variant. No assignments use GPIO35–37, reserved for octal memory on this configuration. See the [pin table](https://documentation.espressif.com/esp-dev-kits/en/latest/esp32s3/esp32-s3-devkitc-1/user_guide_v1.1.html).

| Port and cavities | Function | Destination and constraints |
|---|---|---|
| J2 1–2, 21–22 | V33, V33, V5, GND | Logic only. Check the DevKit regulator budget before attaching sensors. |
| J2 4–7 | FL A/B, FR A/B | Front dual bridge AIN1/2 and BIN1/2 |
| J2 8–11 | RL A/B, RR A/B | Rear dual bridge AIN1/2 and BIN1/2 |
| J2 12 | ENABLE | 1 kΩ pulldown. Active-high request to Permit J1.5 |
| J2 15–18 | Encoder edges | FL, FR, RL, RR. One 3.3 V signal each. Verify 20 rising edges per turn. No physical direction bit. |
| J2 19–20 | SDA, SCL | Shared 3.3 V bus, 100 kHz, 3.3 kΩ pull-ups on carrier |
| J4 1, 21–22 | GND | Logic references |
| J4 4–5 | BLE_RX, BLE_TX | HM-10 TX, RX at 3.3 V and 9600 baud. Diagnostic output only. |
| J4 6–7 | TRIG, ECHO5 | Buffer TRIG for the actual module. ECHO5 passes through R9 10 kΩ and R5 15 kΩ to GPIO41. |
| J4 8 | FAULT_N | Wire compatible open-drain bridge faults together, 10 kΩ to V33 |
| J4 9 | RUN_OK | Dry auxiliary contact to V33 when interlock closed. Tee to Permit J1.6. External safety chain must interrupt power directly. |
| J4 17 | SERVO_OE | 4.7 kΩ to V33 inhibits PWM on reset. To Permit J1.4. Take PWM_OE from Permit J2.4 only. |
| J4 18 | FAN_TACH | B20 yellow FG, 3.3 V via R8 10 kΩ. Red and black join the logic feed at J2.21 and J2.22. O requires two valid windows of falling edges. Test tach lead loss and a running fan with low airflow in the [cooling study](cooling-o.md). [ACM routing, speed and diagnostics](../fabrication/ACM-01.md). |

The [Pololu 2130 carrier](https://www.pololu.com/product/2130) pulls nSLEEP high and has current limiting disabled as supplied. **Never assume a disconnected ENABLE lead inhibits these modules.** Install and verify the [local biases and wiring](permit/README.md) on the actual modules. A detached motor sleep wire does not override the servo output. Verify with a meter and scope before connecting motors. An acceptable module alternative exposes nSLEEP without pull-ups and has a documented appropriate current limit. The [DRV8833 data sheet](https://www.ti.com/lit/ds/symlink/drv8833.pdf) distinguishes package thermal limits. Validate dissipation with both bridges loaded. The simulated 1.6 A per-winding peak screen gives no continuous rating.

| I²C address | Function | Configuration |
|---|---|---|
| 0x40 | PCA9685 | 50 Hz using prescale 121 at nominal 25 MHz. Logic VCC 3.3 V, servo V+ separately supplied. Check servo input thresholds. |
| 0x41 | INA226 | A0 high and A1 low. Raw signed shunt count × 0.25 mA. |
| 0x49 | TMP102 | ADD0 high, 12-bit format. O uses shutdown and one-shot conversions, checking busy and ready. Verify placement against both boards and converters. |
| 0x68 | MPU6500 | AD0 low. Raw gyro Z for diagnostics. |
| 0x0D | QMC5883L | Check identity. A GY-271 label does not specify the installed IC. |

The [PCA9685](https://www.nxp.com/docs/en/data-sheet/PCA9685.pdf) has one shared PWM frequency. Channels 0, 1 and 2 drive pan and mirrored jaws, respectively. Pan is 1500 ± 400 µs. The mirrored jaw width offsets are ±(floor(162 × grip) − 32) µs about 1500. Grip runs from 0 to 1. Establish real neutral and mechanical endpoints with the horns removed first. Eight ESP32 LEDC outputs handle the bridges separately at 20 kHz. Remove conflicting breakout pull-ups, check total capacitance and verify 30–70% rise time against [UM10204](https://www.nxp.com/docs/en/user-guide/UM10204.pdf). The modeled 397 ns edge exceeds the 300 ns fast-mode limit.

## External fixture and commissioning holds

Use [the supplier schedule](../sourcing/buy.csv) to identify the proposed parts. J2 and J4 plug tails are hand-wired. Their unkeyed headers require an orientation check, insulated joints, strain relief and deliberate polarity marking. The site of each assembly and a first cut length are listed in the [harness plan](cut-list.csv). Check final branch lengths, local supplies, contact types and return paths before cutting.

- B38 is the original master and actuator switch pair on the external 2S fixture. Its 12 V rating precludes a fully charged 3S pack. The [AC carrier](../fabrication/rear/README.md) replaces both with panel-mounted 24 V candidates and [six revised lead ends](../results/ac-tails.csv). The second actuator pole provides isolated RUN_OK indication. Demonstrate interruption of both actuator branches and no backfeed. These switches do not implement safety-rated reset or undervoltage lockout. In particular, closing a maintained switch while software remains enabled can restore motion. Resolve restart inhibition before powered operation.
- B41 and B42 form a proposed 5 V AHCT buffer fixture for TRIG. Ground the selected active-low OE, ground spare inputs and inhibit unused channels. Keep the divider on ECHO. Use a 100 nF local bypass. Test thresholds and boot state with the module disconnected.
- Each [axle board](encoder/README.md) uses two ITR9608-F forks, 100 Ω per LED and 20 kΩ per collector to 3.3 V. B66 buffers the outputs. The ESP32 inputs use pull-downs. The rear board rotates 180°, swapping the A/B wheel mapping. Verify LED current, pinout, polarity, edge slew, optical margin and counts before trusting stall detection. The four outputs remain single-channel.
- The K 7 A fuse is a candidate pending interruption and inrush review. PWM pulses may exceed the motor's published 6 V rating. See [source limits](../sourcing/README.md). Do not commission the drive from this proposal without resolving both issues.

## Fabrication and routing

[Bottom copper](../results/copper.svg) and [isolation preview](../results/isolation.svg) use board coordinates. Yellow shows copper, green shows the swept cut in the preview. These are top-view references. [Gerbers and drills](../exports/cam/) require CAM setup, underside registration, stock thickness, tool choice, probing and a witness coupon. No machine motion files are provided. The board has no vias. Single-sided stock requires solderable through-hole leads from the underside. Maskless boards need isolation from the conductive deck and standoffs.

[isolation.py](../isolation.py) reconstructs pads and segments from KiCad, checks each net for one connected region and compares a 0.27 mm effective cut plus 0.055 mm registration per side with the actual nearest gap. It checks the swept cut against copper and the board edge. [Drill centers](../results/drill-centres.csv) use center origin, X right, Y up. Check a 2.54 mm pitch coupon, hole sizes, mirror orientation and continuity before committing material.

[Cut list](cut-list.csv) lengths are estimates, including termination allowance. [Center lines](../results/loom.json) are visual routing aids. They do not resolve individual cables against every solid. Use rated crimp contacts and matched dies for the actual conductor and insulation diameters. Pull-test samples. Route twisted motor pairs away from the compass, RF feed, echo and I²C. Protect both bridge openings with grommets, strain-relieve plugs and check the complete battery and camera service loops. Keep the HM-10 exit bend at least 15 mm. Use the radio supplier's minimum bend on the U.FL cable and check the installed antenna against [Espressif layout guidance](https://docs.espressif.com/projects/esp-hardware-design-guidelines/en/latest/esp32s3/pcb-layout-design.html). The control AP, camera and HM-10 share the 2.4 GHz environment. Test with all three active.
