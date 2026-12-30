# TitanBot V2 · power, cable clearance and wheels

**Historical baseline.** For the new assembly, firmware, source and regenerated load studies see [revision L](revision-l.md).

30 December 2026 · engineering review · **Unpowered prototype**

[Wheel and tooling](../fabrication/hub/README.md) · [Cable drawing and model](../fabrication/harness/Harness-K.step) · [Chassis model](../fabrication/preload/Titan-V2-I.step) · [Cut list](circuit.csv) · [Source reconstruction](revision-j.md)

## Power path

The [previous 5 A pack](https://power.tenergy.com/AT-7.4-2600mAh-5A-batterypack/) would be overloaded at the specified simultaneous demand. Use the K design only with a verified high-drain supply. The proposed change is **B22, Enepower LICB-18650-2S1P-HD-F (RL809)**. The [supplier drawing](https://www.simpower.co.nz/wp-content/uploads/2021/09/LICB-18650-2S1P-HD-F.pdf#page=1) specifies a 37 × 67 × 21.2 mm pack, 2,750 mAh capacity and 10 A continuous limits for both the cells and the protection board. The nominal voltage is 7.2 V. The 7.4 V point in the comparison is an open-circuit test voltage.

**Purchase hold.** [SIMPOWER](https://www.simpower.co.nz/product/individual-cells-batteries/lithium-batteries/lithium-specialised-batteries/enepower-licb-18650-2s1p-hd-f-lithium-ion-battery/) lists a barrel jack and offers engineering changes. Request a supplier-built, protected, polarized XT30U-F variant, factory 18 AWG tails, positive at BAT.PACK, negative at BAT.GND, and an approved external charger. Get a supplier drawing and quote for the exit points and free lead lengths in [the harness](../results/harness.json) and [W001/W002](circuit.csv). The model places the exit on the upper face at x 15, y −24 and −20, z 26.7 mm. Confirm strain relief, current rating, polarity, fit, pack impedance and protection response on the supplied assembly. The catalog part number identifies the base pack. Do not splice a barrel lead, alter the pack or charge it in the robot.

The source goes through B39/B40, B23, MASTER, then the B19 high-side shunt. The logic regulator taps RAW. The other two [regulators](../electronics/power-pins.csv) receive power only through CUT. Separate load returns meet the input returns on their respective modules. See the [wire-by-wire continuity faults](../results/open-wires.csv) and [distribution layouts](distribution/). All four switch configurations and 123 electrical opens are tested. The harness includes 13 parallel return or supply paths.

B23 is the [Littelfuse 0251007.MXL](https://www.digikey.com/en/products/detail/littelfuse-inc/0251007-MXL/700753) 7 A axial fuse. The series [drawing](https://www.littelfuse.com/assetdocs/littelfuse_fuse_251_253_datasheet.pdf?assetguid=f47a0bb7-8ede-4679-9646-7114c3787688#page=3) gives 3.18 mm maximum diameter. The nominal 2.80 mm representation fits a Ø3.30 groove. At maximum body size only 0.06 mm radial allowance remains. Gauge the cradle and qualify insulation and retention. The network uses 14 mΩ as a warm estimate versus 10.7 mΩ catalog cold. The fuse protects the source branch. Validate time-current coordination, startup, fault interruption and harness heating with a current-limited source before connecting a battery. MASTER and CUT remain external fixtures.

## What the controller permits

Use the [rl809_3v3 firmware target](../platformio.ini) only for the verified K supply and 3.3 V motor branch. It retains the seated controller transitions. All earlier firmware targets keep the 4.50 A trip. No image was flashed.

| Condition at the [INA226](https://www.ti.com/lit/ds/symlink/ina226.pdf) | K response at the next valid control sample |
|---|---|
| Below 6.40 V or above 8.55 V | Supply trip |
| Above 5.65 A or reverse current greater than 4.50 A | Current trip |
| Above 4.50 A through 5.65 A | Allow up to 200 ms from a full budget, then trip |
| 0 through less than 4 A | Recover 2.5 ms of budget per 10 ms sample |
| STOP and rearm | Preserve used budget |

The [native test](../test_harness.py) drives the same [C++ code](../src/control.h) as the firmware with nominal and late samples. A 10 mΩ shunt develops 56.5 mV at 5.65 A. The ADC saturates near 8.19 A, below the pack rating. A software trip responds after measurement and scheduling delay. It cannot limit an initial short, disconnect a stalled servo supply, enforce a precise hardware pulse width or replace pack protection. Check the shunt value, Kelvin routing, terminal ratings, bus timing, inhibit behavior and fault energy on the bench.

## Load cases

[12 routed network solves](../results/load-flow.csv) · [48 impedance cases](../results/pack-sensitivity.csv) · [Live sweep and limits](../results/harness-check.json)

At 7.4 V open circuit the working point draws 2.762 A. Simultaneous 1.5 A logic, 2.3 A traction and 3 A servo requests draw 5.357 A, leaving 4.643 A to the new pack rating. The simulated bus is 6.481 V at the shunt and 6.285 V at the servo regulator. The latter has only **55 mV modeled margin** over the estimated operating requirement. The earlier setup requested 5.377 A on its original route. The same old pack and fuse on the K routes request 5.379 A.

Five combinations pass continuously. The two full-load cases at 8.4 and 7.4 V pass only for a brief pulse. At 6.8 V only the light case passes. None pass at 6.4 V. Retain the low-voltage stop. Values calculated below dropout describe hypothetical demand. The controller receives measured shunt quantities, while the engineering screen also checks converter headroom and load voltages.

The [solver](../harness_check.py) uses 115 mΩ source impedance for both pack options, plus contacts and warm cut-length resistances. The sensitivity run spans 80–200 mΩ. [Pololu 2851](https://www.pololu.com/product/2851) dropout is approximated by 0.70 + 0.16 × load current in volts with 50 mV extra and 6 V minimum. [Pololu 2849](https://www.pololu.com/product/2849) uses 4.5 V and 2.5 A screening limits. The discharge, SPICE and drive studies retain separate component approximations. They do not validate the full harness or the battery manufacturer's protection timing. The earlier direct-pack overload case remains a deliberate fault injection.

## Cable clearance

The design target for the stationary harness is **0.40 mm** between jackets and to nearby geometry. It is a project routing allowance. It does not establish insulation, assembly or fatigue certification.

| Check | J | K |
|---|---:|---:|
| Minimum finite-segment clearance, including full-radius tails | 0.10118 mm | 0.40945 mm |
| Minimum sampled jacket gap to assembly | 0.0351 mm | 0.4568 mm |
| Minimum sampled gap after spacing and rounding allowance | — | 0.44425 mm |
| Distribution lands | 88 | 92 |

The closest pair is W099 and W102 at the IMU. W026 passes the permit lead at the tightest assembly location. The [static audit](../results/wire-fit.json) checks triangle surfaces and board envelopes every 0.025 mm and deducts half a sample plus rounding. Bare terminal joints are excluded from that surface check. Measure tolerances and protect against rubbing before energizing. The 10.862 m of modeled routing includes 123 leads and one coax. [Belden 83008](https://www.belden.com/products/cable/electronic-wire-cable/lead-wire-hook-up-wire/83008) uses 1.5 mm nominal OD and a 6.1 mm minimum bend radius. The bend screen uses local 1 mm chord circumradii. The wider fan and servo lead exits are proposed fanouts. Verify supplied pigtails, support and strain relief. Four extra wire lands on [Sonar](distribution/Sonar.kicad_pcb) move solder joints clear of the DIP. All four boards passed DRC and connectivity checks.

W064 and W072 each have a 59 mm flex span. [49 poses](../results/cable-motion.csv) sweep ±36° pan and −10° to +13° jaw commands. The model solves a fifth-degree curve for fixed wire length and checks the rotating parts in their own coordinate frames. The lab interpolates [the same paths](../results/pan-paths.json). This is a geometric feasibility check. Validate actual cable stiffness, anchor retention, cycling, vibration, connector pull, service removal and manufacturing spread. The [wheel envelope](../results/cable-motion.json) includes 0.20 mm radial reserve.

## Reproduce

Run `python project.py rebuild` in the V2 directory using the documented environment. Use `python project.py test` to verify the saved results. The approved geometry input is `results/harness.json`. For a routing study, `dress.py` smooths the field approximation, `clearance.py` refines near the measured mesh, and `cable_motion.py --update` writes a checked pan loop. After any contact edits repeat the distribution, wire, motion, STEP, electrical and render checks. The [J checkpoint](revision-j.md) records the earlier source review and failure cases.
