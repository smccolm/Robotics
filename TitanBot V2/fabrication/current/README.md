# TitanBot AE · Installed example

30 December 2026 · Simulation and unpowered review

[Complete robot STEP, zipped](TitanBot-AE.zip) · [Assembly index](instances.csv) · [Removed O components](superseded.csv) · [Supplier BOM](buy.csv) · [Custom parts](make.csv) · [Lead schedule](wires.csv)

Unpack the STEP before opening in CAD. The 14 groups share a single millimetre coordinate system. This example starts from O, removes 96 superseded objects and fits the Y 3S proposal, Z02 return, AA01 servo board, Q probes, AB jaws, AD graded mounts and [AE switch guard](../guard/README.md). It uses G2 on FL and RR and G6 on FR and RL. Drive geometry shifts by ±0.050 mm, including the shafts and encoders. The grades are a worked example. Measure all four loaded heights on each real build before selecting them.

[Assembly generation](../../current_assembly.py) includes harness K with revised supply and return connections, W069, the motor ends, and switch tails. The two encoder resistor types use a tangent R0.7 bend. RF and W083 use fresh sweeps of the routed points because a second STEP conversion lost their end caps. The [reimport record](../../results/ae-installed.json) covers 1,992 named instances and 2,471 valid solids with input and output hashes. The export measures contact between AE01 and the actual Bridge and Y01 keel in the combined file. It also checks that each of the six switch extensions meets exactly one end of its own routed lead. A contact gap below 0.000001 mm is a CAD coincidence check. It says nothing about crimp strength or electrical resistance. Valid solids can still interfere. Studio images illustrate the AE mechanical retrofit on the O chassis. Use the full STEP to inspect the combined installation.

## Simulation record

For the live version choose **3.3 V · AE guard + AD wheels**. The corresponding catalog contains 128 supplier lines and 90 custom lines. The guard retrofit also appears in the earlier live profiles. Historic studies retain their original configurations.

- [Programmed missions](../../results/ae-plan.csv) passed 704 of 704. All 96 injected faults latched and ended without power. Their mission pass flags are zero by design.
- [Tolerance and stress runs](../../results/ae-new.csv) passed 320 of 320 each, paired by build. The smallest simulated stand gap was 0.638 mm. The closest gap across the planned set including faults was 0.546 mm.
- [Reaction trials](../../results/ae-reaction.csv) covered 320 builds. The highest modeled stop force was 59.81 N. The [960 cutoff cases](../../results/ae-cuts.csv) had a largest modeled payload drop of 2.63 mm. No case reached 5 mm or 25 mm.

The same 320 sets appear in several tests. These results describe modeled scenarios, with no independent physical builds and no measured probability of real-world success. Archive evidence for the drive, RF, battery, controller and switching electronics stays tied to the respective assumptions of those studies.

## Release holds

Y22 and Y50 are custom pack and charger requests awaiting vendor acceptance. The lead schedule contains 144 identifiers, including 20 probe conductors. W087 and W119 remain on hold until an appropriate pigtail, transition and strain relief are selected and tested. AC04 accepts larger conductors than those sense leads. Other harness cut lengths are proposals. The colored terminals, blades, connections and insulation are simplified for routing. Check polarity, continuity, cable flex, cutoffs, guarding and thermal behavior on a current-limited fixture before a powered build. Follow the [physical qualification plan](../../bench/README.md).

## Reproduction

From the V2 environment with the previous design stages present, run these in order. The STEP export writes an intermediate file under the project cache.

```text
python guard_cad.py
python guard_study.py
python guard_fea.py
python guard_trials.py
python current_bom.py
python current_assembly.py
python -m unittest test_guard
```

The full engineering rebuild includes these stages. Normal verification replays the guard seats, local gaps and gravity controls, then tests the stored trials and STEP hashes. Re-run the expensive studies after geometry or dynamics changes.
