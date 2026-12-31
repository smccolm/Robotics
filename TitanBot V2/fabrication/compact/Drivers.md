# AW · Two Pololu motor drivers on AF01 AV

31 December 2026 · Unbuilt · Dimensions in mm

**Leave X36 and X41 empty.** The AF01 AV deck artwork retains those two footprint positions for the SLEEP and ground nets. The [schematic](../../exports/Deck.pdf) and board mark both DNP and omit them from the deck parts list. X55 also stays empty as a set of test points. Place the two B34 resistors on the carriers instead. Each resistor lead passes through both boards. Solder at both ends of the stack. Do not add separate posts in SLP or SG.

[Inspect the model](http://127.0.0.1:8790/#motor-drivers) · [Part numbers](buy.csv) · [Pin map](../../results/aw-pins.csv) · [Forming dimensions](../../results/aw-form.csv) · [Installed STEP](TitanBot-AF.zip)

![Motor driver with the sleep lead selected and an example simulated fault](../../renders/driversAW.png)

## Install on the loose deck

1. Disconnect all power. Identify **X32 left** and **X37 right** on AF01 AV. Use the [Pololu #2130 drawing](https://www.pololu.com/file/0J1615/drv8833-dual-motor-driver-carrier-dimensions.pdf) and compare both faces of the parts in hand. The drawing labels are a bottom view. In the lab, **Pin guide** adds virtual labels. **Below** flips the row positions. Check the two open holes together at the sense end and the single open VMM hole across from VIN before tacking. Check the stock sense bridges against [Pololu’s instructions](https://www.pololu.com/product/2130).
2. Dry fit the Q02 tile and bond layers, then the component-side-up carrier, before fitting the upper deck, probes or neighboring obstructions. Keep every pad clear of adhesive. Slide two straight AW01 pieces through FLT and PG at opposite corners to align the boards. Confirm the whole row fits freely and the board bears evenly on the tile. If another pin catches, lift and check pitch, centering, board bow and tile thickness. Never use a solder joint to pull a corner down.
3. Position the thermal stack, confirm orientation again and retain alignment during bonding. Tack opposite corners. Solder eleven [Belden 8021 000100](https://www.digikey.com/en/products/detail/belden-inc/8021-000100/7006801) links per board on both faces of the stack. Trim to a finished span of 5.60, about 0.68 above the carrier and 0.75 below the deck. Inspect with magnification now. B34 will obstruct access to the four control links.
4. Measure each loose [Yageo MFR-12FRF52-1K8](https://www.digikey.com/en/products/detail/yageo/MFR-12FRF52-1K8/9133275) before fitting. Expect 1.8 kΩ ±1%. Support the leads near the body. Form each through 90° on a 1 mm centerline radius to a **15.24** pitch. Keep the body centered and level. Leave trim allowance. [Yageo MFR-12 dimensions](https://yageogroup.com/content/Resource%20Library/Datasheet/YAGEO-MFR_DATASHEET.pdf#page=3) give a 3.4 ±0.3 by Ø1.9 ±0.2 body and Ø0.45 ±0.05 leads. The nominal developed length of each installed leg is 12.891.
5. Fit one B34 last through **SLP (2)** and **SG (8)** on each carrier. Hold the body clear of the trimmed links with a removable nonconductive gauge. Aim for 0.85 gap under the body. Check both bends clear the neighboring pads. Solder these four joints per resistor, trim underneath, remove the gauge and recheck clearance. Verify 13 joints per face per carrier, isolation from adjacent nets and continuity from each carrier to its intended destination. The three empty carrier holes on each side are **VMM, AISEN and BISEN**.
6. Fit the two temperature probes to each chip after inspecting the stack. For repair, isolate power, remove obstructing parts and protect the probes. Desolder the resistor first. Free each remaining link individually before disturbing the thermal bonds. Practice removal on a spare stack. No rework temperature, adhesive release method or tool envelope has been qualified.

| Driver | Motor | A tab | B tab | Logic pair in tab order |
|---|---|---|---|---|
| X32 | Front left | 11 | 12 | 3, 4 |
| X32 | Rear left | 14 | 13 | 6, 5 |
| X37 | Front right | 11 | 12 | 3, 4 |
| X37 | Rear right | 14 | 13 | 6, 5 |

Use **Motor mount → Trace driver output** at the chosen station. Check the [connector](Connectors.md) and [mounting holes](Cradle.md) for the same corner. The B channel reverses the numerical order. Validate actual shaft direction unloaded with the wheels clear in a restrained fixture.

## What the models establish

The [supplier STEP](https://www.pololu.com/file/0J1616/drv8833-dual-motor-driver-carrier-step.step) is the geometry source. [The export check](../../bridge_fit.py) reopens the complete assembly, compares all 32 bores to both supplier and routed deck data and traces the four motor pairs back to the harness and GPIO assignment. Nominal radial play on a 0.64 link is 0.188 in the carrier and 0.205 in the deck. The smaller resistor leads give 0.283 and 0.300. These are centered clearances before plating variation, board registration error and hand forming. The nearest package is 0.792 from the modeled top solder fillet. All [16 thermal interfaces](../../results/aw-seats.csv) meet at nominal dimensions. The model uses ideal solder and does not certify wetting, tool reach or thermal resistance.

**Broken SLP connection.** [Pololu describes a 47 kΩ pull-up](https://forum.pololu.com/t/drv8833-sleep-mode/6196) on this carrier. With both resistors on the deck a break below the module can release its sleep input. Moving each resistor across the module pads keeps its local return through the board ground. The [divider study](../../results/aw-bias.csv) assumes a high-impedance command, 2.7–3.432 V, ±5% pull-ups and +1% pull-downs. Omitting the internal pull-down gives 3.432 V maximum on the isolated old input and 0.13427 V on the revised one. Losing both pull-downs still fails. A cracked carrier joint above B34, loss of ground or stuck-high output is a different fault.

At 5.5 V, two 1.782 kΩ resistors draw 6.17 mA together. Four draw 12.35 mA, beyond the 8 mA test point of the [SN74AHCT132](https://www.ti.com/lit/ds/symlink/sn74ahct132.pdf). Check the actual Z02 output high and low at each receiver under load, including local ground movement. The [DRV8833 data sheet](https://www.ti.com/lit/ds/symlink/drv8833.pdf) specifies at most 0.5 V for low and at least 2.5 V for high on nSLEEP. There is little guaranteed low-level margin. Measure before relying on inhibition.

The [link sensitivity sweep](../../results/aw-links.csv) uses 70 °C copper and all return current in PG. At 1.6 A on both channels, a 2 mΩ joint assumption gives 27.90 mV across the VIN and PG paths. At 10 mΩ per joint it rises to 130.30 mV. These are stress inputs to a DC model. Check real drop and heating before setting operating limits.

## Shutdown timing

The [AY output study](../../bench/Pulse.md) follows the permit through Z02 to both SLP pads and the AA01 receiver. Confirm the local ground offsets and inhibition on the bench. The [AX scan study](../../bench/Timing.md) adds delayed sensor reads and command expiry to these fault checks. [Compare all three firmware builds](http://127.0.0.1:8790/#control-timing).

The [compact firmware](../../src/main.cpp) shares one active-low GPIO40 fault input between both carriers. Its falling edge drops GPIO8 and inhibits servos via GPIO47. A 1 ms timer also checks the line. Foreground code checks it before renewing drive or brake permission. A fault with permission active latches through line recovery and STOP. Isolate power, diagnose the cause and reset before the normal jaw inspection and fresh neutral arm. A low line while idle restarts a required 250 ms high interval. Telemetry can report a high line and still show bridge trip 6. It cannot identify a specific motor.

[Simulation](../../bridge_trials.py) · [Phase counts](../../results/aw-phases.csv) · [Interactive traces](../../results/aw-scope.json). The host exercises the compiled latch, controller and permit timer with synthetic events. The shaded 2.97 ms window represents 33 bytes at 100 kHz including ACK bits, with foreground checks at either end. TI lists a typical 1.35 ms overcurrent retry interval. We use that as a hypothetical low width. The physical pulse can differ. Each row samples 297 onset times and 20 timer phases. The graph uses a 500 µs timer offset. Delays are assumed. The counts describe this grid only.

| Input and service | Polling detections | Revised latches | Cuts before release |
|---|---:|---:|---:|
| No fault | 0 | 0 | 0 |
| 1.35 ms low, 40 µs edge delay | 2700 | 5940 | 5940 |
| 1.35 ms low, timer alone | 2700 | 5940 | 5940 |
| 1.35 ms low, 1550 µs edge delay, timer off | 2700 | 5940 | 2700 |
| 120 µs low, 40 µs edge delay | 240 | 5940 | 5940 |
| 120 µs low, timer alone | 240 | 924 | 924 |
| 1.35 ms low, both interrupts masked | 2700 | 2700 | 2700 |

These results end at the controller outputs. They exclude gate propagation, current decay, shaft coast and servo behavior. A missed edge and a short pulse can leave the motors enabled. An open FAULT_N wire can also read healthy. Test with motors disconnected, a current-limited supply and an open-drain fault fixture. Scope GPIO40, ENABLE, both local SLP pads and OE during startup, I²C traffic, resets, rail interruptions and simulated faults. Check that STOP and incoming drive requests cannot clear a latched trip. Repeat with restrained loads under supervision and keep an independent power disconnect accessible. The firmware was compiled only. No unit has been qualified.
