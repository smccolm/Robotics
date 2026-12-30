# Revision L · power and mission review

30 December 2026 · unpowered engineering prototype · [Assembly study](../fabrication/hub/assembly.md) · [Eleven matched cases](../results/recovery.csv) · [Fresh builds](../results/validation-system.csv)

## What passed

All 320 original builds passed the revised simulation, including the 11 recorded failures. This is a development replay. A second cohort of **316/320** passed the same checks using different assembly and sensor draws. That is 98.75% with a one-sided exact 95% lower bound of 97.16% for the assumed model population. The four misses are retained in the data. These counts exclude the battery and connector qualification, operator assembly, cable wear, BMS faults and physical trials.

| Study | K | L paired | L validation |
|---|---:|---:|---:|
| First seed | 720000 | 720000 | 810000 |
| Sensors | 2777831 | 2777831 | 3777831 |
| Combined pass | 309 | 320 | 316 |
| Worst qualified-process hot spot, °C | 72.69 | 62.59 | 62.03 |
| Shoulder limit, N | 20 | 20 | 20 |
| Mean added cooling time, s | 0 | 37.72 | 49.84 |

* **Gripper.** K missed two insert fits before driving. Keep the 20–30 mN·m torque window with 7.5% variation, 20 N thrust and 0.20 mm compression limits. Supply two spare D033 pairs. Choose the first pair passing the same gauge, before motion. The original 303 first and 15 second choices remain. The new third pair recovered 720002 and 720177. No failed motion is replaced.
* **Cooling.** Keep the same load profile, airflow uncertainty, efficiency spread, 67 °C limit and 1,200 active seconds. Allow separate 60 s blocks. Start each at or below 58.5 °C at the monitor. If necessary park unloaded, inhibit the drives, maintain logic and full airflow, and wait for cooling. The [thermal calculation](../thermal_guard.py) advances the idle equation to the next whole second and does not credit bridge sleep. Six failures recovered with 559–1,155 seconds of extra elapsed time. The worst build now takes 39 min 15 s for 20 min of work. A ±1 °C static monitor bias is checked separately. Sensor lag, placement, ambient changes and actual efficiency remain unmeasured.
* **Wheel reactions.** D061 recesses the shoulder 1.80 mm behind its former datum. D062 is a 2.00 mm free silicone ring, 9.90 OD, 8.25 ID. The flat bears between the sleeve and wheel. Require measured 45–55 N/mm dynamic stiffness at operating preload, frequency and temperature. Treat this as a purchasing and test target. At the nominal 9.8 N load the predicted ring compression is 0.178–0.218 mm. The [solver](../seat_response.py) places the ring in series with each original 100, 500, 1,500 and 4,762 N/mm support. The three failed builds now peak at 15.91, 15.50 and 18.33 N respectively. No bearing rating is implied.
* **Cup.** Three short springs touched the standard stop in a low-damping sensitivity replay. Measure each installed length at the specified load. Below 4.78 mm use D063 with 4.39 mm pocket depth. Otherwise retain D059 with 4.51 mm. Hold the depth to ±0.02 mm. The cut is entirely at the rim. The nut, spring seat and drawbar datums remain fixed. The matched set uses [579 short cups out of 1,280](../results/buffered-cups.csv). The model retains the full D059 rotational inertia for both, an excess of about 0.003 g per short cup. The cup stays on the shaft in the axial model.

The rigid drive uses the [53.672 g CAD estimate](../results/cushion-inertia.json) and the one-way response uses 48.172 g moving mass from the [part ledger](../results/cushion-mass.csv). The sealed access hole is represented as continuous material for inertia. The model does not feed axial displacement back into roller contact. There are 20,480 force checks per cohort. The [342 sensitivity rows](../results/buffered-refined.csv) cover selected builds at 1, 0.5 and 0.25 ms, both beams, and 0.05, 0.15 and 0.30 damping. All passed the axle limits, including the 11 original failures. Clearance and force margins still need instrumented measurement. Confirm loaded compression, creep, pin retention, friction and the response of the rotor and bearings.

**Validation exceptions.** 810034 and 810047 failed optical contrast. 810106 had 0.096825 mm floor clearance against 0.10 mm required. 810111 missed yaw, stopping and grasp at 1 ms, then passed the finer steps. Keep that original failure. See [light cases](../results/validation-screen.csv), [gaps](../results/validation-gaps.csv) and [motion](../results/validation-broad.csv). Single-unit rechecks cannot establish a new independent pass rate.

## Servo supply

**Do not energize this model.** The new B22 is a proposed custom protected 2S1P assembly, project identifier TB-L22. [SIMPOWER](https://www.simpower.co.nz/) offers custom battery manufacture. The request uses the [Molicel INR-18650-P30B data sheet](https://www.molicel.com/wp-content/uploads/Product-Data-Sheet-of-INR-18650-P30B-80111-2.pdf#page=1). At 50% state of charge, two cells at the manufacturer's typical 17 mΩ DC each leave 16 mΩ for protection and internal connections within the 50 mΩ source requirement. Cell impedance is not a finished-pack guarantee.

Require a supplier drawing, compatible external charger, documented protection and balancing, temperature and current limits, fault-current assessment, polarized factory XT30U-F and 18 AWG leads per W001/W002. The assumed protected continuous rating is 10 A. The new maximum envelope is 38.5 × 68 × 21.2 mm. The model retains the lead exits and changes side and end cushions D013/D014. Verify the enclosure radii, insulation, lead relief and clearances. The source and lead specification has no supplier acceptance or quote. Do not substitute the K or original 5 A pack.

**Measurement gate.** Reject a source above 50 mΩ including its protection board at the modeled BAT pads. Measure the warm MASTER and CUT paths separately at no more than 4 mΩ each with four-terminal voltage sensing. These are required measured values for B38. Do not assume an off-the-shelf switch meets them. Account for connector and wire loss once at the same boundaries as the [netlist](circuit.csv). Characterize actual pulse sag at the lowest permitted charge, after ageing and at operating temperature. Check fuse clearing and interruption against the lower-impedance source. Require a current-limited bench supply and no connected motor loads for initial checks.

The [DC solver](../harness_check.py) uses the same simultaneous 1.50 A logic, 2.30 A motor and 3.00 A servo demand and the K dropout estimate. The [Pololu D24V50F5](https://www.pololu.com/product/2851) has load-dependent dropout. The model requires 6.230 V at 3 A, including 50 mV modelling allowance. At 7.40 V open circuit, K gave 6.285 V at S. L gives 6.756 V, **0.526 V input headroom**. The working draw is 2.676 A. The peak is 4.992 A at 90% 5 V buck efficiency. **Correction from [N](revision-n.md).** RAW is 6.908 V above battery negative. Monitor ground rises 0.066 V and the actual modeled reading is 6.842 V. The 6.85 V high-load inhibit trips immediately. The 7.40 V point is a comparison, not the 7.2 V nominal cell-pair rating.

| Test | Result |
|---|---|
| [12 routed DC cases](../results/load-flow.csv) | Five sustained and seven low-voltage rejections |
| [105 source cases](../results/pack-sensitivity.csv) | Includes the 7.2 V point and packs up to 200 mΩ |
| [216 peak cases](../results/servo-corners.csv) | Sweep source, contact and efficiency independently. At 7.4 V and specified resistance, headroom spans 0.495–0.553 V. |
| [60 output cases](../results/servo-output.csv) | Include one 1.50 A branch and two 0.75 A branches. The full catalog low setpoint can leave just 4.629 V at a servo. |

**Screen B21.** The published ±4% output tolerance is too wide to guarantee a 4.75 V terminal floor. Bin for a measured 4.98–5.02 V setpoint under the specified thermal conditions, then measure every servo at the end of its own harness. All 36 selected-setpoint cases retained at least 4.808 V at the terminals and 0.473 V converter headroom. These terminal values assume continued regulation. Only 12 of the 36 clear the local voltage gate. The converter is fixed output. Reject outlying parts. Check startup, stalled-servo spikes, load steps, overshoot, shared returns, regeneration and regulator temperatures with a scope. DC calculations do not bound those transients.

## Firmware and reproduction

[buffered_3v3](../platformio.ini) is the opt-in L build. It uses the common controller, 3.3 V traction rail and transition profile 2. Supply below 6.70 V, or below 6.85 V while drawing over 4.50 A, inhibits the outputs. The earlier 5.65 A ceiling, cumulative 200 ms pulse budget, interlocks, range and timeout checks remain. At 65 °C it inhibits immediately at the control sample. Above 58.5 °C at an admission boundary it requires cooling and deliberate rearming. A software trip cannot replace independent isolation. No firmware has been flashed.

Run `python project.py rebuild` with the V2 toolchain. For already generated results use `python project.py test`. See the [controller tests](../test_buffered.py), [regression log](../results/regression.txt) and [assembly path study](../fabrication/hub/assembly.md). The prior electrical baseline is [K](revision-k.md). Historical studies in the lab retain their original pack, motion and thermal assumptions for comparison.
