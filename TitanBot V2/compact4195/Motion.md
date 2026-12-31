# Compact 4195 assembly motion and support tests

Reviewed 2026-12-31. **Engineering hold.** This is a service motion study. The harness still has collisions and bend violations. Do not release production cut lengths from this animation.

## Inspect a finding

Open [Assembly](http://127.0.0.1:8790/#view-built). **Separate** runs from the installed robot. **Assemble** reverses the same paths. Select an operation to stop halfway through it. Use **Frame operation** and orbit while scrubbing. **Clearance review** shows the seated findings at Reset. During a move it lists candidate contacts new or worse than seated, including already separated parts still near each other. **Show contact** seeks to the sampled pose and frames the affected objects. A candidate can be occluded. Rotate to inspect it.

The [service recording](studio/service.json) contains the part membership, two anchors for every jacket, operations, key offsets in [service.bin](studio/service.bin) and the complete report. The first report stage is installed. Later stages are numbered in removal order. Each finding contains the stage, travel fraction after easing, type, objects, measurement in mm and disposition. A rigid crossing stores zero for distance, with one witness time. The data describe simulated nominal geometry.

## Sweep results

| Check | Result |
| --- | --- |
| Sequence | 86 operations, 45 connector operations including simultaneous paired headers |
| Coverage | 2,366 drawn parts, 18,423,767 test triangles, 151 jacket segments, 3,570 sampled poses |
| Largest sampled jacket length change | 0.002007 mm |
| Rigid translations | 77 surface crossings at assigned mating interfaces and fasteners. No other moving rigid pair flagged. |
| Seated jacket overlaps | 105 pairs, down from 545 in the first scan |
| Distinct jacket overlap candidates through travel | 528 pairs including seated contacts. 329 jacket pairs including self-approaches and 199 jacket-to-part pairs. |
| Minimum radius below design screen | 137 of 151 at rest and 151 of 151 at some point in travel |

Some endpoints sit inside the simplified commercial component envelopes. Others are free-span conflicts. Examples include Hall exits, converter probe transitions, the sonar return bend and the ADC loom crossing other harnesses during removal. The original cooling tray column penetrations are absent throughout the new sweep. The test suite protects that result. The two additional EDGE circuits now terminate on the same housing as the other five. Encoder leads have a formed return under the deck to permit the 25 mm lift.

The [motion schedule](service_motion.py) assigns rigid parts to supported units and separates male posts from fixed solder tails. It assumes a service fixture holds each lifted unit. Hands, tools, support stands, screw helix motion, spring force, latch flex and bond strength are outside this study. The position of a parked subassembly is prescribed. Gravity on the dock is tested independently below.

[Harness routing](dress.py) relaxes sampled jacket positions using placement envelopes. [Flex playback](flex.py) holds each exit with its fitting, estimates incremental sag and relaxes wire contacts at operation boundaries. The sag estimate uses an assumed mass of 2.5 g/m and bending stiffness of 18 N mm² on up to 80 mm of unsupported length. An arc-length solve and adaptive subdivision limit intermediate shortening. These are provisional kinematics. Multiple routes can have the same length. A trial with fixed guide points gave 695 distinct overlap pairs. The unconstrained span trial gave 566. Allowing contact deflection at stops reduced this to 528 on the same geometry. No external cable specifications were inferred from those trials.

[The checker](check_service.py) uses the same piecewise linear centerlines and translations as the browser. Reverse playback visits the identical geometry in reverse order. All jackets are checked at rest and affected pairs are rechecked at every sampled pose. Unchanged relationships carry forward. The [C++ kernel](service_check.cpp) tests moving triangle surfaces continuously for pure translation using separating axes. Drilled PCB dielectric profiles are extruded to finished thickness. The test omits individual foil relief. Interface classifications remain in the raw data. The sweep does not establish initial static solid containment, fit tolerances, thread compatibility or latch engagement.

- Gap checks use capsule segments against other jackets and triangle surfaces. They trim 1.5 mm from each end for terminations and skip local self-neighbours within two diameters of arc separation. A negative gap indicates an overlap candidate. It is not penetration depth into a solid.
- The nominal running gap target is 0.25 mm. Each key interval is subdivided for at most 0.5 mm vertex travel per sample. Gaps below 0.75 mm are retained, including the 0.50 mm relative-motion review band. A positive sample alone cannot exclude grazing between samples.
- The bend measurement uses local three-point circumradii on the full jacket polyline. Short spans and abrupt tangent changes are flagged as drawn. Provisional centreline floors are three jacket diameters, 6.1 mm plus jacket radius for 20 AWG and 18 mm on the coax. See [power entry](../fabrication/compact/PowerEntry.md) and [antenna](../fabrication/compact/Antenna.md). Verify each purchased cable and termination before signoff.

## Gravity bench

[MuJoCo test](dock_gravity.py) uses millimetres, grams and seconds, downward acceleration 9,806.65 mm/s² and a 0.25 ms timestep for 1.2 s. The shelf, keeper and load are separate free bodies. Rounded edges are approximated with boxes. The board is fixed. Wheels use conservative 30 mm radius cylinders. The model assumes a friction coefficient of 0.35 and printed density of 1.14 g/cm³. Adhesive and harness tension are absent. The web bench replays the 6 g cases at quarter speed using the assembly meshes. [Recorded results](studio/gravity.json) include a 12 g sensitivity test.

The first throat allowed EDGE to touch a wheel. The longer return then interfered with AF05, so the final lip extends 2.00 mm inboard with a 1.70 mm throat. At 6 g and 12 g all ten hooks stayed engaged with less than 0.35 mm final housing drop and no wheel or floor contact. Maximum numerical contact penetration was 0.034 mm. With 3 mm initial outward displacement all ten unsupported assemblies hit a wheel or the floor. EDGE caught on the wheel after only a short fall. Verify print tolerances, retention force, inversion, fatigue, shocks and wheel clearance on hardware. The 0.10 mm nominal throat allowance needs a coupon test.

## Repeat

Run the [studio rebuild](Studio.md) from TitanBot V2. Compile the kernel before the motion step. On Windows use an x64 Visual Studio developer prompt with a C++17 compiler.

```text
cl /std:c++17 /O2 /EHsc /LD compact4195/service_check.cpp /Fo.cache/service_check.obj /Fe.cache/service_check.dll /link /IMPLIB:.cache/service_check.lib
```

On Linux use `c++ -std=c++17 -O3 -shared -fPIC compact4195/service_check.cpp -o .cache/service_check.so`. Create the .cache directory first. The analysis library is only needed to regenerate the sweep. The web studio serves the verified recordings.

Run `python -m unittest compact4195.test_service` for continuity, terminal ownership, seated and moving checks and the gravity controls. Run `node bench/assembly4195.cjs` against the live studio for playback and visibility. These are software regressions. Passing them preserves the open mechanical findings.
