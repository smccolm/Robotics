# AE01 · Rear switch guard

30 December 2026 · CNC proposal for an unpowered fit trial

![One-piece rear guard with the post spanning both decks](../../renders/sideAE.png)

The former AC support carried both rockers on narrow rails attached above the upper deck. A downward pull on either corner bent those rails. AE01 puts the face, rounded perimeter, deep side webs and both rear posts in **one continuous solid**. The diagonal ribs transfer load from the rim to both deck levels. The assembly uses the same four deck holes. There is no joint at either marked bezel corner, separate guard rail or thin tab under a screw.

[Machine geometry](AE01.step) · [Fitted assembly](Guard.step) · [Parts and supplier references](kit.csv) · [Installed robot](../current/README.md)

## Geometry and process

Dimensions are in mm in the chassis frame. Machine from one 6061-T6 blank. The finished envelope is 101 × 84 × 84. The R8 outside corners surround a 77 × 54 opening with R5 inside corners. A 17-deep recess puts the leading edge at X −222, about 4.2 beyond the illustrated paddle tips. The switch plate is 2 thick. Each 3.5 side web has two through windows with R4 corners. Web roots blend into the back of the face with R1.65 fillets.

The two openings at Y ±20, Z 55 are 21.08 × 36.83 with proposed R0.35 corners. Dimensions and part selection were checked on 30 December against [DigiKey's VAB1SW0B-AZW00-0 listing](https://www.digikey.com/en/products/detail/carling-technologies/VAB1SW0B-AZW00-0/5114763) and the [Carling V-series drawing](https://www.carlingtech.com/sites/default/files/documents/V-Series_datasheet.pdf#page=21). The blade, case, snap retention and rocker contours are approximations. Prove fit, full travel and finger access with a finished coupon and actual parts.

Request a machining review for opposed setups, tool reach behind the switch plate, burr removal, warpage of the thin panel and finish allowance. Wire EDM is an option for the through cutouts if cutter radius interferes. The colored legend areas represent printed markings. The assumed anodized finish needs a sample. Supplier links identify quoting options. No vendor has accepted this drawing.

## Fastening and removal

The posts replace two D003 spacers. They extend from Z 3 to 43 at X −126 and Y ±36. Reuse four B06 M3 × 0.5 × 8 screws through the 3 mm decks. Nominal engagement is 5 mm in each 7 mm tapped end. Confirm drill depth, tap runout and thread gauge after finishing. The [seat report](../../results/ae-seat.csv) lists full post face area before trimming against the deck outline. It is not the loaded bearing area. The unloaded modeled thread flank gap is approximately 0.045 mm. Bolt heads seat against the decks.

Dry-fit on a fixture supporting both decks. Measure the actual 40 mm gap and match post span before coating. Zero nominal clearance can bind. Remove the cooling assembly for tool access. Isolate power, unplug all six terminals, support the guard and both decks, remove the four screws and relieve any deck clamping before sliding the guard 15 mm rearward. The [seat check](../../guard_study.py) samples seven positions against the two local deck ends. At full withdrawal each deck clears the posts by at least 4 mm at nominal size. Tool access, clamp loads and the extraction path of the individual terminals require a physical trial.

## Static comparison

[All 36 solves](../../results/ae-fea.csv) · [Solver](../../guard_fea.py)

Peak displacement in mm on the 1.25 mm target mesh, with the same aluminum assumptions and local restraint rule for both versions.

| Load | AC | AE |
|---|---:|---:|
| 5.886 N downward through seats | 0.25946 | 0.00485 |
| 10 N switch push | 0.14575 | 0.00687 |
| 15 N sideways at corner | 0.18079 | 0.07261 |
| 15 N downward snag at corner | 0.95313 | 0.02616 |
| 25 N end load | 0.40179 | 0.02261 |
| 5 g equivalent at seats using respective mass budgets | 0.25946 | 0.00768 |

Linear elastic tetrahedra, E 69 GPa and Poisson ratio 0.33. Nodes on mating faces within radius 3.1 of fastener centers are fixed. Threads are replaced by plain bores only in [the mesh input](AE01-fe.step). The corner and seat loads are distributed by available area. Contact patches differ with the geometry. The AE corner snag moves 0.02506, 0.02567 and 0.02616 mm at target pitches 2, 1.55 and 1.25. The finest mesh has 131,111 nodes and 579,988 elements. Snag von Mises stress peaks at 19.17 MPa, with 3.11 MPa at the volume-weighted 99th percentile. Local peaks depend on the mesh and boundary conditions. This calculation omits deck flex, screw preload, wear, fatigue and impact dynamics.

## Motion and clearances

The bare part weighs 126.64 g by CAD against about 60.32 g for AC01. The simulation budgets 190 g for the complete carrier, up from 120 g. It uses an estimated center at (−186, 0, 49) and box inertia. The base mass still includes the replaced posts, conservatively counting about 5.6 g twice. The [gravity replay](../../results/ae-gravity.json) uses rigid collision envelopes. The supported slide is prescribed. After release at zero velocity, the first bench contact occurs at 60.3125 ms with either 62.5 or 31.25 µs steps. Fixed and zero-gravity controls stay still. A reverse approach contacts the guard first.

The [local rigid screen](../../results/ae-fit.csv) includes the battery withdrawal envelope. Minimum modeled separation is 2.00 mm outside the intended seats. Across [144 jacket paths per configuration](../../results/ae-clearance.csv), minimum sampled clearance to the guard assembly is 6.349 mm at W087 after sampling and diameter allowances. These are local checks. They do not establish whole-robot collision freedom, strain relief or production tolerances.

In the lab select **Rear switches**. Use the load selector to compare AC with AE, or **Release carrier** and **Refit** for the supported slide and gravity replay. Use **Studio → Rear posts** to see the machined web.
