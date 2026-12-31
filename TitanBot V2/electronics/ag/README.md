# AG01 · Logic and servo power

31 December 2026 · Engineering prototypes for AF01 · No physical evidence

[AU · Retained logic cooler and service lift](Cooler.md) · [AT · Thermal study and link installation](Heat.md) · [Interactive comparison](http://127.0.0.1:8790/#heat)

![Simulated junction estimates and bond temperatures at actuator cut](../../renders/heatAT.png)

## One layout, two setpoints

| Position | L at Y −22.5 mm | S at Y +22.5 mm |
| --- | --- | --- |
| KiCad and PDF | [AGL](L/AGL.kicad_pro) · [Schematic](../../exports/AGL.pdf) | [AGS](S/AGS.kicad_pro) · [Schematic](../../exports/AGS.pdf) |
| Fabrication | [CAM](../../exports/cam/AGL) · [Population](L/parts.csv) | [CAM](../../exports/cam/AGS) · [Population](S/parts.csv) |
| J1 pins 2 / 3 / 4 / 5 | RAW / GND / GND / V5 | ACT / GND / GND / VS |
| R1 / R2 | 40.2 kΩ / 10 kΩ | 42.2 kΩ / 10 kΩ |
| Ideal voltage | 5.02 V | 5.22 V |

Both cards fit the [same envelope](../../fabrication/compact/AG01.step). They are electrically different and mechanically interchangeable. Label the boards on receipt and measure each regulated output before attaching the controller or servos. J1 position 1 is vacant. Four short soldered links run vertically to the matching AF01 pads. EN/SYNC connects to the input locally. The motor board in the middle remains the [Pololu 2849](https://www.pololu.com/product/2849). Inspect deck orientation against [contacts.csv](../deck/contacts.csv). Fit both thermal probes to the underside of each converter. Calibrate the board-to-junction offset under load.

## Selection and manufacturing review

The earlier [Pololu 2851](https://www.pololu.com/product/2851) needed selection by measured setpoint. At the same 11.4 V battery, 3 A servo load, 1.54 A logic and 2.30 A motor demand, the earlier selected 5.04 V source gives 4.806 V at the lowest servo terminal with the [BD wiring](../../fabrication/compact/Host.md). AG01 gives 4.986 V nominal there. The [RECOM RPM-6.0](https://g.recomcdn.com/media/Datasheet/pdf/.fSsH8a5Y/.td51e9ec9f8532ef81853/Datasheet-282/RPM-6_0.pdf) was also considered. An adjustable integrated-inductor [TI TPSM63606RDLR](https://www.ti.com/product/TPSM63606/part-details/TPSM63606RDLR) fits the mounting pattern with one R1 change. Only the topside legend and population need to distinguish the boards. This adds an assembly expense. Quote the pair together before deciding whether it is economical.

Follow [TI SLVSGB4B](https://www.ti.com/lit/ds/symlink/tpsm63606.pdf), especially table 6-1, table 8-1, the 5 V application, layout guidance and RDL0020A land and stencil drawings. Use C1/C2 10 µF 50 V X7R, C3/C4 47 µF 10 V X7R, C5 22 pF and R3 13 kΩ. Check at least 25 µF effective output capacitance after bias, temperature and aging. The model assumes the nominal 1 MHz operating point. Validate switching noise with the on-board radio and encoder active. SW, VCC, PG and NC have isolated pads. RBOOT and CBOOT are linked. VLDOIN senses the output. Both analog ground pins connect directly to pad 19 under U1 and the upper ground pour.

* Board 20.32 × 17.78 mm. Model thickness 1.5748 mm. Check the actual thickness against screw engagement and pin projection. Specify four-layer FR4 with 35 / 70 / 70 / 35 µm finished copper. In1 and bottom are GND. In2 has isolated input and output pours. Confirm clearances, stackup and finished hole tolerances in DFM.
* U1 pin 1 is at lower right on the front, beside the silk dot. Position file shows 180° from the TI top view. Check orientation on the contract assembler's preview. Require filled, planarized, copper-capped thermal vias in pads, including the eight 0.20 mm drills under U1. Review 0.125 mm stencil and reduced pad apertures. Check X-ray voids, solder bridges, exposed-pad bond and actual coil clearance.
* KiCad's [logic](../../results/AGL-drc.txt) and [servo](../../results/AGS-drc.txt) checks include schematic parity. Symbols encode passive pin connectivity. A clean result cannot establish compensation, thermal performance, alternate-assembly correctness or supplier acceptance.

## Electrical limits

The [DC screen](../../results/ag-dc.csv) solves the AF01 deck, copper returns, cables, contacts, switch drops and 3S source at four channel splits per row. The converter itself uses an ideal setpoint and a 14 mΩ allowance. These are engineering assumptions. The [servo rating](https://www.adafruit.com/product/1143) sets a 4.8 V floor. The downstream [TPS22990](https://www.ti.com/lit/ds/symlink/tps22990.pdf) imposes a 5.5 V operating ceiling. Check the logic supply separately at its loads.

The sensitivity envelope uses 0.1% feedback resistors drifting oppositely by 25 ppm/K over 50 K, 10 nA FB error, a 1% reference term and 20 mV static uncertainty. The reference test conditions differ from the installation. These corners do not define guaranteed production limits.

* [Adverse results](../../results/ag-power.json) for 150 mΩ pack resistance, 20 mΩ switches, 80% copper and 20 mΩ servo contacts gave minima of 4.860 V servo and 4.861 V logic across the 36 sampled combinations at 11.2–12.6 V open circuit. Two of nine adverse 11.1 V combinations still trip the supply monitor. Keep protection enabled. Measure cold, aged and discharged pack resistance.
* The module's 6 A nameplate exceeds the modeled 3.030 A peak including overhead by 2.97 A. At 85% efficiency continuous operation here would dissipate 2.84 W. A 45 °C ambient and 125 °C junction ceiling require no more than 28.17 K/W. [Cooling table](../../results/ag-cooling.csv). The small board has no measured thermal resistance. Do not assume TI evaluation board performance.
* [Load-step sensitivity](../../results/ag-step.csv) assumes a delayed current response, 10 mΩ ESR and only 25–75 µF effective local capacitance. It excludes downstream storage, cable inductance, compensation and actual load dynamics. Only 28 of 54 combinations stay in the window. This charge-balance calculation gives a bound. It cannot predict success rates or substitute for a measured waveform. Scope startup, brownout, hard cutoff, overshoot, regenerative current, rail sequencing and simultaneous servo steps before a build decision.

The [AJ01 paired transient study](AJ.md) uses the new host board, actual pad locations, leakage, a swept inductance model and a separate ngspice calculation. With just 1 µF assumed at each remote servo, the reservoir still allows large excursions. The [AK cable study](../ak/README.md) repeats the comparison with estimated loop inductances and a local bypass at each servo.

Regenerate the KiCad inputs with `python ag_board.py`, then run `toolchain/ag.sh` in the project KiCad container. Run `python guard_trials.py ag` and `python ag_power.py --report` after the AF host and plane solve. The [motion results](../../results/ag.json) cover the coupled controller and rigid mount assumptions.
