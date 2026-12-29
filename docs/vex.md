# VEX competition archive

[Projects](../README.md) · [Shooter parts](parts.md#vex-shooter) · [Pipe Layer parts](parts.md#vex-pipe-layer)

## 2019 Shooter

**Use the packaged program as the historical reference.** The [club's 2019 page](https://sites.google.com/view/harmony-maker-club/robotics/vex/2019-vex-robot) embeds a [Duelling Citadels code listing](https://docs.google.com/document/d/1e7465ODZHl65Phivnr5vN-Hs5qQ_0EuKrnhLZN94lb8/edit). On 29 December 2026 its text matched `main.cpp` inside [ShootRobot.vex](https://github.com/TrueNorthMech/Vex_2019_Shooter/blob/276f8755dc49f071ebc9921129b7852225cb6af0/ShootRobot.vex) after removing whitespace. The separate [Shooter Code.vcs](https://github.com/TrueNorthMech/Vex_2019_Shooter/blob/276f8755dc49f071ebc9921129b7852225cb6af0/Shooter%20Code.vcs) did not match. This identifies a documented version. A deployed binary or team log would be needed to identify the exact competition build.

### What stays together

The `.vex` file is a tar container with a JSON member. Its `files` object holds Base64-encoded `robot-config.h` and `main.cpp`. The header supplies the following configuration. The line sensor is declared in the program itself.

| Function | Ports | Source detail |
|---|---|---|
| Rear left / right | 1 / 2 | Forward direction argument in the drive loop |
| Front left / right | 11 / 12 | Reverse direction argument in the drive loop |
| Drum / bucket | 5 / 6 | Separate control threads. Initialization assumes an open bucket when its rotation is reset. |
| Tilt 1 / 2 | 9 / 10 | Declared as two motors. Their presence in the header does not establish active use. |
| Conveyor | 16 | Separate thread |
| Shooter 1 / 2 | 19 / 20 | Separate shooter thread |
| Top / bottom / trigger limits | Three-wire G / H / E | Configured as limit inputs |
| Line sensing | Three-wire F | Declared in `main.cpp` |

The main loop combines axes 3 and 4 as left = 3 + 4, right = 3 − 4 and requests a 20 ms sleep. The standalone file also references axis 2 and needs `SlideMotor`, `LiftMotor`, `LiftMotor2`, `TiltMotor` and `OpenMotor`. The packaged header lacks those exact identifiers. Preserve the alternate source until its device map turns up.

### How to verify the match

From the repository root, run the following with Python 3.10 or later. The second command reads the live club document, which can change.

```sh
python tools/parts.py fetch Vex_2019_Shooter --group code
python tools/verify.py --club
```

The normalized text digest on the review date was `8b83fcd6089a20ecea2eda71e0e72034dd41d161e200317bb09c826af4987317` (SHA-256). Whitespace removal is a text comparison. It cannot prove semantic or binary identity. No VEX compiler, motors or limit switches were exercised.

**Mechanical selection.** The six Blender files and 26 STLs include competing gearbox, dump and ramp variants. Use the [photos at the reviewed commit](https://github.com/TrueNorthMech/Vex_2019_Shooter/tree/276f8755dc49f071ebc9921129b7852225cb6af0/images) to match bracket positions before combining files. The mesh scan flags six exports, including 161 over-shared edges in Ball Ramp Gear 1. Inspect these in a slicer before reusing them.

## 2018 Pipe Layer

The [club history](https://sites.google.com/view/harmony-maker-club/robotics/vex/2018-vex-robot) describes the Pipeline challenge and the team's regional result. The [repository note](https://github.com/TrueNorthMech/Vex_2018_PipeLayer/blob/bd3520ee2e7ab29ab6e37c1efc599cd8eb246a89/README.md) says the archived design was retired for size. A competition result does not identify this particular configuration.

Start with the six Blender designs for the cuff, claw, bearing guides, wheel bearing mount and battery box. There are 18 meshes in the STL directory and a [nineteenth bracket under images](https://github.com/TrueNorthMech/Vex_2018_PipeLayer/blob/bd3520ee2e7ab29ab6e37c1efc599cd8eb246a89/images/45%20degree%20bracket.stl). Two exports trigger the edge check. There is no controller in this revision. For reuse, measure the swept envelope with the cuff rotated and the claw open, then compare against the intended event rules.
