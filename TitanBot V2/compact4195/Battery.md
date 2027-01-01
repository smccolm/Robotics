# Compact 4195 · Y22 protected battery and underside service hatch

[Open Battery](http://127.0.0.1:8790/#view-battery) · [Install and remove, 1080p](Y22.mp4) · [40-solid bay STEP](Y22.step) · [Purchase list](studio/buy.csv) · [Make list](studio/make.csv)

Reviewed 2027-01-01. Prototype design, pending physical fit, electrical and charger qualification. The module is purchased sealed. There is no cell assembly, welding, separate protection board or internal cutaway for the user to reproduce.

## Procurement decision

Select Liion Wholesale **3s1pmj1**. Of the documented protected packs compared, this had the lowest listed pack price and cleared a 2× continuous-current screen against the 4.5 A controller threshold. US dollars at quantity one, before freight, taxes, brokerage and termination labor. Availability and delivered cost to Canada need a checkout quote. See [seller policies](https://liionwholesale.com/pages/store-policies).

| Protected option | List price | Continuous rating | Decision |
| --- | ---: | ---: | --- |
| [Liion Wholesale 3s1pmj1](https://liionwholesale.com/products/3s1p-3-7v-3500mah-18650-battery-with-wires-and-connector-lg-mj1-cell-inside) | $26.99 | 10 A | LG MJ1, 3.50 Ah typical, 3.35 Ah minimum. Supplier lists overcharge, overdischarge, overcurrent and temperature protection. Two 80 mm 22 AWG leads. |
| [Tenergy 3S offerings](https://power.tenergy.com/battery-packs/li-ion-packs/11-1v/) | $29.49 / $51.99 / $72.99 | 4 / 5 / 9 A | The 4 A version falls short in the stress cases. 31013 leaves little reserve at 5 A. The 9 A MJ1 option costs more. |
| [BatterySpace CU-JAS432P28A-V2](https://www.batteryspace.com/Li-Ion-18650-Battery-10.8V-2.8Ah-30.24Wh-7.3A-rate-3S/S-INR-18650-P28A.aspx) | from $62.50 | 7.3 A | 2.8 Ah, 73 × 56 × 20 mm, factory connector. [3S chargers](https://www.batteryspace.com/smartchargersfor111v3cellsli-ionpack.aspx) from $34.65. |

Y50 is [GlobTek GTM91128LI3C1000T00](https://www.globtek.com/_0/GTM91128LI3C1000T00/o), a [3-cell charger](https://www.globtek.com/datasheets/GTM91128_Smart_Battery_Chargers.pdf) with 12.6 V and 1 A output. The [DigiKey listing](https://www.digikey.com/en/products/detail/globtek-inc/GTM91128LI3C1000T00/9837769) was $46.63. The pack and charger subtotal is **$73.62**. Allow $5.37 for the [Qualtek 223021-01](https://www.digikey.com/en/products/detail/qualtek/223021-01/1164220) C7 mains lead and $10.25 for the [Tensility 10-03136](https://www.digikey.com/en/products/detail/tensility/10-03136/9761060) jack pigtail. That brings the priced subtotal to **$89.24** before the XT30 hardware, insulation and shop work. These charging accessories can be shared between spare packs.

The [$24 PowerStream PST-P2012-L3](https://www.powerstream.com/li-chargers-3-cell-wallmount.htm) lists both 12.6 V CV and a contradictory 16.6 V finish condition. Exclude it pending written clarification. [Tenergy's 2 A unit](https://power.tenergy.com/tenergy-11-1v-3s-li-ion-lipo-battery-pack-smart-charger-output-12-6v-2a/) exceeds the selected pack's published 1.675 A standard charge current.

**Charging hold.** Nominal electrical match only. Confirm the charger's complete CV tolerance, termination and restart behavior with the pack supplier and verify the Canadian approval marks, tip polarity and finished harness before use. The charger uses a single-use locking tip. Specify 5.5 × 2.1 mm, a short insulated Y51 adapter terminated in Y52 XT30U-M and a recessed B39 XT30U-F on the battery. Have a qualified battery shop terminate and test the leads. The two-wire pack exposes no temperature sense or balance port. Cell balancing is unverified. Never rely on the protection trip for normal termination. Remove the pack to charge away from the robot. Follow the manufacturer's instructions and [Health Canada guidance](https://www.canada.ca/en/health-canada/services/household-products/battery-safety/lithium-ion.html).

## Fabrication and first assembly

The service opening goes through the [Y01 keel](cad/Y01.step). Route the [85 × 77 mm Y11 hatch](cad/Y11.step) from the same 3 mm G10 sheet. The [underside view](studio/renders/hatchY11.png) shows two mounting holes along each side. Centers are at X = +/-36 and Y = +/-22 mm relative to the bay center. The four smaller screw heads visible through the 5.2 mm reliefs at X = +/-36.8 and Y = +/-5.75 stay in the chassis. The keel profile and hole pattern are unchanged. Round and seal the cut edges. The hatch sits below the keel. The underside screw heads reach 6 mm below the keel, leaving about 8.8 mm to level ground at the nominal wheel radius. Verify loaded ride height and obstacle clearance on the actual chassis.

Print one [Y12 gate frame](cad/Y12.stl) in tough resin using millimetres. [STEP source](cad/Y12.step). Two end gates, return webs, side guides and mounting lugs share one print. The checked STL has 45,592 triangles with two oppositely oriented incident faces at every edge. Support the outer faces, keep the nut seats clear, wash through the relief holes and gauge the part after curing. Check the full print for flatness. The padded frame measures 82.5 by 92.5 by 26.7 mm before installation.

1. Trial-fit a nut in a pocket before committing to the frame. The [DIN 985 reference envelope](https://www.hardwarespecialty.com/Product/910683) is 5.5 mm across flats and 4 mm high. Confirm the purchased lot. Each hex seat is 5.8 mm across flats by 4.2 mm deep, with a 3.9 mm through relief. The locknut bears against the G10. The print restrains rotation.
2. Leave the printed pockets and screw clearances unthreaded. Fit Y13 side pads (0.5 by 54 by 20), Y14 end pads (46 by 1.5 by 12) and Y16 crown pads (3 by 49 by 2.5). Center each crown strip along Y from -24.5 to +24.5 under its guide lip. This leaves 0.75 mm to each return along Y and removes the corner interference of the longer strips. All dimensions include backing in mm. Bond the 53 by 70 by 4.2 mm Y15 cushion centrally to Y11.
3. Select **Gate build** in the studio. Support the frame upside down. Fit the crown strips, then seat four side and four end Y17 nuts nylon collar first. Lay the bare keel onto the frame and fasten the four existing Y06 M3 by 8 screws into the end nuts at X = +/-18 and Y = +/-42.05 mm. Each screw extends 1 mm beyond the nut. The keel traps the nuts. Leave the frame in place during battery service.

The 2027-01-01 Canadian hardware check found [M3NUTNYLOC10](https://ca.robotshop.com/products/3d-printing-canada-usa-3d-printing-canada-stainless-steel-metric-thread-nyloc-hex-nuts-m3-10-pack) and [M3X12SHCS10](https://ca.robotshop.com/products/3d-printing-canada-usa-stainless-steel-metric-thread-socket-head-cap-screw-m3-12-mm-10-pack) at C$0.95 per ten. Buy one pack of each for C$1.90 before tax and shipping. Eight nuts and four long screws consume C$1.14. This excludes the four reused short screws, resin, pads, G10 and machining. Test the nylon locking torque on a cured pocket coupon. Inspect for cracking or rounding and replace worn locknuts. Verify retention under vibration and shock before use.

## Battery service

Restrain the chassis upright on a stand with at least 115 mm clear below the keel for the modeled path. Leave the central opening and withdrawal side clear. Allow additional workspace for hands and tools. Prove the path with a dummy pack first. The animation assumes an operator supports the hatch, pack and loose parts. Its staged screws are held off to the sides.

1. With MAIN off, inspect the insulation and verify polarity. Center the sealed MJ1 on the padded hatch with its lead exit toward negative X and negative Y as shown. Hold the loose XT30-F above the pack and park the harness half clear.
2. Bring the supported hatch 112 mm horizontally below the wheels. Lift vertically 90 mm so the pack enters the 59.6 by 74.2 mm keel opening and the hatch seats against the underside. Keep the wires within the opening. Start all four side-mounted Y18 M3 by 12 socket screws by hand from below, then tighten evenly in a diagonal sequence. Each passes through 6 mm of G10 with nominally 2 mm beyond the locknut. Verify no trapped leads and free wheel rotation.
3. Grip both XT30 bodies and mate the harness half through its 10 mm stroke. For removal isolate first, separate the housings, support the hatch, undo the screws, lower fully, then slide out beneath the wheels. Never pull on the leads.

The [CAD model](battery_cad.py) uses the supplier's **maximum 72 by 58 by 21 mm** envelope with assumed corner radii. The centered opening gives 0.80 and 1.10 mm clearance per edge along X and Y. Inside the bay, the pads leave 0.50 mm per side, 0.25 mm per end and 0.30 mm at the crown. Gauge each lot and adjust padding to prevent rattle and chafe without squeezing the cells or protection circuit.

The lead corner follows the product photographs. Exit datums, 1.8 mm jacket diameter, R8 bends, edge radii and connector envelopes are fit assumptions. The two modeled free spans are 44.03 and 49.03 mm. Include terminations and strain relief in a physical routing trial before the shop trims either stock lead. Electrical losses conservatively include all 80 mm of each supplied lead at elevated copper temperature, the separate 20 AWG harness, contacts, fuse, switch, monitor, board and conversion losses.

## What the sweeps establish

The old lateral path offered just 1.4 mm per side between nominal 30 mm radius wheels at X = +/-60.4 mm with a 58 mm pack. The new path keeps the pack between the wheel faces until it clears the treads underneath. No wheel indexing or removal is required.

| Conservative wheel gap in mm | FL | FR | RL | RR |
| --- | ---: | ---: | ---: | ---: |
| Pack, leads and plug | 10.521 | 10.527 | 10.521 | 10.527 |
| Hatch and cushion | 7.671 | 7.672 | 7.672 | 7.671 |
| Captive gates | 4.727 | 4.727 | 4.727 | 4.727 |
| Hatch screws | 21.419 | 21.419 | 21.419 | 21.419 |

The [calculation](battery_service.py) checks 50 removable solids per corner against a 30.01 mm swept cylinder extending outward from 46.17 mm off center. For each movement it bounds every triangle over the complete translation and uses the full outside diameter for rotating screws. The bounds cover every wheel angle, both directions and the entire travel. The fixed motor and drive hardware remain in the chassis collision scan. The 3 mm criterion applies to wheel clearance. Guide and cushion fits are listed separately above.

The [battery sequence](studio/battery-service.json) shares nine reversible operations with the [chassis service sweep](Motion.md). The checker found no moving solid crossing or cable overlap across 862 poses. Rigid triangles sweep continuously. Flexible jackets are sampled at up to 0.5 mm travel. BAT1 and BAT2 bend radii reach 7.265 and 7.817 mm against a 7 mm target. The 0.141 mm BAT1 gap at its own XT30 collar needs inspection. Maximum centerline length drift stays under 0.002 mm. Fifteen other leads miss provisional bend targets somewhere in full chassis service.

The five-stage gate fixture sweep found no crossings. A separate volume check on the exported STEP covered 779 pairs with no overlap above 0.0001 cubic mm. The only excluded pair is the mated XT30 solid pilot gauge and its shell. [Regression tests](test_battery.py) verify the nuts fit, cannot escape either face and cannot turn past 30 degrees. The screw animations use 0.5 mm lead per turn, with cylindrical thread envelopes in the rigid analysis. Fixture support, grip access, off-axis moves, manufacturing error, screw preload, resin creep, local keel flex and impact strength require physical checks. The course and wheel drop study retain their existing mass assumptions.

## Local rigidity comparison

[Plate model](hatch_fea.py) and [mesh results](studio/hatch.json), reviewed 2027-01-01. For both cases the model uses the same central 110 mm length of Y01, the same 3 mm stock and a 10 N load distributed over the 53 by 70 mm cushion. The separate torsion case imposes opposite slopes across the two end sections.

| Calculated result | End-fastened reference | Side-fastened Y11 |
| --- | ---: | ---: |
| Hatch plate mass | 26.87 g | 32.49 g |
| Peak deflection under cushion | 0.383 mm | 0.144 mm |
| Local torsional stiffness | 43.76 N m/rad | 48.19 N m/rad |

Moving the attachments onto the two long rails reduces modeled peak displacement by 62.45% and increases local torsional stiffness by 10.13%. Plate mass excludes hardware, including four additional nuts. A Gmsh mesh of each STEP face drives triangular Morley plate elements in scikit-fem. Only mean transverse displacement is tied across each matching pair of holes. The ends of the keel segment can rotate. The final two of three mesh levels differ by less than 0.1% on both coupled metrics.

The model uses [GSF Plastics sheet data](https://www.gsfplastics.com/pdfs/TYPICAL%20PROPERTIES%20of%20GLASS%20LAMINATES%20G10%20FRAC%20BALLS.pdf#page=1) for typical G10 density of 1.80 g/cm3 and crosswise flexural modulus of 2,400 ksi, with an assumed Poisson ratio of 0.25. This isotropic estimate omits weave direction, printed frame stiffness, clamp friction, preload, contact between plates and other chassis structure. Use a dummy pack and a dial indicator to compare the loaded and unloaded centers before relying on these estimates. The model does not qualify the whole chassis for an impact.

## Power and operating limits

[10 ms traces](studio/battery-traces.csv) · [Design cases](studio/battery-duty.csv) · [Stress cases](studio/battery-screen.csv) · [Sag](studio/battery-sag.csv)

| Repeated use | Mean | Peak | Hours from full, estimate |
| --- | ---: | ---: | ---: |
| Idle | 4.40 W | 4.40 W | 7.93 |
| Idle and blower | 5.58 W | 5.58 W | 6.21 |
| Drive course | 8.02 W | 10.42 W | 4.18 |
| Gripper cycle | 9.33 W | 14.48 W | 3.49 |
| Driving and gripping | 10.47 W | 16.44 W | 3.07 |

The [load model](battery.py) reports simultaneous terminal volts × pack amps. It integrates a repeated load with 3.35 Ah, a generic 3S open-circuit curve and modeled cutoff. Drive starts at 84% charge. Mixed use superposes the jaw cycle on the recorded traction demand. Real capacity, cold behavior, ageing, motor constants and auxiliary currents need measurement.

[Control](firmware/dual.h) scales the four requested duties together. Each wheel stays within 82% and average absolute duty stays within 60%, tapering to 50% and 40% as the bus falls or current rises. A universal 60% wheel cap caused 27.67 mm tracking error. The shared limit achieved 9.82 mm on the same path against 15 mm allowed. The duty budget is feed-forward. It cannot clamp inrush, regen, stalls or single-motor current. Existing trips and bench inhibit remain in force.

- **Design peak** is 41.56 W at 3.767 A, with 10.37 V at the monitor. All 1,008 design combinations passed the modeled guard. The 1.5 A VM input screen uses 60% of a 2.5 A aggregate stalled-current allowance, plus 3 A of servos and 1.64 A logic. Only admit the high-demand test at resting voltage ≥11.6 V for measured pack resistance ≤150 mΩ or ≥11.8 V for ≤200 mΩ. These are qualification conditions. The firmware senses loaded bus voltage and current and cannot infer those resting conditions.
- **Forced overload** at 2.4 A VM reached 48.00 W and 4.387 A in an accepted 300 ms screen. The 10 A pack has over 2× reserve even here. The 4.5 A controller leaves very little. Of 360 grouped stress cases, 174 armed, 182 tripped on supply and 4 on current. The 49.60 W rejected request is unavailable.
- The resistance sweep covers 100–250 mΩ. These values are sensitivities, not vendor guarantees. Obtain four-wire pulse data at the intended temperatures and states of charge, check each rail and measure the peak with a scope before commissioning. The DC screen omits switching spikes and individual cell imbalance. The nominal 37.8 Wh rating does not all reach the loads.

## Reproduction

Use the [studio rebuild order](Studio.md). After the geometry, service, vehicle and DC outputs, regenerate the demand, motion and stiffness studies using the current geometry. Run the battery browser check and film generator against the rebuilt preview with Playwright, Chromium and FFmpeg, then reseal the release. The film captures the same Three.js timeline as the slider. The release server pins asset hashes, so restart it after resealing.

```sh
python -m compact4195.hatch_fea
python -m compact4195.battery
python -m compact4195.battery_service
node bench/battery.cjs
node bench/battery_movie.cjs
python -m compact4195.viewer_release
python -m unittest compact4195.test_battery
```
