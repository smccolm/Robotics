# Compact 4195 assembly motion and support tests

Reviewed 2026-12-31. **Engineering hold.** This is a service motion study. The harness still has collisions and bend violations. Do not release production cut lengths from this animation.

## Inspect a finding

Open [Assembly](http://127.0.0.1:8790/#view-built). **Separate** runs from the installed robot. **Assemble** reverses the same paths. Select an operation to stop halfway through it. Use **Frame operation** and orbit while scrubbing. **Clearance review** shows the seated findings at Reset. During a move it lists candidate contacts new or worse than seated, including already separated parts still near each other. Select **Connector banks and leads** and **Next overlap** to move between affected operations. **Show contact** seeks to the sampled pose and frames the affected objects. A candidate can be occluded. Rotate to inspect it.

The [service recording](studio/service.json) contains the part membership, two anchors for every jacket, operations, key offsets in [service.bin](studio/service.bin) and the complete report. The first report stage is installed. Later stages are numbered in removal order. Each finding contains the stage, travel fraction after easing, type, objects, measurement in mm and disposition. A rigid crossing stores zero for distance, with one witness time. The data describe simulated nominal geometry.

## Sweep results

| Check | Result |
| --- | --- |
| Sequence | 78 operations including 45 disconnects, with Z1 and Z2 paired |
| Coverage | 2,356 drawn parts, 18,168,943 test triangles, 151 jacket segments, 4,062 poses |
| Largest sampled length change | 0.002006 mm |
| Rigid motion | 77 surface crossings at assigned mating interfaces or fasteners. No other rigid pair flagged. |
| Installed bank leads | All 78 clear the overlap screen. 117 gaps below 0.25 mm and 76 leads below the provisional bend floor. |
| Other installed leads | 51 part contacts and four self-overlaps, concentrated at the hub pickups, RF and sonar |
| Service | 103 distinct overlap pairs involving bank leads, 241 across the whole chassis, excluding unchanged installed findings |

### Connector detail

All dimensions below are in mm. The wheel columns give conservative bounds for the whole sequence. The installed gap is the minimum jacket-to-part or jacket-to-jacket distance in the installed pose. Service flags count distinct pairs involving that port's leads, so two ports may share one pair.

| Port | Housing to wheel | Leads to wheel | Installed gap | Closest pair | Service flags |
| --- | ---: | ---: | ---: | --- | ---: |
| EDGE | 32.092 | 8.049 | 0.155 | AA1.2.feed and TEMP2.plug | 12 |
| VS | 32.092 | 28.416 | 0.239 | AA2.1.plug and AA3.1.plug | 0 |
| TEMP | 41.055 | 23.585 | 0.040 | TEMP4.plug and Servo/AA01_J6_1 | 25 |
| NT0 | 48.180 | 30.891 | 0.131 | Q0B.plug and Servo/AA01_U11_1 | 29 |
| NT1 | 41.055 | 21.681 | 0.096 | P1A.plug and Post/Z1/3/pin | 16 |
| NT2 | 32.092 | 21.983 | 0.032 | Q2B.plug and Servo/AA01_contact_J5.3_1 | 4 |
| NT3 | 48.180 | 23.956 | 0.083 | Q3A.feed and AU01 | 15 |
| NT4 | 41.055 | 23.949 | 0.191 | Q4B.plug and Servo/AA01_J4_1 | 5 |
| MON | 32.092 | 20.784 | 0.086 | MON1.feed and AF08 | 3 |
| SENSE | 41.055 | 13.621 | 0.095 | SENSE1.feed and SENSE2.feed | 4 |

The narrowest installed clearance is about 0.032 mm at the servo connector. Printed tolerances or jacket variation could close it. While unplugging, check the AA01 lift first. It sweeps through ADC return leads. With the same paths and rigid operations, moving only the leads attached to each moving part flagged 268 distinct service pairs involving bank leads. Letting nearby leads deflect reduced that count to 103. Increasing contact correction and limiting the length adjustment in a further trial increased the count to 129 and drove AA4.1 into the left platform. The selected solver keeps the printed platforms, covers, spacers and screws clear of all jackets throughout the sampled sequence. Moving housings and other components still have interference. This remains a failed service clearance check.

## Wheel clearance

The [wheel check](wheel_clearance.py) verifies all four installed wheel and retainer meshes against cylinders of radius 30.01 mm starting at |Y| = 46.68 mm and extending outward. The hub and rollers can spin through any angle within those bounds. Axles and inboard pickups are separate CAD obstacles. Per-triangle interval boxes cover the complete translation of every bank part, including the underside heads. The closest bounds are 20.47 mm at the bottom screws, 21.75 mm at the spacers, 27.76 mm at the platforms and 32.09 mm at the connector pairs. The 20 mm minimum applies to the new hardware.

The same calculation uses both endpoint positions of each cable span at both ends of each linear animation interval. This bounds the intervening surface and subtracts the jacket radius. It includes the terminal runs. The minimum is 8.049 mm. Fixed board pads near the wheel prevent claiming 20 mm along every conductor. See `report.wheelBounds` in [the recording](studio/service.json) for every value.

## How the routing was checked

The [motion schedule](service_motion.py) assigns rigid parts to supported units. It assumes a fixture holds each lifted unit and separated housing. Hands, tools, thread motion, latch deflection, spring force and bond strength are outside the study. Both covers lift after the four upper screws withdraw. The lower screws retain the standoffs. Lift the IMU screw just clear of the nut and keep it with the IMU to avoid striking the left bank.

The initial hand-guided pass flagged 195 overlaps involving relocated leads at rest. The [grid router](router.py) rasterizes installed parts at 0.30 mm pitch, adds existing jackets and searches for a route to each crimp. It reserves previously routed runs and smooths the result against the distance field. The six deck feeds beneath N01 use separate side outlets in AF08. The [loom board](dress.py) still dresses the remaining harness.

[Flex playback](flex.py) projects the moving runs back to their cut lengths. During bank service the solver subdivides each travel into steps of at most 0.48 mm. It includes neighbouring jackets in the swept volume even if both ends are fixed. Local contact corrections use nearest triangle points and wire samples. A length constraint limits the displacement along each span. Other leads use a chord fit with a provisional fixed-end sag estimate of 2.5 g/m and 18 N mm² bending stiffness over at most 80 mm. The animation is a fixture study. It cannot predict free cable shape, material memory or contact friction.

[The checker](check_service.py) uses the same piecewise linear centerlines and translations as the browser. Reverse playback visits the identical geometry in reverse order. All jackets are checked at rest and affected pairs are rechecked at every sampled pose. Unchanged relationships carry forward. The [C++ kernel](service_check.cpp) tests moving triangle surfaces continuously for pure translation using separating axes. Drilled PCB dielectric profiles are extruded to finished thickness. The test omits individual foil relief. Interface classifications remain in the raw data. The sweep does not establish initial static solid containment, fit tolerances, thread compatibility or latch engagement.

- Gap checks use capsule segments against other jackets and triangle surfaces. They trim 1.5 mm from each end for terminations and skip local self-neighbours within two diameters of arc separation. A negative gap indicates an overlap candidate. Its magnitude does not measure depth inside a solid.
- The nominal running gap target is 0.25 mm. Each key interval is subdivided for at most 0.5 mm vertex travel per sample. Gaps below 0.75 mm are retained, including the 0.50 mm relative-motion review band. A positive sample alone cannot exclude grazing between samples.
- The bend measurement uses local three-point circumradii on the full jacket polyline. Short spans and abrupt tangent changes are flagged as drawn. Provisional centreline floors are three jacket diameters, 6.1 mm plus jacket radius for 20 AWG and 18 mm on the coax. See [power entry](../fabrication/compact/PowerEntry.md) and [antenna](../fabrication/compact/Antenna.md). Verify each purchased cable and termination before signoff.

## Gravity bench

The [MuJoCo model](dock_gravity.py) holds the bolted structure fixed. Each housing is a free rigid body with gravity of 9,806.65 mm/s². At 100 ms it receives an upward velocity increment of 430 mm/s, then an outward increment of 380 mm/s after another 6 ms. The impulses are comparison inputs. The solver runs at 50 µs steps for 1.2 s. The pocket uses a rounded fence contact approximation. A box-only trial produced spurious deep contacts near parallel edges, so the regression limits both peak displacement and numerical penetration.

All ten 6 g and 12 g trials with covers stayed within 0.46 mm of their starting centres, with peak numerical penetration below 0.042 mm. With the cover removed, all ten 6 g loads left the pocket and hit the floor. NT2, EDGE, MON and VS also struck a wheel envelope. This isolated comparison excludes cable forces, other modules and chassis flexibility. The screws and platform are constrained in both cases. Test actual fastener loosening, material creep and connector pull before relying on the hardware.

## Repeat

Run the [studio rebuild](Studio.md) from TitanBot V2. Compile both libraries before generating the chassis. On Windows use an x64 Visual Studio developer prompt with a C++17 compiler.

```text
cl /std:c++17 /O2 /EHsc /LD compact4195/routing.cpp /Fo.cache/routing.obj /Fe.cache/routing.dll /link /IMPLIB:.cache/routing.lib
cl /std:c++17 /O2 /EHsc /LD compact4195/service_check.cpp /Fo.cache/service_check.obj /Fe.cache/service_check.dll /link /IMPLIB:.cache/service_check.lib
```

On Linux use `c++ -std=c++17 -O3 -shared -fPIC compact4195/service_check.cpp -o .cache/service_check.so`. Repeat with `routing` in place of `service_check`. Create the .cache directory first. The libraries are required for regeneration. The web studio serves the verified recordings.

Run `python -m unittest compact4195.test_service` for continuity, terminal ownership, seated and moving checks and the gravity controls. Run `node bench/assembly4195.cjs` against the live studio for playback and visibility. These are software regressions. Passing them preserves the open mechanical findings.
