# Mecanum drive and encoder fit · revisions G and H

Reviewed 29 December 2026. Dimensions in mm. The [assembly](../exports/Titan-V2.step) includes the wheels as purchased subassemblies. Order two of each hand. The archived G configuration uses the four supplied adapters. Revision H substitutes [machined sleeves, drawbars, caps and locknuts](retainer.md). Both models include 36 roller pins and 20 internal wheel screws. Confirm package contents and retention with the supplier. Do not order the inferred internal pieces for separate manufacture.

![Wheel inboard socket, D055 sleeve and outboard insert](../renders/interface.png)

The left wheel shows its inboard face. Its silver D055 sleeve is drawn 36 mm back from its seated location to show both ends. The right wheel shows its outer face. See the [installed view](../renders/drive.png) and [sourcing table](../sourcing/buy.csv).

## From the catalogue to the CAD

| Basis | Inputs used | What still needs measurement |
|---|---|---|
| B01 [Adafruit 3777](https://www.adafruit.com/product/3777) and [manufacturer STEP](../vendor/adafruit/3777.step) | Shaft OD 5.40, flats 3.70, modeled outer tip 43.80 from robot centre plane | Shaft lot variation, angular play in gears, axial float, actual usable flat length |
| B02 [DFRobot FIT0765](https://www.dfrobot.com/product-2268.html) and B03 [FIT0766](https://www.dfrobot.com/product-2269.html) | 60 OD, 30.62 width, nine 45° silicone-covered rollers, plastic structure. Adapter diameter 6.71, length 27.28 | Whether the diameter is across flats, across corners or another section, key depth, axial restraint, tread deflection |
| Supplier photographs at the links above | Hex socket, stepped pale adapter, five rear cross recesses, paired front ribs, recessed cavities and rounded supports. Approximate image checks yielded a 38 px socket and 150 px screw circle on a 318 px wheel, a 149 px face insert on a 306 px wheel | Perspective and molding details preclude toleranced measurements from pixels. Confirm L and R against roller angle before fixing |
| [Parametric reconstruction](../mecanum_cad.py) | G adapter collar OD 8.76, H sleeve OD 10.20, end socket 5.46 across the curves and 3.76 across the flats. Rounded male key 6.71 AF, 0.13 corner radius, assumed hub 6.90 AF. Insert OD 29.60 | Hidden geometry, material grades, screw pattern and thread forms all provisional |

Five illustrative M2 × 0.40 fasteners per hub sit on a 27.20 pitch circle. The model uses a 16.0 under-head length, 10.8 grip, 5.2 helical engagement and 6.4 tapped depth. The modeled cross recess indicates the observed head style. Each roller rotates around one continuous Ø1.80 × 33.10 pin in a Ø2.04 roller bore. The blind seats are Ø1.84. These dimensions describe a fit hypothesis inside the bought part. The manufacturer's drawings do not identify the hardware or how the assembly is retained.

### Which gaps matter

The seated adapter starts at 36.05 from the chassis centre plane. The imported shaft extends 7.75 into it. The hex projects 12.13 into the hub. A cylinder bounding a full revolution of the collar stays 1.25 from the imported housing. [Contact checks](../results/wheel-play.csv) test both directions of each interface 0.12° before and after the angular contact predicted by [the section equations](../mecanum.py). Contact begins at about 0.88° on the flat and 3.07° on the hex. Combined reversal from stop to stop spans **7.895° or 4.13 mm at the tread**. A 20-slot encoder sees 18° per count on the motor side. One count therefore cannot resolve the reversal. Gear lash upstream, contact friction and preload remain unknown.

A [rotation check](../wheel_study.py) bounds all four wheel stations with 30.20 radius cylinders of width 30.62. It verifies containment on the front-left B-reps, checks the axial extent on all four and tests the symmetric envelopes against nearby stationary parts at their nominal positions. The 0.20 radial allowance includes modeled eccentricity and radius error. The closest part at every station is the motor tie at 3.19. This does not cover a loose wheel sliding along the axle, harness flex or a distorted chassis.

The archived G adapter has **clearance at both ends**. These calculations supply no evidence of pull-off force. Confirm whether the delivered fit is a press fit, a separate fastening operation or requires a different coupling. Reject a loose or unsupported interface and update the part model before physical trials. G assumed no axial fastener. The [H stop checks](../results/axle-stops.csv) depend on a machining operation that requires internal inspection.

## Rolling and drive model

The following mass and matched mission comparisons describe G, available as original_mass and original_mount in the shared results. H uses a [separate mass ledger](../results/axle-mass.csv), [angular checks](../results/axle-play.csv), a 54.127 g rotating assembly and one axial joint per wheel.

[Mass ledger](../results/wheel-mass.csv) and [tensor and fit checks](../results/wheel.json) come from transformed solids, including the screw helices. Assumed densities in g/cm³ are 1.13 for the molded structure and simplified homogeneous rollers, 1.41 for the adapter and 7.85 for steel pins and screws. Representative materials are [Bayblend T65 XF](https://solutions.covestro.com/en/products/bayblend/bayblend-t65-xf_000000000006563805?SelectedCountry=US), [ELASTOSIL LR 5040/60](https://www.wacker.com/h/en-cn/medias/ELASTOSIL-LR-504060-AB-en-2024.06.16.pdf) and [acetal](https://www.mcam.com/en/products/pom). They give 31.755 g fixed mass and nine 2.024 g rollers, 49.969 g total including the adapter. [BerryBase](https://www.berrybase.de/en/product-datasheet/019330f0af9973cf8d45e21dd8889f03/create) lists 0.05 kg. [TME](https://www.tme.eu/en/details/df-fit0766/accessories-for-robotics-and-rc/dfrobot/fit0766/) gives a gross weight. Neither is a measured inertia or a verified bill of materials. The rig retains the same total vehicle mass distribution across sampled builds by subtracting wheel mass from the lumped chassis.

For support angle θ within a 40° roller sector, let ρ = 24.8 be the pin radius from the hub, R = 30, k = sin(θ)/√2. A roller section at distance s along the pin with section radius a has support ρ cos(θ) + ks + a√(1−k²). Tangency to the required cylinder gives s = k(R + ρ/cos(θ)). Solve for a and revolve the interpolated section. Contact extends to ±13.638 within a ±13.90 barrel. At each sampled θ, the MuJoCo sphere has centre offsets (ρ tan(θ), ±ρ tan(θ), 0) relative to the pin centre and radius R − ρ/cos(θ).

[One pitch sampled at 1,601 angles](../results/wheel-contact.csv) compares numerical geometry only. The earlier circular barrel missed the target by as much as 111.51 µm near the handoff. The new continuous formula sampled at 501 axial positions stays within 0.008 µm. This is a numerical residual of the ideal profile. It says nothing about molding precision, CAD spline error or silicone compliance. The old seven-sphere model dipped 43.32 µm. The selected 11-sphere model dips 15.72 µm and the 21-sphere check dips 3.97 µm.

Each axle now has a separate motor joint, bounded relative rotation and nine free roller axes. The encoder follows the shaft. The viewer divides coupling movement in proportion to the nominal angular clearances. The solver uses one compliant stop for the combined clearance. It does not resolve impacts within the adapter. [Unsorted](../results/wheel-samples.csv) and [depth-selected](../results/sorted-wheels.csv) draws use independent uniform errors of ±0.025 on the female double D, ±0.04 on each hex width, ±0.06 eccentric offset and ±0.10 effective roller radius. A 60° key index is equivalent to either 0° or 20° modulo the roller pitch. Measure each source of variation on delivered samples.

### Matched motion comparison

All five settings use the same 64 payload, drive, washer and wheel draws. Each mission requires 100 mm forward, 75 mm sideways and 0.5 rad turn, along with the existing retention, current, timeout, braking and release checks. [Raw trials](../results/wheel-paired.csv) and [comparison](../results/traction.json).

| Setting | Pass | Minimum sideways mm | Median mm | Peak winding A |
|---|---:|---:|---:|---:|
| Rigid key, 11 contacts | 55 | 57.95 | 108.50 | 0.591 |
| Combined clearance, 11 | 57 | 50.14 | 93.67 | 0.579 |
| Add 8 duty points, 11 | 61 | 62.00 | 107.99 | 0.618 |
| Add 16 duty points, 11 | 63 | 72.82 | 122.49 | 0.618 |
| Add 16 duty points, 21 | 63 | 65.89 | 123.60 | 0.628 |

Seeds 260035 and 260042 exchanged outcomes at finer resolution. Borderline individual predictions remain sensitive to contact discretization. Deliberately reversing the hand of the front-left wheel cut a nominal 0.9 s lateral move from 176 mm to 57 mm. Swapping all four reversed direction. Record the direction of each wheel and test roller freedom before applying a load.

The [shared controller](../src/control.h) adds at most 0.16 to the 0.59 ceiling, scaled by the positive part of normalized lateral demand minus absolute forward and yaw demands. Only the fitted 3.3 V target enables it. Other targets retain the original ceiling. Full lateral duty tops out at 0.75. Verify current, driver and motor temperature, braking distance and rail behavior at this setting. The extended thermal calculation still uses the assumed one-minute current cycle. Its currents have yet to be measured with this controller.

## Inspect before ordering a run

1. Weigh and identify each complete station by serial, hand and lot. Record OD under load, width, runout and lateral bearing play. Compare the delivered adapter with B01 and all mating dimensions above.
2. With power isolated, measure signed shaft-to-wheel reversal and axial pull-off under a guarded fixture, before and after representative cycling. Determine a retention requirement from the expected axial loads and shock. Stop if engagement, positive retention or clearance is unresolved.
3. Establish the X roller pattern by viewing from above. The proposed FIT0765 stations are FL and RR. Verify against the actual L marking and contact direction. FIT0766 goes on the opposite diagonal. Check full rotation, clearances at both axial limits and 20 encoder transitions per turn.
4. Complete the [fork screen and final inspection](../bench/README.md) and the [open dimensions](../sourcing/inspection.csv). Keep failed articles and record each substitution. Only a separate [physical ledger](../bench/units.csv) can support a field reliability estimate.

Run `python wheel_study.py` for geometric checks, `python wheel_trials.py --compare --mission` for the comparison and unsorted population, then `python fork_fit.py --mission` for the depth-selected population. Use the project's virtual environment. Re-running without mission flags summarizes stored trials.
