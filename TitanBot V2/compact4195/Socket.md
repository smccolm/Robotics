# AA01 removable host interface

Reviewed 2026-12-31 for Compact V2 4195. Prototype only. The [assembly camera](http://127.0.0.1:8790/#view-built?detail=j1) has a **J1 socket** preset. Select **AA01 · lift J1, J2, J3 and J7** and scrub the installation slider to inspect the pins.

The original deck already provided seven plated holes in the right locations. The revised [servo board](boards/Edge/Edge.kicad_pcb) extends over those holes. The 4195 [schematic](boards/Edge/Edge.kicad_sch), [Gerbers and drill file](cam/Edge), [parts list](buy.csv) and [connection schedule](connections.csv) form one set. No flying wire loads a J1, J2, J3 or J7 surface land. This eliminates the seven-way EDGE disconnect, 14 flexible tails, 14 inline crimps and the wire forming gauge. AA01 grows from 25.4 × 62.23 to 33.50 × 69.115 mm within the existing deck footprint.

| Deck | Header under AA01 | Installed X, Y in mm | Function |
| --- | --- | --- | --- |
| AA1 | J1 | 54.525 through 64.685 at −36 | Ground, PWM_OE, SCL, SDA, 3.3 V in increasing X |
| AA2 | J3 | 42.25, −1.8 and +1.7 | VS, servo ground |
| AA3 | J7 | 45, 20.415 | Permit loop |
| AA4 | J2 | 45, 29.210 | 5 V through R99 to PWM_OE |

The four single contacts are at different spacings from the five-way row. Mate the assembled boards straight on. Align pin 1 with the **1** on AA01 before applying pressure. R99 is the 10 kΩ 0603 pull-up on the servo PCB. Omit the former axial bias lead. Two separately aligned posts at 3.5 mm spacing supply J3. The three servo plugs remain on J4–J6. Keep the main servo return populated.

## Fitting and inspection

1. Fit one [SSQ-105-01-G-S](https://www.samtec.com/products/ssq-105-01-g-s) and four [SSQ-101-01-G-S](https://www.samtec.com/products/ssq-101-01-g-s) sockets to the top of AF01. Fit one [TSW-105-07-G-S](https://www.samtec.com/products/tsw-105-07-g-s) and four [TSW-101-07-G-S](https://www.samtec.com/products/tsw-101-07-g-s) to the **underside** of AA01 with the long posts pointing down. Hand fit these through-hole parts separately from the SMT placement list. Use a parallel jig to keep all single pins upright and aligned. Inspect each solder joint, then check continuity and isolation before mating.
2. Measure finished bores against the square posts. The nominal 1.05 mm plated signal holes leave 0.152 mm of diametral clearance across the diagonal of a 0.635 mm square tail. Check actual drill, plating, registration and pin tolerances on both boards. A rigid nine-contact pattern can bind even when one pin fits.
3. The 12.00 mm space between board surfaces leaves 0.95 mm between the 8.51 mm socket body and 2.54 mm header insulator. A 5.84 mm post therefore enters by 4.89 mm. The [Samtec socket catalog](https://suddendocs.samtec.com/catalog_english/ssq_th.pdf) gives 3.68–6.35 mm insertion. The two U02 supports and four U03 film cuts establish the board spacing. Confirm support seating, available overhead, contact resistance and pull force. Keep the PCB supported at the connectors when mating. Follow the [removal sequence](Service.md) for the films.
4. Check output enable, permit return, bus logic levels and the two independent grounds before applying actuator power. The [DC screen](power_review.py) replaces the former 22 AWG return jumper with 6.79 mm of 0.8 mm top copper at 80% of nominal thickness and 85 °C. It adds 2 mΩ for joints and sweeps 5 and 10 mΩ per mating contact. These are modeling assumptions. Verify the assembled return under load and scope bus edges.

[KiCad ERC](checks/Edge-erc.txt) and [DRC with schematic parity](checks/Edge-drc.txt) cover the board layout. [Geometry tests](test_service.py) compare the modeled posts to both independent drill sets and require two tip contacts per pole. The [model](header.py) approximates the internal springs. It does not predict contact force, wear, vibration retention, film peel or solder fatigue. See [motion results](Motion.md) for harness limitations.
