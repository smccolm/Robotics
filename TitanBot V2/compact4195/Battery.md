# Compact 4195 · Y22 protected battery and slide bay

[Open Battery](http://127.0.0.1:8790/#view-battery) · [Install and remove, 1080p](Y22.mp4) · [26-solid bay STEP](Y22.step) · [Purchase list](studio/buy.csv) · [Make list](studio/make.csv)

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

## Installation

Use a service stand. Restrain the chassis and index the wheels as shown. Support the module, connector bodies and loose hardware throughout. The camera isolates the bay, omitting the operator, fixtures and surrounding chassis. The collision study includes those chassis parts.

1. With MAIN off, inspect insulation and verify polarity. Pre-fit the side and crown pads to the guides and the end pads to the fixed stop and keeper. Place the sealed battery on Y11 with its corner outlet toward the bay opening. The service label in the preview is a project identifier.
2. Slide the supported skid 115 mm into the guides. Guide the loose XT30-F above the pack and keep the harness half clear. Fit the padded keeper. Insert each pin from below and seat its E-ring fully in the groove. Check both rings and retention before mating.
3. Hold the two connector bodies with insulated service grips. Move the harness half through its 10 mm stroke. Verify seating, strain relief, free wheel rotation and absence of trapped leads. For removal isolate first, separate the housings, release rings and pins, withdraw the keeper and support the skid as it comes out. Never pull on the leads. Prove grip access and the service tool on a dummy pack before live use.

The [CAD model](battery_cad.py) uses the supplier's **maximum 72 × 58 × 21 mm** envelope. Y13 is 0.50 × 54 × 20 mm, Y14 is 48 × 1.50 × 19 mm and Y16 is 3 × 54 × 2.50 mm including backing. Nominal free gaps at maximum size are 0.50 mm per side, 0.30 mm at the crown and 0.25 / 0.50 mm at the ends. Gauge each delivered lot and select padding to prevent rattle and chafe without loading cells or the protection circuit. Inspect retention under vibration and shock. End-stop fastening, pins, clip retention and pack support under impact require physical proof.

The lead corner follows the product photographs. Exit datums, 1.8 mm jacket diameter, R8 bends, edge radii and connector envelopes are fit assumptions. The two modeled free spans are 44.03 and 49.03 mm. Include terminations and strain relief in a physical routing trial before the shop trims either stock lead. Electrical losses conservatively include all 80 mm of each supplied lead at elevated copper temperature, the separate 20 AWG harness, contacts, fuse, switch, monitor, board and conversion losses.

## What the sweeps establish

The [battery sequence](studio/battery-service.json) uses the same 10 mm coupling stroke and flexible centerlines as the [chassis service sweep](Motion.md). The nine operations are reversible. The 788 poses include jacket checks at up to 0.5 mm travel between samples, plus swept rigid triangles. At the indexed wheel position the projected skid-to-wheel gap is **0.900 mm**. Both flexible leads clear the 7 mm bend screen at 7.265 and 7.817 mm minimum. Maximum centerline length drift is under 0.002 mm. The general chassis study still flags 15 unrelated leads for bend review.

The rigid baseline identifies two intentional interferences at the retaining rings. A separate [mesh calculation](battery_service.py) opens each 1.70 mm throat over its 2 mm groove with 0.215 mm maximum movement per arm. It samples pin clearance every 0.01 mm through the snap and finds 0.018 mm minimum nominal radial clearance. The animation uses that motion. It does not predict spring forces, plastic deformation, fatigue, tolerance, hand access or tool interference. No other moving solid crossing or jacket overlap was flagged.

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

Use the [studio rebuild order](Studio.md). After the geometry, service, vehicle and DC outputs, regenerate the STEP, battery study and installation sweep with the three battery modules. Run the battery browser check and film generator against the rebuilt preview with Playwright, Chromium and FFmpeg, then reseal the release. The film captures the same Three.js timeline as the slider. The release server pins asset hashes, so restart it after resealing.

```sh
python -m compact4195.battery_cad
python -m compact4195.battery
python -m compact4195.battery_service
node bench/battery.cjs
node bench/battery_movie.cjs
python -m compact4195.viewer_release
python -m unittest compact4195.test_battery
```
