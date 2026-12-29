# Robotics engineering handoff for Codex

**Review date** 29 December 2026 · **Scope** 11 projects, 16 accessible source repositories and the SparkBot V2 design series

Use this document to identify what can be reused, which electronics belong to each design and where the published implementation stops. The [source repository register](#source-repository-register) links to the exact revisions reviewed. Project plans come from the original sources. Suggested checks are separate engineering recommendations.

## Executive summary

**TitanBot provides the strongest mechanical starting point.** It includes editable FreeCAD models, STEP exports and printable meshes. The controller assignments and drive firmware still need confirmation. **Bluetooth Sumobot provides the most complete rebuild example.** Its mechanical design, circuit board, Android controls and Arduino sketch can be traced together. In simulation, the sketch kept the last drive command when input stopped. Resolve this before powered trials.

**SparkBot V2 has the newest design evidence.** The videos document substantially more work than the roadmap describes. **Claver** has code for the interface and server across seven repositories. The mobile client still simulates delivery, and the board does not consume the tested server message format. **Maestro** remains a concept in the available sources.

### Project inventory, newest first

| Latest record | Project | Delivered or documented | Planned work or remaining uncertainty |
|---|---|---|---|
| 2026-05-10 | SparkBot V2 | 17 design lessons for a two-wheel robot | Assembly and custom shield listed as upcoming. Source unavailable. |
| 2026-02-23 | TitanBot | Four-wheel Mecanum platform, CAD, print files and parts list | Controller migration proposed. Drive firmware absent from reviewed revision. |
| 2025-11-25 | AIP1640 LED Matrix | Arduino C++ library v1.0.1 and three examples | Display rotation requested by a user. |
| 2020-12-24 | Claver | Touchscreen, server, client, admin and rendering prototypes | Live mobile-to-display delivery unverified. |
| 2020-03-17 | Maestro | Interactive robot description and license | Gestures mentioned in Claver. No actuator implementation published here. |
| 2019-03-04 | G4 Tethered Sumobot | Printable double gearbox reference | Full robot design unavailable in this repository. |
| 2019-02-25 | VEX Shooter | Mechanical designs, photos and two distinct control programs | Determine which program fits the physical machine. |
| 2019-02-24 | VEX Pipe Layer | Claw, cuff and mounting designs | Team retired the design because of its size. |
| 2019-02-24 | SumobotController | Java Android app with Bluetooth drive controls | Current Android and hardware compatibility unverified. |
| 2018-08-22 | Bluetooth Sumobot | Printable body, KiCad shield, Arduino sketch and Android material | No automatic stop on loss of commands in the sketch. |
| 2017-10-29 | Tethered Sumobot | Four-AA battery enclosure | Remaining mechanisms and controller unavailable here. |

Dates use the latest reviewed default-branch commit in UTC, taking the newest of Claver’s seven components. SparkBot uses a video publication date. A later issue, competition date or third-party use does not move a project in the list.

**Evidence convention.** Delivered means a file, example or release is present at the linked revision. A roadmap, a bill of materials (BOM) or a video establishes intent or design evidence. Only the checks explicitly described as run below were executed. No robot was assembled, powered or flashed.

## 01. SparkBot V2

**Purpose.** An educational differential-drive robot for learning CAD, navigation and sumo mechanics. It borrows structural ideas from TitanBot. Its two driven wheels and caster require a different motion model from TitanBot’s four independently driven Mecanum wheels.

**Design evidence.** The [project roadmap](https://github.com/TrueNorthMech/.github/blob/cb6db8851628671acdbe26c82aed9630712f53ed/profile/README.md) describes V1 as stable and schedules a V2 redesign for Q3 2026, with a stiffer chassis, simpler assembly and tool-free battery access. The [encoder lesson dated 10 May](https://www.youtube.com/watch?v=MB-qOTCFYkU) and [enclosure lesson](https://www.youtube.com/watch?v=ro-xF23cnQA) document V2 work in FreeCAD 1.0.2. Their build lists cover the following systems.

| Lessons | Design work documented |
|---|---|
| 1 to 6 | Mobility base, TT motor shims, 20-slot encoder disks for infrared sensing, accessory deck, rail supports and caster geometry |
| 7 to 12 | Battery enclosure and tray, retaining clip, HC-SR04 mount, infrared sensor guard, front scoop and stabilizer |
| 13 to 17 | Arduino mounting platform, enclosure sides and covers, rear stops and sliding latches |

**Planned.** The build list labels full mechanical assembly and the Arduino Uno L293D prototype shield as upcoming parts 18 and 19. It describes a two-cell 18650 power system. The lessons establish the design of encoder and sensor mounts. Closed-loop wheel control, autonomous navigation and sumo behaviour still need implementation evidence.

**Source gap.** The advertised [TrueNorthMech/SparkBot](https://github.com/TrueNorthMech/SparkBot) returned HTTP 404 during review. Access status and publication status cannot be distinguished from that result. Treat the videos as documentation. Recover a revision containing native CAD, electronics and code before assigning build status or assuming dimensions match TitanBot.

## 02. TitanBot

**Purpose.** A modular four-wheel platform designed for forward, lateral and rotational motion. The assembly separates the mobility base, frame rails, battery and control trays, electronics and accessory decks, sensor brackets and exterior panels.

**Delivered.** The [FreeCAD source directory](https://github.com/TrueNorthMech/TitanBot/tree/811f1314258d096d35ee0950c2469369b3753ab2/CAD/3D_Models) contains 15 native models including the prototype assembly. There are also 24 [STEP exports](https://github.com/TrueNorthMech/TitanBot/tree/811f1314258d096d35ee0950c2469369b3753ab2/CAD/3D_Models/STEP), 24 [STL meshes](https://github.com/TrueNorthMech/TitanBot/tree/811f1314258d096d35ee0950c2469369b3753ab2/STLs), a [2D base profile](https://github.com/TrueNorthMech/TitanBot/tree/811f1314258d096d35ee0950c2469369b3753ab2/CAD/2D_Profiles) and a [BOM](https://github.com/TrueNorthMech/TitanBot/blob/811f1314258d096d35ee0950c2469369b3753ab2/Docs/BOM.md). The master assembly is labelled V2.4 while the base and several component files are V2.5. Check mating holes, deck heights and wheel clearance before committing to a full print.

### Controller and power decisions

| Evidence | Technology described | What Codex can rely on |
|---|---|---|
| [Project README](https://github.com/TrueNorthMech/TitanBot/blob/811f1314258d096d35ee0950c2469369b3753ab2/README.md) | FreeCAD 1.0.2, Arduino Nano, Adafruit Motor Shield V1, 2S Li-Po, INA226 and HC-SR04 | Describes the legacy design. The tree has no Firmware directory or Arduino sketch. The only file in Docs is the BOM. |
| [BOM, drive and control](https://github.com/TrueNorthMech/TitanBot/blob/811f1314258d096d35ee0950c2469369b3753ab2/Docs/BOM.md) | Four 1:48 TT gearboxes, 60 mm Mecanum wheels, four encoder disks and slotted IR sensors, one Uno R3, two Nano V3 boards, a V1 shield, two NRF24L01 radios and two joysticks | Parts inventory. Controller roles, wheel order, pin assignments and the radio message format remain unresolved. |
| [BOM, sensing and power](https://github.com/TrueNorthMech/TitanBot/blob/811f1314258d096d35ee0950c2469369b3753ab2/Docs/BOM.md) | HC-SR04, INA226, GY-271, MPU6500, HM-10, two EVE 25P 18650 cells, HX-2S-JH20 protection board and LM2596S converter | The listed cells differ from the README description. Reconcile the actual pack, protection, charging specification and wiring before selecting parts. |
| [Phase 4 proposal](https://github.com/TrueNorthMech/TitanBot/issues/4) | ESP32-S3 N16R8, two DRV8833 drivers, PCA9685 PWM controller, KiCad or EasyEDA, Carvera Air milling | Proposed replacement board and firmware port. The reviewed tree contains no corresponding board layout or firmware. |

**Planned work.** The [2026 roadmap](https://github.com/TrueNorthMech/.github/blob/cb6db8851628671acdbe26c82aed9630712f53ed/profile/README.md) marks the frame and internal systems complete, the exterior in progress and the firmware and board migration planned for Q2. The repository includes exterior models through the roof deck. The four open issues cover [active cooling and an HM-10 mount](https://github.com/TrueNorthMech/TitanBot/issues/1), [battery build documentation](https://github.com/TrueNorthMech/TitanBot/issues/2), [legacy electronics and cable routing](https://github.com/TrueNorthMech/TitanBot/issues/3) and [the replacement PCB](https://github.com/TrueNorthMech/TitanBot/issues/4). A scheduled quarter gives no evidence of completion.

**First engineering check.** Identify the physical revision and make one table mapping each wheel to its roller orientation, driver channel, polarity and encoder input. Link any recovered firmware to that table. Check forward, strafe, rotation and zero-command outputs in simulation for that revision. Keep the Arduino and ESP32 configurations separate until each has a verified board definition.

## 03. AIP1640 LED Matrix

**Delivered.** The [v1.0.1 release](https://github.com/TrueNorthMech/AIP1640_LED_Matrix/releases/tag/v1.0.1) is an Arduino C++ library for a 16 × 8 display. The [public API](https://github.com/TrueNorthMech/AIP1640_LED_Matrix/blob/f92a692e4b82d1ae2e5238d0b610112048f2ae37/src/AIP1640_LED_Matrix.h) exposes initialization, clear, pixel, pattern, brightness and update operations. The [driver](https://github.com/TrueNorthMech/AIP1640_LED_Matrix/blob/f92a692e4b82d1ae2e5238d0b610112048f2ae37/src/AIP1640_LED_Matrix.cpp) clocks out a 16-byte column buffer over two GPIO pins. It includes [basic, joystick and Pong examples](https://github.com/TrueNorthMech/AIP1640_LED_Matrix/tree/f92a692e4b82d1ae2e5238d0b610112048f2ae37/examples). An [independent robot-car sketch](https://github.com/Gus-Robot/robot-car-keystudio/blob/af2f140eb07622d9429c897dd846d6774dffeb66/robot_final/robot_final.ino#L2-L15) imports the library. That example provides no evidence of integration into SparkBot or TitanBot.

**Requested.** [Issue 2](https://github.com/TrueNorthMech/AIP1640_LED_Matrix/issues/2), dated 17 October 2026, requests a 180-degree orientation option for a rotated module. The reviewed API has no such option. If implemented, preserve the default orientation and check that both pixels and patterns map consistently from `(x, y)` to `(15 - x, 7 - y)`.

**Host check run.** With simulated clock and data pins, the corner pixels produced bytes `0x01` in column 0 and `0x80` in column 15. Out-of-range coordinates left the frame unchanged and a 2 × 2 pattern starting at (15, 7) clipped to one pixel. Brightness inputs 0 and 9 produced control bytes `0x88` and `0x8F`. The header calls zero “off”, but the driver retains the display-enable bit. Verify actual brightness on a display before promising a blank screen.

## 04. Claver

**Purpose.** Claver connects a Raspberry Pi touchscreen, mobile and desktop clients, a message server and a web administration interface. Its relevance to robotics is the operator interface and the proposed link to Maestro. No motor controller is established by this software.

### Component inventory

| Component | Delivered technology and entry points | Limit or dependency |
|---|---|---|
| MessageBoard | [ClaverMessageBoard.py](https://github.com/mccolm-robotics/ClaverMessageBoard/blob/a63f338c4ee791f9dbf9c2791d1dc8e6326d32f2/ClaverMessageBoard.py) and [NodeConnector.py](https://github.com/mccolm-robotics/ClaverMessageBoard/blob/a63f338c4ee791f9dbf9c2791d1dc8e6326d32f2/NodeConnector.py) implement a Python GTK 3 application with PyGObject, Cairo, asyncio and WebSockets. The target is a Pi 4 with Ubuntu and a 1080p touchscreen. | The [messages panel](https://github.com/mccolm-robotics/ClaverMessageBoard/blob/a63f338c4ee791f9dbf9c2791d1dc8e6326d32f2/interface/messages/MessagesManager.py) contains a label and button. A complete inbox is missing. |
| WebAdmin | [PHP dashboard](https://github.com/mccolm-robotics/ClaverWebAdmin/blob/089931a9a8a5dca9df6bfb5be3c1bbfc40b1579d/gui/content/dashboard/node_admin.php) and [MySQLi node operations](https://github.com/mccolm-robotics/ClaverWebAdmin/blob/089931a9a8a5dca9df6bfb5be3c1bbfc40b1579d/actions/db/nodes.php) support account, node and device administration. | Confirm schema and account identifiers against Dispatch before sharing a database. |
| Dispatch | [Python WebSocket server](https://github.com/mccolm-robotics/Claver-Dispatch/blob/84ce0b4b65862c48c892759d66506be9990d4449/server/ClaverDispatch.py), [event router](https://github.com/mccolm-robotics/Claver-Dispatch/blob/84ce0b4b65862c48c892759d66506be9990d4449/server/messages/Router.py), [RabbitMQ message bus](https://github.com/mccolm-robotics/Claver-Dispatch/blob/84ce0b4b65862c48c892759d66506be9990d4449/server/messages/Bus.py) using aio-pika and [MySQL access](https://github.com/mccolm-robotics/Claver-Dispatch/blob/84ce0b4b65862c48c892759d66506be9990d4449/server/database/DBConnection.py) | The database code imports `aiomysql`, which is absent from [requirements.txt](https://github.com/mccolm-robotics/Claver-Dispatch/blob/84ce0b4b65862c48c892759d66506be9990d4449/requirements.txt). Verify dependencies and schema in isolation. |
| Launcher | [Python bootstrap and updater](https://github.com/mccolm-robotics/ClaverLauncher/blob/738788420998dc084bdf219da14b27c1f2eb7e7f/init.py#L18-L33) manage a virtual environment and fetch the application. A [release candidate](https://github.com/mccolm-robotics/ClaverLauncher/releases/tag/v0.1.2-alpha-RC1) exists. | The default target is [ClaverMessageBoard stable](https://github.com/mccolm-robotics/ClaverMessageBoard/tree/9c15908bac4ab1831366b6039a160b3caa9df23b). The launcher also tracks its own [stable branch](https://github.com/mccolm-robotics/ClaverLauncher/tree/9b35a7578836ea42572d14c220f5a63601663be7). Pin both before comparing a deployment with the default branches. |
| Node | [GTK client](https://github.com/mccolm-robotics/ClaverNode/blob/8fde6d11145dfc242437ff9fd3a81c612ba86d39/src/ClaverNode.py), [WebSocket connection](https://github.com/mccolm-robotics/ClaverNode/blob/8fde6d11145dfc242437ff9fd3a81c612ba86d39/src/ClaverWebsocket.py) and [alpha release](https://github.com/mccolm-robotics/ClaverNode/releases/tag/v0.1.1) | The client points to localhost on port 6789. It is a separate prototype from the board’s connector. |
| Mobile App | Flutter and Dart with [message composition](https://github.com/mccolm-robotics/Claver-Mobile-App/blob/ba50a003359be61ae673f3e1093e6f76bf8a3174/lib/MessageCompose.dart), list and detail views and an [alpha release](https://github.com/mccolm-robotics/Claver-Mobile-App/releases/tag/0.0.1). The [manifest](https://github.com/mccolm-robotics/Claver-Mobile-App/blob/ba50a003359be61ae673f3e1093e6f76bf8a3174/pubspec.yaml) specifies Dart 2.7 or later and below 3.0. | The [README](https://github.com/mccolm-robotics/Claver-Mobile-App/blob/ba50a003359be61ae673f3e1093e6f76bf8a3174/README.md) describes photo collections, account preferences and Maestro gestures. Their full integration is unverified. |
| AI Assistant | [GTK window](https://github.com/mccolm-robotics/Claver-AI-Assistant/blob/12b31633b4a45709403ed9599c626e63743318c7/Claver/interface/MainWindow.py), [OpenGL avatar renderer and GLSL shaders](https://github.com/mccolm-robotics/Claver-AI-Assistant/tree/12b31633b4a45709403ed9599c626e63743318c7/Claver/assistant/avatar) | Graphics prototype. The reviewed rendering work does not establish a working conversational model or a robot-control interface. |

### Where message delivery stops

1. **Mobile client.** [Message.browse](https://github.com/mccolm-robotics/Claver-Mobile-App/blob/ba50a003359be61ae673f3e1093e6f76bf8a3174/lib/Message.dart) retrieves JSON from mock HTTP endpoints. The compose form returns a subject and body. [ComposeButton](https://github.com/mccolm-robotics/Claver-Mobile-App/blob/ba50a003359be61ae673f3e1093e6f76bf8a3174/lib/ComposeButton.dart) appends the result to a local list and displays a success notice. This path supplies no server acknowledgement.
2. **Server.** For a delivery event, the [Dispatch router](https://github.com/mccolm-robotics/Claver-Dispatch/blob/84ce0b4b65862c48c892759d66506be9990d4449/server/messages/Router.py#L19-L32) uses the recipient as the queue destination and packages the endpoint and message together. The [server-side node](https://github.com/mccolm-robotics/Claver-Dispatch/blob/84ce0b4b65862c48c892759d66506be9990d4449/server/connections/Node.py#L98-L119) forwards the complete package when the endpoint is `client`.
3. **Display.** The [board router](https://github.com/mccolm-robotics/ClaverMessageBoard/blob/a63f338c4ee791f9dbf9c2791d1dc8e6326d32f2/interface/system/Router.py) checks for a top-level `type`. The active branches handle system and doodle events. The messages branch is commented out.

**Isolated check run.** The following synthetic request exercised the existing Python handlers with simulated queue, socket and GUI services.

```json
{
  "channel_type": "deliver",
  "recipient": "board-01",
  "endpoint": "client",
  "message": { "type": "system", "value": "sample" }
}
```

Dispatch forwarded `{"endpoint":"client","message":{"type":"system","value":"sample"}}`. The board made zero calls to its system handler for that object. Passing the inner object alone produced one call. This isolates a format mismatch. It does not establish a live connection, authentication or successful inbox delivery.

**Next check.** Choose where to unwrap the message, specify a recipient and message ID, then trace one composed message through Dispatch to the intended board. A useful acceptance test requires the correct subject and body to appear exactly once, a second board to receive nothing and a failed send to remain visibly unsent. Use disposable local service configuration for this test. The historical repository includes development key and certificate files.

## 05. Maestro

**Documented goal.** The [project description](https://github.com/mccolm-robotics/Maestro-Interactive-Social-Robot/blob/229dd1313fd269a78d81b6e91e5b6b69cb7a68d9/README.md) proposes an interactive social robot. The [Claver mobile README](https://github.com/mccolm-robotics/Claver-Mobile-App/blob/ba50a003359be61ae673f3e1093e6f76bf8a3174/README.md) is the explicit link to gesture configuration.

**Delivered.** The Maestro repository contains a README and a license. It provides no mechanism, joint layout, actuator list, firmware or gesture protocol. Claver’s rendered avatar does not establish physical motion. Before defining a gesture interface, locate a mechanical design and a controller specification or treat those as new design decisions.

## 06. G4 Tethered Sumobot

**Delivered.** One [Tamiya 70168 double gearbox STL](https://github.com/TrueNorthMech/G4-Tethered-Sumobot/blob/bfc35597a93b6bf3ce2e977e82887baa32aa2bf5/Tamiya%2070168%20Double%20Gearbox.stl) and a short README. The model can inform clearance studies. The repository has no complete chassis, wiring diagram or control program. The 2018 Bluetooth robot specifies a different gearbox, the Tamiya 70097. Verify the mounting pattern before sharing parts.

## 07. VEX Shooter

**Purpose and delivery.** A VEX V5 ball-handling robot for the 2019 competition. The archive contains six [Blender models](https://github.com/TrueNorthMech/Vex_2019_Shooter/tree/276f8755dc49f071ebc9921129b7852225cb6af0/Blender%20Files), 26 [STL files](https://github.com/TrueNorthMech/Vex_2019_Shooter/tree/276f8755dc49f071ebc9921129b7852225cb6af0/STL%20Files), [build photos](https://github.com/TrueNorthMech/Vex_2019_Shooter/tree/276f8755dc49f071ebc9921129b7852225cb6af0/images) and two C++ control variants.

| Source | Control logic found | Implication |
|---|---|---|
| [ShootRobot.vex](https://github.com/TrueNorthMech/Vex_2019_Shooter/blob/276f8755dc49f071ebc9921129b7852225cb6af0/ShootRobot.vex) | The packaged `main.cpp` mixes controller axes 3 and 4 for four wheels. Separate threads handle the conveyor, drum, shooter and bucket. The embedded `robot-config.h` defines motor ports and limit switches. | Preserve the packaged code and configuration together. The four drive ports are 1, 2, 11 and 12. Shooter motors use 19 and 20. |
| [Shooter Code.vcs](https://github.com/TrueNorthMech/Vex_2019_Shooter/blob/276f8755dc49f071ebc9921129b7852225cb6af0/Shooter%20Code.vcs) | The standalone program handles four wheel motors, a slide, two lifts, tilt and opening. It references `SlideMotor`, `LiftMotor`, `LiftMotor2`, `TiltMotor` and `OpenMotor`. | These names are absent from the packaged header. Find the corresponding device configuration before compiling this variant. |

**Verification boundary.** The VEX project archive was unpacked and the embedded source and motor declarations were compared with the standalone file. No VEX build or field trial was run. The repository does not establish which variant ran in competition.

## 08. VEX Pipe Layer

**Delivered and retired.** Six [Blender models](https://github.com/TrueNorthMech/Vex_2018_PipeLayer/tree/bd3520ee2e7ab29ab6e37c1efc599cd8eb246a89/Blender%20Files) and 19 STL files document a claw, rotating cuff, bearing guides, brackets and battery enclosure. Eighteen meshes are in [STL files](https://github.com/TrueNorthMech/Vex_2018_PipeLayer/tree/bd3520ee2e7ab29ab6e37c1efc599cd8eb246a89/STL%20files) and the [45-degree bracket](https://github.com/TrueNorthMech/Vex_2018_PipeLayer/blob/bd3520ee2e7ab29ab6e37c1efc599cd8eb246a89/images/45%20degree%20bracket.stl) is stored under images. The [project note](https://github.com/TrueNorthMech/Vex_2018_PipeLayer/blob/bd3520ee2e7ab29ab6e37c1efc599cd8eb246a89/README.md) says the 2018 design was retired because it was too large. The 2019 date records repository activity. Reuse individual mechanisms only after checking the applicable size limits. There is no published control program in this revision.

## 09. SumobotController

**Delivered.** The [Android project](https://github.com/TrueNorthMech/SumobotController/blob/768e6361cfae2e278d337045c621c845a448c9c3/app/build.gradle) uses Java, Gradle, minimum SDK 21 and target SDK 28. [ControllerActivity.java](https://github.com/TrueNorthMech/SumobotController/blob/768e6361cfae2e278d337045c621c845a448c9c3/app/src/main/java/com/example/harmonylab/sumobotcontroller/ControllerActivity.java) opens a Bluetooth Classic RFCOMM serial connection. A direction button sends a lowercase command on press and `stop` on release.

**Compatibility.** The four direction words and stop match the 2018 sketch. The reviewed activity has no equivalent buttons for its three speed commands. The 2018 test report concerns a separately supplied APK. It does not validate this 2019 source build or modern Android behaviour. Check release, cancellation, backgrounding and disconnect events with a simulated serial receiver.

## 10. Bluetooth Sumobot

**Delivered.** The [build notes](https://github.com/lead-harmony-lab/Bluetooth-Sumobot/blob/7d8e8bc482a4e9a7af41832b26f4a0041aca9887/README.md) describe a Tamiya 70097 twin-motor gearbox, Arduino Uno, HC-06 Bluetooth serial module and L293D motor driver. The archive includes [Blender models and eight meshes](https://github.com/lead-harmony-lab/Bluetooth-Sumobot/tree/7d8e8bc482a4e9a7af41832b26f4a0041aca9887/3D%20Model%20%28Blender%20%26%20STL%29), [KiCad schematic, PCB and Gerber files](https://github.com/lead-harmony-lab/Bluetooth-Sumobot/tree/7d8e8bc482a4e9a7af41832b26f4a0041aca9887/L293D%20BlueTooth%20UNO%20Shield), photographs, an [Android example](https://github.com/lead-harmony-lab/Bluetooth-Sumobot/tree/7d8e8bc482a4e9a7af41832b26f4a0041aca9887/Android%20Sumobot%20Controller) and the [Arduino sketch](https://github.com/lead-harmony-lab/Bluetooth-Sumobot/blob/7d8e8bc482a4e9a7af41832b26f4a0041aca9887/Bluetooth_Sumobot.ino). The notes identify Blender 2.79b and Arduino IDE 1.8.5 and report an Android 8 app test in August 2018.

### Interface recovered from the sketch

| Interface | Published behaviour |
|---|---|
| Serial | `SoftwareSerial` at 9600 baud. Pins 3 and 4 are RX and TX. Each pass collects the currently available bytes, waiting 5 ms after each byte, then compares the entire string. |
| Motor outputs | Right direction uses pins 5 and 6. Left direction uses pins 8 and 7. Left and right PWM enables use 9 and 10. These assignments apply to this sketch only. |
| Motion | `forward` and `reverse` drive both sides. `left` stops the left side and advances the right. `right` does the opposite. `stop` sets all four direction outputs low. |
| Speed | Initial PWM is 255. `half` sets 155. `faster` and `slower` change the value by 50 when allowed. PWM is written on the next loop pass. |

**Host check run.** All five motion commands matched the direction outputs above. From `forward`, 1,000 empty loop passes left the direction unchanged. A single burst containing `forwardstop` and a separate burst containing `stop` followed by a newline also left forward selected. An exact `stop` cleared the direction outputs. The simulated speed sequence `half`, `faster`, `slower` produced 155, 205 and 155.

**Before powered reuse.** Define command boundaries and a lost-link stop policy together with the app. The app currently sends once on press, so a timeout alone would also stop a legitimate long press. If adopting periodic refresh while held, test sustained press, release, dropped connection, stale commands and reconnection with mocked outputs. Record the agreed timeout and require a fresh command to resume movement. This is proposed engineering work.

## 11. Tethered Sumobot

**Delivered.** The [Blender file](https://github.com/lead-harmony-lab/Tethered-Sumobot/blob/9ea9a2de0b2c42884dec38e3cd41944bc6b39022/new%20battery%20box3.blend) and separate [box](https://github.com/lead-harmony-lab/Tethered-Sumobot/blob/9ea9a2de0b2c42884dec38e3cd41944bc6b39022/4XAA%20box.stl), [lid](https://github.com/lead-harmony-lab/Tethered-Sumobot/blob/9ea9a2de0b2c42884dec38e3cd41944bc6b39022/4XAA%20lid.stl) and [tray](https://github.com/lead-harmony-lab/Tethered-Sumobot/blob/9ea9a2de0b2c42884dec38e3cd41944bc6b39022/4XAA%20tray.stl) meshes document a four-AA enclosure. There is no published complete drivetrain, tether interface or robot controller here. Treat this as a mechanical reference. A shared project name does not establish compatibility with the G4 or Bluetooth designs.

## Source repository register

Each repository name opens its GitHub page. The revision link opens the reviewed tree at its full commit SHA. For a reproducible checkout, use that SHA and record any later changes separately. The seven Claver rows belong to one system.

| Source repository | Role | Commit date | Branch | Revision |
|---|---|---|---|---|
| [TrueNorthMech/TitanBot](https://github.com/TrueNorthMech/TitanBot) | TitanBot chassis and BOM | 2026-02-23 | `main` | [`811f1314258d`](https://github.com/TrueNorthMech/TitanBot/tree/811f1314258d096d35ee0950c2469369b3753ab2) |
| [TrueNorthMech/AIP1640_LED_Matrix](https://github.com/TrueNorthMech/AIP1640_LED_Matrix) | Display driver and Arduino examples | 2025-11-25 | `main` | [`f92a692e4b82`](https://github.com/TrueNorthMech/AIP1640_LED_Matrix/tree/f92a692e4b82d1ae2e5238d0b610112048f2ae37) |
| [mccolm-robotics/ClaverMessageBoard](https://github.com/mccolm-robotics/ClaverMessageBoard) | Claver touchscreen | 2020-12-24 | `master` | [`a63f338c4ee7`](https://github.com/mccolm-robotics/ClaverMessageBoard/tree/a63f338c4ee791f9dbf9c2791d1dc8e6326d32f2) |
| [mccolm-robotics/ClaverWebAdmin](https://github.com/mccolm-robotics/ClaverWebAdmin) | Claver administration | 2020-11-11 | `main` | [`089931a9a8a5`](https://github.com/mccolm-robotics/ClaverWebAdmin/tree/089931a9a8a5dca9df6bfb5be3c1bbfc40b1579d) |
| [mccolm-robotics/Claver-Dispatch](https://github.com/mccolm-robotics/Claver-Dispatch) | Claver server and broker integration | 2020-11-11 | `master` | [`84ce0b4b6586`](https://github.com/mccolm-robotics/Claver-Dispatch/tree/84ce0b4b65862c48c892759d66506be9990d4449) |
| [mccolm-robotics/ClaverLauncher](https://github.com/mccolm-robotics/ClaverLauncher) | Claver deployment | 2020-10-24 | `master` | [`738788420998`](https://github.com/mccolm-robotics/ClaverLauncher/tree/738788420998dc084bdf219da14b27c1f2eb7e7f) |
| [mccolm-robotics/ClaverNode](https://github.com/mccolm-robotics/ClaverNode) | Claver desktop client | 2020-10-02 | `master` | [`8fde6d11145d`](https://github.com/mccolm-robotics/ClaverNode/tree/8fde6d11145dfc242437ff9fd3a81c612ba86d39) |
| [mccolm-robotics/Claver-Mobile-App](https://github.com/mccolm-robotics/Claver-Mobile-App) | Claver mobile client | 2020-07-18 | `master` | [`ba50a003359b`](https://github.com/mccolm-robotics/Claver-Mobile-App/tree/ba50a003359be61ae673f3e1093e6f76bf8a3174) |
| [mccolm-robotics/Claver-AI-Assistant](https://github.com/mccolm-robotics/Claver-AI-Assistant) | Claver avatar renderer | 2020-06-30 | `master` | [`12b31633b4a4`](https://github.com/mccolm-robotics/Claver-AI-Assistant/tree/12b31633b4a45709403ed9599c626e63743318c7) |
| [mccolm-robotics/Maestro-Interactive-Social-Robot](https://github.com/mccolm-robotics/Maestro-Interactive-Social-Robot) | Maestro concept | 2020-03-17 | `master` | [`229dd1313fd2`](https://github.com/mccolm-robotics/Maestro-Interactive-Social-Robot/tree/229dd1313fd269a78d81b6e91e5b6b69cb7a68d9) |
| [TrueNorthMech/G4-Tethered-Sumobot](https://github.com/TrueNorthMech/G4-Tethered-Sumobot) | G4 gearbox | 2019-03-04 | `master` | [`bfc35597a93b`](https://github.com/TrueNorthMech/G4-Tethered-Sumobot/tree/bfc35597a93b6bf3ce2e977e82887baa32aa2bf5) |
| [TrueNorthMech/Vex_2019_Shooter](https://github.com/TrueNorthMech/Vex_2019_Shooter) | VEX Shooter | 2019-02-25 | `master` | [`276f8755dc49`](https://github.com/TrueNorthMech/Vex_2019_Shooter/tree/276f8755dc49f071ebc9921129b7852225cb6af0) |
| [TrueNorthMech/Vex_2018_PipeLayer](https://github.com/TrueNorthMech/Vex_2018_PipeLayer) | VEX Pipe Layer | 2019-02-24 | `master` | [`bd3520ee2e7a`](https://github.com/TrueNorthMech/Vex_2018_PipeLayer/tree/bd3520ee2e7ab29ab6e37c1efc599cd8eb246a89) |
| [TrueNorthMech/SumobotController](https://github.com/TrueNorthMech/SumobotController) | Android drive controller | 2019-02-24 | `master` | [`768e6361cfae`](https://github.com/TrueNorthMech/SumobotController/tree/768e6361cfae2e278d337045c621c845a448c9c3) |
| [lead-harmony-lab/Bluetooth-Sumobot](https://github.com/lead-harmony-lab/Bluetooth-Sumobot) | Bluetooth Sumobot design and sketch | 2018-08-22 | `master` | [`7d8e8bc482a4`](https://github.com/lead-harmony-lab/Bluetooth-Sumobot/tree/7d8e8bc482a4e9a7af41832b26f4a0041aca9887) |
| [lead-harmony-lab/Tethered-Sumobot](https://github.com/lead-harmony-lab/Tethered-Sumobot) | Tethered Sumobot enclosure | 2017-10-29 | `master` | [`9ea9a2de0b2c`](https://github.com/lead-harmony-lab/Tethered-Sumobot/tree/9ea9a2de0b2c42884dec38e3cd41944bc6b39022) |

### Other sources

- **SparkBot V2** · [Advertised repository](https://github.com/TrueNorthMech/SparkBot) unavailable at review. [Part 2](https://www.youtube.com/watch?v=MB-qOTCFYkU) and [part 17](https://www.youtube.com/watch?v=ro-xF23cnQA) provide the design evidence. SparkBot is excluded from the 16 accessible repositories.
- **Engineering roadmap** · [TrueNorthMech/.github](https://github.com/TrueNorthMech/.github) hosts the [2026 plan](https://github.com/TrueNorthMech/.github/blob/cb6db8851628671acdbe26c82aed9630712f53ed/profile/README.md). The organization lists FreeCAD, Blender, FDM printing, Carvera Air, PlatformIO, Arduino IDE and MicroPython. Project-specific files determine which tools were actually used.
- **External usage example** · [Gus-Robot/robot-car-keystudio](https://github.com/Gus-Robot/robot-car-keystudio) includes the [display library import](https://github.com/Gus-Robot/robot-car-keystudio/blob/af2f140eb07622d9429c897dd846d6774dffeb66/robot_final/robot_final.ino#L2-L15). This is an independent example.

## Reproducing the review

| Check performed | Method | Outside the check |
|---|---|---|
| Source inventory | Compared paths, source files, release metadata, branches, roadmap and issue descriptions at the listed revisions. | Private or inaccessible files, unrecorded builds and physical fit |
| Sumobot and LED library | Compiled the original sketch and driver separately with GNU C++ 14.2 in C++17 mode. Used Arduino-compatible stubs, generated sketch function declarations, queued serial bytes, no-op delays and recorded digital and PWM writes. Decoded LED data on rising clock edges, least significant bit first. | Board compilation, timing, electrical behaviour, Bluetooth transport, motor motion and display output |
| Claver | Used Python 3.12 to exercise the selected Dispatch, node, connector, board and GUI routing methods with mock dependencies. Compared the wrapped event with the same inner payload. | Live services, persistent storage, authentication, real GTK rendering and a full mobile build |
| VEX | Read the packaged project metadata, decoded its source files and compared identifiers with the standalone control file. | VEX toolchain, motor wiring and competition performance |

**When work resumes.** Start with the linked revision for the selected robot. Record the hardware revision, software entry point and observable pass condition together. Keep any new design or test result separate from the historical record so a future reader can tell what existed at handoff.
