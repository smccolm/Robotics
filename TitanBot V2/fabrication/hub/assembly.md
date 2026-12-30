# Mecanum wheel assembly study · L

30 December 2026 · millimetres · prototype hold

[35-solid front left and rear right assembly](Wheel-L-FL-RR.step) · [35-solid front right and rear left assembly](Wheel-L-FR-RL.step)

Each exchange assembly contains two halves, a face insert, five threaded screws and nine sets of three roller parts. The plugs are coloured orange for inspection. The drawing origin is the centre of the mating plane. The drive sleeve, shutter and clamping hardware are in the [chassis assembly](../preload/Titan-V2-I.step).

[Current N assembly with screw axles](registered.md) · [Tool and thread checks](../../results/wheel-access.csv) · [FL / RR paths](../../results/process-FL-RR.csv) · [FR / RL paths](../../results/process-FR-RL.csv) · [Manufacturing files and checksums](assembly-parts.csv)

**Build the wheel on the bench.** Work on a removed, isolated rotor. This document preserves the L plug design. The current film shows N, which replaces the L retention method. The rear right uses the same parts. For the other diagonal use both opposite-hand mouldings. Mirroring the complete wheel would reverse the threads.

## Why the original assembly failed

The original design traps nine inclined pins in two sets of blind holes. Closing the halves axially over the pins produces 2.424 mm³ of interference at one representative seat 1.50 mm before closure. Inserting from outside after closure intersects 2.743 mm³ of the blind end. Both failures reproduce on each hand. These tests rule out those two sequences. They do not establish how DFRobot makes the purchased wheel.

L04 opens only the outboard end of the seat. This leaves the inboard stop and the original pin length. The final whole-robot STEP represents the sealed hole as continuous material. Use the separate L04 drilling and L05 plug drawings for manufacture. Never use a K03 outer in this sequence. The preloaded assembly uses the measured cup choice below.

## The joint through the screw line

In the [shaft section](../../renders/retainer.png) the actual split crosses the screw at the start of its thread. The tapped post is integral to L04. Earlier illustrations tessellated each post independently, drawing a false U-shaped boundary on the cut face. The renderer now unites the bodies before cutting. This correction leaves the machined geometry unchanged.

The [continuity check](../../wheel_joint.py) imports both STEP halves of each wheel design. It requires one valid solid per half, then intersects narrow rectangular probes with the outer wall, back plate and mating faces at each screw. [All 30 probes](../../results/wheel-joint.csv) fill to within 0.0000001 mm³. Shifting the outer face by 0.05 mm produces the expected missing volume of 0.05 mm³ in all ten controls. This tests the probed locations in the nominal shape.

The joint can still open under load. A [separate calculation](../../results/wheel-opening.csv) balances axial load and both bending moments on five compression pads at the 13.6 mm screw radius, assuming rigid faces before first opening. With equal stiffness, the peak unloading demand is F/5 + 2Fe/(5 × 13.6) for force F in N and offset e in mm. A hypothetical 20 N separating force at the 30 mm tread radius gives **21.65 N** at the most affected pad. Doubling one pad's stiffness increases the worst demand to **27.06 N**. The 20 N example is a sensitivity case, independent of the axle shoulder screen. These figures are neither torque settings nor evidence of retained preload.

Review dated 30 December 2026. The [NASA-STD-5020B discussion of joint separation, appendix A.11](https://standards.nasa.gov/system/files/tmp/2025%20-01-05%20NASA-STD-5020B%20Final%20-Revalidated.pdf#page=75) motivates checking minimum retained preload. This is a first-opening estimate only. It excludes torque scatter, pad flatness, screw bending, face flexure, local crushing, stripped threads, creep and redistribution after lift. On sacrificial PA12 pairs measure pull-out and retained compression after thermal cycling. Instrument the split during eccentric loading at each station and check for opening, slip and cracking. A fastening specification remains open until those measurements are available.

| Part | Quantity for four wheels | Exchange models |
|---|---:|---|
| Inboard · FL / RR | 2 | [K03 inner](K03-FL-RR-in.step) |
| Drilled outboard · FL / RR | 2 | [L04 outer](L04-FL-RR-out.step) |
| Inboard · FR / RL | 2 | [K03 inner](K03-FR-RL-in.step) |
| Drilled outboard · FR / RL | 2 | [L04 outer](L04-FR-RL-out.step) |
| Pin, roller and plug | 36 each | [L06](L06-pin.step) · [L07](L07-roller.step) · [L05](L05-plug.step) |
| Cross-drive screw | 20 | [L08](L08-screw.step) |
| White insert | 4 | [K01](K01-cap.step) |
| Shoulder sleeve and cushion | 4 each | [D061](../preload/D061_Sleeve.step) · [D062](../preload/D062_Cushion.step) |
| Guide cup | 4 total | [D059](../preload/D059_Cup.step) or [D063](../preload/D063_Short_cup.step) |

The [process list](make.csv) includes historical parts. L04–L08 are custom manufacturing candidates. Use PA12 for the rim and closure, a moulded TPU barrel, precision ground stainless pins and turned stainless screws. Request a process review from [PCBWay](https://www.pcbway.com/rapid-prototyping/) for machining and prototyping. Treat STL as geometry only. Finish bores and threads in dedicated fixtures. Obtain tolerances, material data and a quote before ordering.

## Assembly order and inspection

1. Clamp the mating faces against a concentric mandrel. Match the 40° indexed ears and engage the five M2 × 0.4 screws from inboard in a star pattern. Hold both halves registered during finishing. Gauge receiver depth, starting torque, edge distance and drive fit. The animation shows the nominal helical advance, with tightening torque left for bench testing.
2. Index the fixture about the axle at 40° intervals. Guide a finishing tool at 45° from the outside through each L04 seat into its matching blind seat. Keep the blind floor at 16.89 mm from roller centre. Deburr and inspect after cleaning. A 1.80 mm pin in a 1.84 mm seat leaves only **0.020 mm nominal radial clearance**. The sum of coaxial error, radial size error, straightness and debris allowance must fit within this budget. Reject a binding assembly. A printer alone cannot be assumed to hold it.
3. Load one roller radially. The barrel is 27.80 mm long between faces 28.20 mm apart. Hold it centred with a soft fork. Pass the pin from outside using a guided plunger smaller than the hole. The roller bore is 2.04 mm. With the pin centred, the inboard tip is 0.34 mm from the blind floor.
4. Close with an L05 plug flush at 17.70 mm. The 0.80 mm plug leaves 0.35 mm at the outer pin tip. Keep any bonding process outside the bearing. This tiny joint is unresolved. Require a validated bond or weld procedure, sectioned coupons and push-out and centrifugal retention tests after ageing. No plug retention rating is claimed. Check drag and end float at both axial extremes. Repeat at all nine stations.
5. Seat K01 against the outboard land and hold with a fixture until captured. Fit the shutter to the removed through-bored rotor, pass the drawbar from inboard and slide D061 onto the shaft flats. Slide the free 2 mm D062 over the male key. Align the hex and engage the wheel. The ring should finish near 1.80 mm loaded. Check the measured preload and displacement.
6. Install D057, the measured B71 spring, the guide cup and a fresh B70 locknut. Use D063 if the measured length at the specified load is below 4.78 mm, otherwise use D059. The short guide removes 0.12 mm from the rim while retaining both load datums. Use a counterhold and a 2.7 mm AF socket. Adjust to the measured spring response. Follow the [preload gauges](../../bench/README.md#spring-loaded-axles). Check all threads, roller freedom, runout, encoder clearance, locknut retention, balance and rotation under guard.

## What was tested

[Wheel path code](../../wheel_process.py) uses an extruded meridian plus the start and end revolutions to enclose the entire 40 mm radial sweep. The pin, pusher and plug follow coaxial cylindrical sweeps. Each hand has nine-fold rotational symmetry. One station is checked against the other eight occupied stations, both supporting webs and the rim. The screw circle lies inside the rim boundary. Per hand, 267 comparisons clear and two deliberately blocked paths collide. Bounding boxes reject separated pairs first. Remaining cases use CAD distances and solid intersections.

[Tool access code](../../wheel_access.py) checks a further 117 intended fits and three negative controls, including the wrong thread phase, a rotated hex and a cup past its stop. It uses continuous tool envelopes, mandrels and selected axial and helical positions. This is a nominal geometric test. Thread phase sampling, simplified tools and a sectioned rotor cannot certify tool grips, print distortion, part elasticity, assembly inside the gearbox or production interchangeability. The animation shows a removed rotor, hides the operator and fixture, and interpolates the coil length and cushion compression. Gold identifies the small plugs, tooling and compliant ring.

**Release gate.** Make and gauge one sacrificial pair of each hand first. Measure the actual roller profile, spring rate, hot cushion stiffness and damping. Verify loaded travel, wear, balance, retention, and key and shutter engagement. Do not authorize a powered build from this study alone.
