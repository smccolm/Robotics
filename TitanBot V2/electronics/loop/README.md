# Z · Drive cutoff on loss of servo health

Engineering study reviewed 30 December 2026. **Unbuilt.** Use the [qualification plan](../../bench/README.md#z-drive-return) before any hardware decision. The optional Z configuration uses the proposed [Y battery and slide](../../fabrication/series/README.md), the O wheel assembly and Q temperature probes. The standard lab still opens with O. No field reliability claim or release for powered use follows from these runs.

[Z01 drawing](../../exports/Loop.pdf) · [Z02 drawing](../../exports/Return.pdf) · [Kit changes](../../fabrication/loop/kit.csv) · [Z01 STEP](../../fabrication/loop/Loop.step) · [Z02 STEP](../../fabrication/loop/Return.step) · [Two new leads](../../fabrication/loop/ReturnLeads.step)

## What failed

On [Y](../../results/z-series-motion.csv), forcing the normally closed U9 contact shut while driving cut servo power. The controller still commanded 35.4% wheel duty 850 ms later. Releasing the contact could allow the circuit to reset after a normal stop. The original controller had no way to distinguish a healthy servo supply from a tripped monitor.

On [Z](../../results/z-loop-motion.csv) the same contact event pulls down the signal that permits motor drive. Both boards see it through the existing actuator switch. The controller also records a loss of permission. Clearing the injected fault and sending STOP and ARM cannot clear that record.

![Simulated drive response at the same forward command](../../renders/Z-cutoff.jpg)

## Circuit and assembly changes

1. Replace X01 with [Z01](Loop.kicad_pcb). Retain the X board spacers, film and B31 pull-up procedure. The [53 placements](parts.csv) include [U17](https://www.ti.com/lit/ds/symlink/tlv809.pdf), a TLV809K33DBZR supply supervisor, and local bypass capacitors C18 and C19. U17 alone clears [U15](https://www.ti.com/lit/ds/symlink/sn74lvc1g74.pdf). Losing the actuator request leaves the trip stored while the logic rail remains healthy.
2. [U16](https://www.ti.com/lit/ds/symlink/sn74lvc2g08.pdf) qualifies the inverted latch output with RESET_N twice. SAFE disables U7 and clears the PWM gate locally. SEND drives the separate outgoing loop through [R12](https://www.digikey.com/en/products/detail/yageo/RC0603FR-07150RL/726958), 150 Ω, 1%. A load on the long wire does not directly load SAFE. Both gates still share a package and supply.
3. Replace the permit board with [Z02](../return/Return.kicad_pcb). The [SN74AHCT132N](https://www.ti.com/product/SN74AHCT132/part-details/SN74AHCT132N) retains the PDIP-14 pinout and adds Schmitt inputs for the slow decay of an open wire. Keep the local 10 kΩ pull-down at R2 and the separate carrier pull-down at R4. An asserted ENABLE alone cannot release either sleep input. Both SLEEP and RUN_OK must be checked at the actual receivers.
4. Use only the Z [return_3v3 firmware target](../../platformio.ini) with this combination. The new supply and cutoff depend on the independent Y restrictions. The [build digest](../../results/firmware-return.json) records compilation without upload.

![Z01 component side in the simulator](../../renders/Z-board.jpg)

### Harness change

**Remove the old V33 feed to the switch.** CUT.V33 in the old coordinate system names the physical switch terminal. Relabel it CUT.LOOP. Driving it from V33 could mask a loss of permission. Insulate unused BUS6.V33.4 and BUS13.RUN_OK.1. Retain the actuator pole separately.

| Circuit | Installed endpoints | Cut length |
| --- | --- | ---: |
| W087 | Z01 J7 to CUT.LOOP | 230 mm |
| W119 retained | CUT.RUN_OK to BUS13.2 | 215 mm |
| W120 retained | BUS13.3 to Z02 J1.6 | 85 mm |
| W118 | Z02 J1.7 to carrier J4.9, GPIO39 | 125 mm |

J1.7 is a separate through-wire after two unused positions on the row. J1.6 and J1.7 join on Z02. This places the controller input downstream of the hardware receiver. See the [wire list](../../fabrication/loop/leads.csv) and [ten switch and continuity cases](../../results/z-loop.csv). Opening W087, W119 or W120 drops both inputs. Opening W118 alone leaves Z02 high and depends on the processor disabling ENABLE. A simultaneous hung processor defeats that protection.

The model uses a conservative 0.86 mm jacket envelope for [Adafruit 3164](https://www.adafruit.com/product/3164) with published 0.8 mm OD and 331 Ω/km. The black purchased jacket is shown in circuit colors. The 2.95 mm sleeve on the Z02 tail represents the installed jacket. Confirm the strip, solder fillet and strain relief on a sample. The [first routing check](../../loop_fit.py) led to a revised W118 approach above the tool bridge. The final [lead sweep](../../results/z-route.json) gives 0.590 mm minimum wire separation at W087/W038, 0.770 mm lower bound to checked solids and 26.0 mm clearance from the battery sweep. The [Z01 fit](../../results/z-fit.json) covers 144 routed wires, with 0.496 mm lower bound to jackets and a 0.132 mm rigid gap at a spacer. That rigid gap needs a tolerance review. CAD envelopes omit solder growth and bundle movement.

![W087 outgoing signal across the deck](../../renders/Z-send.jpg)
![W118 returning to GPIO39](../../renders/Z-wire.jpg)

## Timing and limitations

- [512 digital combinations](../../results/z-truth.csv) use both exported KiCad netlists. The [48 electrical cases](../../results/z-edges.csv) screen 3.15–3.45 V supply, ±50 mV ground shift, ±1% resistors, 90–500 pF line capacitance and assumed driver loss of 0.20 V plus 45 Ω. The receiver checks use the [AHCT132](https://www.ti.com/lit/ds/symlink/sn74ahct132.pdf) thresholds and [ESP32-S3](https://documentation.espressif.com/esp32_s3_datasheet_en.pdf) input limits. Minimum modeled high and low margins were 0.387 V and 0.257 V. An isolated input took up to 10.29 µs to fall through the test threshold. Check noise, contact resistance at sub-milliampere current, leakage, ground bounce and actual pull-downs.
- In the [ngspice model](loop.cir), U9 closes at 70 ms and the controller holds ENABLE high. The shared [DRV8833](https://www.ti.com/lit/ds/symlink/drv8833.pdf) sleep line drops below 0.5 V after 0.129 µs and the servo rail after 25.35 ms. The latch remains set through the fall of REQ at 32.17 ms after the fault. These [samples](../../results/z-scope.csv) use behavioral gates with ideal logic propagation and lumped wiring. The simulated edge cannot establish a physical stop time.
- A pre-existing closed contact initially admitted traction during the monitor delay. The [controller](../../src/control.h) now discards wheel demands for 70 ms after the first successful output publication. A new command must arrive after the hold. A held stick continuously sends fresh frames. The [ESP32 implementation](../../src/main.cpp) revokes permission on the falling edge, checks the input again at the permit timer and before restoring output, and reports return_lock. The hardware trip survives loss of request, the firmware lock survives STOP. Loss of logic supply or reboot can clear stored state. Recovery needs an independently inhibited restart and inspection.
- The [36 motion traces](../../results/z-trip.csv) compare nine Y controls with 27 Z trips. The Z cases span U9 closure, an open W118 and loss of RUN, three maneuvers and three injection times. All 27 ended locked and rejected rearm. At startup, the contact trip took 30 ms with zero wheel demand at the bridge. With the [AC carrier](../../fabrication/rear/README.md) fitted, the chassis shifted 0.325 mm during settling. Moving cases lost drive by the next 10 ms sample. Peak center displacement in the following 850 ms was 27.99 mm. A different turning trial reached 14.88° of additional rotation. These samples describe motion after fault onset. A full stopping envelope still requires measurement.
- [704 intended motion runs](../../results/z-missions.csv) passed the simulated criteria. The other 96 runs injected faults and failed the mission. All ended latched with torque and power disabled. **32 of 32 interrupted writes during release still delivered a mixed jaw pair.** The [timing study](../window/verified.md) explains why readback can arrive too late. This remains a release blocker.
- Of [3,456 load cases](../../results/z-loads.csv), all 432 short simultaneous stress cases stayed armed for 300 ms. Maximum pack draw was 3.441 A, the servo terminal minimum was 4.839 V and logic stayed above 4.948 V. The [thermal study](../../results/z-heat.csv) at 0.25 mm pitch and weak cooling gives 62.05 °C running and 135.41 °C with one permanently closed, undetected contact. The [hot startup model](../../results/z-pulse.csv) peaked at 64.47 °C across the tested grids when protection worked. Board pad temperatures depend strongly on the cooling and via assumptions. No component junction limit or continuous service has been validated.

![Behavioral SPICE scope](../../renders/Z-voltage.jpg)

## Reproduce and inspect

From the V2 folder, use the project Python environment with the existing native toolchain. The isolated controller has no connection to real motors.

```text
python project.py lab
```

Select **Digital twin → Motor rail → 3.3 V · Z drive return**. Open **Servo PCB → Deck fit** and select W087 or W118. With the virtual bench at neutral, use **Jaws checked → Arm**. Inject **U9 stuck closed** or **Open W118**, then clear the fault. The display distinguishes a restored GPIO39 level from a persistent drive lock. Use **Reset** between runs. **Logic → Z · Drive cutoff** compares Y and Z. **Z · Return voltage** shows the circuit trace.

For a full regeneration use the project electronics and firmware actions first. To replay Z alone from a prepared Y checkout, keep the stored KiCad outputs and SPICE summary or regenerate them with the toolchain below. Run the shell scripts and ngspice inside the project KiCad container at /work.

```text
python permit.py --loop
python window_board.py --loop
sh toolchain/loop.sh
sh toolchain/return.sh
ngspice -b electronics/loop/loop.cir
python window_copper.py --loop
python loop_study.py --spice
python window_install.py --loop
python loop_fit.py
python window_fit.py --loop
python verified_trials.py --loop
python drain_heat.py --loop
python loop_study.py
python -m unittest -v test_loop
```

[Z01 Gerbers](../../exports/cam/loop) and [Z02 Gerbers](../../exports/cam/return) include both outer copper and mask layers, board edges and drill data. Z01 also has internal copper and top paste. Review CAM, mounting tolerances, tooling and termination details with the intended fabricator. Both boards remain engineering samples.
