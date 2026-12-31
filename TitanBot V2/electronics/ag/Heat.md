# AT · AG01 heat and assembly checks

30 December 2026 · Unbuilt · Dimensions in mm · Temperatures in °C

[AU · Current logic cooler](Cooler.md) adds a top path to the logic module and a vented guard on the tray. The three earlier layouts remain available as bare-board controls. Choose **AT · No heat sink** for the AT results below.

Open [Heat](http://127.0.0.1:8790/#heat). Start at 45 °C with still air and choose **Stop · logic stays at 1.54 A**. Compare the previous layout, the rerouted layout and the rerouted layout with wider links. Switch to **First minute** for the turn-off event. Use **Drive** to see both estimated junction temperatures while operating the virtual robot.

## What still needs attention

An actuator stop can leave the logic converter dissipating heat. With a 45 °C start, 85% efficiency and no credit for forced airflow, the projected steady junction at 1.54 A is about **123 °C** on the new card. This leaves little room below the 125 °C operating screen. Changing the assumed thermal spreading area or the internal package path can reverse that result. The blower tachometer alone cannot establish cooling.

In the [logic-only sensitivity study](../../results/at-logic.csv) with the same assumptions, the estimated current at the junction screen changed as follows. All four links to each board are included.

| Layout | Tinned copper diameter | Nominal deck area | Half the area |
| --- | ---: | ---: | ---: |
| Previous | 0.68 | 1.426 A | 1.232 A |
| Ground rerouted | 0.68 | 1.510 A | 1.294 A |
| Ground rerouted | 0.81 | 1.579 A | 1.340 A |

These crossings assume 12 K/W between the junction and ground lands. Raising that assumption to 24 K/W with nominal deck area puts the last crossing at 1.301 A. These numbers cannot serve as current ratings. Keep sustained maximum logic demand and operation near 45 °C outside the proposed operating envelope until measured on a prototype. Review [all 2,916 steady cases](../../results/at-limit.csv), including cases where the thermal equations extrapolate past 125 °C. No behavior beyond the rating is qualified.

## Fit the two power boards

Both boards have four vertical links. Put AG01-L at Y −22.5 and AG01-S at Y +22.5. Confirm the silk and R1 value against the [population table](README.md). Swapping these boards would put the wrong voltage on both loads. Leave J1 position 1 vacant. The middle motor board has a different installation.

Use [Belden 8020](https://www.belden.com/products/cable/electronic-wire-cable/lead-wire-hook-up-wire/8020) solid tinned 20 AWG wire, [8020 000100 from DigiKey](https://www.digikey.com/en/products/detail/belden-inc/8020-000100/7006800). The eight [modeled links](../../results/at-links.csv) are 0.81 nominal diameter and 11.60 finished length. Allow temporary extra length for handling. The 7.00 free span is above the deck. Projection is 0.80 below AF01 and 0.625 above AG01. Check actual board thicknesses and solder access before cutting.

1. With power disconnected, inspect the plated holes on both boards. Verify the finished wire diameter, straighten the stock and deburr the ends. Reject dented or bent stock. Check that each wire slips through each individual hole without scraping. Install the rear headers and [check the two pockets under AF07](../../fabrication/compact/Connectors.md) first.
2. Fit and inspect the two underside probe bonds on each AG board before closing the carrier. Seat the board flat. Start the two M1.6 × 5 fasteners without clamping it. Check thread depth, screw clearance, probe leads and seating. Keep both ends of each link accessible at the bench.
3. Insert **all four links loose** through both boards. Center the row between the limits of free travel in both axes. Recheck with the screws seated. All four wires should still lift and slide individually. If any bind, stop and inspect the hole pattern and carrier. Keep the links straight. Never force the screws to align the holes.
4. With the assembly supported, tack opposite ends of the row, check flatness and free movement of the remaining wires, then finish both ends. Inspect for solder bridges and verify the two grounds, RAW or ACT input and V5 or VS output against the [pin map](../deck/contacts.csv). Check the two outputs separately before connecting electronics. Establish the fastening torque with sample parts.

The [alignment sweep](../../results/at-align.csv) holds identical perturbations across fixed pins, loose pins and centered loose pins. The nominal radial hole allowance is only 0.12. At ±0.12 placement, ±0.05 hole location per axis on each part, ±0.30° residual yaw and 1.05 finished holes, 740, 2,367 and 2,400 of 2,400 cases respectively cleared. The centered calculation splits opposite extremes with a common translation, then tests both screw shanks and the four straight links against holes and the rounded carrier slot. At ±0.20 placement, ±0.10 hole errors and 1.00 finished holes, 75 centered cases still failed. This is a reproducible geometry comparison. It excludes plating defects, lead curvature, thermal expansion, operator precision and actual insertion force.

## Thermal design and verification

[TI’s TPSM63606 data sheet](https://www.ti.com/lit/ds/symlink/tpsm63606.pdf) gives a 125 °C recommended junction upper limit, a 22.6 K/W evaluation board result and 33.1 K/W on a 75 × 75 four-layer test board. Neither board represents this installation. The new 20.32 × 17.78 cards connect AGND pins 6 and 11 to PGND pad 19 on top, retain eight 0.20 thermal via drills under U1 and add a top ground pour. The [geometry comparison](../../results/at-copper.csv) reads the filled KiCad sources. Top ground area before subtracting drills increased from 31.9 to 249.3 mm². Both [AGL](../../exports/cam/AGL/AGL-job.gbrjob) and [AGS](../../exports/cam/AGS/AGS-job.gbrjob) jobs now explicitly specify 35/70/70/35 µm copper. The proposed four-layer stack uses 0.16 prepregs, a 1.0048 core and 0.02 masks. Confirm the stack, registration, filled vias, paste and finished plating with the assembler before ordering.

[Finite-volume solver](../../ag_heat.py) · [Dynamic model](../../ag_plant.py) · [Grid refinement](../../results/at-grid.csv) · [Reduced model comparison](../../results/at-reduction.csv)

- Four coupled sheets follow the actual filled polygons, traces, lands and drills. Axial conductance includes a nominal 17.5 µm copper barrel wall. The material assumptions use 400 W/mK copper, 0.23 W/mK FR4 and 10 W/m²K natural convection following [TI AN-2020](https://www.ti.com/lit/an/snva419c/snva419c.pdf). Volumetric heat capacities of 3.45 and 1.665 MJ/m³K, 0.18 J/K per module and the deck capacity are estimates.
- The [previous AGS source](../../results/at-7d90656.pcbdata) is frozen from commit 7d90656. The comparison holds the proposed stack constant. The thin control substitutes 35 µm inner copper as in the old default job. At 40 W/m²K with the deck temperature fixed and a 0.10 grid pitch, the calculated pad rise per watt was 33.15 K with the previous routing, 29.56 K with new routing and 27.57 K after changing wire. This comparison isolates board heat spreading. Junction and deck rise are additional.
- The coupled model uses a shared 28 cm² deck region with 8.4 J/K heat capacity. Its upper coefficient follows the selected cooling level and its lower coefficient is 10 W/m²K. AG01 underside convection is 3 W/m²K. The top coefficient spans 10–80 W/m²K. The Drive model scales from 10 to 40 with simulated delivered flow. These are boundary assumptions. There is no measured relation between fan speed and local heat transfer.
- Both modules discharge through the modeled ground lands. Internal package resistance spans 6–24 K/W. These are sensitivities. TI’s [package thermal metrics](https://www.ti.com/lit/an/spra953d/spra953d.pdf) explain why a characterization parameter cannot simply stand in for a thermal resistance. The model omits direct module-top and PEEK heat sinking. Ideal solder joints and pure copper links can overestimate heat removal. The deck receives an assumed 35% of motor converter loss. Motor card sensing retains the earlier regional model.
- The 0.14 mm mesh is projected into a smaller system using the heat source and link temperatures as inputs. Energy balance is checked on the full grid. Compare unit power and unit deck-temperature responses at three airflow levels, both steady and transient. The numerical comparison does not bound modeling error.

## Load histories and physical test

The [energy challenge](../../results/at-trips.csv) starts with a cold board and a working tachometer. A constant 11.4 V open-circuit supply feeds the existing DC network at the high settings, including 1.54 A logic, 2.30 A motor demand, 3 A servo demand and opto, bleed and leakage currents. The host build of the C++ controller receives those bus measurements and simulated sensor samples every 10 ms. The energy limit stops the command after 4.27 s. The fixture assumes immediate removal of actuator power at that point. The bench must verify actual gate delay and residual demand.

**Heat** compares two post-stop assumptions. Logic stays at maximum with 85% efficiency or falls to 0.944 A at 90%. The overload control ignores shutdown to expose the effect of holding the load. Its trace ends at the first sampled 125 °C crossing. The bond trace is the maximum of four simulated underside surface temperatures. The controller samples lagged and quantized sensors. A surface crossing of 62 °C is only a diagnostic marker. **Drive** uses the existing instantaneous power demand and 90% logic and servo efficiency. Its safety inputs use the separate simulated bond locations. Neither mode commands hardware.

Before raising load, use a current-limited bench source and independent shutdown. Check both no-load outputs first. Record input and output power, both underside sensors, top case temperature, ambient, blower speed, local air velocity and the actual time to remove actuator current. Characterize the logic board separately after a stop. Start with low power. Stop for unexpected rise, a detached sensor, wrong voltage or loss of airflow. Use measured thermal response and uncertainty to establish an operating envelope before any high-load or blocked-flow work. Keep [physical qualification records](../../bench/README.md) separate.

Regenerate with the V2 compact pipeline. For the thermal portion after board fill, model export and CAM generation, run `python ag_heat.py`, `python ag_links.py`, `python ag_study.py` and `python -m unittest test_at`. The lab needs the generated at-model.json. No physical measurements have been supplied.
