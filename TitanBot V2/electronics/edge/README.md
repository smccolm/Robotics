# AA01 · Paired jaw control

Reviewed 30 December 2026. **Unbuilt engineering option.** This board addresses mismatched commands during interrupted writes. An abrupt loss of permission can still release a load. Keep an independent catch under the payload. See the [bench plan](../../bench/README.md#aa01-paired-jaws).

[Drawing](../../exports/Edge.pdf) · [Schematic](Edge.kicad_sch) · [PCB](Edge.kicad_pcb) · [CAM](../../exports/cam/edge/) · [55 placements](parts.csv) · [Kit changes](../../fabrication/edge/kit.csv) · [STEP](../../fabrication/edge/Edge.step)

In **Digital twin → Motor rail**, select **3.3 V · AA paired jaws** and inspect **Servo PCB**. In **Logic**, select **AA · Jaw pulses** or **AA · Power loss**. The lab opens on O. AA replaces Z01 only. Retain the [Z02 permit circuit and wiring](../loop/README.md), [Y pack and tray](../../fabrication/series/README.md) and underlying O drivetrain. Use the matching `edge_3v3` controller image. A5 high moves U1 from 0x40 to 0x60 to distinguish these configurations. This address check cannot verify the installed components.

![Simulated AA board on the servo deck](../../renders/AA-board.jpg)

## Why share an edge

Z updates the two jaws separately. A STOP after seven data bytes can apply a new left width with the previous right width before readback detects the error. AA encodes the handoff between the jaws in one variable byte, LED1_OFF_L. LED1_OFF_H remains 1. The [encoder](../../src/edge.h) inherits Z's slew limit and pan rules. [Firmware](../../src/main.cpp) writes 16 data bytes at setup, 12 per update and verifies all 16. Readback still matters for detecting failures.

| Signal | Nominal 50 Hz frame | Function |
| --- | --- | --- |
| P1 | 160 to 449–494 ticks | Ends the left pulse and starts the right pulse |
| P2 | 440 to 774 ticks | Fixed window covering every intended handoff |
| U18 output | P2 high and P1 low | Feeds U5 pin 10 |
| J5 and J6 | U5 gates both with RUN | Left 289–334 ticks, right 280–325 ticks |

A full pair spans 614 ticks, or 2998.047 µs. The fixed sum trades independent adjustment for a shared update. Check both mechanical stops, especially the shortest right command of 1367.19 µs. P2 starts at least nine ticks early. A missing P1 can leave a right pulse as long as 334 ticks. A stuck U18 output, P1 line failure or asymmetric cable fault can bypass the expected relationship without changing any register. There is no independent pulse monitor at the servo connectors.

The [NXP PCA9685 data sheet](https://www.nxp.com/docs/en/data-sheet/PCA9685.pdf) Rev. 4, sections 7.3.2–7.3.4, informs the STOP and end-of-low timing assumptions. The [TI SN74LVC1G58 data sheet](https://www.ti.com/lit/ds/symlink/sn74lvc1g58.pdf), tables 4-1 and 7-1, defines the pin order and logic. Pin 1 takes P1, pin 3 takes P2 and pin 6 is grounded. U18 is [SN74LVC1G58DBVR](https://www.ti.com/product/SN74LVC1G58/part-details/SN74LVC1G58DBVR). C20 is [Murata GRM188R71H104KA93D](https://www.digikey.com/en/products/detail/murata-electronics/GRM188R71H104KA93D/587143), 100 nF.

## Interrupted writes

| Same simulated input on each board | Z | AA |
| --- | ---: | ---: |
| Mixed pairs among [623,493 before/after/STOP combinations](../../results/aa-prefix.csv) | 185,536 | 0 |
| Mixed pairs among [12,288 byte-seven timing cases](../../results/aa-phases.csv) | 384 | 0 |
| Mixed pairs in 32 interrupted releases | 32 | 0 |

The first screen covers 219 old and 219 new offsets at each whole-byte STOP from 0 to 12. This includes changes larger than the controller normally permits. The second tests +96 to +100 µs at 4096 clock phases under three timing assumptions. A complete new pair can still pass before shutdown. Neither test excludes partial bits, corrupted bytes, an unexpected reset or a hardware fault.

![Calculated signals at the two servo connectors](../../renders/AA-scope.jpg)

The [ngspice circuit](edge.cir) gives 1601.57 and 1396.48 µs with a 17.47 ns gap at 1.65 V. It uses behavioral logic and assumed 90 and 500 pF connector loads. Measure both actual thresholds and cable delays before drawing timing conclusions.

## Abrupt removal of RUN

Cutting output permission is a separate failure mechanism. P1 and the derived right pulse now occur sequentially. A cut can leave one complete pulse and one shortened or missing pulse. The [timing sweep](../../results/aa-cut.csv) assumes a decoder accepts widths of at least 1000 µs and otherwise retains its previous command. The sweep covers 219 offsets and 3200 interruption times per offset. These are selected inputs, with no probability distribution.

| Across 700,800 grid points per design | Z | AA |
| --- | ---: | ---: |
| Exactly one complete pulse | 24,849 | 323,570 |
| Absolute pair sum error above 100 µs | 102,584 | 174,778 |
| Largest absolute error | 1000 µs | 627.93 µs |

![Last pulse widths as permission falls](../../renders/AA-loss.jpg)

The board reduces the largest error but **increases the number of affected cutoff times**. The [trace](../../results/aa-loss.csv) shows the +100 µs case. Measure the decoder on each actual servo. A vehicle with a suspended load needs independent retention through power loss.

## Installed checks

* [ERC](../../results/edge-erc.txt), [DRC](../../results/edge-drc.txt), schematic connectivity and routed lands agree. The [500-solid assembly](../../results/aa-cad.json) has no detected overlap. Each of U18's six leads touches its package and intended land. Among [144 wires](../../results/aa-fit.json) the modeled jacket clearance lower bound is 0.496 mm. B31 has 0.809 mm at the exit. The rigid gap at U02 is only 0.132 mm before tolerances.
* In [432 simultaneous load cases](../../results/aa-loads.csv) at 3 A servo and 2.30 A drive demand over 300 ms, the model remained armed. The highest pack draw was 3.442 A. The lowest servo and logic voltages were 4.839 and 4.948 V. This short test gives no continuous rating.
* The [board heat study](../../results/aa-heat.csv) assumes 2 mW extra dissipation at U18. The hottest modeled running pad was 67.32 °C. With monitoring defeated, an undetected closed discharge path reached 139.86 °C, and three reached 226.39 °C. These fault cases fail the thermal check. Verify the monitor and cutoff independently.
* In [800 motion cases](../../results/aa-missions.csv), all 704 intended tasks passed and all 96 injected failures latched off. The model latches individual jaw commands at their falling edges during steady operation. Power state and startup acceptance still use 10 ms boundaries. In [27 trip tests](../../results/aa-trips.csv) with the [AC carrier](../../fabrication/rear/README.md) fitted, travel after fault onset reached 27.99 mm or 14.88° in separate cases. An interlock cannot eliminate coasting.

## What happened to the load

The [MuJoCo study](../../edge_payload.py) copies the state of a moving robot two seconds into a 50 g trial. Traction torque goes to zero. The controller stops issuing commands. The jaws keep the current pulse pair unless a shortened pulse reaches 1000 µs. The model then removes active servo stiffness at the computed cutoff, preserving passive damping. The integration step splits at the cutoff. Each branch ends at 500 ms or 25 mm of vertical drop relative to the chassis.

| Remaining torque assumption | Z drops | AA drops |
| --- | ---: | ---: |
| Immediate torque loss | 0 / 16 | 0 / 16 |
| Measured-in-model operating current, three paths, 4.8 V cutoff, up to 0.276 ms | 0 / 144 | 0 / 144 |
| 150 mA, one path, 2 V cutoff, 6.639 ms | 14 / 144 | 6 / 144 |

Both the 0.50 and 0.25 ms integrations classified every run the same way. [Raw data](../../results/aa-payload.csv) contain both resolutions. [Summary](../../results/aa-payload.json) counts each resolution separately. The six AA drops all used seed 1630006, at 1001, 1200 and 1450 µs in both beam settings. The 25 mm crossing shifted from 220.64 ms to 215.89 ms at the finer resolution. Repeated beam settings reuse simulated assemblies. These counts cannot estimate field reliability.

The two discharge assumptions use a constant load on 470 µF, 48.25 Ω per discharge path and a 150 µs switch tail from 5.06 V. Full torque at low voltage is a sensitivity test. Neither the discharge current nor the decoder threshold has been measured on a servo. The simulated 50 g loss warrants a physical retention feature and a guarded test even if the measured tail proves shorter.

## Reproduce

Use the [project environment](../../README.md) with KiCad and ngspice in the pinned toolchain. Run these from the V2 directory. The first command refreshes motion trials, the second refreshes cutoff branches and the third assembles the study from existing layout, thermal and SPICE outputs. For a complete regeneration use `python project.py rebuild`.

```sh
python verified_trials.py --edge
python edge_payload.py
python edge_study.py
python -m unittest -v test_edge test_loop
python project.py lab
```

The [ESP32-S3 build record](../../results/firmware-edge.json) identifies the resulting binary. No firmware was flashed. No hardware was powered or qualified.
