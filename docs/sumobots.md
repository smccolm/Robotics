# Sumobot family

[Projects](../README.md) · [G4 videos](videos.md#g4) · [Drive demonstrations](videos.md#demonstrations) · [Host checks](review.md)

The [club's wireless project page](https://sites.google.com/view/harmony-maker-club/robotics/sumobots) identifies Bluetooth Sumobot as a modification of the G4 platform. This explains the similar body shape. Compare the gearbox and mounting plate independently. The [G4 file](https://github.com/TrueNorthMech/G4-Tethered-Sumobot/blob/bfc35597a93b6bf3ce2e977e82887baa32aa2bf5/Tamiya%2070168%20Double%20Gearbox.stl) says **70168**, while the [Bluetooth parts list](https://github.com/lead-harmony-lab/Bluetooth-Sumobot/blob/7d8e8bc482a4e9a7af41832b26f4a0041aca9887/README.md) says **70097**.

## Bluetooth Sumobot

[Body, wheel and mounting files](parts.md#bluetooth-sumobot) · [Shield schematic](https://github.com/lead-harmony-lab/Bluetooth-Sumobot/blob/7d8e8bc482a4e9a7af41832b26f4a0041aca9887/L293D%20BlueTooth%20UNO%20Shield/L293D%20BlueTooth%20UNO%20Shield.sch) · [Arduino sketch](https://github.com/lead-harmony-lab/Bluetooth-Sumobot/blob/7d8e8bc482a4e9a7af41832b26f4a0041aca9887/Bluetooth_Sumobot.ino) · [Phone and robot demo](https://www.youtube.com/watch?v=xmqpQw_RJdU&t=17s)

### Pin trace and two discrepancies

**Arduino D5 goes to U1 pin 15 in the design files.** The [sketch comment](https://github.com/lead-harmony-lab/Bluetooth-Sumobot/blob/7d8e8bc482a4e9a7af41832b26f4a0041aca9887/Bluetooth_Sumobot.ino#L8) says pin 14. Both the [netlist](https://github.com/lead-harmony-lab/Bluetooth-Sumobot/blob/7d8e8bc482a4e9a7af41832b26f4a0041aca9887/L293D%20BlueTooth%20UNO%20Shield/L293D%20BlueTooth%20UNO%20Shield.net#L308-L325) and the [PCB pads](https://github.com/lead-harmony-lab/Bluetooth-Sumobot/blob/7d8e8bc482a4e9a7af41832b26f4a0041aca9887/L293D%20BlueTooth%20UNO%20Shield/L293D%20BlueTooth%20UNO%20Shield.kicad_pcb#L503-L508) put D5 on pin 15 and pin 14 on J3.4. The [TI L293D pin table, page 3](https://www.ti.com/lit/ds/symlink/l293d.pdf#page=3) identifies 15 as input 4A and 14 as output 4Y. This corrects the annotation. The Arduino pin number in the code remains 5.

| Uno | Published connection | Sketch role |
|---|---|---|
| D3 | J1.3 | SoftwareSerial RX, 9600 baud |
| D4 | R1.1 and R2.2, R1.2 to J1.4 | SoftwareSerial TX, see below |
| D5, D6 | U1.15, U1.10 | Right direction |
| D8, D7 | U1.7, U1.2 | Left direction |
| D9, D10 | U1.1, U1.9 | Left and right PWM enables |

**The HC-06 receive path also needs review.** The sketch's opening comment calls for a voltage divider on TX. In the [recorded nets](https://github.com/lead-harmony-lab/Bluetooth-Sumobot/blob/7d8e8bc482a4e9a7af41832b26f4a0041aca9887/L293D%20BlueTooth%20UNO%20Shield/L293D%20BlueTooth%20UNO%20Shield.net#L401-L410), D4 shares the R1/R2 junction, R2 returns to ground, and the module-side J1.4 has only R1 in series. The junction is on the driven side. Do not assume this implements the expected attenuation at the module input. Confirm the board revision, module ratings and real signal levels before connection. These observations describe files only. They do not validate the fabricated board or apply to SparkBot's proposed shield.

The [board layout](https://github.com/lead-harmony-lab/Bluetooth-Sumobot/blob/7d8e8bc482a4e9a7af41832b26f4a0041aca9887/L293D%20BlueTooth%20UNO%20Shield/L293D%20BlueTooth%20UNO%20Shield.kicad_pcb#L905-L967) labels the resistor footprints by value, `1K` and `2K`. They correspond to R1 and R2 in the netlist. The [source checks](../tools/verify.py) compare both representations before running the host tests.

### Reproduced command behavior

The [active loop](https://github.com/lead-harmony-lab/Bluetooth-Sumobot/blob/7d8e8bc482a4e9a7af41832b26f4a0041aca9887/Bluetooth_Sumobot.ino#L41-L79) writes PWM before collecting available serial bytes and comparing a whole burst. The separately declared `left()` and `right()` helpers would turn differently. The active branches stop one side.

| Exact burst | D5 D6 | D8 D7 | Interpretation from the code |
|---|---|---|---|
| `forward` | 0 1 | 1 0 | Both forward |
| `reverse` | 1 0 | 0 1 | Both reverse |
| `left` | 0 1 | 0 0 | Left side stopped |
| `right` | 0 0 | 1 0 | Right side stopped |
| `stop` | 0 0 | 0 0 | Both direction pairs low. PWM remains set. |

On the host, the forward pattern persisted for **1,000 empty iterations**, a combined `forwardstop`, a newline-terminated stop and a stop split into `st` and `op`. Exact `stop` cleared it. The delay stub has no wall clock. This checks parser behavior under specified burst boundaries.

`half` sets 155 despite a comment mentioning 153. `faster` and `slower` step by 50. From 255, repeated decreases reach **5**, so speed reduction is not a stop command. Changes reach the enable outputs on the following pass. See the [test](../checks/bench.cpp).

## SumobotController

The [2018 activity](https://github.com/lead-harmony-lab/Bluetooth-Sumobot/blob/7d8e8bc482a4e9a7af41832b26f4a0041aca9887/Android%20Sumobot%20Controller/app/src/main/java/com/example/harmonylab/bluetootharduinocontroller/MainActivity.java) and [2019 activity](https://github.com/TrueNorthMech/SumobotController/blob/768e6361cfae2e278d337045c621c845a448c9c3/app/src/main/java/com/example/harmonylab/sumobotcontroller/ControllerActivity.java) both send the direction on touch-down and `stop` on release. The later [Gradle file](https://github.com/TrueNorthMech/SumobotController/blob/768e6361cfae2e278d337045c621c845a448c9c3/app/build.gradle) targets SDK 28 with minimum 21. Its Bluetooth Classic serial path has no periodic hold refresh or speed buttons in the reviewed activity. The 2018 app test in the README concerned a separately supplied APK. The demo shows motion without identifying a source build.

**Proposed next test, with mocked outputs.** Define a framed command, maximum age and explicit session reset at both ends. A receiver timeout alone would stop a legitimate long press. Refresh while held, then test these cases together.

| Stimulus | Acceptance condition |
|---|---|
| Hold beyond several timeout periods | Fresh frames maintain movement. Record interval and maximum command age in the test fixture. |
| Release, touch cancellation, app backgrounding | Sender ends the hold and issues a stop. Receiver goes idle even if that final frame is lost. |
| Partial, adjacent or delayed frames | Decoder processes complete current commands in order. Invalid traffic cannot renew motion. |
| Disconnect and reconnect | Expiry clears outputs. Reconnection requires a new deliberate press. |

## G4 Tethered Sumobot

The [two-file Git tree](https://github.com/TrueNorthMech/G4-Tethered-Sumobot/tree/bfc35597a93b6bf3ce2e977e82887baa32aa2bf5) gives only the gearbox reference and a short README. The [club build guide](https://sites.google.com/view/harmony-maker-club/jr-skills/tethered-sumobots/g4-tethered-sumobot) fills several gaps.

- The [body dimensions](https://docs.google.com/document/d/1m-wOTvF50hGY5REr9SBnbOnH9ZucRgvIMEh0G68LOB0/edit) cover the body, pedestal, plate, ballast chambers and screw features. The starting block is **125 × 129 × 50** in unitless Blender coordinates. The Bluetooth body mesh spans **129.721 × 125 × 50** in its own axes. That similarity warrants a datum comparison. It does not prove interchangeable plates.
- [Episode 1 at 28:48](https://www.youtube.com/watch?v=tcNrL2220q0&t=1728s) exposes a pedestal collision. Continue to [episode 2](https://www.youtube.com/watch?v=vidZT8Iv0Qk) for the relief and removable plate. [Episodes 5–7](videos.md#g4) distinguish the hub, mold and tread. Treat the gearbox mesh as a clearance reference. It has 84 edges shared by more than two triangles.
- The [controller dimensions](https://docs.google.com/document/d/1kuo9eRcoYk3bTATIJ68OpUdEhG4xJI-0AbHJvFJNC2U/edit) start from a **26 × 68 × 11** unitless switch body and also cover thumb plate and wire guide. The controller lessons show mechanical double-pole, double-throw switching and a board. This is a tethered motor circuit, separate from the Android protocol.
- **Watch by task.** [Contact preparation](https://www.youtube.com/watch?v=4Ufz9ZDSdVA), [controller board](https://www.youtube.com/watch?v=vtQQIMZ4JZ8), [switch assembly](https://www.youtube.com/watch?v=fOr3OD8SDt0), [joining and testing](https://www.youtube.com/watch?v=hjPirZezdjI). The last three are labeled episodes 4–6 on the site and 1–3 on YouTube. A [placeholder](https://www.youtube.com/watch?v=BFeiB2g8nkI&t=14s) supplies no missing procedure.

The [G4 match](https://www.youtube.com/watch?v=aNRyhy4PJpg&t=25s) shows tethered machines in use. The evidence supports a physical design lineage. A full G4 CAD package or schematic still needs recovery or reconstruction.

## Tethered Sumobot

The [2017 enclosure](parts.md#tethered-sumobot) supplies a Blender design and separate 4×AA box, lid and tray meshes. The box and lid have unusual edge counts. Check scale, latch travel and mounting before adapting them. The source gives no complete chassis, cable map or evidence that this is the exact G4 controller box.
