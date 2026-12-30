# TitanBot V2 · spring-loaded wheel seat · revision I

**Current L release.** Use the [L manufacturing sequence](../hub/assembly.md) and [load and fitting limits](../../electronics/revision-l.md). This page records the earlier spring design. The shared assembly has been rebuilt with D061 and D062. D063 is an alternative to the nominal D059.

For the updated wheel, counts and independent electrical limits see [revision K](../../electronics/revision-k.md). The figures below record the earlier I run. Files regenerated in place use the revised mass.

Reviewed 29 December 2026. **Engineering hold.** The proposed joint needs a destructive inspection of a spare gearmotor and wheel, then a measured bearing load limit and a guarded endurance test. There is no measured hardware performance.

[Whole robot](Titan-V2-I.step) · [Wheel load path](Seated-wheel.step) · [A3 detail DR-02](spring.svg) · [Purchase list](buy.csv) · [Mechanical parts](make.csv) · [Model reconciliation](coverage.csv) · [Inspection plan](../../bench/README.md#spring-loaded-axles)

![Drawbar, cut cap, spring, cup and nylon-insert nut](../../renders/spring.png)

## What changed

An outward pull on H can accelerate the wheel across its free travel before it hits the end cap. Revision I seats the wheel against the D055 shoulder at rest. A compression spring acts between the D057 cap and the D059 cup. The cup reacts through the B70 locknut and D060 drawbar into the inboard rotor end. The intended static preload closes through the rotor and hub. External loads still reach the bearings. If the wheel separates from its seat, travel beyond the cup clearance would create a second hard impact.

Use **four sets**. Dimensions are in mm. Outward distances are from the robot centre. For the right side reflect the station, retaining a right-hand thread. The bar extends to 85.20 on either side, giving 170.40 overall at the tips. Check side clearance in the arena and prevent snagging. Each modeled wheel assembly weighs 54.508 g, an increase of 0.381 g from H. [Mass and inertia](../../results/spring-inertia.json) use the catalog mass for the coil.

| Part | Process and controlling dimensions |
|---|---|
| [D055 sleeve](../parts/D055_Axle_sleeve.step), D057 cap and D058 modification | Use [DR-01](../retainer.svg) and the [rotor procedure](../retainer.md) for these parts only. Confirm the actual drive flats, rotor centre, thrust surfaces and structural wheel annulus. Hold Ø2.00 ±0.02 through the removed rotor, radial centre error ≤0.06, wall ≥0.75. The model lacks the internal gearing. No machining authorization. |
| [D060 drawbar](D060_Drawbar.step) | Replaces D056. Swiss-turn 17-4 PH H1150, 78.00 ±0.06 under the AF 5.50 × 1.60 head. Ø1.52 ±0.015 shank over 72.20 followed by Ø1.08 × 0.20 relief and 5.60 of M1.6 × 0.35-6g. Inspect straightness and gauge the finished thread. Confirm the tool can produce the relief. |
| [D059 cup](D059_Cup.step) | CNC turn 6061-T6. Opening toward cap. OD 5.60 ±0.03, pocket Ø4.50 ±0.03 × 4.51 ±0.02 deep, base 1.00 ±0.025 and through bore Ø1.86 ±0.02. Confirm concentricity, squareness and burr removal. Check cup motion over the actual threaded major diameter. |
| B71 · [Gutekunst Federn D-111](https://www.federnshop.com/en/products/compression_springs/d-111.html) | EN 10270-1, 0.63 wire, 3.20 mean diameter, OD 3.83 ±0.15, free length 5.50 ±0.19, 3.5 active turns, closed and ground ends, nominal 13.993 N/mm, 0.1362 g. Trade supplier. Verify lot and quote. |
| B70 · [Accu HNN-M1.6-A2](https://www.accu.co.uk/hexagon-nylon-locking-nuts/429108-HNN-M1-6-A2) | A2 locknut with polyamide insert facing out. AF 2.70 and height 1.70. Use a fresh nut at final setting. Verify actual height and running torque. No torque-to-force conversion is assumed. |

[DR-02](spring.svg) supersedes the H free-play instruction. At nominal 4.80 installed length there is 0.29 cap-to-cup clearance and 1.10 thread projection. The catalog's max guide pin of 2.30 and minimum guide bore of 4.20 clear the nominal bar and cup. The coil model assumes one inactive turn at each end and represents the installed helix. End clocking, preload deflection shape and actual end grinding remain unmeasured. A STEP solid is a design reference. Use the catalog part. D059 and D060 are in this directory, inherited shop files are in [parts](../parts), and PCB layouts are in [electronics](../../electronics). Confirm process capability, plating, material certificates and tolerances with the shop before ordering.

## Checks on shape and fit

- The [static assembly check](../../results/spring-clearance.json) evaluated 747 instances and found zero external intersections in its scope. Three overlaps inside a supplier model are itemized separately. The 12-body wheel reference omits the housing, gear teeth, bearings, roller cage and assembly screws. [66 pair checks](../../results/spring-cad.json) and nominal tool access test solid fit.
- The [contact tests](../../results/spring-stops.csv) find a collision at 0.31 travel and none through 0.29. The locknut and insert advance cleanly when rotated through a quarter and a full pitch. Advancing half a pitch without rotating gives positive interference. This checks phase and pitch. Nylon prevailing torque, locking, thread strength, proof and fatigue still need tests.
- In [1,280 sampled stations](../../results/pulse-dimensions.csv) the fixed 4.80 setting met 7.5–12.5 N on all four wheels of 200/320 builds. The fitted design met the modeled dimensional screen on 320/320. We sampled catalog OD and free length tolerances uniformly and **assumed** rate ±8.5%, measurement ±0.01 on free length and ±2% on rate, setting ±0.02, effective friction radius 2 and coefficient 0.05–0.24. The model estimates the installation length from free length and rate, targets 9.8 N and clips to 4.68–4.92. Physical inspection uses a two-load calibration and direct force checks. Evaluate actual measurement capability separately. An observed set, drift or lost contact fails.

## Load calculation and trials

The motion model uses 36 rollers and zero axial travel while seated. Relative angular motion at the key sees estimated friction. [Rig.observe_seat](../../rig.py) projects the force from [MuJoCo 3.3.7 inverse dynamics](https://mujoco.readthedocs.io/en/3.3.7/APIreference/APIfunctions.html#mj-rnepostconstraint) on each axle, with positive demand outward. A free-body regression checks both signs. The [secondary model](../../src/axial.h) uses 48.75 g moving mass, linearly interpolated 1 ms input and 10 µs integration. It starts at preload equilibrium. Forces are N, lengths mm and time ms.

- At displacement x and velocity v, shoulder force is max(0, P − kx − cv) while x < P/k. Spring force is max(0, P + rx). Add an opposing unilateral contact beyond cup travel. Damping c = 2ζ√(mk). Free play uses P = r = 0 and the H gap. Both replays receive the same force history. This is a one-way comparison. Motion after lift or contact loss cannot feed back into the wheel trajectory.
- The screen covers both optical profiles, every wheel and k = 100, 500, 1,500 and 4,762 N/mm at ζ = 0.15. Reject if shoulder, outer reaction or net load exceeds **20 N**, contact lifts, cup bottoms, stroke exceeds 0.58, spring length falls below 3.94 or spring force exceeds 18.799 N. The spring ceiling subtracts the stated 3.03 N tolerance from the supplier's 21.829 N dynamic force. The other joint limits are proposed engineering criteria. Gearbox allowable loads remain unknown.
- [First group](../../results/spring-system.csv) passed 288/320. On [36 selected cases](../../results/spring-transitions.csv), joint passes were 18 on the earlier controller, 33 with shorter lateral braking, 35 with additional yaw modulation and 33 with extra lateral duty. We retained the third setting and tested a separate group. The [firmware changes](../../electronics/motor-supply.md) apply only to the fitted spring target.
- [New group](../../results/pulse-system.csv) used seeds 720000–720319 and fork stream 2777831. Two assemblies failed washer selection. All 318 admitted builds reached the motion targets in both profiles. Six missed thermal reserve. Three exceeded the proposed shoulder limit and one lifted 0.000327 mm. **308/320** passed the combined model. The exact one-sided 95% binomial lower bound of **93.99%** assumes independent draws under this model. Shared errors in material, contact, thermal and optical assumptions are outside the interval. The [optical stress case](../../results/pulse.json) at 50 µA failed all 320.
- Across [10,176 load cases](../../results/pulse-impacts.csv), peak net demand in the free-play replay was 105.44 N and the spring version reached 11.84 N. Its highest internal shoulder force was 21.67 N. Peaks can come from different times and stations. [Force input](../../results/spring-excitation.csv) and [10 ms trace](../../results/spring-impact-trace.csv) preserve the largest free-play event. These estimates are sensitive to contact assumptions.
- [Resolution study](../../results/spring-refined.csv) on 21 selected broad-beam replays kept the motion result at 1, 0.5 and 0.25 ms. The joint failed on 4, 0 and 3 cases respectively, or 6, 1 and 7 with lighter damping ζ = 0.05. **Impact predictions have not converged.** The selected group cannot estimate population frequency. Record transient loads and deflection, correlate the damping and stiffness and rerun the screen before relying on the peaks. The [earlier rotor FEA](../../results/rotor.json) also lacks verified material, bearing support and local stress convergence.

## Reproduce

Run from TitanBot V2 in the project environment. `python project.py test` checks committed results and replays the stored waveform without private measurements. For a rebuild, `python project.py prepare` regenerates the geometry and mass model. With earlier studies present, run these commands in order. The force caches stay local.

```text
python spring_trials.py --pilot --sensitivity --mission --impact
python transition_study.py
python spring_trials.py --final
python preload.py --trace --refine
python project.py test
```

Use [the bench procedure](../../bench/README.md#spring-loaded-axles) to collect independent data. The simulation and worksheet cannot release a physical build.
