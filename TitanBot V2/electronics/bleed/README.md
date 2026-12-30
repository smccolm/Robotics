# W01 · Servo power with a larger capacitive load

Reviewed 30 December 2026. **Unbuilt engineering sample. Keep the actuators disconnected.** W01 retains the [V controller](../window/verified.md), connector coordinates and frame gate. It replaces the B08 assembly on the O chassis for this experiment. The standard O STEP, purchases and default drive still specify B08.

The [previous freeze test](../../results/v-stall.json) left a 470 µF load above 0.5 V after 250 ms. W01 slows the charging ramp and provides four parallel discharge paths. The proposed screen requires the switched rail below 0.5 V within 180 ms of falling permission, leaving 70 ms of the existing restart dwell. Validate the decoder's actual reset threshold, coast time and motor torque separately.

## Inspect or reproduce the design

* In the [lab](http://127.0.0.1:8790/), select **Digital twin → Motor rail → 3.3 V · W discharge**. Open **Servo PCB** and switch between the populated face, underside and **Deck fit**. The schematic, STEP, KiCad, clearance, kit and load links follow the selected board. The R3–R6 labels in the preview are inspection overlays.
* Run **Jaws checked → Run 50 g payload trial** to observe the charge, release and residual rail voltage. After simulated radio loss, clear the fault, arm at neutral and deliberately release over the catch tray. Use **Logic → W · Inrush**, **W · Decay**, **W · Load** and **W · Heat** for repeatable comparisons. The heat map samples the top layer on pointer or arrow-key movement.
* [Board view](../../renders/W01-board.jpg) · [Supply trace](../../renders/W01-supply.jpg) · [OE pull-up](../../renders/W01-B31.jpg) · [Discharge comparison](../../renders/W01-decay.jpg) · [Pad temperatures](../../renders/W01-heat.jpg)
* [Schematic](Bleed.kicad_sch) · [Printable schematic](../../exports/Bleed.pdf) · [Four-layer PCB](Bleed.kicad_pcb) · [CAM and drill](../../exports/cam/bleed/) · [Copper](../../results/bleed-copper.svg) · [XML netlist](../../results/Bleed.xml) · [ERC](../../results/bleed-erc.txt) · [DRC](../../results/bleed-drc.txt)
* [Populated STEP](../../fabrication/bleed/Bleed.step) · [Kit changes](../../fabrication/bleed/kit.csv) · [30 purchased components](parts.csv) · [Placement](placement.csv) · [Pads](pads.csv) · [Harness mapping](ports.csv) · [Installed checks](../../results/w-fit.json)

## What changed

C4 uses [KEMET C0805C333J5RACTU](https://www.digikey.com/en/products/detail/kemet/C0805C333J5RACTU/2212599), a 33 nF, 50 V X7R part with 5% nominal tolerance. The [TPS22990 data sheet](https://www.ti.com/lit/ds/symlink/tps22990.pdf), sections 9.3.2 and 9.3.4, warns that the CT pin can reach 15 V. The device's non-N version has an internal discharge path. Retain that part. Its VIN thermal pad stays on the input net. U7 terminal 7 is the unused open-drain PG tied low. VS feeds J3 and U7. VOUT feeds the three positive header contacts, C3 and R3–R6. Never bridge the two rails.

The supplier's small-load measurements at 5 V give 30.5 µs without CT and 598.5 µs at 10 nF. A linear extrapolation to 33 nF suggests about 1.90 ms. The model accepts 1.5–2.4 ms from 10 to 90% with up to 0.5 ms extrapolated start delay. Neither the capacitor value under bias nor the large-load slope is guaranteed. Screen actual hardware over voltage, temperature and age. At 564 µF, 5.08 V and the fastest accepted slope, the capacitive current estimate is 1.528 A. Adding 200 mA idle and the low-resistance bank gives 1.815 A including rounding. The slowest modeled ramp finishes at 3.50 ms, 5.86 ms before the earliest gate clearance.

R3–R6 are [YAGEO RC1206FR-07240RL](https://www.yageogroup.com/component-documentation/download/specsheet/RC1206FR-07240RL), each 240 Ω, 1%, 0.25 W at 70 °C, ±100 ppm/°C. Each branch has its own land pair and ground via. The common conductors remain single points of failure. Use 235–245 Ω as an incoming and operating screen. At 5.08 V the bank consumes at most 86.47 mA, 0.4393 W total and 0.1099 W per part in this range. It also dissipates stored energy when the switch opens. The live panel displays estimated resistor current from VOUT. The pack model charges a conservative full step during switching.

## Electrical comparison

The [ngspice deck](bleed.cir) uses controlled ramps, a 10 mΩ on path, 50.5983 ms of possible RC hold and 0.5 ms additional switch delay. [Startup traces](../../results/w-rise.csv) show a 3.191 A peak for U at 470 µF and 1.614 A for W at 564 µF with the resistor load. These peak traces exclude active servos and the 200 mA fixture allowance. The input supply stays ideal here. The [separate harness sweep](../../results/w-loads.csv) addresses static losses. Inspect switching overshoot, B21 response, transient input droop and reverse current physically.

| [After permit falls](../../results/w-decay.csv) | Below 0.5 V | VOUT at 180 ms | Screen |
| --- | ---: | ---: | --- |
| U, 470 µF, 253 Ω internal path, no backfeed | 326.79 ms | 1.718 V | Fail |
| First W proposal, 270 Ω nominal, one open | 181.00 ms | 0.508 V | Fail |
| Revised W, 240 Ω nominal, one open | 165.35 ms | 0.386 V | Pass |
| Revised W, two open | 229.01 ms | 0.890 V | Fail |

All open-path challenges use 564 µF total, 1 mA backfeed, no credit for the internal pull-down and 276 Ω or 245 Ω per surviving resistor. The [analytic replay](../../bleed_study.py) adds the hold to the time for an exponential to reach 0.5 V above a nonzero asymptote. With three 245 Ω paths the asymptote is 81.67 mV. At 7 mA it exceeds 0.5 V indefinitely. The [corner table](../../results/w-discharge.csv) keeps this failure. The [SPICE crossings](../../results/w-spice.json) agree with the simple model within 0.01 ms for these cases. Both use the same physical assumptions. The V control-task stall scenario adds up to 21.999 ms before permission falls, for a combined 187.353 ms estimate. Interrupt latency remains unmeasured.

### Pack and converter limits

[The copper solver](../../window_copper.py) extracts a seven-port positive and eight-port return matrix from the filled artwork. Mesh pitches of 0.10, 0.06 and 0.04 mm on the positive layer give a [final change](../../results/w-refinement.csv) of 0.039 mΩ in the three-header loop block. [The harness model](../../meter.py) injects four independent bleed currents at these physical terminals. The 10 ms mechanical integration averages charge over each interval. Short peaks require the separate transient analysis.

The [DC sweep](../../results/w-electric.json) uses the existing protected custom B22 request, 1.54 A logic, 2.30 A motor demand and the screened [Pololu D24V50F5](https://www.pololu.com/product/2851) on the servo branch. Its catalog accuracy is 4% and the 5 A typical maximum depends on cooling and voltage. Measure 5.04–5.08 V under the prescribed loads. Reject unsuitable specimens. The [pack acceptance limits](../revision-l.md#servo-supply) still apply.

| Assumed servo profile | Peak pack | Lowest terminal | [Meter cases still armed](../../results/w-protection.csv) |
| --- | ---: | ---: | ---: |
| 1.80 A continuous design check | 4.230 A | 4.917 V | 432/432 |
| Startup with 200 mA idle allowance | 4.163 A | 4.922 V at the modeled setpoint | 432/432 |
| 3.00 A sustained stress | 5.386 A | 4.839 V | 72/432 |

Each row covers 108 combinations of source voltage, efficiency, regulator output and branch split, each with four monitor error signs. The startup row is a full-voltage equivalent current screen. VOUT rises from zero during the actual ramp. The 3 A case leaves only 4.802 V with another 12 mΩ of common loss. It caused 120 voltage trips and 240 overcurrent trips on the shared metered controller, all within 200 ms. **Do not rate 3 A servo demand as continuous.** The 1.80 A value is a test point, with no independent servo current limiter implied. The firmware's 4.5 A continuous control threshold remains intact.

## Heating and installation

The [finite-volume model](../../bleed_heat.py) assigns 385 W/m·K to copper and 0.40 W/m·K to the nominal laminate, using [Isola 370HR](https://www.isola-group.com/wp-content/uploads/data-sheets/370hr.pdf) as a reference. The 0.30 W/m·K alternative omits barrel credit. The trial stack has 30/15/15/30 µm copper, 0.20/1.08/0.20 mm dielectric gaps and nominal 18 µm barrel plating. Effective face heat transfer coefficients are sensitivity assumptions. Board edges are insulated. Confirm the actual stack with the fabricator. The solver checks energy conservation for every source. It spreads the four resistor losses over both ends and places allowances of 90 mW at U7 for power-path losses, 70 mW at U1 and 62 mW at Y1 for logic. The thermal case is continuous operation, separate from the short robot runs and 3 A stress.

The [first layout](../../results/w-heat-first.csv) used a 0.65 mm trunk with 0.40 mm branches. Two 2.60 mm top traces now spread heat at both ends. At 12 W/m²K with a 0.25 mm grid, the hottest resistor pad rise fell from 37.02 K to 30.97 K. At 31 °C ambient that gives 61.97 °C. The 0.35 mm mesh gave 30.67 K. With 6 W/m²K the same coarser mesh predicts a 48.73 K rise, exceeding the provisional 70 °C pad screen at 31 °C. [Heat sweep](../../results/w-heat.csv) · [Interactive field data](../../results/w-field.json). The [Vishay multi-resistor study](https://www.vishay.com/docs/28844/tmismra.pdf) illustrates layout and mutual heating effects. The selected YAGEO film temperature requires measurement. These figures establish no ambient or continuous service rating.

Use the [existing supports and films](../../fabrication/window/README.md) under W01. The 25.40 × 62.23 × 1.57 mm envelope, mounting datums and 17 contacts remain unchanged. The DRC checks 51 vias, 11 plated contacts and schematic parity. The [CAD check](../../results/w-cad.json) found no internal solid overlap among 284 solids. All [144 wire paths](../../results/w-jackets.csv) and [17 exits](../../results/w-exits.csv) were checked with the O assembly and Q kit. The conservative free jacket gap is 0.4957 mm and the closest exit gap is 1.14 mm. Package envelopes, solder, socket bodies, wire spread, fabrication tolerance and adhesion still need a physical check.

## Loaded trials and limits

The [800 rows](../../results/w-missions.csv) reuse [the same seeds](../../results/w-pairs.csv) as V. Both encoder beams passed for 320 modeled O units each. Another 32 ran with the slow gate, one open resistor, 1 mA backfeed, no internal discharge and 564 µF. Another 32 ran with fast charging at 564 µF. The nominal W load is 470 µF. The 704 intended trials retained the 50 g token through radio loss and neutral rearm. A 25 mm fall followed the deliberate release command by 220–490 ms. Minimum active terminal was 4.947 V. Peak pack demand was 2.337 A. Median extra energy for the paired broad and narrow runs was 2.23 J.

The 96 injected trips remain failed missions. All ended latched with switched power and torque disabled. All 32 phase-aligned interruptions during release still admitted one mixed jaw pair. The revised power path does not correct that timing hazard. Backfeed, a failed disconnect, a stuck clock, common-mode failures and servo behavior after supply loss require physical verification. Keep the independent energy disconnect. The [bench protocol](../../bench/README.md#w01-charge-and-discharge) and [blank ledger](../../bench/units.csv) remain separate from simulation.

### B31 and the enable line

Select **Deck fit → B31 · PWM_OE · J2.1** to inspect the pull-up in place. The menu covers the 17 numbered leads and this formed connection. The green X-ray lines on the numbered routes show the path through the assembly even where parts hide the wire. The [B31 STEP](../../fabrication/bleed/B31.step) shares the populated board's coordinates. It replaces the rectangular OE placeholder only for the W installation. This is the existing eighth B31 from the [buy list](../../sourcing/buy.csv).

The [YAGEO MFR-12 drawing, pages 3 and 15](https://yageogroup.com/content/Resource%20Library/Datasheet/YAGEO-MFR_DATASHEET.pdf) gives a 3.4 ± 0.3 mm body, 1.9 ± 0.2 mm diameter and 0.45 ± 0.05 mm leads. [MFR-12FRF52-10K at DigiKey](https://www.digikey.com/en/products/detail/yageo/MFR-12FRF52-10K/9133128) is 10 kΩ ±1%. Brown, black, black, red and brown encode the value. The lacquer, band spacing and edge rounding are illustrative.

* Form and fixture the resistor before attaching the wire. The [nominal bend paths](../../results/w-bias.json) use 10.67 mm of lead on the supply side and 6.33 mm on the OE side. Leave stock for forming and trim in the fixture. The tightest centerline radius is 1.00 mm. Land the 0.93 mm straight toe flat on J2.1. Verify the toe and bend clear the mask and adjacent copper on the finished board.
* On a W sample only, strip W069 to 3.09 mm along the proposed conductor, including the 0.52 mm radius return. Jig 1.30 mm of side-by-side contact on the straight core at R_OE.1. The original 2 mm strip left 0.217 mm to the jacket in the initial 1.10 mm lap trial. The revised model clears its jacket by 0.511 mm and other wires by at least 1.661 mm. The supply and land coordinates stay fixed.
* The [fit check](../../bleed_bias.py) uses maximum body and lead diameters against surrounding envelopes. The [solid test](../../test_bleed.py) checks contact with the nominal core and pad, and detects a 0.05 mm lift. Solder volume, insulation at the splice, strain relief, tool access, wire flexibility and lead springback remain open. Make a joint coupon and inspect, pull test and flex it before accepting this termination. Check resistance from V5 to OE with the assembly isolated and check for shorts to ground and the servo supply.

## Replay

Use the V2 environment and the saved O, Q and V inputs. Run the shell commands inside the existing KiCad and ngspice image mounted at the project root. The other commands run in the V2 host environment.

```text
python window_board.py --bleed
sh toolchain/bleed.sh
ngspice -b electronics/bleed/bleed.cir
python window_copper.py --bleed
python window_install.py --bleed
python window_fit.py --bleed
python bleed_heat.py
python bleed_study.py --spice
python verified_trials.py --bleed
python bleed_study.py
python -m unittest -v test_bleed
```
