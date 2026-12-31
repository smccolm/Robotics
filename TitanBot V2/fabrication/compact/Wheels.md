# Compact V2 mecanum wheels

31 December 2026 · CAD and simulation review · Unbuilt

[Assembled](http://127.0.0.1:8790/#wheel-assembled) · [Post sections](http://127.0.0.1:8790/#wheel-cutaway) · [Thrust seat](http://127.0.0.1:8790/#wheel-seat) · [Exploded](http://127.0.0.1:8790/#wheel-exploded) · [Mesh](http://127.0.0.1:8790/#wheel-mesh) · [Assembly sequence](http://127.0.0.1:8790/#wheel-animation)

![Installed Compact front-left roller support](../../renders/wheelRoot.png)

## What carries the roller load

Each half carries nine integral posts. The tread profile and bearing centres stay fixed. On each post a periodic bicubic B-spline runs from the bearing eye to the foot. The web uses single interior knots for C2 continuity. Revolving the same meridian forms the upper crown. The web meets that crown tangentially and meets the rim through a 0.60 mm root fillet. The lands between the fillet and rim lip measure about 0.141 mm outboard and 0.202 mm inboard. Those are surface widths. The wheel viewer shades the supports with surface normals sampled from the installed CAD faces.

[Blind post](http://127.0.0.1:8790/#wheel-dome) � [Screw post](http://127.0.0.1:8790/#wheel-support) � [Screw section](http://127.0.0.1:8790/#wheel-thread) � [Custom recessed axle STEP](O03.step)

The screw post surrounds a �3.06 � 0.52 mm head. The �3.26 mm pocket gives 0.10 mm radial clearance. The lip curves into the opening at R0.16 and extends 0.22 mm past the head. Use the matching O03 and rim as a set. Along the roller axis the thread starts at 14.28 mm, the seat is at 16.53 mm and the head ends at 17.05 mm. All five M2.5 � 0.45 turns remain. The socket is 1.36 mm across flats and 0.84 mm deep. The model uses a 1.30 mm bit. Verify socket strength, thread life, seat depth and retention with the actual parts. The outer and inner post tips respectively clear the unloaded floor by about 0.413 and 0.411 mm. Test floor clearance under load.

### Silicone clearance

[Dimensioned tread gap](http://127.0.0.1:8790/#wheel-gap) � [44 distance measurements](../../results/compact-clearance.csv) � [Inspection code](../../compact_clearance.py)

The minimum required distance from silicone to either rim half, including its posts, is **1.00 mm**. Turning a 0.20 mm relief into the centre band brings its radius to 18.50 mm. A fifth-degree curve blends back into the 18.70 mm post pads. The male register follows the relief across its entire projecting width. An earlier trial left a narrow strip with only 0.901 mm clearance at that register.

The inspection places the unchanged O05 tread at each of nine positions on each of the four unique STEP halves. The four corner wheels use these parts in diagonal pairs. The 36 centred measurements give minima of 1.100 mm at the inner half and 1.142 mm at the outer half. Translating a solid cannot reduce the gap by more than the length of the translation. Subtracting the full 0.080 mm permitted axial displacement from each measurement gives a lower bound of **1.020 mm throughout the travel**. Eight extra checks at the stops of roller 1 measure at least 1.079 mm. The exterior profile is rotationally symmetric. The silicone keys are enclosed by the resin core.

These are rigid, nominal dimensions. The conservative bound leaves just 0.020 mm above the requirement. Print and cure one matched pair first. Measure tread runout, casting flash and axial float. With power isolated, check the minimum gap while turning each roller through a full revolution at both axial stops. Repeat with the intended wheel load in a fixture. Reject any measured clearance below 1.00 mm. Check the lip for burrs and chips. The smooth post cannot guard the moving pinch points. Keep fingers away from a powered wheel.

### Post bending

[Rotate the stress map](http://127.0.0.1:8790/#wheel-stress) � [Screw post results](../../results/post-Outer.csv) � [Blind post results](../../results/post-Inner.csv) � [Solver](../../compact_post_fea.py)

A local comparison uses one post sector from each FR/RL STEP half. A fixed plane 17.65 mm from the wheel centre supports the sector. Each case distributes 10 N over the inner-ring stop, giving a conservative lever arm. The tapped region uses a smooth �2.65 mm envelope. The study assumes isotropic material with E = 1,600 MPa and Poisson ratio 0.38. These are screening assumptions. Use the cured material data and measured loads for qualification.

| Post | Direction | Load point travel (mm) | Web peak (MPa) | Web 99th percentile (MPa) |
| --- | --- | ---: | ---: | ---: |
| Screw | Radial | 0.0356 | 7.36 | 3.38 |
| Screw | Tangential | 0.0652 | 7.95 | 4.50 |
| Screw | Lateral | 0.0703 | 7.88 | 4.41 |
| Blind | Radial | 0.0243 | 5.22 | 2.78 |
| Blind | Tangential | 0.0513 | 7.94 | 4.10 |
| Blind | Lateral | 0.0565 | 6.87 | 4.13 |

Linear tetrahedral meshes use 0.65, 0.47 and 0.34 mm target sizes. The table gives the finest mesh. The viewer averages the surface colours by adjacent element volume. The reported von Mises values use the individual elements with centres above radius 18.40 mm and below local Y = 24.4 mm. Peaks vary with mesh density. Use the volume-weighted percentile and displacement to help interpret them.

Adding the clearance increased bending. Widening the back of the web brought the tangential screw-post peak down from [9.72 MPa](../../results/post-throat-Outer.csv) to 7.95 MPa, compared with 6.15 MPa on the [earlier exposed-head model](../../results/post-before-Outer.csv). This comparison omits actual thread contact, preload, bearing reactions, impact, print defects and fatigue. The 10 N cases are illustrative. They establish neither a load rating nor child safety.

Design references reviewed 31 December 2026 include the [Open CASCADE B-spline surface API](https://occt3d.com/dev/doc/refman/html/class_geom___b_spline_surface.html) and [Peterson's Stress Concentration Factors, shoulder fillets](https://onlinelibrary.wiley.com/doi/10.1002/9781119532552.ch3). The geometry, fits and simulation results here come from this project.

![Blind support and bearing seat](../../renders/wheelDome.png)

In **Cutaways** choose **Outer root** or **Inner root**. The colored section is a plane intersection of the production solid. The post and rim form a single solid. Use **Inner STEP** or **Outer STEP** to download the selected side and wheel hand. The relief under the roller end provides running clearance.

| Stations | Inner half | Outer half |
| --- | --- | --- |
| Front left and rear right | [O01 FL/RR](Rim-Inner-FL-RR.step) | [O02 FL/RR](Rim-Outer-FL-RR.step) |
| Front right and rear left | [O01 FR/RL](Rim-Inner-FR-RL.step) | [O02 FR/RL](Rim-Outer-FR-RL.step) |

Each pair uses its own hand. Never mirror the finished threads. The nominal outside roller profile, 45° inclinations, 40° indexing, nine screw axles, ten-vane insert, bearing centers and drive datums are unchanged. The [Compact make list](make.csv) points to these four files. PA12 is a service-bureau candidate. Use a resin print for dry fitting and qualify material, loads, finishing and thread life before using a printed wheel under power.

## Printed roller core and silicone tread

[Cross section](http://127.0.0.1:8790/#wheel-keys) · [Core mesh](http://127.0.0.1:8790/#wheel-core) · [Drawing](O04.svg) · [Resin STL in mm](O04.stl) · [Core STEP](O04.step) · [Silicone STEP](O05.step)

The two MR52ZZ inner rings locate the 1.992 mm pin. The old 3.30 mm through-bore was a clearance allowance. The new 2.40 mm bore gives 0.204 mm radial clearance to that pin. The bearing bore itself has 0.004 mm nominal radial clearance. The dimensions serve different purposes.

| O04 feature | Nominal dimensions in mm |
| --- | --- |
| Body | Ø6.20 × 27.60, Ø2.40 through |
| Six closed-ended axial keyways | 60° apart, 16.00 long, 1.50 wide and 0.75 deep with R0.25 floor fillets |
| Wall under each key | 1.15 |
| Bearing relief, each end | Ø4.50 to depth 2.60 |
| Bearing seat, same end face | Ø5.00 to depth 2.40, minimum radial wall 0.60 |
| O05 cast tread | Ø10.40 maximum × 27.60, minimum end cover about 0.361 |

All 36 cores share one drawing. The silicone flows into six rounded slots. Their sides carry torque and their ends resist axial movement. The outer spline and length match the earlier tread. An independent STEP check compares the entire layer outside radius 3.11 mm. [24 interlock tests](../../results/compact-keys.csv) deliberately twist each key 5° in either direction and move it 0.30 mm either way. Every trial creates solid interference. This establishes a mechanical interlock under rigid motion. It gives no allowable torque for deformable silicone.

**First article.** The [Formlabs Tough 2000 V2](https://formlabs.com/products/tough-2000-resin/) resin and [Smooth-On Smooth-Sil 960](https://www.smooth-on.com/products/smooth-sil-960/) 60A silicone are candidates for trials. Confirm compatibility with the actual printer and exposure profile. Keep supports off both bearing seats and out of the bore. Drain, wash, dry and post-cure per the resin maker. Check for shrinkage. Finish the seats from a common axis and check with the purchased rings. The STL gives finished geometry. Establish any machining allowance with a coupon before batch printing.

Use a small cure coupon against the actual printed surface before pouring. Residual resin can inhibit platinum silicone. See [Formlabs processing guidance](https://formlabs.com/support/Silicone-mold-making-and-silicone-part-production/). Use a removable mandrel with end plugs to keep silicone out of the seats. Vent both ends of the keyways and check every slot for voids. Remove the mandrel after curing. Gauge concentricity, seat retention, loaded floor clearance and tread runout. Test edge tearing, cyclic torque and pull-off before committing to 36 rollers. Color in the viewer identifies the parts.

## MR52ZZ bearings

[Open bearing motion](http://127.0.0.1:8790/#wheel-rolling) · [Bearing section](http://127.0.0.1:8790/#wheel-bearing) · [Blind end](http://127.0.0.1:8790/#wheel-blind) · [Threaded end](http://127.0.0.1:8790/#wheel-thread) · [Reconstruction STEP](MR52ZZ.step) · [72 seat checks](../../results/compact-core.csv)

The [EZO MR52ZZ data](https://www.ezo-brg.co.jp/english/product/spec.php?eid=00077) reviewed 31 December 2026 give a 2 × 5 × 2.5 mm bearing with six Ø0.80 mm balls, Ø2.60 shaft abutment, Ø4.50 housing abutment and 0.10 mm maximum housing fillet. The 2.40 mm seat leaves 0.10 mm of each bearing projecting beyond the core. Behind the outer ring there is 0.20 mm of relief. A nominal Ø5.00 seat specifies no interference allowance. Fit and retention remain subject to measurement.

Each installed B74 is one purchased unit containing eleven CAD solids. The two races have toroidal tracks. Six balls, a pocketed cage and two captured shields occupy the space between them. The 3.50 mm pitch diameter, 0.406 mm track radius, cage, shields and internal clearances are estimates. The [inspection](../../compact_roller_verify.py) checks all 55 internal pairs on the issued reconstruction. A deliberate 10° cage error must collide. The motion view removes the front shield and sections the cage. The inner ring is stationary. Ideal rolling places the speed of a ball centre halfway between the speeds at the two contacts. This gives the cage 61.43% of outer ring speed for the assumed pitch diameter. The demonstration neglects loaded contact deformation, preload, slip and lubrication.

The [installed inspection](../../compact_core_fit.py) checks all 36 cores against O04, 216 silicone keys, 72 bearing seats, 432 balls, both tool approaches, the pin and the post stops. A material check behind each shoulder detects the former hidden annular slot. A deliberate 0.05 mm bearing overtravel must interfere within the flat contact band at radii 2.26–2.38 mm. This avoids an unreliable Boolean between coincident cylinders. [Installed results](../../results/compact-core.json) · [Interlocks, posts and running clearance](../../results/compact-roller.json).

## Thrust seat and white insert

The outer web now extends to the back of the insert. The old 8 mm counterbore left a 1.8 mm deep recess here. Each outer half now has 73.75 mm³ of additional material and a continuous Ø3.44 bore. The Ø3.02 pilot retains 0.21 mm nominal radial clearance. The check cuts an annular witness from each installed rim and rejects any missing material, interference with the pilot or interference with the insert.

The ten pockets of the [white insert](http://127.0.0.1:8790/#wheel-face) are smooth lofts through five closed periodic spline profiles, with a 0.18 mm lip fillet. The 29.6 mm diameter, 0.8 mm floor, bore, central land and assembled position are unchanged. [STEP solid](Compact-cap.step) · [Printable STL](Compact-cap.stl). The STL is in millimetres. A closed mesh does not establish as-printed fit.

## Scrubbing the exploded assembly

**All parts** shows 63 components including the shaft and encoder. **Wheel** isolates the 53 wheel components, **Roller** isolates a five-part roller and **Axle stack** shows the ten axial parts. The camera stays where you put it as the slider moves. Drag from 100% to 0% to assemble. The inverse motion is as follows.

1. Release the locking nut and preload. All nine pins unscrew five turns and withdraw along their 45° axes. The five cross screws turn thirteen times and withdraw inboard.
2. Slide the shaft hardware along the centerline. Withdraw the thrust cap before the insert can pass over it. The lock ring remains in the nut.
3. Once all journals clear the supports, move the nine rollers radially outward. Keep the tread bonded to the core. Separate each bearing pair only after the rim clears its path.
4. Split the rim along the register after the screws and rollers clear. The separated pins stay aligned with their respective rollers for inspection.

The [motion check](../../compact_explosion.py) evaluates all 1,001 slider detents using the same JavaScript as the viewer. It checks thread lead, axial ordering, release distances and cylindrical envelopes. Adjacent 45° roller axes have at least 1.94 mm clearance between the bounding cylinders, each of radius 5.21 mm. The installed solids are checked against those bounds. The nut and lock ring are checked against the drawbar at five thread positions on both hands. [Recorded checks](../../results/compact-explosion.json).

The view illustrates synchronized movement. The parts would need support during handling. The preload motion approximates spring and cushion deformation by axial scaling. The checks cover nominal dimensions, selected thread poses and geometric bounds. They do not establish tolerance limits or operator access. **Assembly animation** retains the separate tool sequence and tightening order.

## Inspection and installation

1. Inspect all post transitions and check both halves dry. Clock the key, engage the annular register, and seat the five M2 × 0.40 cross screws in order 1, 3, 5, 2, 4. Gauge the inclined seats in the assembled rim.
2. Each tread is overmoulded on a core. Press two MR52ZZ bearings into a loose roller by their outer rings. Keep load off the shields and inner rings. Check both bearings for binding after seating.
3. Introduce one roller radially. Feed the journal through both bearings into the blind bore. Engage the recessed hex driver before turning the M2.5 × 0.45 screw axle. Repeat at the next station. Free rotation and retention need bench checks.
4. Fit the turbine insert and assemble the drive stack shown in the animation. Verify actual cup length, spring compression, retention torque and axial travel on the assembled wheel. The animation omits the surrounding gearbox and uses illustrative tools. Use the exploded slider to inspect the interfaces before following the tool sequence.

| Interface | Nominal clearance |
| --- | --- |
| MR52ZZ to core shoulder | 0 mm |
| Each bearing end to adjacent thrust land | 0.080 mm |
| Ø1.992 journal in Ø2.000 bearing | 0.004 mm radial |
| Same journal in Ø2.040 blind bore | 0.024 mm radial |
| Rim split, insert seat and cap seat | 0 mm |

The bearing bore fit is especially sensitive to actual diameters and misalignment. Measure the purchased bearings and shaft together. Check free play, shield clearance and drag at both ends. The display tessellation cannot establish micron-scale fits.

## Evidence and limits

The [108 root samples](../../results/compact-roots.csv) test a cylindrical volume under the center and both wings of all 36 distinct supports in the two handed assemblies. [430 roller and driver checks](../../results/compact-paths.csv) include 16 intentional faults. [142 register and screw checks](../../results/compact-register.csv) include 22 intentional faults. The checks require a clash in each injected fault and include expected solid contact at the joint. They use swept envelopes and selected thread phases. They do not cover every tolerance combination, a physical tool handle in a person's hand, or new root fatigue performance.

## Drive demo

The [drive demo](http://127.0.0.1:8790/#drive-demo) repeats one 37.16 s simulated lap. Select **360° turn** to start at the pivot. The thin line is the planned course and the bright trail follows the last three seconds of actual simulation. **Tracking error** is the distance between the simulated chassis center and its scheduled target at that instant. The gold arc follows the measured turn.

Each half has a 450 mm straight, a stop for a 90° change of travel direction, a 595 mm strafe, a quintic Bézier bend and a 215 mm straight. The robot holds its heading at the square corners. The spline meets both adjoining lines tangentially with zero curvature and uses arc length to set speed. The second half is a half-turn of the same course in the arena. One full positive yaw turn separates the halves, centered at 18.58 s.

The simulated operator in [compact_demo.py](../../compact_demo.py) uses the simulator's XY position and a heading estimate from the [motion carrier](Motion.md) register model. The compiled AV poller and AP03 serializer provide gyro Z and compass X/Y. The operator integrates gyro rate, corrects drift toward the compass on each fresh packet and damps the turn using measured angular speed. A uniform 30 µT horizontal field and ideal mounting are assumed. The rig's sonar and encoder guards remain active. Single-channel encoder ticks are unsigned. Signed rpm comes from simulated shaft velocity. The scenario does not establish onboard localization or modify the drive firmware.

In the [100 Hz recording](../../results/compact-demo.json), the chassis traveled 3.339 m without a collision. The commanded 360° pivot measured 359.97° with 1.75 mm maximum center displacement from pivot entry. Time-matched tracking error was 2.33 mm RMS and 11.53 mm peak. The end position was 0.76 mm from the start. The first trial crossed the edge of obstacle 01's echo during the return and tripped the range guard. Moving the lower straight 35 mm south kept the return clear. The revised lap's minimum reported range was 25.87 cm. These are nominal simulation results. Each repeat resets the telemetry and wheel angles to the first sample.

Each frame contains the planned XY and unwrapped heading in metres and radians (`goal`), measured pose (`xyh`), fused heading (`yaw`), AP03 sample time in ms and raw Z, X, Y counts (`motion`), usable range in cm (`cm`), echo width and age in µs (`echo`, `age`), four encoder counts, four shaft and hub angles, four axial displacements and 36 roller angles. Contact and inertia use the existing calibrated model. The new roots are represented in CAD, while inertia and friction remain estimates. Use **Compact V2 → Live drive** for a separate interactive run.

## Reproduction

Run `python compact_demo.py` to regenerate the route with the V2 environment active. Then run `python -m unittest test_compact_wheels` to check the path, sensors and wheel motion.

With the V2 environment active, `python project.py compact` regenerates the Compact solids and checks. The rim generator is [compact_rims.py](../../compact_rims.py). [compact_cap.py](../../compact_cap.py) generates and checks the insert. Run `python compact_rims.py` to export the matched axle and rim halves. Run `python compact_clearance.py` and `python compact_post_fea.py` for the clearance and stress views. Run `python compact_core.py`, `python compact_bearing_view.py` and `python compact_roller_verify.py` before rebuilding the rim checks and installed model. Run `python compact_core_fit.py` after the STEP export. The motion audit requires Node. [compact_wheel.py](../../compact_wheel.py) extracts the installed assembly, and [compact_root_sections.py](../../compact_root_sections.py) sections its four component drawings. Run `blender --background --python-exit-code 1 --python studio/compact.py` in the V2 directory to refresh the gallery after a geometry or harness change. Run `python -m unittest test_compact_wheels` with Node installed to compare the actual browser thread motion against the checked poses. The server checks the binary, STEP, wiring reports, replay and still-image hashes before startup.
