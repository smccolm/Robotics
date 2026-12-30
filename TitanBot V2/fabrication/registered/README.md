# Integrated prototype N

30 December 2026 · Simulation only · Hold for inspection and bench testing

**Roller update** · The N simulation omits load-dependent sliding friction. An assumed sliding coefficient of 0.12 and 0.12 mm loss of radius gave 225/320 loaded mission passes. See the [O bearing study](../rolling/README.md) and [N04 alignment procedure](../hub/registered.md#registration-loads-and-fit) before fabrication.

[Robot STEP](Titan-V2-N.step) · [Harness STEP](../harness/Harness-K.step) · [Buy](buy.csv) · [Make](make.csv) · [Installed item references](coverage.csv) · [Bench plan](../../bench/README.md)

![TitanBot with the four registered wheels](../../renders/registered.png)

Open both STEP files at the same origin, in millimetres. Harness K includes the distribution boards. The robot STEP contains the four complete wheel stacks and the headerless current monitor. The geometry is nominal. Inspect the actual threads with gauges before accepting parts.

## What changed

- [Each wheel](../hub/registered.md) takes one N01, one matching N02, a K01 insert, five L08 screws and nine L07 rollers with N03 screw axles. The key sets angular orientation. The visible split is the mating plane. A locating fit allows assembly clearance. Measure retained clamp force separately.
- At the right wheels the inclined journal reverses about the local Y axis before the station rotation. [Vertex comparisons](../../results/keyed-installed.csv) check the socket, helix and seat at all 36 placements. A second check projects the actual viewer vertices onto each inclined axis and checks the asymmetric ends at −16.55 and +17.56 mm. Reversing a formerly symmetric pin would have put the socket inside.
- [TB-N01](../monitor/N01-monitor.step) replaces the INA226 module. The KiCad board drives both the copper geometry and [sheet calculation](../../electronics/revision-n.md#budget-for-board-losses). The two extra CB2-5 fasteners are included under B55. The support has a nominal 0.20 mm bond layer. Check process coupons, electrical isolation and solder fill.
- The schedule supersedes the wheel, loom and monitor entries in the earlier preload schedule. Use the [terminal and cut schedule](../../electronics/circuit.csv). Treat custom pack B22 as a request for engineering review. Procurement links identify candidates. Availability, substitutes, shaft modification and manufacturing acceptance remain open.

## Limits of the checks

[Static intersections](../../results/keyed-clearance.json) cover 784 items. The STEP round trip preserved 1,357 solids. The screen flags more than 0.001 mm³ of common volume. Long mounting screws use head envelopes, and selected pillars use cylindrical envelopes. Three internal overlaps in the supplied PCA9685 model are listed separately. Zero additional flagged intersections were found. This screen does not resolve microscopic gaps, deformation or tool access. The [wheel assembly study](../hub/registered.md) covers insertion and driver motion.

The [cable screen](../../results/keyed-wire-fit.json) compares 124 routes against the neutral-position mesh and distribution board envelopes. The closest sample is W026 beside Permit lead 24. Subtracting the 0.0125 mm half-step and 0.00005 mm rounding allowance leaves **0.44425 mm** on the mesh. [Close approaches](../../results/keyed-jackets.csv) exclude stripped ends and intended antenna contact. This bound does not include tessellation error, real wire shape, assembly motion or dimensional variation.

![Current monitor with solder mask omitted for inspection](../../renders/monitor.png)

Select N registered in the lab to use the N wheel inertia and 3.3 V motor profile. The [installed O revision](../integrated/README.md) is the default. Manual driving estimates servo loads while slewing. The payload trial draws current from simulated jaw forces. The servo and logic voltages are calculated branch minima. The displayed input margin is servo converter input less its modeled minimum. The on-board INA260 observes local bus voltage and current only. Use [the full electrical report](../../electronics/revision-n.md) for overload cutoffs and physical limits.

## Reproduction

After the upstream wheel, monitor and loom exports, run `monitor_mount.py`, `monitor_copper.py`, `registered_build.py`, `registered_bom.py` and `registered_fit.py` from the V2 directory. Run `project.py render` to rebuild the plates, [cutaways](../hub/registered.md#read-the-sections) and film. The default lab uses all three mesh files. The regression suite checks their digests against the renders and cable report. A full build requires the tools in the [lab setup](../../README.md).
