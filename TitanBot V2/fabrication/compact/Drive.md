# AF drive and power distribution

The current drive uses [timestamped commands](../../bench/Feedback.md). Use **Test a 120 ms delay** to hold the final packets in transit, or **Run link-loss test** to simulate a complete outage. The firmware for this revision is **compact_3v3**. The motion trials in this document used the earlier radio model.

**Fixed-module baseline** · The compact viewer now uses the [AG01 pair](../../electronics/ag/README.md) and [AH01 mounts](Cradle.md). The instructions for the drive controls still apply. The fixed-module comparison uses the revised AJ deck, AK servo leads and the earlier source settings.

30 December 2026 · Simulation only · No hardware trials

[Live lab](http://127.0.0.1:8790/) · [Build notes](README.md) · [KiCad](../../electronics/deck/Deck.kicad_pcb) · [Pinout](Pinout.pdf) · [Test summary](../../results/af-live.json)

![Drive controls and two-channel simulation trace](../../renders/af-drive.png)

## Drive the compact build

In **Compact V2 → Drive**, confirm the simulated jaws are clear, choose **Jaws checked**, then **Arm**. Hold W or S for forward or reverse, A or D to strafe, Q or E to turn. Use the matching touch buttons or press Escape to stop. **Run link-loss test** commands forward, strafe and yaw, then interrupts commands. Reset before repeating. Opening a different view closes the AF connection. Disconnects release ownership and request stop. The simulator listens on loopback only.

The AF view has its own control session at `/af-sim`. The earlier AE twin retains `/sim`. AF is a driving exercise with the servo and control electronics present. The pan and jaw meshes remain in their neutral pose. The automated grip studies use a separate payload fixture. The switch inspection view previews mechanical travel independently. Both physical toggles are assumed closed in Drive.

The camera follows translation with a fixed world heading. **Wide view** reveals the full arena. The model uses MuJoCo pose, shaft, coupling, axial and roller states. The remaining chassis contact shapes are simplified. The 36 passive rollers spin on their individual 45° axes. The assemblies retain the original 284 drive meshes and four AD saddles. The 60 g rear module is an allowance. Other inertial properties, airflow and radio propagation are inherited assumptions. Compare [mass estimates](../../results/af-comparison.json) with a weighed assembly before drawing conclusions about traction.

The plot samples the simulated monitor at the 40 ms display interval while moving. It shows input current and the difference between open-circuit battery voltage and the locally referenced INA260 bus. Each supply solution integrates 10 ms of motor demand. The drive rail is a dynamic common-reservoir estimate. The servo indication uses the lower of the gate's capacitor model and the weakest calculated powered terminal. The gate state takes precedence when it disconnects. The display cannot resolve converter ripple, contact bounce, instantaneous inrush or switching spikes.

## Electrical change

The common layout now includes a front VS pour, back V5 pour and inner ground plane. The track-only board failed the heavy servo load even though the motion tests drew far less current. The second outer copper pour also shortens the resistive path from the logic converter to the distant camera. No extra cable, connector, layer or custom metal part was added. The existing deck mass estimate already charges the entire unetched area. Obtain a stack-up, solderability and clearance review from the board house. Solid pad connections will absorb heat during soldering.

[Load pairs](../../results/af-peak.csv) compare the same circuitry, load splits, harness and return plane with the outer fills disabled or enabled. At 11.4 V open circuit, 85% efficiency, a 3.432 V motor setting, 1.54 A logic, 2.30 A motor demand and 3.00 A servo demand plus discharge supervision, each row reports the worst of four servo splits. Three rotate a 1.5 A load through the channels with 0.75 A on each other channel. The fourth applies 1 A to each. Voltages below use a 5.00 V logic source.

| Board | Servo source | Lowest servo terminal | Lowest logic terminal |
| --- | ---: | ---: | ---: |
| Tracks only | 5.04 V | 4.742 V | 4.760 V |
| Filled | 5.04 V | 4.806 V | 4.932 V |
| Filled | 5.06 V | 4.826 V | 4.932 V |
| Filled | 5.08 V | 4.846 V | 4.932 V |

**Do not accept an unscreened 5 V regulator on the basis of this simulation.** [Pololu 2851](https://www.pololu.com/product/2851) specifies fixed 5 V with 4% accuracy. Its nominal maximum current depends on thermal conditions. The model's selected output bins are hypotheses. There is no adjustment screw. The [2849 motor module](https://www.pololu.com/product/2849) also needs a loaded thermal test. Neither board has been measured here.

[Source sweep](../../results/af-threshold.csv) uses 5.08 V on both 5 V sources. At 25 mV increments, first passing open-circuit voltages were 10.850 V with 100 mΩ pack and 10 mΩ switches, 11.025 V with 150 mΩ and 10 mΩ, and 11.075 V with 150 mΩ and 20 mΩ. The controller pulse test combines worst voltage and current errors over 300 ms. These numbers are sensitivity results. They do not set protection thresholds or qualify the proposed battery.

[Component sweep](../../results/af-tolerance.csv) repeats the peak case at 11.1 V, 150 mΩ source and 20 mΩ switches. At 80% of nominal deck foil thickness and 10 mΩ per servo plug contact, 5.04 V gives 4.8012 V with the [BD return](Host.md), up from 4.7997 V. Raising contact resistance to 11 mΩ drops the result to 4.7982 V in [the boundary test](../../test_compact_power.py). A 1.2 mV calculated margin is too small for hardware selection. With a 5.08 V source the predicted minimum is 4.8412 V, falling to 4.8112 V at 20 mΩ contacts. At the 4.80 V source corner, the logic supply can fall below its 4.75 V floor. These are deterministic design corners. They carry no manufacturing-yield probability.

## What the model solves

- [Sheet results](../../results/af-plane.json) contain the normalized PCB hash, grid refinements, port ordering, resistance matrices and current residuals. The solver parses the filled KiCad polygons and confirms the route segments, layers and all 264 contact locations against the physical layout. Ground uses 27 ports, VS four and V5 fourteen. Terminal cells at the plated wall share a potential. Isolated raster fragments without contacts are dropped. All ports on a sheet must be connected. The AF01 AV meshes use 471,744 ground, 996,630 VS and 729,277 V5 unknowns including ports. The final grid change shifts the VS result by 0.094 mΩ, about 0.28 mV at 3 A. The 5.04 V comparison case at 11.4 V pack and 5.00 V logic now gives a minimum of 4.805–4.806 V across the three meshes using the default contact model. Resolution, pin and termination errors matter at that margin.
- The [circuit solver](../../compact_bus.py) connects reduced sheets with finite barrel allowances to the 70 °C copper tracks, factory tails, XT30 pair, fuse, toggles, monitor, hot harness, AA01 impedances and separate converter inputs. Constant-power input loads iterate to a residual below 10 nW. Independent current checks cover the main switch, shunt and actuator switch. Logic draw is divided into six fixed fractions. Same-layer tracks covered by a pour are omitted from the branch model. VS and V5 routes now stay in the front and back pours respectively. The projected PCB view omits copper fills for clarity. Inspect the KiCad file for fabrication.
- The motor model replaces the old external loop allowance with 38.41 mΩ, the higher of two modeled unilateral VM feeds, plus individual traces, 22 AWG leads, joints and two contacts per motor. The [JST XH data sheet](https://www.jst-mfg.com/product/pdf/eng/eXH.pdf) lists 10 mΩ initially and 20 mΩ after environmental tests. The model uses 20 mΩ for XH. Servo plugs use a separate 10 mΩ assumption. The aggregate motor feed bounds the positive-current DC paths. It does not solve separate reservoir dynamics or simultaneous regeneration on opposite sides.
- Firmware trials use the mobile-panel controller and gate interlocks. [Fit and stress](../../results/af-live-new.csv), [mission and fault plan](../../results/af-live-plan.csv), [wheel reactions](../../results/af-live-reaction.csv) and [interrupted grip](../../results/af-live-cuts.csv) retain the same test populations. The 640 fit and stress runs cover 320 specimens twice. The 704 ordinary missions are separate from the 96 injected interruptions. A fault counts as a shutdown only if it latched and ended with both power and torque disabled. It remains a failed mission. Motion peaked at 1.45 A servo demand. The 3 A electrical sweep is a separate load case.

## Prototype acceptance work

Use a current-limited fixture and an independently verified disconnect. The switch rating, wetting current, fuse coordination, regulator start-up, capacitor inrush, cell protection and connector temperature remain open. Do not treat the simulation as permission to energize the prototype.

1. Check the source configuration, actual foil thickness, pin direction, polarity, continuity and isolation. Measure the VM loop and both switch contacts with a four-wire instrument. Measure the actual servo harness resistance including both mating contacts.
2. Screen candidate converters under the specified loads, including the hot end of the intended operating range. Start with the 5.08 V servo case and a 5.00 V logic case for comparison. The decisive limits are at the loads. Confirm every attached component's permitted upper voltage before trying any source. A source that cannot deliver the required loaded voltage needs replacement or a distribution redesign.
3. Measure at all three servo connectors and at the controller, camera and fan. Cycle the asymmetric and equal splits. Record minimum, peak, temperature, contact losses, re-arm behavior and actual bus current. Reject excursions below the 4.80 V servo and 4.75 V logic design floors. Allow for instrument uncertainty, ageing, cold start and transient margin before release.
4. Capture real switch-on and interruption traces with a scope. Compare them against the DC model only after averaging over the same interval. No physical build has passed this procedure.

To reproduce the decision, run `python compact_plane.py`, `python guard_trials.py live`, `python compact_power.py --report` and `python -m unittest -v test_compact_power` from the V2 environment. Use `python project.py compact` for a full board rebuild. The supply curves and component specifications were reviewed on 30 December 2026.
