# X01 · Monitored servo discharge

Reviewed 30 December 2026. **Unbuilt engineering sample. Hold fabrication and powered operation pending independent review.** The main O purchase list, STEP and default motor rail still use B08. X01 is an alternative assembly for the [V firmware](../window/verified.md) and the Q sensor pair. Remove B08 and its spacers for the proposed installation. The external harness still lacks a fault return to the controller.

## Inspect the design

In the [engineering lab](http://127.0.0.1:8790/) select **Digital twin → Motor rail → 3.3 V · X contact trip**. Use **Servo PCB** for the board, underside, installed view and downloads. The 17 wired terminals and formed B31 pull-up have individual views. The three relay channels run alongside the servo supply. The reference labels are inspection overlays.

To exercise the fault in simulation, select **Jaws checked → Arm**, then **X · U9 stuck closed** under fault injection. Observe the PWM gate and servo voltage. Selecting **None** removes the simulated defect. The latch holds while the request remains active. **Stop** drops the request after the hardware delay. **Reset** starts a new virtual unit. Under **Logic** use **X · Cutoff**, **X · Decay**, **X · Load**, **X · Hot start** and **X · Heat** to inspect the waveforms and thermal field.

[Board preview](../../renders/X01-board.jpg) · [Cutoff scope](../../renders/X01-scope.jpg) · [Heating comparison](../../renders/X01-hot-start.jpg)

| Deliverable | Files |
| --- | --- |
| Circuit and layout | [Schematic](Drain.kicad_sch) · [Print](../../exports/Drain.pdf) · [PCB](Drain.kicad_pcb) · [Copper](../../results/drain-copper.svg) · [Netlist](../../results/Drain.xml) |
| Manufacture for review | [Gerbers and drill](../../exports/cam/drain/) · [48 fitted components](parts.csv) · [Placement](placement.csv) · [Kit changes](../../fabrication/drain/kit.csv) |
| Assembly | [Installed STEP](../../fabrication/drain/Drain.step) · [B31 STEP](../../fabrication/bleed/B31.step) · [W069 termination](../bleed/README.md#b31-and-the-enable-line) · [Ports](ports.csv) |
| Verification | [ERC](../../results/drain-erc.txt) · [DRC and schematic parity](../../results/drain-drc.txt) · [Mechanical fit](../../results/x-fit.json) · [Cable distances](../../results/x-jackets.csv) · [Exits](../../results/x-exits.csv) |

KiCad 9 reported zero ERC errors or warnings, layout violations, unrouted pads or schematic mismatches. The [connectivity test](../../test_drain.py) compares all 203 pins to the exported schematic, simulates the logic from the pin connections and checks the four copper outputs. The 25.40 × 62.23 × 1.57 mm board has 110 vias and 11 plated connector holes. The populated CAD has 442 solids with no nominal intersection. Across 144 routed wires the conservative jacket gap is 0.4957 mm. The closest mating exit is 1.14 mm. Nominal package envelopes, assumed leads and assembly clearances require fixture checks. The 0.132 mm support gap is filled by the adhesive film. Verify the film, lead forming, mask, lands, drill tolerances, polarity and placement rotations before requesting assembly.

## Why change W01

The [W board](../bleed/README.md) draws as much as 0.439 W continuously in four resistors. With two paths missing it took 229.01 ms to reach 0.5 V at 564 µF and 1 mA backfeed. Its modeled weak-cooling pad temperature reached 79.73 °C in 31 °C air. X01 spends power on the relay LEDs in normal operation and dumps the capacitor through normally closed contacts on shutdown. Each of three branches has its own contact, drive and resistor. They share U8, the supply, command and return. Failures need not be independent.

* **Contacts.** [Panasonic AQY412S](https://industry.panasonic.com/ap/en/products/control/relay/photomos/number/aqy412s) is a normally closed 60 V, 500 mA SOP4 PhotoMOS. The [Form B timing table](https://docs.rs-online.com/f200/0900766b813ec2cd.pdf) identifies up to 3 ms to open under illumination and 1 ms to close in darkness at the stated test conditions. The model adds 0.25 ms per edge. Screen timing on the real load and over temperature. The [package drawing](https://media.digikey.com/pdf/Data%20Sheets/Panasonic%20Electric%20Works%20PDFs/PhotoMOS%C2%AE%20Dimensions_2017.pdf) informs the 2.54 mm terminal pitch and 6 mm pad row spacing.
* **Drive.** Each 499 Ω feed runs from unswitched VS through one LED to its own [SN74LVC3G06](https://www.ti.com/lit/ds/symlink/sn74lvc3g06.pdf) open-drain output. All inputs follow POWER. With 4.84–5.08 V locally, screened 489–509 Ω feeds, 0.90–1.50 V LEDs and no more than 0.55 V sink drop, the acceptance window is 5.48–8.55 mA per LED. These are test limits. Confirm hot sink levels and dead-rail leakage. The load solver assigns the three LED currents upstream of U7 at J3.
* **Discharge.** Each switched 47 Ω branch uses [Vishay CRCW120647R0FKEAHP](https://www.digikey.com/en/products/detail/vishay-dale/CRCW120647R0FKEAHP/2227609). The model screens the hot resistor at 46–48 Ω with up to 3.5 Ω contact and 0.5 Ω interconnect. At 5.08 V, the low limit gives 110.44 mA and 0.561 W per resistor. Check actual pulse energy, repetition rate and film temperature. An open contact leaves the sense node pulled up through the 47 Ω part. A broken resistor leaves it pulled down by its 10 kΩ bias and should trip the monitor.
* **Ramp.** C4 changes to [KEMET C0805C473J5RACTU](https://www.digikey.com/en/products/detail/kemet/C0805C473J5RACTU/2212856), 47 nF, 50 V X7R. The [TPS22990 CT guidance](https://www.ti.com/lit/ds/symlink/tps22990.pdf) specifies at least 25 V at this pin. Extrapolating the small-load data suggests about 2.7 ms for 10–90%. The accepted range of 2.1–3.5 ms and start delay up to 0.5 ms require measurement. The latest linear-ramp finish is 4.875 ms, ahead of the modeled earliest DELAY edge at 9.365 ms. Actual contact opening may overlap the ramp.

## A stuck contact needs a separate cutoff

The pack monitor stayed armed in all 432 cases with one closed contact and 1.8 A servo demand. A persistent contact fault would overheat the resistor. X01 monitors D1, D2 and D3 between each resistor and its contact.

1. [U12](https://www.ti.com/lit/ds/symlink/sn74lvc3g17.pdf) conditions the three slow edges with Schmitt inputs. [U13](https://www.ti.com/lit/ds/symlink/sn74lvc1g10.pdf) asserts BAD if any input is low. Verify low recognition below 0.85 V and high recognition by 2.4 V with actual logic supply and temperature. At 4 Ω to ground and 46 Ω to 5.08 V, the ideal closed node is at most 0.407 V before ground error.
2. [U14](https://www.ti.com/lit/ds/symlink/sn74lvc2g08.pdf) qualifies BAD with DELAY. A rising edge clocks a one into [U15](https://www.ti.com/lit/ds/symlink/sn74lvc1g74.pdf). Its inverted output SAFE falls. U14 removes U7 enable. U5's fourth gate clears U4 asynchronously, blocking all PWM channels.
3. U6 keeps REQ high during the existing hold. U15 clears only when REQ drops. Verify boot, brownout, pulse widths, edges near the sample clock and minimum rearm dwell with a logic analyzer. A late trip can truncate an in-flight pulse. Mechanical holding and a safe release are unproven.

The [behavioral ngspice deck](drain.cir) includes ideal controlled switches, a 10 mΩ feed, a threshold latch, and an imposed ramp. It produces [scope samples](../../results/x-scope.csv) and [adaptive crossings](../../results/x-spice.json). With U9 held closed the trip appeared 44.65 ms after request, while D1 peaked at 0.359 V. This single-fault circuit conservatively leaves the other two contacts open through most of the decay. The digital twin models the hardware latch separately from the firmware. **The CPU can remain armed and continue driving after servo shutdown.** A lost payload, a failed latch, rapid retries or an ambiguous intermediate contact resistance remain hazards. Do not treat this as a safety-rated interlock.

## Discharge and heat

From permission loss the slow analytical case includes 50.598 ms of hold, 0.5 ms switch tail and another 1.25 ms for contact closure. Backfeed charges the isolated 564 µF load during that last interval. No internal pull-down or sense resistor receives discharge credit. [All 160 corner cases](../../results/x-discharge.csv) include missing paths, alternate loads, excess delay and sustained injection. If every path is gone, the constant-current source is an ideal stress assumption without real compliance or clamps.

| Paths available | Injected current | Time to 0.5 V | 180 ms screen |
| --- | ---: | ---: | --- |
| Three | 7 mA | 77.53 ms | Pass |
| Two | 7 mA | 92.49 ms | Pass |
| One | 7 mA | 156.44 ms | Pass |
| One | 10 mA | 0.520 V asymptote | Fail |

The [four-layer finite-volume model](../../drain_heat.py) uses [W's stack assumptions](../bleed/README.md#heating-and-installation) with component losses split over pads and U7 loss at the paddle. It assumes 0.400 W total in normal service. At 31 °C air the highest modeled pad reaches 51.16 °C at 12 W/m²K, or 61.88 °C at 6 W/m²K. With weaker laminate and no barrel credit the coarse weak-cooling screen reaches 67.02 °C. [Steady cases](../../results/x-heat.csv) retain the uncontrolled closed-contact failures.

For a hot restart the model begins at steady temperature. It applies full branch power for 45.65 ms, then a conservative single-path decay including 7 mA backfeed. Assumed volumetric heat capacities are 1.4 MJ/m³K for laminate and 3.4 MJ/m³K for copper. The implicit solver checks energy balance and omits package thermal mass. At 0.25 mm pitch and 1 ms steps, widening the switched trunk from 0.78 to 1.70 mm and adding copper on each D node brought the all-closed transient from [76.49 °C](../../results/x-pulse-first.csv) to [64.24 °C](../../results/x-pulse.csv). The 0.35 mm, 2 ms result was 64.27 °C. These pad estimates apply to one event. A persistent undetected closure still gives about 135 °C in this model. Film and junction temperatures, coupled heating, airflow and restart frequency remain unqualified.

## Shared supply

The [extracted network](../../results/x-impedance.json) uses actual filled copper. The maximum header loop change from 0.06 to 0.04 mm grid was [0.0834 mΩ](../../results/x-refinement.csv). The [load sweep](../../results/x-loads.csv) uses W's protected 2S request, 1.54 A logic, selected [Pololu #2851](https://www.pololu.com/product/2851) at 5.04–5.08 V and the unchanged 4.5 A continuous control limit. Each row includes 108 supply and sharing combinations and four monitor error signs. Startup includes 200 mA idle, three closed contacts, bias and LED draw. The scope's 1.422 A peak excludes idle and upstream LED feed.

| Servo demand | Traction | Stayed armed | Peak pack |
| --- | ---: | ---: | ---: |
| Initial 33 nF ramp | 2.30 A | 416/432 | 4.42 A |
| Revised 47 nF ramp | 2.30 A | 432/432 | 4.01 A |
| 1.8 A | 2.30 A | 432/432 | 4.17 A |
| 3 A | 2.30 A | 96/432 | 5.33 A |
| 3 A | 0.50 A | 432/432 | 4.22 A |
| 3 A | 0.10 A | 432/432 | 3.98 A |

**The full 3 A simultaneous demand remains outside the operating envelope.** Of 432 full-drive tests, 112 tripped supply and 224 tripped current. The two lower traction rows are hypotheses. No physical current governor enforces them. B22 supplier acceptance, regulator selection yield and the actual loaded pack curve remain open.

The [800 matched runs](../../results/x-missions.csv) reused 320 O specimens. All 704 intended trials passed. All 96 interrupted-write and readback trials ended with the servo switch and torque disabled. The minimum active terminal was 4.949 V and peak pack draw was 2.287 A. The median change from W on the matched broad and narrow runs was −1.56 J. These are repeated simulations. They provide no physical reliability percentage.

## Reproduce

From the V2 environment, run the following commands in order. Use the existing KiCad and ngspice container for the two shell commands. The [first thermal run](../../results/x-heat-first.csv) and first pulse file are archived comparisons. The release scripts regenerate the revised board. Use the [fixture protocol](../../bench/README.md#x01-contact-monitor) for physical evidence.

```text
python window_board.py --drain
sh toolchain/drain.sh
ngspice -b electronics/drain/drain.cir
python window_copper.py --drain
python window_install.py --drain
python window_fit.py --drain
python drain_heat.py
python drain_study.py --spice
python drain_study.py
python verified_trials.py --drain
python drain_study.py --report
python -m unittest -v test_drain
```
