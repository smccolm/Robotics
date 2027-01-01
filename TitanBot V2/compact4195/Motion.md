# 4195 service motion · clearance and bend review

[Assembly](http://127.0.0.1:8790/#view-built) · [Wiring](http://127.0.0.1:8790/#compact-wiring) · [Bend review by lead](checks/bend-review.csv) · [Recorded poses and findings](studio/service.json)

**Hold for physical routing and service trials.** The nominal solid and cable overlap tests pass. The bending and tolerance screens remain open.

| Check | Result |
| --- | --- |
| Coverage | 60 reversible operations, 3,402 sampled poses, 14,261,915 triangles, 93 flexible leads |
| Chassis and jackets | No unclassified moving solid crossings. No negative cable gaps flagged in the installed pose or sampled service sequence. |
| [Battery](Battery.md) | Shared 862-pose removal and installation sweep. BAT1 and BAT2 minimum radii 7.265 and 7.817 mm against 7 mm. Full-rotation bounds leave at least 10.52 mm to the pack and 7.67 mm to the moving hatch. |
| Installed bend | B12 coax reaches 10.20 mm against the provisional 18 mm radius. Verify a formed route and actual ferrule straight length before release. |
| All poses | 15 of 93 leads below their provisional radius in at least one pose, including the coax. 46 installed gap findings below 0.25 mm and 212 in the additional review band. |
| [Motor plugs](Motor.md) | All 24 motor leads pass the bend screen throughout. The minimum radius is 3.144 mm on the 16 signal and logic leads against 2.52 mm required, and 4.079 mm on the eight motor power leads against 3.66 mm required. Confirm the extraction path and crimp support physically. |
| [Servo taps](Harness.md) | All nine installed servo leads pass the 3.3 mm bend screen. During removal the six jaw leads still fall below that limit. Sampled W050 running gaps reach 0.281 mm at the right case, 0.526 mm at the capacitor and 0.552 mm at the seal. The checker trims 1.5 mm at terminations. Verify the physical exit separately. |
| Probe service | All five plug assemblies and 20 leads clear the overlap and bend screens. Minimum conservative gap to rotating wheel envelopes is 20.4739 mm at the connectors and 18.1781 mm at the leads. The latter is below 20 mm. |
| Length | Maximum modeled jacket length error 0.001958 mm. This measures solver drift only. |

## Inspection

Trying to park both PH housings on the centerline produced overlaps during the second withdrawal. The motion now moves each left housing beside its sleeve before drawing the opposite one inboard. The [solver](flex.py) redistributes samples along the bend, tapers the forming force beside each crimp and retains the full jacket for the radius measurement. The [regression](test_service.py) checks all 24 exit centers, the four plug strokes and the recorded radii.

Choose an operation and use **Frame operation**. Open **Clearance review** and select **Next tight bend**. Each finding identifies the part or wire, pose and gap or local radius. Check the pull tool and hand clearance separately. The gravity bench compares each of the five seated housings with the same housing released from its assumed grip.

The [forming solver](form.py) fits ordered lead lanes with clearance, length and curvature costs. A battery return threaded through the rear decoder loop passed the installed screen but caught during extraction. Both power leads now pass forward of the loop. Release the bridge with the pan and camera plugs together, park the two jaw bundles clear of the permit screws and raise the tray with its three detachable leads. Support the deck at 12 mm for the underside withdrawals. The [pull tool regression](test_service.py) checks all seven plugs at this height. A 1 mm housing sleeve clears adjacent rigid envelopes by over 1.25 mm throughout withdrawal. Confirm hand access, cable deflection and latch release on a mockup. The 25 mm STEP study is a separate envelope check. Grip all four decoder housings together for the 3.25 mm stroke before lifting the board. A physical multi-plug grip is still to be qualified.

[Service motion](service_motion.py) uses supported translations. [Flexible lead playback](flex.py) relaxes the jacket paths against neighboring solids in increments up to 0.48 mm and projects each span back to its original length. It assumes an operator or fixture guides loose ends. Tight bends may reflect either a route limit or local kinks in the discretized model. Keep all flags until the path and the actual cable have been checked. Unmodeled effects include friction, tolerances, aged insulation, ribbon stiffness, grip forces and connector creep.

[The checker](check_service.py) uses the same piecewise linear centerlines and translations as the browser. Reverse playback visits the identical geometry in reverse order. All jackets are checked at rest and affected pairs are rechecked at every sampled pose. Unchanged relationships carry forward. The [C++ kernel](service_check.cpp) tests moving triangle surfaces continuously for pure translation using separating axes. Drilled PCB dielectric profiles are extruded to finished thickness. The test omits individual foil relief. Interface classifications remain in the raw data. The sweep does not establish initial static solid containment, fit tolerances, thread compatibility or latch engagement.

- Gap checks use capsule segments against other jackets and triangle surfaces. They trim 1.5 mm from each end for terminations and skip local self-neighbours within two diameters of arc separation. A negative gap indicates an overlap candidate. Its magnitude does not measure depth inside a solid.
- The nominal running gap target is 0.25 mm. Each key interval is subdivided for at most 0.5 mm vertex travel per sample. Gaps below 0.75 mm are retained, including the 0.50 mm relative-motion review band. A positive sample alone cannot exclude grazing between samples.
- The bend measurement uses local three-point circumradii on the full jacket polyline. Short spans and abrupt tangent changes are flagged as drawn. Provisional centreline floors are three jacket diameters, 6.1 mm plus jacket radius for 20 AWG and 18 mm on the coax. See [power entry](../fabrication/compact/PowerEntry.md) and [antenna](../fabrication/compact/Antenna.md). Verify each purchased cable and termination before signoff.

## Gravity bench

The [MuJoCo comparison](dock_gravity.py) applies gravity, then 430 mm/s upward and 380 mm/s outward velocity increments 6 ms apart. Integration is at 50 µs for 1.2 seconds. The nominal 1 g payload peaks at 0.180 mm displacement under an assumed 2 N/mm grip. Doubling its mass raises peak travel to 0.290 mm. All five released controls reach the deck. The box proxies omit cable traction and do not predict retention under vibration.

## Repeat

Run the [studio rebuild](Studio.md) from TitanBot V2. Compile both libraries before generating the chassis. On Windows use an x64 Visual Studio developer prompt with a C++17 compiler.

```text
cl /std:c++17 /O2 /EHsc /LD compact4195/routing.cpp /Fo.cache/routing.obj /Fe.cache/routing.dll /link /IMPLIB:.cache/routing.lib
cl /std:c++17 /O2 /EHsc /LD compact4195/service_check.cpp /Fo.cache/service_check.obj /Fe.cache/service_check.dll /link /IMPLIB:.cache/service_check.lib
```

On Linux use `c++ -std=c++17 -O3 -shared -fPIC compact4195/service_check.cpp -o .cache/service_check.so`. Repeat with `routing` in place of `service_check`. Create the .cache directory first. The libraries are required for regeneration. The web studio serves the verified recordings.

Run `python -m unittest compact4195.test_service` for continuity, terminal ownership, seated and moving checks and the gravity controls. Run `node bench/assembly4195.cjs` against the live studio for playback and visibility. These are software regressions. Passing them preserves the open mechanical findings.
