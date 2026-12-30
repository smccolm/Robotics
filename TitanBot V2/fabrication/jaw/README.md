# AB · Tapered gripper fingers and AC drive comparison

30 December 2026 · Simulation only. [Assembled pair](Jaws.step) · [Kit and suppliers](kit.csv) · [Fit tests](../../results/ab-fit.csv) · [Study table](../../results/ac-study.csv)

![Comparison of payload motion after an interrupted jaw pulse](../../renders/AB-comparison.jpg)

AA synchronizes jaw updates. If power is lost during a pulse, residual torque can still pull one jaw away. The 50 g token then needs a bearing surface underneath. Extending a straight toe to 11.5 or 12 mm caused stand contact on some small tokens. AB reaches farther at the heel and tapers toward the opening.

## Fabrication and fit

* [Left](AB01.step) and [right](AB02.step) each form one solid. Print the finger and toe together in [MJF PA12](https://www.protolabs.com/services/3d-printing/plastic/nylon/pa12-black/), then finish the critical features. Each finger weighs 3.67 g at an assumed 1.01 g/cm³. From the horn axis, the 2 mm thick toe runs from X 43 to 57 mm. Its inward edge tapers from 11.1 to 9.0 mm from the finger centerline. The bearing face sits 12.75 mm below the horn face.
* Sample the [B05 servo](https://www.adafruit.com/product/1143) before making the [AB03 horn](AB03.step). Verify spline, shoulder and OEM thread. Machine two integral Ø1.80 mm pins at X ±4.35 mm, 4.50 mm proud. Ream the matching Ø1.82 holes in a single fixture. A 2° misalignment causes 2.12 mm³ of interference per hand. Check clocking before sliding the finger onto the pins.
* Finish the Ø3.24 bore and Ø5.30 counterbore to leave a 2.24 mm land. Fit the [AB04 sleeve](AB04.step) with a Ø2.20 bore, Ø3.20 × 2.30 stem and Ø5.00 × 0.70 flange. Match the 0.06 mm axial gap by measurement. Raw print tolerances cannot guarantee it. AB05 M2×8 clamps the sleeve against the horn. The pins transmit torque. Verify retention, bottom clearance and free play. Reuse D043 and D039 pads, qualifying the bond separately.
* The fit check samples axial insertion, then tests envelopes for the rotating screw and driver. It excludes binding under load, manufacturing drift and real spline tolerances. The servo armature in the physics model keeps the earlier effective inertia with the extra toe mass integrated in 32 strips.

[Linear elastic FEA](../../results/ac-fea.csv) uses three tetrahedral meshes of the exported AB01 solid. The assumed modulus of 1.6 GPa and Poisson ratio 0.38 are provisional. Compare the [HP PA12 S material reference](https://h20195.www2.hp.com/v2/getpdf.aspx/4AA8-4684ENW.pdf) and obtain conditioned coupons from the chosen process. Fixing the heel and applying 2.5 N lateral and 2.45 N downward on one finger gave 0.61, 0.66 and 0.69 mm combined deflection. Finest mesh peak stress reached 7.79 MPa and was mesh sensitive. The rigid contact trials omit this compliance. Deflection is comparable to the smallest simulated stand gap, so measure directional deflection, clearance and creep together.

## What improved and what still failed

In **Logic → AB · Grip test**, compare the same power interruption at 0.25 ms resolution. The [original](../../results/ab-stock-cuts.csv) and [tapered](../../results/ab-all-cuts.csv) trials share 320 simulated builds and two cutoff times per build. A drop means at least 25 mm of downward token motion during the observation window. The count fell from 19/640 to 0/640. In the smaller [refinement sweep](../../results/ab-replay-cuts.csv), residual-torque drops fell from 6/144 to 0/144 at both 0.5 and 0.25 ms.

| Build and control | Planned missions passed | Injected faults latched off |
|---|---:|---:|
| AB with original chassis mass | 704/704 | 96/96 |
| Add 120 g AC bracket assembly | 681/704 | 96/96 |
| First duty correction | 697/704 | 96/96 |
| Raise lateral duty cap to 96% | 702/704 | 96/96 |
| Also shorten lateral transition brake to 50 ms | 704/704 | 96/96 |

See the [trim experiment](../../results/ac-trim.csv), [mounted runs](../../results/ab-balanced.csv) and [cutoffs](../../results/ab-balanced-cuts.csv). AC uses zero added yaw bias. Current, energy and stall guards remain active. The 704 intended runs reuse 320 modeled units.

The [second cohort](../../results/ab-check.csv) alternated eight combinations of ±0.20 mm at the two toe ends and ±0.10 mm stand width. **317/320 passed.** Units 1250165, 1250233 and 1250305 strafed 67.56, 74.80 and 71.22 mm. All three retained and released the token. No stand contacts were detected in this sweep. Minimum projected stand gap during pickup was 0.555 mm. No 25 mm drops occurred in 320 nominal or 320 extended 9 ms [torque tails](../../results/ab-check-cuts.csv). These are simulated sensitivity tests. Physical success probability remains unknown.

Run `foot_cad.py`, `mounted_fea.py`, `balance_study.py`, then `foot_trials.py` for stock, all, replay, mobile, tuned, final, balanced and check in order. Run `mounted_report.py` to regenerate the comparison and `python -m unittest test_mount` to verify the evidence. The full rebuild includes these steps.
