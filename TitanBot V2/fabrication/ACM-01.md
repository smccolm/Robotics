# ACM-01 • cooling, radio and slide

**29 December 2026 · mechanical proposal for [TitanBot issue 1](https://github.com/TrueNorthMech/TitanBot/issues/1).** No measured specimen, thermal qualification or supplier release. Dimensions are in mm.

[Editable FreeCAD assembly](ACM-01.FCStd) · [Full STEP](../exports/Titan-V2.step) · [A3 drawing](acm.svg) · [Drilling coordinates](acm-bores.csv) · [Fastener stacks](../exports/acm-fasteners.csv) · [Purchase lines](../sourcing/buy.csv) · [Inspection record](../sourcing/inspection.csv)

![ACM-01 at the rear of TitanBot, looking into the port outlet](../renders/cooling.png)

## Geometry and production

Use the four positive-quantity parts below. Request a [PA12 SLS or MJF manufacturing review](https://www.pcbway.com/rapid-prototyping/3d-printing/). Check slide allowance, surface finish, warp, powder removal and dye compatibility before ordering a second set. Shop files have local origins. The FreeCAD model, hole coordinates and full assembly share a common datum at the lower frame centre. +X faces the jaws, +Y points to port and +Z is up.

| Part | STEP and print mesh | Installation and inspection |
|---|---|---|
| D027 | [Tray](parts/D027_ACM_plate.step) · [STL](parts/D027_ACM_plate.stl) | 77 × 100.25 overall, 3 base, 2 tongue, 7 overall height. Print once with integral guides. D030 and D031 are zero-quantity inspection references for their two profiles. Fit the four post bores first. |
| D029 | [Diffuser](parts/D029_Outlet_loft.step) · [STL](parts/D029_Outlet_loft.stl) | 43 × 16 base, 2.6 thick. Ruled 16 long transition between 17.8 × 13.6 and 23 × 14.5 openings. Nominal profile offset 1.5 on each side. Match to the actual fan before machining the two flange holes. |
| D032 | [Slide](parts/D032_HM10_cassette.step) · [STL](parts/D032_HM10_cassette.stl) | 32 × 25 × 2 floor. Four 1.6 high end stops leave 27.5 between faces. Seat the bare module between them. The 25.6 clear guide width allows 0.3 on each side and 2.5 under each return leaves 0.5 above the slide. |
| D050 | [Keeper](parts/D050_BLE_keeper.step) · [STL](parts/D050_BLE_keeper.stl) | 6 × 22 × 4.2 bridge with a 13.8 × 2.55 opening. Retains the nominal 13 × 2.2 module with 0.4 side and 0.35 top play. The bridge should seat on D032 without pressing components or antenna. |

The [HM-10 drawing on p. 4](https://people.ece.cornell.edu/land/courses/ece4760/PIC32/uart/HM10/DSD%20TECH%20HM-10%20datasheet.pdf) gives 26.9 × 13. Treat the 2.2 height and pad artwork as provisional for [e-Gizmo 580012548](https://e-gizmo.net/gizmoshop/index.php?page=11&product_id=1199&route=product%2Fproduct). Reject a breakout board or variant that fouls the keeper. Place the printed antenna toward −X. Route 3.3 V, ground and UART through the open +X end, maintain the 15 mm harness bend and check solder and RF clearance. The RF coax serves the ESP32-S3 separately.

The [Same Sky sheet](https://www.sameskydevices.com/product/resource/cbm-50bf.pdf) dated 09/12/2024, pp. 1–6, gives the [B20 model](https://www.digikey.com/en/products/detail/same-sky-formerly-cui-devices/CBM-5015BF-045-348-20/19524664), envelope 51.6 × 51.2 × 15 and discharge 16.8 ±0.5 × 12.8 ±0.5. The simulated inlet is down at (−84, 15.75, 72), discharge toward +Y. Mirroring the underside view and rotating it puts the two Ø4.5 ±0.2 holes at offsets (−23.1, −20.7) and (+20.3, +18.1). The previous nominal symmetric pattern was unsuitable. The inlet Ø33, inside scroll, 40 blades, hub, case details and label are reconstructed. The supplier's own solid and a sample remain unavailable. Check the Ø34 tray opening against the actual rotor, label orientation, case protrusions and cable exit.

### Assembly and service

1. Work on the loose tray with all energy sources isolated. Deburr the Ø5.2 ear holes and Ø3.8 post holes. Verify fit and bearing area at both ends. Position the discharge face at Y40.95 and throat at Y41.75. Check the full rectangular overlap with a gauge. The 0.8 gap is intentional. Both lip interference and leakage are possible under tolerance.
2. Use two [B60 M4 × 0.7 × 25 PH2](https://www.aspenfasteners.com/content/2D_PDF/product67/ME298-407X25.PDF) and [B61 7 AF nuts](https://www.aspenfasteners.com/content/2D_PDF/product93/ME180-407.PDF) on the fan. The 18 grip and 3.2 nut leave 3.8 nominal projection. Confirm these candidate ISO heads fit the JIS B1111 seats specified on p. 5. No torque has been qualified for the PBT case or printed tray.
3. Secure the diffuser with two B06 M3 × 0.5 × 8 and [B62 nuts](https://www.aspenfasteners.com/m3-0-5-din-934-iso-4032-metric-hex-finished-nuts-class-8-steel-yellow-zinc-plated/). Grip 4.6, nut 2.4, protrusion 1.0. Check shaft alignment and dust removal through the duct.
4. Slide D032 into D027 from +X. Seat B13. Align the two Ø2.5 holes in the keeper, slide and tray at X−81, Y−36.1 and −17.9. Fit [B63 M2 × 0.4 × 12](https://www.aspenfasteners.com/content/2D_PDF/product66/ME242-204X12.PDF) with [B64 nuts](https://www.aspenfasteners.com/content/2D_PDF/product37/ME181-204.PDF). Grip 9.2, nut 1.6, protrusion 1.2. Inspect for contact with leads. For removal take off the tray, disconnect the loom, remove the bridge and slide 34 toward +X. [Service sweep](../results/service.json) checks the rigid path with the post screws and keeper removed. Check vibration, tool approach and creep physically.
5. Fit the panel connector and route the feed as below. Verify clearance to the three converter modules, all exposed terminals and the 12 power leads before seating D027. Fit the four post screws. Check rotor freedom by inspection with power isolated.

### Radio feed

[Adafruit 852](https://www.adafruit.com/product/852) specifies RG178. Its [C933 drawing](https://cdn-shop.adafruit.com/product-files/852/C933%20datasheet.jpg) dimensions the panel end at 13 overall, 11 from shoulder, ¼–36 UNS, with the 150 length to the far side of a Ø2.69 plug. The model therefore allocates 148.655 to the plug centre. The former symbolic path entered on the antenna side. [antenna.py](../antenna.py) now approaches the underside at (−119, −6, 67), with a 6.1 straight tail. The thread and nut have matched helix phase. The connector flat, 8 AF hex, washer, contact geometry, antenna socket and strain relief need inspection.

The [HUBER+SUHNER RG178 proxy](https://www.hubersuhner.com/en/shop/product/cables/coaxial-cables/flexible/22510043/rg178-50-ohm-3-ghz-200-c-1-8-mm-fep-jacket) specifies a 1.8 ±0.1 jacket, static radius ≥10, repeated ≥18 and dynamic ≥27. The static path uses 10.4 radius circular fillets. The sampled centreline and 0.95 jacket radius leave 0.70 minimum to the screened parts. The feed is fixed in use. Do not flex it through the service stroke. Verify the actual B12 cable limits and length before fitting. [Wire check](../results/wire-fit.json) covers rigid parts, converter tails, factory jackets and representative bundle paths. Connector mating regions, solder, sleeves, clips and thermal movement still need a physical gauge. Signal loss, coupling to the converters and antenna detuning need separate radio tests.

## Performance and limits

The [curve points](../sourcing/cbm-curve.csv) were read from the 045-348 graph on p. 3. Marker positions have limited accuracy. The steep region near 1.8 CFM is interpolated between markers. [AMCA's fan curve guidance](https://www.amca.org/educate/articles-and-Technical-papers/amca-inmotion-articles/straightening-out-fan-curves.html) explains the intersection with quadratic system resistance. The [solver](../airflow.py) uses 9.80665 Pa per mm water and 0.00047194745 m³/s per CFM. It retains the two rated endpoints, 2.85 CFM at zero pressure and about 112 Pa at zero flow. Neither describes the assembled duct.

- Model inlet loss as ½ρK(Q/A)², K = 2.6 through the remaining annular eye area, ρ = 1.16 kg/m³. Use a 0.55 collector loss coefficient plus two abrupt expansion estimates (1 − upstream area / downstream area)² referenced to the respective upstream speeds. Assume no static regain. Omit an additional exit velocity penalty on the static curve.
- Split outlet flow by two parallel effective areas, throat area divided by √K and gap × perimeter × 0.62. This approximates leakage and assumes leaked air does no useful cooling. It cannot predict separation or recirculation. Pressure scales with speed squared and flow with speed in the sensitivity run.
- For 12,000 [sampled cases](../results/cooling.json) vary the gap by independent ±0.5 and ±0.2 offsets, speed ±15%, inlet K from 1–6, collector K from 0.35–1.1 and gap coefficient 0.45–0.8, all uniform. The 5th, median and 95th percentiles are 1.75, 2.10 and 2.48 CFM. The separate ear comparison uses ±0.3 and ±0.2 per axis, 4.3–4.7 fan bores, tray drilling ±0.08 and a Ø4 screw at fixed fan registration with each screw free to float. Ø4.5 passed 10,919/12,000 and Ø5.2 passed 12,000. Unobserved process bias can invalidate these results.
- A straight collector delivered 2.218 CFM versus 2.194 for the loft. The larger exit reduces mean discharge speed from about 4.32 to 3.10 m/s in this model. Its benefit is outlet direction and velocity. Check noise and delivered flow on both geometries. A zero gap predicts 2.392 CFM and a 2 mm gap predicts 1.948. A zero gap leaves no assembly allowance.

| Fitted scenario | Captured CFM | Tach Hz | Peak lumped °C | First modeled limit |
|---|---:|---:|---:|---|
| Clear | 2.194 | 150 | 46.42 | 6.4 V at 7,395 s |
| 12% free area | 0.838 | 150 | 58.98 | 6.4 V at 7,395 s |
| Power removed from blower | 0 | 0 | 72.00 | Overheat at 491 s |
| Weak coupling | 2.194 | 150 | 66.10 | 6.4 V at 7,395 s |

[Pressure data](../results/airflow.csv) · [One-second traces](../results/cooling.csv) · [FG waveform](../results/tach.csv) · [FG release](../results/tach-edge.csv)

The 31 °C [pack study](../power.py) now also treats the 1.22/0.98/1.38 A motion profile as the fitted 3.3 V output demand at 90% efficiency. Conversion losses heat a 9 J/K lump with conductance 1/36 + ερQ × 1006 W/K, Q in m³/s, ε = 6.5% or 1.5% for weak coupling. These are priors. Motor power is different from the direct-pack case. No claim of improved battery life follows from that comparison. This study lacks junction temperatures, start current, stall heating, speed dependence on voltage and calibrated combined load. No deliberate rotor lock is called for. The live short-duration body model separately interpolates its original 54 and 21 K/W limits by relative duct flow with a 180 ms speed time constant. It pauses at rest.

### Signals and commissioning evidence

B20 uses 5 V, nominal 0.21 A, 4,500 rpm after warm-up at rated conditions, three 26 AWG leads, red power, black return and yellow open-collector FG. The [cut schedule](../electronics/cut-list.csv) separates the two logic supply joints at J2.21 and J2.22 from J4.18 FG. Confirm lengths on the supplied 300 ±15 harness first. R8 pulls FG up to 3.3 V through 10 kΩ. The maximum ideal pull-up current is 0.33 mA against the sheet's 5 mA limit. At two falling edges per turn, rpm = 30 × frequency. Synthetic release from 0.5 V gives 3.30 µs and 43.94 µs 10–90% rises for 150 pF and 2 nF. Both capacitance and 50% duty are assumptions. A stopped signal can stay either high or low. No auto-restart is specified for 045-348.

Record FG, 5 V rail, current, ambient, converter temperatures and differential pressure together on a guarded fixture. Compare an independent tachometer after three minutes at 25 °C and measure outlet flow separately. A normal edge count can coexist with a blocked inlet. The [capture reader](../capture.py) uses elapsed controller time and counter deltas, flags empty half-second windows and discards gaps ≥150 ms. Never infer thermal protection from those windows. The offline captures and [inspection log](../sourcing/inspection.csv) remain empty.

## Manufacturing comparison on the motion cohort

[Process comparison CSV](../results/acm-fit.csv) · [Summary](../results/acm-fit.json) · [Calculation](../acm_fit.py) · [Critical dimensions](acm.svg)

The [Materialise PA12 MJF guide](https://www.materialise.com/en/industrial/3d-printing-materials/pa12-mjf) lists ±0.3% with a ±0.3 mm floor. For features under 100 mm the screening case draws independent uniform errors of ±0.30 mm in width, height, diameter and each coordinate. This distribution is a stress test, not a vendor process capability measurement. A separate finishing case requests ±0.08 mm for each indicated feature, including each bore coordinate and diameter. Confirm capability on conditioned material with the vendor. [PCBWay's CNC guidance](https://www.pcbway.com/rapid-prototyping/CNC-machining/CNC-Milling.html) requires specific tolerances on the drawing for review.

**Order finished geometry.** The files describe final sizes. Ask the shop to allow machining stock on both guide faces, under the return, on the floor thickness, end stops and keeper pocket. Finish from the open ends of the guide channels. A shop can propose CNC from solid PA12 if a near-net print cannot hold enough stock. Inspect the guide with a 25.00 × 2.00 reference slide, verify the measured clearances below and check both faces of the through-bores. Reject lost stock or distortion. No assumption of successful rework is built into the printed case.

| Process assumption | Passes with 5 K reserve | At 72 °C cutoff alone | One-sided 95% lower bound with reserve |
|---|---:|---:|---:|
| As printed | 55 / 320 | 56 / 320 | 13.80% |
| Finish bores only | 254 / 320 | 256 / 320 | 75.30% |
| Finish bores and fits | **314 / 320** | 317 / 320 | **96.33%** |

Each of the [320 existing 3.3 V motion trials](../results/motor-wide.csv) retains its original washer pair choice and result. Generator seed 852000 + motion seed assigns each a new module. Reuse the same deviations across the three manufacturing alternatives. No motion trial was rerun to pass. Bounds use the exact binomial lower quantile for each modeled alternative, conditional on the draws. Comparisons share samples and the preferred route was chosen after comparison. **These results are neither an independent physical qualification nor an estimate of real production yield.**

- A post can move by ±0.08 per axis. The four Ø3.8 holes must each accept a fixed Ø3 post screw. Two M2 locks pass if the projected clearance disks for tray, slide and keeper share a common centre. Pairwise overlap alone does not ensure a through-path. The same check covers both flange pairs. The bulkhead needs Ø6.35 clear and fan ear offsets use the sheet tolerances. The model excludes angular error, warp and torque effects.
- Draw module length and width within ±0.10 and height ±0.12. Require at least 0.15 total clearance at slide width, thickness and end stops, 0.20 on keeper pocket width and lip separation relative to keeper width, and 0.10 overhead on the electronics. Check discharge overlap ≥95% and axial gap ≥0.10. The as-printed case failed 190 lock checks, 115 post checks and 62 slide checks. Failure counts overlap.
- For each module, multiply modeled flow by overlap and repeat the fitted loss cycle for 20 minutes. Independently sample 25–36 °C ambient, 1.5–8% heat exchange and 85–95% motor buck efficiency. A **67 °C study gate** leaves a proposed 5 K margin below the assumed 72 °C cutoff. Case 159182 peaked at 71.978 °C, too close to treat as a robust success. Cases 159036 and 159079 also failed the reserve. Original chassis/washer failures remain 159171, 159254 and 159312. The heat study adds no battery, mission or radio retries.
- Confirm load, fit, measured airflow, insulation, transient response, RF, supplier geometry and material durability on the physical build before drawing conclusions. The simulation does not establish whether the requested tolerance is routinely achievable or economic.

### Reproduction and source fingerprints

Run `python project.py prepare` then `python project.py freecad`, `python project.py render` and `python project.py test`. The [FreeCAD script](../freecad_acm.py) builds the tray, slides and ruled loft from native features, reopens the document, intersects all six solids including the two guide references with the manufacturing STEP files and edits the air exit width from 23 to 24 in memory. The outside follows to 27. See [comparison results](../results/acm-freecad.json). The archived document retains the 23 exit. CAD agreement verifies translation and solids, not supplier fit.

| Retrieved source | SHA-256 |
|---|---|
| [CBM-50BF PDF](https://www.sameskydevices.com/product/resource/cbm-50bf.pdf) | `92fbe2fedfd95496ede6722f57590185bb29a2dd1289caf8c6bfe28cc4caf0b0` |
| [C933 JPEG](https://cdn-shop.adafruit.com/product-files/852/C933%20datasheet.jpg) | `bc155f58eea67bd2a3c219aea5c34755d6deec222c8bf6d6b54b2809ce8a8242` |
