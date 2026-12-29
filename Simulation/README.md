# TitanBot simulation

Drive the latest published TitanBot parts through a 2.5 × 2.0 m test arena. A local Python process runs the physics. The browser shows the actual simulated chassis, hub and roller poses, along with live telemetry. No robot or cloud service is required.

## Launch

From the repository root, with **64-bit Python 3.12**, **Node.js with npm** and a WebGL 2 browser available, run

```sh
python Simulation/start.py
```

The first run creates `Simulation/.venv`, installs the [Python dependencies](requirements.txt) and [Three.js](package-lock.json), fetches the 15 pinned FreeCAD files through [the repository cache](../tools/parts.py), verifies their Git blob IDs and generates `assembly.bin`. Allow an internet connection for this step. Later runs work offline. The Windows test used Python 3.12.7 and Node 24.15.0.

The launcher opens [the dashboard](http://127.0.0.1:8765/). All tabs at that address share one simulation. The clock sleeps after two seconds without state requests. Close the launching process with **Ctrl+C**. Use `--manual` for a stationary start, `--no-browser` to suppress the tab, `--port 8766` for another instance, `--setup-only` to prepare the files or `--rebuild` after changing the CAD layout, pins or dependencies.

| Control | Effect |
|---|---|
| Demo | Reset the run and follow ten pose targets. A dashed line on the map shows the route. The green trace follows the actual position. |
| W / S, A / D, Q / E | Drive forward / reverse, strafe left / right, turn left / right. Combine keys or hold the on-screen buttons. Driving takes over from Demo. The throttle sets the manual command limit. |
| Space or Stop | Apply electrical braking and leave the controller in Manual. A released key drops that input. An unrefreshed manual command expires after 200 ms of simulation time. |
| Pause, Reset | Pause freezes time for inspection. Reset starts a stationary run at the origin with a full pack and clears the log. Save data before Reset or Demo. |
| Follow, Arena, Top | Change camera. Drag to orbit and scroll to zoom. Obstacles in the camera's path can fade without losing collision. |
| Cutaway, Sonar | Hide the exterior to see the internal layout, or show the forward ranging fan. |
| CSV | Download up to ten simulated minutes of samples at 20 Hz. Positions use metres. Angles use the units in the column names. |

**Try a slip test.** Reset, select Arena, turn on Sonar and drive straight into the first obstacle. Watch the front range shrink and the chassis stop. The hubs can continue spinning. Compare `x_m` with `odo_x_m` in the CSV to see the distance that the encoders attribute to slip. Press Space to brake.

## Which TitanBot?

Reviewed **29 December 2026** against [TrueNorthMech/TitanBot at 811f131](https://github.com/TrueNorthMech/TitanBot/tree/811f1314258d096d35ee0950c2469369b3753ab2). This is a reconstruction from the latest lesson bodies. The published master is still a v2.4 prototype. Episodes 1–11 have v2.5 filenames and episodes 12–14 have no version in their filenames. The roof engraving still reads v2.4. See the [revision notes](../docs/titanbot.md) and [lesson evidence](../docs/videos.md#titanbot).

[Assembly generation](assembly.py) reads saved B-rep shapes with [Open CASCADE via OCP](https://pypi.org/project/cadquery-ocp-novtk/7.9.3.1.1/). It does not execute FreeCAD macros or recompute sketches. The 24 lesson shapes plus the master's battery envelope and trunk supply 31 instances including repeated pedestals, rails and shims. This build produced **56,238 triangles**. The [upstream MIT notice](TitanBot-LICENSE.txt) applies to the CAD.

| Placement evidence | Reconstruction decision |
|---|---|
| Master base and lesson 1 share the same frame. Lesson 10 and 12 fender arches have 32 mm radii. | Preserve millimetres and register the fenders near x = ±60.4 mm, z = 15.15 mm above the plate underside. Use y = ±62 mm for the assumed wheel centres. |
| Lesson 7's deck differs from the master. Its two underside mounting features are 40 mm apart. | Match them to x = 61.5 and 101.5 mm. The lesson 9 bezel places the transducer centres at y = ±13 mm, z = 22.5 mm. |
| Registering the lesson 13 hood by the repeated slots left a roughly 1.7 mm gap at the grille. | Move the hood 1.706 mm forward and 0.227 mm down along the slope to meet the grille. Check hole alignment before fabrication. |
| The lesson 14 roof has a central restraint and four mounting holes. | Place its holes at x = ±19 mm, y = ±42.5 mm and fit the lesson cap at centre. The master's offset cap is omitted. |

The controller boards, motor cans, wheels, transducers and selected fasteners are illustrative geometry. The master battery body is a packaging envelope. Colours are for inspection. The layout has not been qualified for fabrication, wiring clearance or internal interference.

## Physics and instrumentation

[The published BOM](https://github.com/TrueNorthMech/TitanBot/blob/811f1314258d096d35ee0950c2469369b3753ab2/Docs/BOM.md) specifies 60 mm Mecanum wheels, four 1:48 TT gearboxes, four optical encoders and two 2,500 mAh cells. Upstream supplies no working drive firmware at this revision. The [controller](session.py) and [dynamics](dynamics.py) are local models with these assumptions.

- [MuJoCo](https://mujoco.readthedocs.io/en/stable/modeling.html) advances in 1 ms steps. The chassis has six free degrees of freedom, four motorized hub joints and 40 passive roller hinges at ±45°. Seven spheres per roller approximate its curved contact surface. The floor and obstacles interact with these rollers, hub cylinders and two chassis boxes. Internal self-collision is disabled.
- The assumed chassis mass is 0.80 kg, plus 44 g per wheel assembly. Friction is 0.92. Each gearbox uses a lumped DC model with 6 V maximum drive, 4 Ω winding equivalent, 0.281 V per rad/s of hub speed, 0.075 N·m/A effective torque and a 1.5 A current limit. The pack model integrates current with a 0.15 A idle load, 0.105 Ω sag and a linear open-circuit voltage curve. Treat run time and current as estimates.
- The [Mecanum convention](https://docs.wpilib.org/en/stable/docs/software/kinematics-and-odometry/mecanum-drive-kinematics.html) uses forward X, left Y and counterclockwise positive yaw. The wheel order is FL, FR, RL, RR. The 100 Hz mixer scales all outputs together when saturated. Demo uses ground-truth position and yaw for feedback. It follows a predefined route without obstacle planning.
- The model counts 20 signed pulses per hub revolution and integrates position using midpoint heading. The board displays filtered hub RPM. Position error is the planar distance from encoder odometry to the simulated chassis. The compass samples yaw rounded to 0.5°. The IMU reports filtered body gyro and specific force. The rangefinder samples seven rays across 15° every 60 ms and selects the nearest arena hit within 4 m. The display flags distances below 2 cm. These idealized instruments omit electrical noise, magnetic interference and acoustic multipath.
- The local service exposes [state](http://127.0.0.1:8765/state), [arena geometry](http://127.0.0.1:8765/config) and [CSV](http://127.0.0.1:8765/telemetry.csv). It does not send hardware commands or emulate an Arduino, radio link or battery protection circuit.

## Validation

From `Simulation` on Windows after setup, run `.venv\Scripts\python.exe -m unittest -v`. On Linux use `.venv/bin/python -m unittest -v`. The [nine tests](test_simulation.py) cover the assembly, bounded mixing, directional motion, expiry, pause, reset, collisions, slip, autonomous return and export.

| Test from rest on 29 December 2026 | Observed in simulation |
|---|---|
| Forward at 50% for 1 s | +0.284 m along X |
| Left at 50% for 1 s | +0.269 m along Y |
| Counterclockwise at 30% for 1 s | +78.9° |
| Forward at 100% for 2.5 s into the first barrier | Chassis at 0.652 m, odometry at 1.140 m |
| First ten-target lap | 17.42 s, no obstacle contact, within 15 mm of the origin |

For hardware calibration, measure the loaded mass, wheel centres, roller handedness and pulses per revolution. Repeat the three one-second moves with external pose tracking and log voltage, current and hub speed. Fit motor constants before adjusting floor friction. Use the same route to compare trajectory and odometry errors before and after tuning.
