# Robotics

**TitanBot Compact V2** · [4195 / P60 baseline and full design specification](TitanBot%20V2/compact4195/baseline/README.md) · [Cost, mass and performance report (PDF)](TitanBot%20V2/compact4195/baseline/output/pdf/Compact-4195-baseline.pdf)

A working reference for 11 robotics projects, from the early tethered Sumobots to the SparkBot V2 and TitanBot chassis. Choose a project below or open a particular design, program or tutorial directly.

**[Mechanical library](docs/parts.md)** · **[Video field notes](docs/videos.md)** · **[Source and software index](docs/sources.md)** · **[Reproduce the checks](docs/review.md)**

**[Run TitanBot in 3D](Simulation/README.md)** with `python Simulation/start.py`. Drive the four Mecanum wheels, inspect the CAD in cutaway, or compare encoder estimates with the MuJoCo trajectory over a ten-target circuit.

**[Open the remote console](Network%20and%20Telemetry/README.md)** with `python "Network and Telemetry/start.py"`. Connect to the same simulation from multiple browsers, steer with the joystick, inspect live charts and export telemetry. The guide covers SSH forwarding and paired HTTPS access on a private LAN.

**[Visit the TitanBot exhibition](Exhibition/README.md)** with `python Exhibition/start.py`. Tour the 3D assembly, follow the robot through the arena and explore recent telemetry without interrupting the operator. Add `--kiosk` for a looping tour.

## Where to start

| Project | What you can use | What to resolve first |
|---|---|---|
| [TitanBot](docs/titanbot.md) | 14 FreeCAD lessons paired with native models, a master assembly and 24 STEP/STL pairs | Compare the v2.4 assembly with the v2.5 parts. Drive firmware is missing. |
| [SparkBot V2](docs/sparkbot.md) | Two-wheel layout, sensing, battery retention and service sequence from 17 lessons | Recover native CAD and confirm caster height and enclosure fit. |
| [Bluetooth Sumobot](docs/sumobots.md#bluetooth-sumobot) | Body, shield design, Android source and Arduino sketch | Resolve the D5 annotation, check the HC-06 input circuit and address lost commands. |
| [SumobotController](docs/sumobots.md#sumobotcontroller) | Android touch events and Bluetooth command vocabulary | Design hold refresh, release and receiver expiry together. |
| [G4 Tethered Sumobot](docs/sumobots.md#g4-tethered-sumobot) | Gearbox mesh, original body and controller dimension sheets, build videos | Match the gearbox to the pedestal and plate. |
| [Tethered Sumobot](docs/sumobots.md#tethered-sumobot) | Four-AA enclosure, tray and lid | Check scale and mating features before reuse. |
| [AIP1640 LED Matrix](docs/display.md) | Arduino driver, examples and 128-position host test | Distinguish packed rows from unpacked patterns. |
| [VEX Shooter](docs/vex.md#2019-shooter) | Club-matched control program, port map and 26 meshes | Keep the packaged header with its program. |
| [VEX Pipe Layer](docs/vex.md#2018-pipe-layer) | Claw, rotating cuff, guides and 19 meshes | Check the working envelope that caused the original design to be retired. |
| [Claver](docs/claver.md) | Seven components and a reproducible message trace | Connect the sender, agree on the payload and implement an inbox. |
| [Maestro](docs/claver.md#maestro) | Social robot concept and a link from Claver preferences | Establish actuators and a gesture interface. |

## Findings that change reuse decisions

**A common outline can hide a fit difference.** Both TT gearbox shims have 8 mm hole spacing. SparkBot V2 calls for Ø3.2 mm while TitanBot's STEP uses Ø3.0 mm. The [comparison](docs/sparkbot.md#repeated-geometry-and-revision-conflicts) also shows a better reuse candidate, the HC-SR04 aperture pattern.

![Gearbox shim comparison. SparkBot V2 and TitanBot have equal spacing but different hole diameters.](docs/shim.svg)

**Before powering a rebuild**, read the [shield trace and serial tests](docs/sumobots.md#pin-trace-and-two-discrepancies). In a host simulation, 1,000 iterations without input left forward selected. A newline after `stop` also prevented recognition.

**For the 2019 VEX archive**, start with [ShootRobot.vex](docs/vex.md#2019-shooter). Its embedded program matches the club's published code after removing whitespace. The standalone program needs different devices.

## Get a local copy of the parts

The catalogs point to pinned upstream files. To retrieve TitanBot's models into an ignored local cache and verify the Git blob IDs, run these commands from this repository with Python 3.10 or newer.

```sh
python tools/parts.py list TitanBot --group models
python tools/parts.py fetch TitanBot --group models
python tools/parts.py verify TitanBot --group models
```

See the [review record](docs/review.md) for all projects, the C++ bench and the Python routing test. The repository holds original notes, indexes and checks. Upstream source, binaries and videos stay with their publishers.

## Evidence and scope

Reviewed **29 December 2026**. The [catalog](catalog/) records 16 project repositories, two context repositories, 231 selected files and 81 mesh measurements. The 59 video entries include 31 current design lessons, 12 earlier FreeCAD tutorials, 11 G4 build and controller videos, four demonstrations and one placeholder. Review used sampled visuals, selected playback and available captions. No physical build, flash, fit test or live deployment was performed.
