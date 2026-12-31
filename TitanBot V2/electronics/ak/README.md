# AK01 · Local servo bypass

30 December 2026 · Proposed cable assembly · No hardware readings

**Decision pending a real load trace.** The [AJ host pair](../ag/AJ.md) alone still allows an excursion at the end of a long lead in the 1 µF per servo model. AK puts a small capacitor on the switched side of each cable at the servo. This costs three boards, six additional solder joints on the cables, 80 mm of added harness length and some discharge time. Omit the taps if testing proves the bare harness adequate. Do not modify an installed servo as a first trial.

[Board](AK.kicad_pcb) · [Schematic](../../exports/AK.pdf) · [Panel quotation inputs](../../exports/cam/AK) · [Parts](parts.csv) · [Installed STEP](../../fabrication/compact/AK01.step) · [Housing and lead dimensions](../../results/ak-parts.json)

![Right jaw bypass with positive stripe beside the red supply lead](../../renders/tapAK.png)

## Make and inspect one spare first

1. Check the physical cable exits, pitch, insulation, conductor size, available straight length and servo clearances against the STEP. The model assumes 1.10 mm OD, 0.41 mm equivalent solid copper diameter and 2 mm power-to-return pitch. The supplied servo leads have not been measured. Stop if the geometry differs, strands are nicked or a molded boot leaves inadequate access.
2. Quote a panel of identical 5.4 × 6.2 × 0.8 mm two-sided FR4 boards with 35 µm copper and four 0.30 mm finished plated vias. Request a panel drawing and actual fabrication tolerances. Keep breakaway tabs clear of the cable side. Verify the [ERC](../../results/AK-erc.txt), [DRC](../../results/AK-drc.txt), polarity, footprints and stencil with the assembler. The [placement file](../../exports/cam/AK/placement.csv) has one top-side part at 90°. J1 denotes two cable lands on the underside.
3. Populate C1 with [KEMET T598B226M010ATE070](https://www.digikey.com/en/products/detail/kemet/T598B226M010ATE070/16672628). The [KEMET T59X data sheet](https://content.kemet.com/datasheets/KEM_T2073_T59X.pdf) gives 22 µF ±20%, 10 V, B3528-20, 70 mΩ maximum ESR at 100 kHz and 22 µA leakage limit under its test conditions. Check frequency and temperature dependence, voltage derating, ripple and surge before acceptance. The stripe on this part identifies **positive**. Set it toward J1.1. The markings on the two AJ cans instead indicate negative. The [Panasonic 35SEPF22M](https://na.industrial.panasonic.com/products/capacitors/lineup/polymer-capacitors/series/91244/model/91442) radial alternative would need more space.
4. With power disconnected, fixture a spare lead straight and measure from the modeled exit. The PCB center lies 3.7 mm out. Expose only 2.4–5.0 mm along each power wire, keeping the strands continuous. CH0 is PAN, CH1 is the left jaw and CH2 is the right jaw. Identify the wires electrically. Connect the switched positive to J1.1 and the return to J1.2. Leave PWM untouched. No connector or break is added in series. The [CAD contact table](../../results/ak-contact.csv) traces each modeled fillet through two barrels to its capacitor termination.
5. Check for bridges, polarity, continuity and solder wicking under magnification. Verify the joint with a current-limited dummy load and a strain test on the spare before committing to a cable. The translucent seal volume represents a proposed [DOWSIL 3145](https://www.digikey.com/en/products/detail/dow/3145-90ML-CLR-MIL-A-46146/11494999) fillet. Establish adhesion to the actual insulation, cure, pull strength, vibration resistance and bend life. Prevent adhesive from entering the servo. Replace the harness and servo as a unit if damage compromises a lead.

![Inspection from beneath with the seal hidden](../../renders/jointAK.png)

In **Compact V2 → Servo tap**, switch faces to inspect the right jaw. The [station check](../../results/ak-station.csv) leaves only 0.32 mm nominal to the deck at the jaws and to the upper bridge at PAN. The [wire scan](../../results/af-fit.csv) puts W048 about 0.186 mm from the PCB. The closest continuation of a lead at its own tap is a modeled joint. The [motion study](../../results/ak-sweep.csv) checks ten moving parts at 93 angles from −10° through +13°. After allowing for motion between samples, minimum estimated clearance is 1.58 mm to the boards and at least 1.81 mm to the jacket samples. Distances to wires are capped at 2 mm before allowances. Check with a physical sweep. Cable flex, strain relief thickness, stack tolerances and alignment can consume the static clearances.

## Why the local part helps

![Same PAN load at 1 µF assumed inside each servo](../../renders/servoAK.png)

The [routed model](../../results/ak-loops.json) estimates 100.1, 85.2 and 103.7 nH at PAN, right jaw and left jaw. It integrates a thin-wire loop along each installed supply and return, includes mutual terms and uses 0.205 mm regularization on self terms. The final 0.2 to 0.1 mm refinement changes each diagonal by less than 0.1 nH. This only checks numerical convergence. Ferrous parts, ground planes, connector parasitics and frequency-dependent conductor losses need measurement.

The [edge sweep](../../results/ak-edges.csv) uses the same AJ pair in both populations, 896 or 1,344 µF combined, with 25, 50 or 75 µF at the regulator. Internal capacitance totals 3, 30, 141 or 470 µF shared equally. Repeat at nominal or doubled cable and deck inductance. AK tests 17.6 or 26.4 µF per wire pair, 10 or 70 mΩ ESR, and paired estimates of 6/2 or 12/8 nH for the final wire segment and local connection respectively. The 2.5 mΩ short segment is included in the wire total. The 10 mΩ case explores damping sensitivity. Each row combines both edges and four load splits. The assumed load ramps in 1 µs by 0.5, 1.5 or 3 A. The assumed source takes 2 µs to respond after a 0–8 µs delay. We check the low limit at servo terminals and the high limit at every sampled node.

| Configuration | Within 4.8–5.5 V | Lowest terminal | Highest node |
| --- | ---: | ---: | ---: |
| AJ only | 756 / 864 | 4.376 V | 5.792 V |
| AJ and AK | 6,912 / 6,912 | 4.877 V | 5.319 V |

All 108 AJ failures occur at the smallest assumed internal capacitance. **Servo scope** displays the PAN-heavy 3 A waveform at 8 µs delay with the smallest host pair, 25 µF source, doubled cable inductance, 17.6 µF bypass, 70 mΩ and 12/8 nH. The [ngspice circuit](AK.cir) and state transition agree within 1 µV over 2,001 samples at nine nodes for the 1 µF internal case. The [SPICE CSV](../../results/ak-spice.csv) gives incremental volts. This compares two integrations of a forced current response. It cannot predict regulator stability, actual current edges or probability of hardware success.

## Shutdown and operating limits

The [cutoff calculation](../../results/ak-power.json) assumes 564 µF downstream before fitting AK, one 52 Ω discharge path, 7 mA backfeed and no active discharge. With three high-tolerance parts, 643.2 µF reaches 0.5 V at 172.65 ms and 0.473 V at 180 ms. The 39.6 µF per branch comparison misses 180 ms. Do not increase storage without rechecking cutoff. The 1.30 A ramp estimate assumes a 2.625 ms linear rise for that downstream load alone. Measure inrush, source recovery, cut timing and residual torque under realistic fault conditions. Two of nine adverse DC corners still trip at 11.1 V. Keep protection enabled.

Rebuild with `python project.py compact` using the project toolchain. For just the electrical comparison with the current routes, run `python ak_loops.py`, `python ak_step.py`, `python ak_scope.py --spice` and `python -m unittest test_ak`. The [motion trials](../../results/ag.json) include leakage and the extra downstream capacitance. They do not resolve microsecond transients.
