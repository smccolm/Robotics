# Compact V2 · 4195 studio

The [studio](http://127.0.0.1:8790/) runs on loopback. Start `python lab.py` from `TitanBot V2` after installing the lab dependencies and the pinned Three.js dependency in the sibling Simulation project. Live control operates the simulated robot only. The physical bench gate is unchanged.

## Inspect this build

Select **[Baseline](http://127.0.0.1:8790/baseline/report.html)** for the [frozen specification](baseline/README.md), [printable report](baseline/output/pdf/Compact-4195-baseline.pdf) and adjustable cost and mass estimates. The report opens separately so the studio retains its current view.

- **[Battery](http://127.0.0.1:8790/#view-battery)** shows the sealed MJ1, printed end gates and 85 × 77 mm side-fastened hatch. Select **Gate build** to see both 49 mm crown pads, eight captive nuts and the fixed end screws, then **Installation** for the battery swap. Enable **Wheels** to compare the withdrawal path with all four installed wheels. The power graph has its own clock. [Assumptions and results](Battery.md).

- **[Wheel assemblies](http://127.0.0.1:8790/#wheel-assembled)** uses 56 solids per station including the motor shaft. FL and RR share a hand. FR and RL share its mirror. The hubcap captures nine smooth pins. Select **Hubcap** to download its matching print. [P60 shop instructions](print-wheel/README.md) cover the fit coupon, stock hardware, cast tread and outstanding print trials.
- **[Cutaways](http://127.0.0.1:8790/#wheel-cutaway)** sections the installed solids. Drag the slice along its normal or orbit without resetting it. **[Exploded](http://127.0.0.1:8790/#wheel-exploded)** withdraws the screws, separates the drive and face, releases the pins and then lifts the rollers. **[Assembly animation](http://127.0.0.1:8790/#wheel-animation)** covers the pre-bond build as well as the three individual screw drives. Parts are held for alignment. The overmould stays with its core. The 9042 magnet and shaft bond stay installed during chassis service.
- **[Drop FEA](http://127.0.0.1:8790/#wheel-drop)** estimates the initial part of a level 200 mm drop at nine rotation angles. The replay superposes elastic post responses from the two printed post sectors. Equal wheel loads, a 6 MPa tread model and the first compression limit restrict the calculation. [Post stress](http://127.0.0.1:8790/#wheel-stress) shows individual test loads. Local peaks remain mesh sensitive. The model stops before the full impact energy has been absorbed. Drop survival is unqualified.
- **Studio** has 23 assembly and detail views, including the deck and battery hatch, and 17 additional PCB portraits. The board selector links each portrait to its layer inspector.
- **Motor mount** has [vent](http://127.0.0.1:8790/#view-mount?face=cover) and [connector](http://127.0.0.1:8790/#view-mount?face=socket) views. Switch cameras while scrubbing the PH withdrawal. See [dimensions and assumptions](Motor.md) before ordering.
- **Servo tap** opens the [right jaw](http://127.0.0.1:8790/#view-tap). **Markings** shows the Murata code and the seal's CH2 identifier. **Signal side** follows the uninterrupted PWM jacket. **Inside seal** hides the custom encapsulation to expose the two soldered windows. See [AK-R dimensions and assumptions](Harness.md).
- **Assembly → J1 socket** frames the five-pin host connector. Choose **AA01 · lift J1, J2, J3 and J7** to inspect the mating stroke. **Assembly** has reversible, independently seekable operations. Choose a connector, click **Frame operation** and drag the slider to inspect it. Every jacket follows its two fittings. **Clearance review** lists findings at the seated pose and new or worse findings in each operation. Choose **Probe connectors and leads** to isolate the relocated parts. **Next overlap** advances to a flagged operation. **Show contact** jumps to the sampled travel and frames the affected objects. **Gravity bench** isolates an unwired housing. Compare the retained and released plug at the same station. See the [test method and limitations](Motion.md) before interpreting the animation.
- **[Feedback](http://127.0.0.1:8790/#view-feedback)** isolates the front left motor, printed drive flange, single 9042 magnet, cradle, pickup and decoder. Use **Reveal magnet** to hide the drive and inspect the mounted pair. The [pickup section](http://127.0.0.1:8790/#wheel-pickup) shows the well and solid web. Check both axes with the [commissioning procedure](Hub.md) before using the counts.
- **Wiring** traces [175 connections](connections.csv) through 82 socket posts and 93 flexible leads. Follow a probe to the deck, then select its T0–T9 net to include the matching Q01 post. [Loom dimensions](checks/loom.csv) include the fine bead transition separately. See [service limits](Motion.md) before cutting.
- **PCB** includes AF01 and 22 mounted daughterboards representing 17 additional display entries. This includes purchased modules and both populations of the shared AG01. The [custom order](lots.csv) has eight artworks. Inspect copper layers on the custom boards and exterior features on purchased ones.

- **Drive demo** uses the 10 ms MuJoCo course samples recorded by [vehicle.py](vehicle.py). The application reports signed 576-count motor and 64-count hub positions. The demo uses simulated position and IMU feedback for steering. The heading correction damps the stop after the midpoint turn. Motion comes from the simulated drivetrain. **Timing** and **Sonar** use those same course samples. **Heat** and **Servo scope** show separate thermal and DC cases, not time histories.
- **Live drive** and the replay use P60 mass and inertia integrated from the STEP parts. Each of 36 independent roller joints uses a tangent-sphere approximation to the 24 mm silicone tread. The clamped wheel and output shaft share an angle. The journal friction coefficient of 0.06, 155 rpm operating point, 0.60 A stall at 5 V and 0.105 Nm/A effective torque require physical measurements. A limited joint introduces 5 degrees of assumed gearbox play between the rotor estimate and output. The Hall model reports signed sectors with hysteresis. The 160 ms lateral preview allows for take-up, with 120 ms retained elsewhere. The viewer models slew, take-up and trim from [dual.h](firmware/dual.h).

## P60 integration checks, 1 January 2027

The [drive recording](studio/compact-demo.json) covers 3.311 m in 37.16 s with a 359.79 degree pivot, 2.19 mm pivot drift, 0.72 mm closure error and 9.82 mm maximum cross-track and along-track error combined. The live driver and recording use the same plant. The end of the old 40 degree support arc landed at 13.64 mm from the roller center. Limit the outer contact tangency to the measured 12 mm CAD half-length. A stiff contact trial missed the path by 180 mm. At 18.25 ms solver time constant and impedance 0.87 to 0.96 over 0.5 mm, mean static compression is 0.1756 mm against 0.176 mm in the [6 MPa tread calculation](print-wheel/working-load.csv). The setting approximates static deflection. Dynamic damping still needs measurements.

The [chassis sweep](Motion.md) covers 3,402 poses with 14,261,915 triangles. There were zero classified crossings or overlaps. Fifteen harness leads still miss provisional bend targets in at least one pose. The [wheel fit study](print-wheel/README.md) separately checks radial loading, journal and pin insertion, plate closure and driver access. Scrubbing the animation does not solve for tool, fixture or finger contact.

## Rebuild and check

Run from `TitanBot V2` with the engineering Python environment active. Start with the [P60 shop build](print-wheel/README.md) through print_pack if changing the wheel. The 4195 assembly uses the retained chassis and current P60 parts. Rebuild the shared geometry before regenerating the service sweep, course, post studies or stills.

```text
python compact4195/service_cad.py --refresh
python -m compact4195.battery_cad
python -m compact4195.hatch_fea
python compact4195/access.py
python -m compact4195.power_review
python compact4195/steps.py
python compact4195/converter_heat.py
python compact4195/viewer_build.py
python -m compact4195.print_spin
python -m compact4195.print_release
python -m compact4195.p60_orders
python -m compact4195.vehicle
python -m compact4195.battery
python -m compact4195.p60_analysis
python -m compact4195.dock_gravity
python -m compact4195.check_service
python -m compact4195.battery_service
python -m compact4195.docks
python -m compact4195.consolidation
blender -b --factory-startup --python-exit-code 1 -P studio/compact.py
python -m compact4195.viewer_release
python -m unittest compact4195.test_variant compact4195.test_studio compact4195.test_service compact4195.test_motor compact4195.test_drop compact4195.test_print_wheel compact4195.test_battery test_compact_power
python lab.py --no-browser --port 8790
```

Build both [geometry libraries](Motion.md) before regenerating the chassis and sweep. The renderer uses Cycles at 2400 × 1600. A complete pass is required after a geometry or harness change. The release command checks source hashes, all board mounts, geometry, wiring, the course and the provenance and pixels of every still. A stale release fails at startup. Restart the lab after any rebuild. The server rejects files replaced while it is running.

With Playwright and Chromium installed, run `node bench/studio4195.cjs`, `node bench/assembly4195.cjs` and `node bench/drop4195.cjs` in another terminal. Optional `CHROME_PATH` selects a Chrome executable. The focused tests in `bench/compact_cards.cjs`, `bench/compact_pcb.cjs`, `bench/compact_display.cjs` and `bench/compact_wheels.cjs` exercise geometry sharing and interactive controls.

## Limits

The 4195 gearbox uses the retained TT housing envelope. The blue motor tail, PH contact arrangement, plug details, shaft flats, Pololu 2850 carrier population, pickup air gap and detector alignment require first-article measurements. Review [the engineering record](README.md) before ordering. Current, traction and travel figures are simulated. There is no physical performance qualification.
