# Rear power cassette and jaw release

**Engineering review · 29 December 2026 · physical qualification pending**

[Assembly](../exports/Titan-V2.step) · [A3 machining drawing](../fabrication/power.svg) · [D048 carrier](../fabrication/parts/D048_Converter_carrier.step) · [D049 rear post](../fabrication/parts/D049_ACM_column20.step) · [Supply list](../sourcing/buy.csv)

![Converter stack with the fan tray and leads removed](../renders/power.png)

## Why the carrier changed

The earlier two rectangular board envelopes sat at Z46 on the aluminium deck. Their actual underside components would occupy the same space as the deck. The dedicated motor regulator was also missing. The new D048 base is 36 × 81 × 3 mm with six integral 4 mm bosses. Its underside is at Z46 and the three PCBs begin at Z53. All three pin rows face +X. The left, middle and right stations in the render correspond to Y −22.5, 0 and +22.5.

| Station | Supplier dimensions | Geometry and mass |
|---|---|---|
| B21 × 2, independent 5 V | [Drawing](https://www.pololu.com/file/0J1436/d24v50f5-step-down-voltage-regulator-dimensions.pdf) · [STEP](https://www.pololu.com/file/0J1437/d24v50f5-step-down-voltage-regulator.step) · [Drill DXF](https://www.pololu.com/file/0J1026/reg15d01-drill.dxf) | [Pololu 2851](https://www.pololu.com/product/2851/specs), 17.78 × 20.32 mm, 3.0 g each. Gap under lowest component 2.9 mm. |
| B56 × 1, 3.3 V drive | [Drawing](https://www.pololu.com/file/0J1414/d24v25fx-step-down-voltage-regulator.pdf) · [STEP](https://www.pololu.com/file/0J1415/d24v25fx-step-down-voltage-regulator.step) · [Drill DXF](https://www.pololu.com/file/0J958/reg15a02-drill.dxf) | [Pololu 2849](https://www.pololu.com/product/2849/specs), 17.78 × 17.78 mm, 2.6 g. Gap under lowest component 2.8 mm. |

[Measured package boxes](../sourcing/converter-shapes.csv) are relative to the top-view lower left corner with board thickness 1.5748 mm. Negative heights are projections below the laminate. Reproduction requires two original STEP files saved as `.cache/0J1437.step` and `.cache/0J1415.step` in the lab root. Run `python converters.py` in the project environment. It verifies both SHA-256 digests, extracts both board faces and compares the two mounting holes, five terminal holes and two vias per product with the assembled template. The [witness record](../results/converter-witness.json) checks nominal solid intersections of each supplier body with the carrier and both screw heads at the laminate plane. The assembly includes a 0.014 mm cosmetic land on top. In the full model the B36 terminals limit overhead clearance to 6.0312 mm below the Z69 tray. Component shapes are reconstructed from package bounds. Neither the render nor the clearance model verifies internal circuits, capacitor polarity or winding counts.

## Machining and mechanical screen

Use the [six-hole coordinates](../exports/converter-fasteners.csv) for D048. B59 is an [Aspen ME242-016035X5](https://www.aspenfasteners.com/content/2D_PDF/product65/ME242-016035X5.PDF), 3 mm diameter head, 1.5 mm hex and 0.70 mm socket depth. The nominal M1.6 × 0.35 thread engages 3.4112 mm with 1.1388 mm tip margin. The supplier board targets a #2-56 fastener. This alternate metric screw gives 0.2922 mm nominal radial space through the 2.1844 mm bore. Combining ±0.10 mm board and ±0.03 mm carrier location per axis gives a 0.184 mm worst radial offset before diameter tolerances. Check bearing area and electrical clearance at both limits. The modeled thread relief is illustrative. Inspect actual thread engagement, tightening limits, pull-out and warm creep on samples.

B58 is [MISUMI SCB3-10](https://sg.misumi-ec.com/vona2/detail/110300239250/?HissuCode=SCB3-10). Each passes upward through 6 mm of bridge plus carrier into a 20 mm D049. Two 23 mm front posts remain D028. This holds the cooling tray at the same elevation. Confirm first-article flatness and thermal distortion, especially near the unsupported edge.

The [plate solver](../fea.py) uses 3.8 GPa flexural modulus and 1.30 g/cm³ for [Victrex 450G](https://www.victrex.com/en/downloads/datasheets/victrex-peek-450g) at room temperature. Poisson ratio 0.38 is assumed. It distributes 11.54 g of carrier mass and applies the three catalog masses plus 2 g of hardware allowance per station at the screw axes. The 4 g load acts away from the bridge. Only transverse displacement in two 3 mm radius post footprints is restrained. The model includes the two post bores. It smears the boss mass and omits local stiffness, thread contact, fillets, clamp preload, thermal expansion and detailed cable loads.

| Q4 pitch, mm | Peak deflection, µm | Peak bending stress, MPa |
|---:|---:|---:|
| 1.50 | 39.58 | 0.725 |
| 0.75 | 25.88 | 0.480 |
| 0.50 | 24.57 | 0.470 |
| 0.375 | 24.21 | 0.464 |
| 0.30 | 23.78 | 0.482 |

[Full mesh study](../results/fea.json) under `carrier.cases`. The discretized support footprint makes local stress sensitive to mesh placement. The final deflection changed by 1.8% from the preceding mesh. Neither value is an allowable load.

## Wiring and measured routes

[Power pads](power-pins.csv) · [Cut list](cut-list.csv) · [Wire clearance](../results/wire-fit.json) · [Electrical assumptions](motor-supply.md)

Use B36 [PBC22SAAN](https://www.digikey.com/en/products/detail/sullins-connector-solutions/PBC22SAAN/859643) as two permit lengths of six and four plus three four-position strips. On the [2849](https://www.pololu.com/product/2849) and [2851](https://www.pololu.com/product/2851), keep EN open and verify VIN, both grounds and VOUT against the actual labels. Check header solderability, strain relief, contact rating, plating and hole fit on coupons. The 0.64 mm assumed square pin has a 0.905 mm diagonal in a nominal 1.016 mm hole. Do not use the logic rail as the motor source. EN cannot provide independent isolation.

[Alpha Wire 3051](https://www.alphawire.com/products/wire/hook-up-wire/premium/3051?popup=pdf) lists nominal 16.2 Ω per 1000 ft at 20 °C and 10 diameters minimum bend. A maximum 0.064 in jacket gives 16.256 mm required radius. The twelve leads use cubic curves after the 3.5 mm stripped end. [Computed minimum radius](../results/cassette.json) is 18.11 mm. For each segment the upper curvature bound is six times transverse rise divided by run squared. Nominal wire-to-wire sampled clearance reaches only 0.25 mm. The original logic path struck J2 and the revised jacket clears it by 0.49 mm. This static check covers these twelve polylines against neutral rigid CAD. It excludes other looms, strain relief, solder fillets and motion. The stripped ends intentionally meet their posts.

The inputs terminate at a harness break near X −51. The longer motor and servo runs stop at the front split near X +51. Connector dressing, branch lengths, switch placement and remaining harness routes need a physical mock-up. The other bundle paths are illustrative. The installed drive case uses two full 170 mm cuts, giving 18.07 mΩ at 20 °C. With an assumed copper coefficient 0.00393/K this rises to 22.33 mΩ at 80 °C. Another 20 mΩ represents terminations and branches. This totals **42.33 mΩ**, slightly over the 42 mΩ wiring target. The revised [trim schedule](motor-trim.csv) limits each finished lead to 160 mm, leaving 18.24 mm per wire beyond the computed path. This reduces the estimate to 41.02 mΩ. Keep the full 170 mm cut resistance in both simulated cohorts for a higher-loss sensitivity case. Measure the assembled loop using four-wire sensing before acceptance. If dressing requires more length, redesign the routing and measure again. The added resistance is in series with the earlier 32–60 mΩ converter model, with hot FET values. The separate ngspice and long-duration studies retain their original circuits.

## Catch and release

[Paired attempts](../results/opening.csv) · [Specimen 127034 trace](../results/opening-trace.csv) · [New cohort](../results/motor-wide.csv) · [Firmware controller](../src/control.h)

The [first wired trial](../results/motor-installed.json) included ten failures where a tilting token rested across the ledges. On 127034 the center stopped 14.62 mm below the initial grip. The 3.3 V firmware build now adds one 240 ms opening sequence after a grip reaches 80%, the drive command is neutral with low commanded wheel output, and the requested grip is zero as the ramp crosses 25%. Offset ramps by 7 µs per 10 ms tick up to 56 µs extra, holds, then returns. Drive, a new grip request, a brake or a trip cancels it. A neutral boot does not trigger a sweep. The control uses commanded output as a rest estimate. Actual wheel speed and travel limits require measurement.

[Paired checks](../results/opening.json) on the same 320 specimens improved release from 310 to 320 with no previous success lost. Peak observed opening was 7.94° and peak simulated joint speed 216.5°/s. The mirrored [49-pose sweep](../results/service.json) covers −10° to +13°. Actual servo dynamics, static friction, contact shape, latency and PWM calibration are unknown. Use a guarded catcher and measure available travel before considering loaded tests.

The independent [159000–159319 run](../results/motor-wide.json) fixed the control profile before drawing specimens. It passed 299/320 first-pair and 317/320 allowing one spare at fitting, with one-sided 95% exact lower bounds of 90.69% and 97.59% for the modeled gates. Fit masks cover the chassis drilling model and washer selection. The mission and stationary release start independently. No component lot, full harness, machining tolerance stack or physical safety acceptance is implied by these rates. All earlier failures remain in the records.

To rerun in the project environment use `python regulated.py --installed`, `python release_check.py`, then `python regulated.py --wide`. Test the same jam live by choosing **3.3 V · fitted → Original release**, then **Reset → Wide release**. The fan tray and harness are hidden in the studio power close-up to expose mounting details.
