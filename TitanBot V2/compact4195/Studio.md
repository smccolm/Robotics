# Compact V2 Â· 4195 studio

The [studio](http://127.0.0.1:8790/) runs on loopback. Start `python lab.py` from `TitanBot V2` after installing the lab dependencies and the pinned Three.js dependency in the sibling Simulation project. Live control operates the simulated robot only. The physical bench gate is unchanged.

## Inspect this build

- **Studio** has 22 assembly and detail views, including the deck, and 18 additional PCB portraits. The board selector links each portrait to its layer inspector.
- **Assembly** has reversible, independently seekable operations. Choose a connector, click **Frame operation** and drag the slider to inspect it. Every jacket follows its two fittings. **Clearance review** lists findings at the seated pose and new or worse findings in each operation. Choose **Connector banks and leads** to isolate the relocated parts. **Next overlap** advances to a flagged operation. **Show contact** jumps to the sampled travel and frames the affected objects. **Gravity bench** isolates an unwired housing. Compare **Cover bolted** with **Cover removed** at the same station. See the [test method and limitations](Motion.md) before interpreting the animation.
- **Feedback** isolates the front left motor, ring, cradle, pickup and decoder. The [wheel viewer](http://127.0.0.1:8790/#wheel-assembled) treats the magnetic ring and adhesive as part of the inner hub. It seats the keyed drive stud on a double-flat shaft. The final socket index shows nut rotation. The rear pair reuse the opposite front hand.
- **Wiring** has 165 circuits. Select a disconnect and a contact, then use **Frame circuit** to isolate the route. 53 socket connections use posts. The other 112 circuits use 151 lead segments because an inline disconnect separates 39 of them into two runs. The release checks endpoint names, net, gauge, segment order and total centerline length against [connections.csv](connections.csv). A length check cannot establish bend radius, cable interference or slack for unplugging. Check the assembled harness before cutting production wire.
- **PCB** includes one deck and 25 installed daughterboards representing 18 designs. AF01, both AG01 converters and AA01 have four copper layers. Other custom boards have two. All use 35 Âµm nominal foil. The back of the hub pickup is etched clear. Plated drills remain open for inspection. Purchased boards show exterior features only. Compare [board lots](lots.csv) and [N01 resistance estimates](checks/monitor.csv).
- **Drive demo** uses the 10 ms MuJoCo course samples recorded by [vehicle.py](vehicle.py). The application reports signed 576-count motor and 64-count hub positions. The demo uses simulated position and IMU feedback for steering. The heading correction damps the stop after the midpoint turn. Motion comes from the simulated drivetrain. **Timing** and **Sonar** use those same course samples. **Heat** and **Servo scope** show separate thermal and DC cases, not time histories.
- **Live drive** uses the same vehicle setup and shaft and hub joints. The display uses an estimated 155 rpm, 0.60 A stall operating corner at 5 V, 0.105 NÂ·m/A effective torque and the inherited contact and mass model. The rotor count is inferred from gearbox output. Gearbox lash upstream of that joint is not separately resolved. The viewer models slew, take-up and trim from [dual.h](firmware/dual.h). Fault injection for the decoder protocol remains in [the firmware tests](test_feedback.cpp).

## Rebuild and check

Use the following order from `TitanBot V2` with the engineering Python environment active. The archived Compact chassis and wheel meshes supply unchanged geometry. The current CAD, board plots, socket locations and contact list replace the affected parts. Regenerate the original engineering outputs first if changing a retained component.

```text
python compact4195/viewer_build.py
python -m compact4195.vehicle
python -m compact4195.dock_gravity
python -m compact4195.check_service
blender -b --factory-startup --python-exit-code 1 -P studio/compact.py
python -m compact4195.viewer_release
python -m unittest compact4195.test_variant compact4195.test_studio compact4195.test_service test_compact_power
python lab.py --no-browser --port 8790
```

Build both [geometry libraries](Motion.md) before regenerating the chassis and sweep. The renderer uses Cycles at 2400 Ã— 1600. A complete pass is required after a geometry or harness change. The release command checks source hashes, all board mounts, geometry, wiring, the course and the provenance and pixels of every still. A stale release fails at startup. Restart the lab after any rebuild. The server rejects files replaced while it is running.

With Playwright and Chromium installed, run `node bench/studio4195.cjs` and `node bench/assembly4195.cjs` in another terminal. Optional `CHROME_PATH` selects a Chrome executable. The focused tests in `bench/compact_cards.cjs`, `bench/compact_pcb.cjs`, `bench/compact_display.cjs` and `bench/compact_wheels.cjs` exercise geometry sharing and interactive controls.

## Limits

The 4195 gearbox uses the retained TT housing envelope. The blue motor tail, PH contact arrangement, plug details, shaft flats, Pololu 2850 carrier population, pickup air gap and detector alignment require first-article measurements. Review [the engineering record](README.md) before ordering. Current, traction and travel figures are simulated. There is no physical performance qualification.
