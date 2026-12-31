# AS · Fit and identify the deck plugs

30 December 2026 · Unbuilt · All dimensions in mm

Open [Connectors](http://127.0.0.1:8790/#connectors) and choose one of ten positions. Turn the slotted edge toward you. The inspection view turns lower headers upright. The triangle marks the pin 1 end of the row on the right. **Contacts** highlights the selected post and terminal in gold. **Withdraw** shows a straight 5.50 stroke. The cropped board, short wire tails and green solder gauges are inspection aids. See the [installed deck](Deck.step) for the complete geometry.

![Rear encoder housing and selected contact](../../renders/contactsAS.png)

## Fit the rear motor connectors first

Four posts on RL and RR projected 1.80 into the old regulator carrier. Each displaced [0.730 mm³](../../results/as-relief.csv) of solid material. Solder on the underside headers before fitting [AF07](AF07.step). Select **Rear pockets** to look up from the board at the two blind slots. Check both pockets on the manufactured part.

| Measure on AF07 | Design value |
| --- | --- |
| Slot centers relative to STEP origin | X −4, Y ±11.75, underside Z 0 |
| Slot length along Y × width × depth | 5.30 × 2.80 × 2.30, ends R1.40 |
| Stock above pocket | 0.70 |
| Nearest modeled M1.6 thread surface | 0.588 |
| Clearance to nominal post tip | 0.50 |
| Clearance above assumed Ø2.10 × 2.00 solder joint | 0.30 |

The production proposal is machined PEEK with finished threads. Use the [resin print](AF07.stl) for a fit check only. Measure actual joints from the top face of the board. Check that each slot covers both joints and that the carrier seats flat under its own weight with no witness marks. Stop if it rocks or contacts solder. Do not use the fasteners to pull it down. Check thread strength, pocket distortion and remaining wall thickness on a sample. The [tolerance screen](../../results/as-tolerance.csv) combines three joint radii, three heights, four lateral errors and three depth errors. 72 of 108 combinations had strictly positive gaps. The other 36 touched or interfered. The grid assigns no probabilities.

## Make and check each harness with the pack removed

Label both ends with the station code before taking a second cable out of its tray. Start with the motor serial or corner mark on the [cradle](Cradle.md). FL and FR are the robot's front left and front right. The gripper is at the front. Use the PCB face named below. Match the long line to the slotted wall and the triangle to cavity 1. Confirm the numbering on the real part, especially when looking into the opposite face of the housing.

| Code | PCB face | Pin 1 | Pin 2 | Pin 3 | Pin 4 |
| --- | --- | --- | --- | --- | --- |
| FL | Lower | FL.A upper | FL.B lower | | |
| FR | Lower | FR.A lower | FR.B upper | | |
| RL | Lower | RL.A upper | RL.B lower | | |
| RR | Lower | RR.A lower | RR.B upper | | |
| ENCF | Lower | ENC_FR | GND | V33 | ENC_FL |
| ENCR | Lower | ENC_RL | GND | V33 | ENC_RR |
| PING | Lower | V5 | TRIG5 | ECHO5 | GND |
| CAM | Upper | V5 | GND | | |
| BLE | Upper | V33 | GND | Radio TX → BLE_RX | Radio RX ← BLE_TX |
| FAN | Upper | GND | V5 | FAN_TACH | |

Read [motor tab heights](../../results/as-motors.csv) with the robot upright. The roof-down assembly pose reverses upper and lower. The model checks each wire endpoint against the corresponding tab envelope. Confirm the actual solder joint on the bench.

1. Compare the free harness against [the termination list](harness.csv). Check insulation diameter, crimp height and conductor support against the contact and approved tooling. Inspect terminal locking and perform a retention check on the sample.
2. Meter each isolated conductor from its numbered cavity to its named destination. Check for shorts between unrelated conductors before connecting the devices. Confirm the reverse order of the two outer encoder signals between ENCF and ENCR. Identify the actual motor tabs and verify direction on the stand during commissioning.
3. Keep the motor harnesses separated by corner. Five wrong pairings survive the [straight-line reach test](../../results/as-plugs.csv) across 42 ordered pairs of matching sizes. Check **FR → FL, RR → RL, CAM → FL or FR, and BLE → ENCR** explicitly. The test ignores obstacles, bends and service slack. A keyed housing can fit the wrong header of the same size.
4. Support the board and grip the housing. Align and move straight. Do not pull on the leads. Verify seating, polarity and correct labels again before connecting a supply. If the grip is obstructed, remove the obstruction or adjust the service sequence and try again while unpowered.

## Access limits

The [withdrawal screen](../../results/as-access.csv) covers the exposed plug from seated to 0.55 past the rim. It uses bounds of surrounding solids and adjacent insulated cable segments, with solid checks for the two battery guides and the new AU01 tray. The [AU01 swept housing tests](../../results/au-plugs.csv) retain 7.70 to the tray above BLE and FAN. The tightest bare housing is FAN at 1.10. Adding 1.00 on each side leaves 0.10 there. A 2.00 allowance has no confirmed clearance at FAN, CAM, ENCF and ENCR. The four motors retain at least 0.725. The plug's own flexible leads, grip depth, fingers, release force and latch deformation need a bench check. The separate [service lift](service.csv) evaluates length only.

The [contact study](../../results/as-contact.csv) samples nine positions per housing and wire size. Reversing a plug at full insertion produces a solid overlap. The spring lands, stamped metal, seams and crimp forms are geometric approximations. No spring force, contact resistance, extraction life or electrical break timing was measured.

## Board checks before ordering

Use the [KiCad board](../../electronics/deck/Deck.kicad_pcb) and [review artwork](../../exports/cam/Deck/) for a fabrication quote. The proposed 1.60 stack uses 70/35/35/70 µm finished copper, 0.20/0.95/0.20 dielectrics and 0.02 mask on each face. Confirm actual stack, finished holes, aspect ratio, registration, heavy copper spacing and solder mask with the fabricator. [DRC](../../results/af-drc.txt) and [ERC](../../results/af-erc.txt) cover the design rules represented in the project.

The [drill check](../../results/as-drills.csv) matches 29 nominal Excellon positions. A sharp 0.64 square in a centered Ø0.95 hole has 0.022 radial allowance at its corners. Reducing finished diameter by 0.05 loses clearance at 19 positions. The other ten holes are Ø1.00. The [JST drawing](https://www.jst.com/wp-content/uploads/2021/01/eXH-new.pdf) distinguishes the two-way hole from the Ø0.90 +0.10/0 for larger housings. Request a finished 0.95–1.00 range for the latter and test actual posts in a plated coupon before ordering the deck. Do not assume plating, drill compensation, rounded corners or vendor tolerances.

At 11.4 V open circuit the [same nine DC cases](../../results/as-copper.csv) gave a lowest servo voltage of 4.882 V with 35 µm outer copper and 4.894 V with 70 µm. Only the AF01 outer sheet resistance changes here. See the [separate N01 comparison](Boards.md#n01-current-path) for the monitor. All nine 10.8 V cases tripped in each build. This is a low-supply limit. It does not establish thermal or transient margins.

## Parts and evidence

Reviewed 30 December 2026. Quantities and supplier references are in [buy.csv](buy.csv).

- [JST family sheet](https://www.jst.com/wp-content/uploads/2021/01/eXH-new.pdf) and [dimensioned drawings, pages 38–40](https://www1.futureelectronics.com/doc/jst/s2b-xh-a%28lf%29%28sn%29.pdf#page=3). Use five B2B-XH-A(LF)(SN), one B3B-XH-A(LF)(SN) and four B4B-XH-A(LF)(SN) with matching XHP-2, XHP-3 and XHP-4 housings. Pitch 2.50, mated height 9.80, header 7.00 tall, post tail 3.40. The [KiCad footprint](https://github.com/KiCad/kicad-footprints/blob/master/Connector_JST.pretty/JST_XH_B2B-XH-A_1x02_P2.50mm_Vertical.kicad_mod) provides a cross-check on the asymmetric 2.35 and 3.40 offsets.
- 29 SXH-001T-P0.6 contacts. The 3 A family rating assumes 22 AWG. Verify wire construction and the 0.9–1.9 insulation range. Compare [Tensility 30-02569](https://www.digikey.com/en/products/detail/tensility-international-corp/30-02569/16731802) and [Belden 39126](https://www.belden.com/products/cable/electronic-wire-cable/lead-wire-hook-up-wire/39126) against the 1.48 and 1.10 modeled jackets.
- [PCBWay capabilities](https://www.pcbway.com/pcb_prototype/PCB_Manufacturing_tolerances.html) and [lamination examples](https://www.pcbway.com/multi-layer-laminated-structure.html) inform the proposal. Obtain fabrication approval for this specific stack.

After regenerating the installed meshes and CAM, run `python xh_fit.py`, `python as_copper.py` and `python -m unittest test_xh` from the lab directory. The solver requires the matching regenerated plane results.
