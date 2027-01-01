# Compact V2 · 4195 module service

[Dock datums](docks.csv) · [Wire schedule](connections.csv) · [Connector parts](buy.csv) · [Mounts](make.csv) · [Forming dimensions](checks/loom.csv)

Bench plan, subject to the [clearance review](Motion.md). Support the chassis, inhibit movement, remove USB and the battery, and verify the rails are discharged before separating modules. Grip each housing. Support each loose module and cable branch. Never use a wire or a heat sink as a lifting handle.

## Harness board

Mark both ends with the port ID, cavity 1 and module. Use the [per-lead schedule](checks/loom.csv) for branches. Form the short sensor groups as parallel four-way runs. Preserve conductor order all the way to the localized fan-out. Restrain the fine bead transitions on the removable unit. Verify the supplied wire diameter and retention with the correct crimp tooling. Do a warm-tip identity test on every channel. Loose jumper wires have no common housing retention. Flat ribbon is a poor fit for the multiple bend planes, gauge changes and moving actuator branches. Keep motor pairs together and apart from signal paths. The simulations model individual round jackets. A production binder, spiral wrap or multiway ribbon changes bend stiffness and needs another sweep.

| Service boundary | Connection and order |
| --- | --- |
| NT0 through NT4 | Right driver, left driver, logic converter, servo converter, motor converter. One fully loaded [ZH](https://www.jst.com/wp-content/uploads/2025/06/eZH.pdf) per unit. Primary, ground, witness, ground. T0–T4 and T5–T9 route in AF01 copper to Q01. |
| Q01 | Two five-pin ADC rows, four-position TEMP row for V33, GND, SCL, SDA. |
| N01 | Two independent SW and RAW posts 10 mm apart, four-way SENSE for V33, GND, SDA, SCL. Never bypass MON. |
| AA01 | [Nine contacts](Socket.md) for control, permit, bias, power and returns. J4–J6 are individually marked three-pole Harwin housings. |
| Front AX | FR motor and hub on J2 and J3, FL motor and hub on J4 and J5. |
| Rear AX | RL motor and hub on J2 and J3, RR motor and hub on J4 and J5. |
| Motor and pickup | Six-way PH at the 4195, separate motor pair to XH, four-way ZH to AX. HA uses plated through holes and an encapsulated strain relief. Replace HA with the pigtail. |

The two AX boards share their connector footprint and read opposite ID levels. Both need [current firmware](firmware/frame.h). Spin each unloaded wheel separately and check both counters against the wheel name and direction. Mechanically identical sensor plugs can be interchanged by mistake.

## Unit removal

1. Support the camera bridge and release its screws. Grip CAM and PAN while lifting the bridge, then free the two jaw plugs. Keep the sealed capacitor and both continuous power conductors with each actuator. J4 is pan, J5 left and J6 right. The pin order is PWM, switched VOUT and ground. Release the lower U03 films, lift AA01 parallel to the deck and renew the films on reassembly. Check both returns independently.
2. Park the jaw branches clear of the two screws and the top of Z02. Remove the screws and lift the permit card vertically. Lift Q01 from its three socket rows with all ten probe wires still attached to their own modules. The [access test](checks/access.json) uses the new 33.5 × 17 mm outline.
3. Support each driver and its ZH housing together. Keep the Q02 stack with the [carrier shim](cad/BridgeShim.step). Omit VMM and both sense contacts on the removable side. Keep SLEEP bias on the driver. For regulators, release the tray screws and support FAN, BLE and the coax plug during withdrawal. Leave each bonded sink on its converter. Release the converter screws, then lift each module and its NT housing in parallel. N01 pulls vertically after its two screws are removed.
4. **Control and inertial sensors.** The controller retains its paired sockets. Remove the antenna lead axially before lifting. The IMU uses the taller [H23 spacer](cad/ImuSpacer.step), a longer screw and a four-way socket. Back the screw out of the nut and lift it with the header. X55 stays empty. Confirm the board revision, supply voltage and magnetic calibration with the four rings installed. The deck and its switches remain a service unit.
5. Support the deck. Use a narrow pull tool on the seven underside XH housings. Separate and support the loose harness before raising the deck farther. Release the AX cross screws, grip the four ZH bodies and withdraw parallel to their axes before raising the decoder. Release the PH body above each motor. The wheel hardware is unchanged.
6. Refit in reverse. Renew sacrificial films, check pin identity and isolation, then verify CUT, permit turn-off, probe fault handling and encoder loss on a restrained fixture. Record extraction forces and hot contact drops before powered drive.

## Mechanical hold points

The [front left](cad/FL-Station.step), [front right](cad/FR-Station.step), [rear left](cad/RL-Station.step) and [rear right](cad/RR-Station.step) stations locate the cradle, pickup, magnet, spindle and maximum proposed rear connector envelope. The tail and connector are clearance gauges. An authoritative motor solid and dimensional tolerance drawing were unavailable. Measure tab spacing, molded case, rear extension, cable exit, double flats and bearing projection before ordering mounts.

The [blind socket spindle](cad/DriveStud.step) replaces D058 drilling, D060 and D061. Keep the original wheel key, thrust hardware and spring. Inspect the socket against the actual output before machining. The double flat transmits torque. The socket requires separate axial retention. Qualify the bonded motor and stud as one service unit under pull-off, reversing torque, temperature cycling and side load before fitting a wheel. Use printed tough resin for the revised supports and order the precision spindle in stainless steel. No custom aluminum parts are needed.

[Mainrich](https://mainrichmagnets.com/multipole-ring-magnets) is an RFQ lead for a 13 mm ID, 20.5 mm OD, 1.5 mm thick magnetic ring on a 0.10 mm bond. Nominal pickup envelope gap is 0.65 mm, read radius 8.375 mm. The Hall die is farther away than the package face. Check runout, polarity, flux on both axes and free movement through a full wheel revolution under load.

The clearance scripts test specified rigid envelopes against selected archived solids and adjacent housings. They include nominal seating contact. They do not establish actual hand access, flexible-wire bends, latch force, tolerance stacks, epoxy strength, heat-sink adhesion or a certified assembly sequence. Treat the first build as a fit test.
