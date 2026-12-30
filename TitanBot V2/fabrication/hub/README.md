# Wheel set K · prototype drawings

**For revision L use the [assembly sequence](assembly.md).** Keep the K03 inner and K01 insert. Substitute the matching L04 drilled outer for the blind K03 outer.

30 December 2026 · millimetres · four wheels · **Hold for measurement and fit trials**

[White face](../../renders/hub.png) · [H section](../../renders/retainer.png) · [Spring section](../../renders/spring.png) · [STEP and STL hashes](parts.csv) · [Mesh measurements](mesh-checks.csv)

These parts replace the corresponding molded features in the [FIT0765 / FIT0766 reconstruction](../wheel.md). The concealed geometry, pin seating and fit of a physical purchased wheel remain unverified. Use one matching pair of halves per station. The exported parts share the same local datum with positive Z outboard. The drawing units also apply to the STL files.

| Item | Qty | Solid model | Print mesh |
|---|---:|---|---|
| White K01 insert | 4 | [STEP](K01-cap.step) | [STL](K01-cap.stl) |
| FL, RR inner | 2 | [STEP](K03-FL-RR-in.step) | [STL](K03-FL-RR-in.stl) |
| FL, RR outer | 2 | [STEP](K03-FL-RR-out.step) | [STL](K03-FL-RR-out.stl) |
| FR, RL inner | 2 | [STEP](K03-FR-RL-in.step) | [STL](K03-FR-RL-in.stl) |
| FR, RL outer | 2 | [STEP](K03-FR-RL-out.step) | [STL](K03-FR-RL-out.stl) |
| K02 inner fit coupon, without roller supports | optional | [STEP](K02-inboard.step) | [STL](K02-inboard.stl) |

## Geometry and process

* The 29.60 mm white insert has ten asymmetric drafted pockets with 0.13 mm edge blends, a rounded outer lip and a continuous 0.80 mm floor. Mask the white lands and finish the ten recess floors in graphite to match the render. Leave the cap seat, axial datum at 13.82 mm and Ø3.44 bore clear. Verify the physical attachment and preload path before fitting a wheel.
* Five 2.80 mm wide ribs bridge the former 0.25 mm slot between the inboard bosses and the rim. A separate saddle behind each outboard threaded receiver fills the outer slot. The two halves meet at z = 0. The M2 × 0.4 receiver is included in the outer solid. Check fastener type, diameter, pitch, depth and head clearance on an actual wheel before making a complete set.
* Each half includes nine inclined roller seats. Ruled lofts terminate at the 18.70 mm rim radius. A smooth loft had folded inward despite passing the CAD kernel validity check. [The generator](../../wheel_study.py) fuses each hand, checks volume against the independent assembly solids and round-trips every file through STEP. The [regression suite](../../test_harness.py) checks both hands and both axial faces.
* Request a [PCBWay](https://www.pcbway.com/rapid-prototyping/3d-printing/) PA12 process review for the thin web and blind bores. Print the coupon first. Finish bearing holes, flats and tapped features against the measured hardware. The printed thread geometry is a mating reference. Require a passage gauge, measured concentricity, thread engagement, free roller rotation, runout and loaded retention checks before operation. Characterize the actual material and density for fatigue and inertia studies.

## Verification limits

The mesh audit requires two oppositely directed uses per edge, no collapsed edges and positive signed volume within 0.1% of the corresponding CAD solid. The complete drive, including the purchased rollers, pins, five wheel screws and axial stack, remains in the [assembly STEP](../preload/Titan-V2-I.step). The K02 coupon is a design aid and adds no extra mass. Measure the real assembly before relying on the [mass and inertia model](../../results/spring-inertia.json). The [resolution study](../../results/wheel-resolution.json) repeats the same drive trials at four roller contact densities. Treat changing outcomes as model uncertainty.

On the same 64 trials, the 11 and 21 station models each passed 63 builds. Their failures were on different seeds. Both 31 and 41 station models passed the same 62 builds. **61 passed at all four resolutions**. The [per-trial results](../../results/wheel-resolution.csv) preserve the denser runs. The [original pairings](../../results/wheel-paired.csv) also show the lower-reserve and rigid controls.
