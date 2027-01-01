# P60 hub feedback

Reviewed 1 January 2027 for a four-wheel Compact 4195 prototype. The [build list](studio/buy.csv) calls for four **Radial Magnets 9042** and four **TI TMAG5273A1QDBVR**. Each wheel takes one magnet and one small two-layer pickup. The 4195 motor encoder stays connected. The design keeps the existing axle cards, four pickup cables, connectors, motor clearance and 64-count interface. Verify the complete system before powering a mobile robot.

## Selection and cost

| Option | Fit and assembly | Small quantity result |
|---|---|---|
| Axial multipole ring and two-axis latch | [CCmagnetics R0921](https://www.ccmagnetics.com/products/axial-incremental-magnetic-rings) has the right 32 poles, but its 18.1 × 2.26 × 3.2 mm OD, ID and thickness conflict with the Ø10.08 neck and available depth. | Requires a different carrier and sensor position. No qualifying small-quantity quote. |
| Radial multipole ring | [R6410 and R6411](https://www.ccmagnetics.com/products/o-d-18mm-encoder-disc-magnet) have small bores. The 18 × 14 × 3.8 mm R1414 clears the neck but has 16 radial poles. Even with a compatible quadrature pickup this gives 32 edges. It also requires putting the sensor beside the rim. | The family advertises US$0.77–9.13 with a ten-piece minimum. There is no part-specific price at the low end. The [dual-track alternative](https://www.ccmagnetics.com/products/multipole-magnet-rings) also has too small a bore. |
| One diametric magnet and X/Y Hall sensor | [9042](https://radialmagnet.com/our-magnets/n35-nicuni-d6mmax2-5mm/) is a stock 6 × 2.5 mm N35 cylinder. The board reads it beside the shaft. No separate target, fine pole placement, pole-indexing jig or additional processor. | Lowest verified small-order solution among the mechanically compatible options reviewed. The tradeoff is a calibrated electronic decoder. |

An on-axis package would occupy the motor shaft or the visible face of the wheel. A side-shaft [MA702](https://www.monolithicpower.com/en/ma702.html) offers incremental outputs, but would require a different board and programming. The selected sensor fits the 6 × 7 mm board and the axle processor can do the angle calculation.

- [DigiKey Canada 9042](https://www.digikey.ca/en/products/detail/radial-magnets-inc/9042/5640338) listed C$0.98 each. [DigiKey Canada TMAG5273A1](https://www.digikey.ca/en/products/detail/texas-instruments/TMAG5273A1QDBVR/15666785) listed C$1.58 with zero stock at review. This gives a **C$2.56 per wheel** price reference only.
- [LCSC C3716049](https://www.lcsc.com/product-detail/C3716049.html) showed available inventory. The [distributor table](https://www.lcsc.com/category/1244.html) listed US$3.0283 at one. At the shop planning rate of C$1.40 per USD this gives **C$5.22 per wheel** for the magnet and sensor, **C$20.88 for four**. Confirm quantities and freight before placing an order. No stock has been reserved.
- The [mechanical budget](print-wheel/budget.json) already includes the magnet. Estimated consumed mechanical cost falls from C$23.27 to C$19.30 per wheel, including the resin change. Add only the sensor price to this number. C$23.54 per wheel with the stocked sensor excludes the motor, board fabrication, passives, wiring, rejects, labour, tax and delivery.

## Installation and calibration

1. Print the [coupon](print-wheel/parts/coupon.stl) first. Verify the stock magnet is magnetized across the diameter. A common axial disc of the same size gives the wrong field. Follow the [carrier bonding procedure](print-wheel/README.md). The 6.20 mm well starts at the outer hex face. The 2.85 mm central web isolates the two adhesive joints. The magnet stays with the drive during wheel removal.
2. Use the [Hub artwork](boards/Hub/Hub.kicad_pcb) with pin 1 toward the upper left. Solder the through-hole lead and secure the strain relief. The existing four-pin plug unplugs at AX. Both HA and AX must match this firmware. An old A/B pickup is electrically incompatible.

| Pickup J1 | Function | AX J3 or J5 | ATtiny1616 J3 / J5 |
|---|---|---|---|
| 1 | Ground | 2 | GND |
| 2 | 3.3 V | 1 | V33 |
| 3 | Clock | 4 | PA7 / PC0 |
| 4 | Data | 3 | PA6 / PC1 |

3. Each device has 7-bit address 0x35 on its own open-drain bus. H0A and H1A are SDA. H0B and H1B are SCL. AX already has 4.7 kΩ pull-ups. Check line rise time, supply decoupling, motor PWM noise and conversion timing with both buses running. The [decoder](firmware/axle.cpp) triggers an eight-average X/Y conversion every 10 ms in ±40 mT low-noise standby. Motor quadrature uses both-edge interrupts throughout. The decoder checks identity and configuration at boot, transaction acknowledgment, conversion status, set count, field magnitude and step size. A fault blocks operation until restart. Bench-check ACK loss, brownout and held lines.
4. Restrain the robot and record raw X and Y against an angle reference for each fitted wheel. Use the forward turn to fit offsets and ellipse amplitudes and reserve the return for verification. Enter offsets in raw counts and the ratio times 256 in the [Trim](firmware/hub.h) array in physical order FR, FL, RL, RR. Rebuild and repeat under load, through temperature and at both extremes of axial float. The default coefficients describe ideal geometry. Reject clipping, field collapse, lost frames, reversal jitter, wrong sign or a turn count error. Do not swap SDA and SCL to change direction.
5. Verify ten revolutions in both directions. Expect 640 net output counts and, subject to the actual motor lot, 5,760 rotor edges at the assumed ratio. Log raw motor and hub deltas during slow reversals. During take-up the [drive controller](firmware/dual.h) limits duty and waits for signed output motion. A stationary hub earns no distance. The count increment is 5.625°, so the system detects lost motion within its sampling and quantization limits. It cannot precisely measure sub-sector lash or distinguish tire slip, a slipping hex or a loose magnet without another reference.

## Fixture data

The live protocol reports counts. For calibration, capture the two I²C result words with a logic analyzer or fixture reader. Decode signed big-endian X and Y from the burst starting at register 0x12. Match them to the external index and store a CSV headed `station,angle_deg,x,y` with one row per sample. Use forward-positive degrees at the wheel, regardless of station. For each of FR, FL, RL and RR, index 0 to 360 degrees and back to 0 with steps no larger than 5 degrees. Start away from a sector boundary. Keep the actual sample order within each wheel.

Run `python -m compact4195.calibrate_hub path/to/capture.csv` from TitanBot V2. The [fitter](calibrate_hub.py) uses the outbound index to estimate the phase, two offsets and Q8 gain ratio. It checks the same coefficients in both directions, rejects clipping, weak or reversed signals, nonmonotonic sector travel and peak errors of half a sector or more. It prints the four initializer entries for `trim` in [axle.cpp](firmware/axle.cpp) only after all four pass. The slow indexed test checks raw sector boundaries before firmware hysteresis. Repeat the live reversal test after programming. Automated fixture tests use synthetic signals only.

## Verification and limits

The [field calculation](hub.py) integrates magnetic surface charge on the cylindrical wall with 384 azimuthal and 48 height samples. [TI figures 6-1 and 6-2](https://www.ti.com/lit/ds/symlink/tmag5273.pdf#page=13) locate the Hall elements. The 8.455 mm package center becomes an 8.066 mm sensing radius, 0.12 mm tangential offset and approximately 0.08 mm axial offset. X and Y peak near 13.4 and 27.9 mT for 1.2 T assumed remanence. The decoder corrects this ellipse, unwraps direction, rejects implausible jumps and applies about half a degree of hysteresis.

The [sweep](print-wheel/pickup.csv) samples 1,441 angles per turn in each direction at nominal radius and ±0.35 mm, with additional axial offsets of 0 and 0.5 mm. Corner ±1 combines ±40 mT remanence variation, 0.08 mm eccentricity, opposing 1% gain errors, ±0.12 mT offsets and 0.04 mT ripple. All 18 operating cases gave ±64 counts with at most 2.14° sampled pre-quantization error. Six distant cases at 13 mm tripped the field gate. This is a sensitivity study. The full data-sheet error range, magnetic steel, nearby motor magnets, temperature and actual noise require bench characterization.

The [native test](test_feedback.cpp) drives the firmware decoder with independent rotor and hub trajectories across 90 phase, direction and backlash combinations. It also injects invalid fields, status faults and chatter. The [studio drive](Studio.md) uses a 5° full-travel gearbox joint, opposite wheel handedness and independent hub angle decoding. [First-article measurements](first-article.csv) remain open.
