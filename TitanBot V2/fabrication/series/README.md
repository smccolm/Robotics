# Y · 3S source and removable battery bay

**Design review · 30 December 2026 · Simulation and inert fit checks only**

The 2S model tripped on 336 of 432 simultaneous peak loads. For the same demand the 3S version cleared all 432 short tests while keeping the 4.50 A limit. It still shuts down under sustained overload. **Keep this variant unpowered.** The custom protected pack and matched charger have no supplier approval. X01 can inhibit servo power while the processor remains armed. There is no evidence yet for a 90% physical success rate.

[Kit changes](kit.csv) · [Custom parts](make.csv) · [Lead changes](leads.csv) · [Physical checks](../../bench/README.md#y-3s-source-and-slide) · [Test results](../../results/y-study.json)

In the [local lab](http://127.0.0.1:8790/), open **Digital twin → Motor rail → 3.3 V · Y 3S pack → 3S bay**. Toggle **Inside pack** for the space study. Drag **Withdraw** to see connector separation. The general studio and catalog still show O. In **Logic**, compare **Y · Pack** with **Y · Trip time**.

![Battery bay, guides and removable assembly](../../renders/Y-bay.jpg)

## What changes on the chassis

Start from [O](../integrated/README.md) with paired Q probes and the [X01 circuit](../drain/kit.csv). Replace D001 and D011 through D015. Keep the D016 stop, D017 keeper and detents. The [bay assembly](Series.step) has 15 solids including the keel. Use the O coordinate system in mm.

| Drawing | Nominal geometry and interface |
| --- | --- |
| [Y01](Y01.step) | D001 with four Ø3.6 clearance holes at x = ±36 and y = ±22. |
| [Y12](Y12.step) | Two machined 6061-T6 guides. Rotate the second 180° about Z. Four B06 CB3-8 screws enter from below through the 3 mm keel. The M3 × 0.5 through threads have 5 mm nominal engagement. |
| [Y11](Y11.step) | 59 × 75 × 1.2 G10 skid. Check edge finish, flatness and travel on an inert gauge. |
| [Y13](Y13.step), [Y14](Y14.step), [Y16](Y16.step) | Installed silicone thicknesses including backing are 0.50 at each side, 2.50 at each end and 1.00 at the crown. |
| Y22 | Complete supplier assembly, 58 × 70 × 22.5 maximum, z = 4.2 to 26.7. Substitute [Space.step](Space.step) for the exterior to inspect the three cell envelopes, 53 × 42 × 2.6 protection allowance and 12 × 7 × 2.6 terminal allowance. |

The [CAD checks](../../series_fit.py) include solid intersections at the mounting screws. Rotating the opposite guide required matching the screw helix phase. The five internal gauges have 0.45 mm minimum distance to the outer surface. That allowance still has to accommodate real insulation, enclosure and production variation. The gauges establish space only.

The [installed and moving clearances](../../results/y-rigid.csv) include a 0.25 mm gap at the keeper. With the keeper removed the skid moves 116 mm toward −Y. The nominal top clearance is 0.30 mm and the side clearance is 0.50 mm. A test with 0.40 mm added at the crown detects contact. The [fit report](../../results/y-fit.json) combines CAD tests with conservative bounds against 1,506 fixed obstacles. It excludes dimensional stack-up, deformation, retention strength, detent operation and hand or tool access.

## Connector and harness

Use [Leads.step](Leads.step) with the bay. It contains four jacket sweeps, eight terminal tails and three connector gauges. The [route data](../../results/y-leads.json) and [generator](../../series_leads.py) supersede the four corresponding K paths for Y. The bay view shortens the fixed tails for visibility. Inspect the complete paths in Electronics.

The [XT30U manual, pages 4–5](https://www.rotorama.com/assets/docs/bae76e5fdfd79e5ff9e41b743533a9f2/47768-1/amass-xt30u-konektor-manual-en.pdf) gives 5.0 mm terminal pitch. K had 4.0 mm. The [mated drawing](https://www.rotorama.com/assets/docs/b44c1efac18d74bc06d6cbcc02bbcd47/45426-1/manual-xt30u-en.pdf) gives 20.1 ± 0.5 mm overall. Individual lengths of 12.4 and 13.7 imply 6.0 mm nominal engagement. The service study uses 5.5 mm height for the nominal 5.2 mm housing. Internal pins, keys, lead boots and chamfers need a physical check.

The two pack exits are at x = 6 and 11, y = −32, z = 26.7. The XF and XM tails are at y = −19.9 and +0.2, z = 36. The female housing moves with the slide. The model assumes separate support for the male housing. No mounting bracket has been designed. **Support both housings and keep tension off the leads.**

| Lead | Endpoints | AWG | Old cut → Y cut, mm |
| --- | --- | --- | --- |
| W001 | BAT.PACK to XF.PACK | 18 | 40 → 30 |
| W002 | BAT.GND to XF.GND | 18 | 40 → 30 |
| W003 | XM.PACK to F1.IN | 20 | 65 → 120 |
| W014 | XM.GND to BUS3.GND.3 | 20 | 75 → 130 |

The tightest modeled bend radius is 6.58 mm. Validate the cut allowances, terminal relief and wire specification with samples. At 0.025 mm sampling the minimum separation involving a changed lead is 0.504 mm between W003 and W014. The lower bound to rigid geometry outside the termination regions is 0.878 mm. In the [144-wire check](../../results/y-jackets.csv), the installed bay has 0.917 mm clearance to the nearest jacket outside its mating stub. The moving pack and skid clear fixed wires by 3.637 mm. The [connector sweep](../../results/y-service.csv) leaves 0.975 mm to W003. These bounds apply to the stated rigid trajectories. They omit vibration, flex, assembly errors and the hand supporting the plug.

## Source assumptions

* TB-Y22 and TB-Y50 are requests for a protected 3S1P assembly and a matched isolated off-board charger. [SIMPOWER](https://www.simpower.co.nz/custom-designed-built-battery-packs/) is a potential custom supplier. No orderable part, quotation or evidence of fit has been received for either. The request includes independent cell protection, balancing, temperature supervision and a 10 A pack capability subject to review. **Keep 2S and 3S hardware and chargers physically segregated.** The shared connector family can allow a wrong connection before software sees the voltage.
* The [Molicel P30B sheet](https://www.molicel.com/wp-content/uploads/Product-Data-Sheet-of-INR-18650-P30B-80111-2.pdf) gives 3.6 V nominal and 4.2 V charged per cell, 2.9 Ah minimum, 18.6 × 65.2 mm and 47 g maxima and 17 mΩ typical DC impedance at half charge. The 10.8 V nominal, 12.6 V maximum model scales the earlier balanced open-circuit curve by 1.5. A 60 g net mass increase centered at z = 15.45 mm represents one extra cell and a mounting allowance. Weigh the finished system and measure the source curve under load.
* The revised upstream path adds 3.75523 mΩ of warm wire and 0.40 mΩ across the pair of contacts at 1.2 mΩ each. The solver retains the original harness resistances and bundles this increase in its 105 mΩ source term. A factory limit of 100 mΩ at BAT leaves 0.845 mΩ spare. Measure all paths before relying on these results.
* B38's 12 V rating is below the maximum. The separate bench fixture candidate is [Carling VAB1SW0B-AZW00-0](https://www.digikey.com/en/products/detail/carling-technologies/VAB1SW0B-AZW00-0/5114763), a 24 V DC, 15 A DPST switch. Its panel cutout is 36.83 × 21.08 mm. Fixture proxies stop at the chassis boundary. Verify each complete path including adapters at ≤10 mΩ and check the RUN_OK pole at logic current. B23 fuse interruption, coordination, inrush and regeneration are open issues.
* Check [Pololu B56](https://www.pololu.com/product/2849), [B21](https://www.pololu.com/product/2851) and [TI INA260](https://www.ti.com/product/INA260) under the actual transient and thermal conditions. Their input ranges cover the nominal sweep. B21 output selection at 5.04–5.08 V requires measurement. The 5 A catalog figure depends on cooling.

## What the tests establish

![Paired simulations of input demand at the same per-cell voltage](../../renders/Y-source.jpg)

The [3,456 paired electrical cases](../../results/y-loads.csv) use eight modes with identical demand to [X](../../results/x-loads.csv). Each mode combines three cell voltages, three efficiencies, three servo settings, four servo load splits and both polarities of voltage and current error. At the peak, logic draws 1.54 A, the 3.30 V motor rail draws 2.30 A, and the servo load draws 3.00 A plus X01 bias and LEDs. The 300 ms screen checks controller response to modeled bus voltage and pack current.

| Peak load result | X, 2S | Y, 3S |
| --- | ---: | ---: |
| Open circuit voltage, V | 7.40 / 7.60 / 8.40 | 11.10 / 11.40 / 12.60 |
| Armed at 300 ms | 96 / 432 | 432 / 432 |
| Supply / overcurrent trips | 112 / 224 | 0 / 0 |
| Highest pack current, A | 5.328 | 3.439 |

Y reached minima of 4.948 V logic and 4.839 V at the servo terminals, or 4.803 V with an extra 12 mΩ in the shared servo path. B21 delivered up to 3.027 A with 4.129 V minimum modeled input margin. These are DC calculations. The sweep cannot resolve switching transients or establish a continuous current rating.

The [low-charge sweep](../../results/y-source.csv) uses 3.432 V motor supply, 85% efficiency and 5.08 V servo supply. It steps open-circuit voltage from 10.2 to 12.6 V by 25 mV. With a 105 mΩ source and 10 mΩ per switch, 10.775 V was the first point where all 12 combinations passed. At 150 mΩ the first pass rose to 10.950 V, then 10.975 V with 20 mΩ switches. These are comparison points for the stated model. Individual cell protection remains essential.

The dedicated [three_series_3v3 build](../../results/firmware-three-series.json) uses verified PWM, metering and the external 3.3 V motor rail. The 4.50 A limit has no 200 ms boost. The running limits are 10.05–12.825 V with 0.05 V and 0.05 A allowances applied toward earlier cutoff. The thresholds constrain operation only. The controller rejects an 8.4 V reading on the first tick. The binary was compiled without upload.

![Compiled controller responding to sustained bench demand](../../renders/Y-duration.jpg)

In the [sustained test](../../results/y-duration.csv) a fixed load begins at 100 ms, with 11.10 V open circuit, 3.432 V motor rail, 85% efficiency, 31 °C probes and synthetic tachometer and encoder input. The controller receives quantized meter readings with +0.049 V and +0.049 A bias. It trips at 4,440 ms on its existing excess-energy limit, 120 J above a 10.4 W allowance. **The overload lasted 4.34 s before shutdown. The permitted duty cycle still needs bench testing.**

### Motion and convergence

[Initial trials](../../results/y-initial.csv) passed 702 of 704 intended short missions. Both misses came from seed 1630193 during yaw with a 1 ms step. They disappeared at 0.5 and 0.25 ms. For pure turns on the Y configuration only, the [controller](../../src/control.h) adds 0.04 times absolute normalized yaw to the duty ceiling. At 0.86 yaw this raises the motor command from 0.5074 to 0.5370. Ramp and stall timeout are unchanged. [Regression tests](../../test_series.py) include a frozen encoder and [both beam widths at all three timesteps](../../results/y-turn.csv).

The [repeat run](../../results/y-missions.csv) passed 704 of 704 intended missions across 320 reused simulated builds. Peak pack current was 1.488 A, minimum bus 10.729 V and minimum servo rail 4.949 V. Median energy increased 1.564 J against X. The 96 separate fault trials ended with the servo supply and torque commands off. **The processor still lacks a return signal for the X01 trip.** A stuck-contact injection in the live lab cut servo power while the drive controller stayed armed. Hold motion testing pending a verified shutdown path.

## Replay

Use the [V2 environment](../../README.md) from the TitanBot V2 directory. The CAD and route checks use the existing integrated meshes and Q harness. The comparison uses the archived X and first Y mission records. To repeat the original Y control, run `python verified_trials.py --initial-3s` and compare `results/y-first-missions.csv` with `results/y-initial.csv`. Keep the original evidence intact.

```text
python project.py firmware
python series_fit.py
python series_pack.py
python verified_trials.py --series
python series_pack.py --refine
python series_pack.py --report
python project.py test
```

[Fit and asset hashes](../../results/y-fit.json) · [Source model](../../series_pack.py) · [Regression log](../../results/regression.txt) · [Qualification plan](../../bench/README.md#y-3s-source-and-slide)
