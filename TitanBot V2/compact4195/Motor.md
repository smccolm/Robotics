# Compact 4195 motor and encoder

Reviewed 31 December 2026. Inspect the [outer sleeve](http://127.0.0.1:8790/#view-mount?face=cover), [inboard socket](http://127.0.0.1:8790/#view-mount?face=socket) and [station STEP](cad/FL-Station.step). The 4195 remains a purchased assembly. Hold the cradle and keel order until measurements confirm the actual case.

## Evidence and design assumptions

| Source | Scope |
| --- | --- |
| [Lee’s Electronic 4195](https://leeselectronic.com/qc/product/4195-tt-motor-3-6vdc-metal-gearbox-w-quadrature-encoder.html) | Metal shaft, incremental Hall sensor at the motor tail and six-position PH2.0 connection. Pin order is GND, A, B, VCC, M+, M−. I found no tolerance drawing establishing this lot's exterior. |
| [Blue 1∶48 metal-shaft product family](https://shopee.com.my/Magnetic-Encoder-TT-Motor-Smart-Car-TT-Motor-AB-Phase-Incremental-Hall-Speed-Measurement-DC-Gear-Motor-i.1349594035.41154151047) | Visual reference for paired ventilation slots, rounded end and a socket opposite the output. Color and finish are illustrative. |
| [Yahboom metal-shaft TT drawing](https://cdn.shopifycdn.net/s/files/1/0066/9686/1780/files/Motor_Yahboom_15_2048x2048.jpg?v=1700121826) | Related envelope with 80 mm overall length, 75 mm body, 29 mm rear section, 6.80 mm end projection, 13.30 mm socket boss, 19.20 mm end diameter, 25 mm cover and 26 mm transverse envelope. The 22.20 mm sleeve length is the difference between 29 and 6.80. Its motor specifications do not transfer to the 4195. |
| [JST PH series, pages 1 and 3](https://www.jst-mfg.com/product/pdf/eng/ePH.pdf) | PHR-6 housing 13.8 × 4.5 × 6.85 mm, 2 mm pitch and 10 mm span. The modeled mating shroud uses the 13.9 × 4.5 × 6 mm top-entry dimensions, with the mating axis horizontal in the chassis. Lee’s does not specify header construction. |

The [reconstruction](motor.py) keeps the original gearbox mounting holes, wheel and double-flat reference. The output center remains at chassis station 60.4 mm. The cover starts at 95.4 mm and the cap ends at 124.4 mm. The old model showed a bare can, an 8 × 15 × 18 mm rectangular extension and an upward-facing plug. The proposed case surrounds the steel can and puts the socket toward the center aisle. Flats, vent lengths, wall thicknesses, fillets, pin 1 orientation and contact interiors are inferred. The station represents the exterior and connector fit. It omits the internal magnet, encoder PCB and motor internals. The hub pickup is a separate sensor.

## Fit and service

The nominal 12.5 mm cover radius reaches 0.40 mm into the original 3 mm keel at the lower shaft position. [Y01](cad/Y01.step) has four 26 × 12 mm pockets with 2 mm corner radii routed 1.10 mm deep. Each leaves a 1.90 mm web. The printed cradle feet have matching radial relief. [CAD distances](checks/mechanical.json) are 0.70–0.80 mm to the pocket floor, 0.65 mm to the cradle and 0.585 mm to the end post. These values exclude manufacturing variation and flex. The post gap is sensitive to the assumed cap radius.

After releasing the deck and decoder leads, draw the left PH plug 5.3 mm inboard. Shift it 7.8 mm toward its gearbox and park it 6.1 mm back toward the sleeve. This clears the opposite row of wires for the right plug. Repeat at the rear. The [motion screen](Motion.md) uses the installed jackets. The [rigid access study](checks/access.json) checks selected obstacles separately. Neither establishes grip force or physical finger access.

Across 2,558 samples the smallest motor lead clearance to a solid falls from 0.450 mm installed to 0.136 mm when RL-M3 passes the rear left cradle. The closest two motor jackets are RL-M4 and RR-M1 at 0.069 mm during removal. Both moving gaps fall below the 0.25 mm review target. The geometry clears in the simulation with little tolerance reserve. Check those locations first on a fit fixture.

Measure each sample from the output center to both bolt holes and the tail face. Record both case widths, diameter, corner profile, shaft flats, socket center and clocking. Check insertion depth, connector retention, lead exit direction and removal space with the ordered terminals. Dry-fit the adjacent pair with sonar, standoffs and the deck fitted. Verify loaded web deflection, vent clearance and the harness bend through withdrawal before releasing these machining dimensions.
