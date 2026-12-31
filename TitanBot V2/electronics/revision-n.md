# Revision N · Prototype decision record

30 December 2026 · No powered qualification · [Wheel assembly](../fabrication/hub/registered.md) · [Lab](http://127.0.0.1:8790/)

**The physical build remains on hold.** TitanBot has no demonstrated field reliability. The [N build](../fabrication/registered/README.md) combines the registered wheels, TB-N01 and a metered drive under the N registered option. The [installed O version](../fabrication/integrated/README.md) now opens by default. The [N schedule](../fabrication/registered/buy.csv) already includes these substitutions. Select M to reproduce the earlier comparison. Fit only one monitor.

## Wheel sensitivity

Treat the 320/320 result below as a baseline. The [paired roller trials](../fabrication/rolling/README.md) found 95 loaded mission misses when sliding resistance and radius loss were included. The bearing prototype has its own metered firmware target `rolling_3v3`. It changes the pure lateral duty ceiling to 84% on the guarded 3.3 V drive. Its short mission checks do not extend the full N power or thermal results to O.

## Why the old peak prediction changed

The [INA226 data sheet](https://www.ti.com/lit/ds/symlink/ina226.pdf) specifies a ground-referenced bus measurement. The L calculation used the battery return instead of the monitor return. Under 1.5 A logic, 2.3 A traction and 3.0 A servo load at 7.4 V open circuit, RAW is 6.90792 V above battery negative. The monitor ground rises 65.86 mV. The resulting **6.84206 V** is below the 6.85 V high-current threshold. The [corrected L cases](../results/load-flow.csv) show immediate inhibition. A positive DC converter margin alone cannot enable operation.

N uses a TI INA260 at address 0x44. The [INA260 data sheet](https://www.ti.com/lit/ds/symlink/ina260.pdf) gives a 2 mΩ shunt and about 4.5 mΩ through the package. The [solver](../harness_check.py) allows 6.5 mΩ for package, pads and board. Reject a monitor assembly that exceeds this under hot four-terminal measurement. The 50 mΩ pack and two 4 mΩ disconnect targets from [L](revision-l.md) still require verification. The [P30B data sheet](https://www.molicel.com/wp-content/uploads/Product-Data-Sheet-of-INR-18650-P30B-80111-2.pdf) supplies the 2.9 Ah minimum capacity assumption for a balanced series pair. The voltage curve remains an interpolation from the existing power study.

## Engineering delta for one robot

| Item | Qty | Part and proposed source | Inspection |
|---|---:|---|---|
| Replace B19 | 1 | TB-N01 · [KiCad project](monitor/Monitor.kicad_pro) · [schematic](../exports/Monitor.pdf) · [CAM](../exports/cam/monitor/) | 20 × 20 × 1.6 FR-4, 2 oz finished copper, 2 layers. Confirm 0.20 mm clearance, drill, plating, mask and current capability with [PCBWay](https://www.pcbway.com/capabilities.html). |
| U1 | 1 | TI INA260AIPWR · [DigiKey](https://www.digikey.com/en/products/detail/texas-instruments/INA260AIPWR/6590780) | PW0016A, pin 1 lower left on the layout. Pins 1–3 SW, 14–16 RAW. Pin 12 picks up the RAW eyelet on the back. A1 high, A0 low. |
| C1 | 1 | Murata GRM188R71H104KA93D · [DigiKey](https://www.digikey.com/en/products/detail/murata-electronics/GRM188R71H104KA93D/587854) | 100 nF 0603 X7R across VS and GND. Keep the existing pull-ups. |
| Holder | 1 | [TB-N01 relieved support](../fabrication/monitor/N01-support.step) · [PCBWay CNC](https://www.pcbway.com/rapid-prototyping/manufacture/?type=1) | PEEK, machine M2 × 0.4. Allow 0.20 for bonding coupons using B49. Hold for surface preparation, coupon strength and actual deck fit. |
| Fastener | 2 extra | [MISUMI CB2-5](https://uk.misumi-ec.com/vona2/detail/110300239070/?HissuCode=CB2-5) | M2 × 0.4 × 5. Confirm head and thread fit. |
| Wheels | 4 | [N registered wheel schedule](../fabrication/hub/registered.md) | Replace both halves and all pins. No plugs. Verify both hands. |

The [monitor STEP](../fabrication/monitor/N01-monitor.step) uses robot coordinates, simplified component bodies, formed U1 leads, 70 µm copper and nominal mounting threads. Copper manufacturing data live in the PCB files. The [six landing positions](../fabrication/monitor/tails.csv) coincide with the harness at Z = 56. J1 accepts the routed 20 AWG cuts in Ø1.35 holes. J2 accepts 30 AWG in Ø0.60. Check solder fill, conductor preparation, insulation setback, strain relief and tool access before bonding. [KiCad DRC](../results/monitor-drc.txt), [ERC](../results/monitor-erc.txt) and [exported connectivity](../results/Monitor.xml) passed. They do not establish resistance, thermal performance or production yield. The proposed custom parts have no supplier approval.

### Budget for board losses

30 December 2026. [TI's package estimate](https://www.ti.com/lit/ds/symlink/ina260.pdf) leaves **2.0 mΩ** of the proposed 6.5 mΩ path for everything outside the package. [Copper Wire Tables](https://nvlpubs.nist.gov/nistpubs/Legacy/circ/nbscircular31e2.pdf#page=18) gives the annealed copper conductivity of 58 MS/m and temperature coefficient of 0.00393/K at 20 °C. The calculation uses 60 °C and 70 µm finished copper. It assumes a uniform temperature.

[The sheet solver](../monitor_copper.py) merges the KiCad tracks and pads on each net. Each cell connects to its four edge neighbours by the sheet conductance. J1 supplies the barrel boundary and three U1 feet per side share an equipotential. The back-layer voltage sense path carries negligible current. [Grid refinement](../results/monitor-sheet.csv) from 25 to 12.5 µm changed the pair by 0.29%. The final SW and RAW estimates are 0.253 and 0.273 mΩ. The nearest terminal carries up to 49% of its group's modeled current. Equal sharing would miss this concentration.

The remaining **1.473 mΩ** must cover contact and plating losses and variation from the assumed package resistance. No temperature rise, paste thickness, terminal constriction, joint ageing or foil tolerance was solved. Retain the full 6.5 mΩ in the system model. Measure total drop at the hot assembled wire ends before accepting a board and check temperature at all six current pins.

The [Compact 3S study](../fabrication/compact/Boards.md#n01-current-path) supersedes this resistance comparison for Compact V2. Its controller disables the older 200 ms pulse allowance described below.

## Power and control checks

The [metered_3v3 target](../platformio.ini) reads signed current and bus voltage at 1.25 mA and 1.25 mV per count, checks ID and configuration at boot and requires a fresh conversion with no overflow on each 10 ms poll. N reserves 50 mV and 50 mA toward the stricter limit. Verify those error budgets over temperature. The 4.5 A continuous threshold, 5.65 A peak ceiling and cumulative 200 ms allowance remain. Software cannot protect against all fast events. The [build report](../results/firmware-metered.json) records compilation only.

[432 peak checks](../results/meter-corners.csv) combine 7.4, 7.6 and 8.4 V open circuit, 85/90/95% 5 V conversion, 4.98/5.00/5.02 V selected setpoints, four servo current splits and both polarities of 49 mV and 49 mA pre-quantization bias. At 7.4 V the controller inhibits immediately in 96/144 cases. At **7.6 V all 144** reach the 200 ms cutoff. Minimum modeled input headroom is **0.714 V** and the lowest servo terminal is **4.809 V**. The [Pololu D24V50F5](https://www.pololu.com/product/2851) dropout estimate and test allowances are unchanged. At 8.4 V, 32 cases reach the pulse limit and 112 stay below it for the 300 ms observation. These are steady load demands. The threshold is a local loaded voltage. Never treat open-circuit voltage as a substitute for the interlock.

[Meter model](../meter.py) reduces the routed network to unit responses for battery, converter inputs, logic, traction and three servo branches. It checks against 108 full DC solutions. The simulation updates the local meter and pack charge every 10 ms using mean traction source current, the actual simulated jaw loads and assumed 0.90 A logic demand with blower. Mission sampling does not resolve inrush, cell imbalance, PWM ripple, ADC timing skew or thermal drift. Validate with a limited source, oscilloscope and dummy loads under a qualified bench procedure before any motor test.

## Trial sequence

The [pilot](../results/strafe-pilot.csv) tested ten prior extremes at three timesteps. Profile 9 adds three percentage points of lateral duty at full fitted reserve. It retains 100 ms yaw entry and the 300 ms stall watchdog. Original motion thresholds stay fixed.

| Study | Nominal joint passes | Meaning |
|---|---:|---|
| [M replay](../results/rerun-system.csv) | 320/320 | Seed 920035 reaches 77.953 mm at 1 ms. |
| [First fresh group](../results/independent-system.csv) | 318/320 | 1030119 had −0.03155 mm radial screw clearance. 1030202 had 1.92121 mm wheel clearance. The legacy aggregate labels these fit rejections as motion. |
| [Same seeds with inspection](../results/registered-system.csv) | 320/320 | [Six second sets](../results/registered-registration.csv), including both rejects. |
| [Fresh inspected group](../results/reserve-system.csv) | 320/320 | Four second sets. |
| [N wheel, new seeds](../results/keyed-system.csv) | 320/320 | Five second sets, [20,480 nominal axle checks](../results/keyed-impacts.csv). Minimum strafe 75.457 mm, just 0.457 mm over the gate. |

Only the last group uses the new [54.052 g assembly inertia](../results/keyed-inertia.json). The original reference is 53.672 g. The shoulder model uses 48.551 g effective moving mass. Treat the groups separately. Replays are paired, beam conditions share physical draws and the simulation distributions are speculative.

[Incoming inspection](../fit_station.py) checks all four gaps, worst screw clearance and head bearing before any drive. Allow 0.02 mm error on each measured minimum. Require lower bounds of 2.0, 0.025 and 0.35 mm respectively. Use at most one additional matched registration set, keeping unrelated fit draws fixed. An out-of-stock build fails. The [12,000-case model](../results/process-registration.json) needed 120 spare sets. The result assumes independent replacements. A shared fixture error could defeat that policy.

The [refined cases](../results/meter-refined.csv) preserved one low-damping miss on 1250219 under both beams at the 1 ms step. It disappeared at 0.5 and 0.25 ms. The [full pad comparison](../results/keyed-damping.csv) retains the misses. The candidate D062 acceptance band is 45 ± 1 N/mm. At the sampled 44/45/46 N/mm, each of the 320 builds passed all tested stiffness corners at damping ratios 0.05, 0.10 and 0.15. Matching broad and narrow traces are evaluated once after an equality check. Require measured damping, cushion force and creep tests. No field success probability is inferred.

Run `project.py rebuild` in the configured engineering environment for regeneration. `project.py test` checks stored trial evidence and recomputes the electrical and combined gates. A full rebuild needs the pinned CAD, firmware, SPICE and rendering toolchains. Never flash a device during these checks.
