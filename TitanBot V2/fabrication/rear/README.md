# AC · Rear switch carrier

Design review, 30 December 2026. Unbuilt. [Parts and suppliers](kit.csv) · [Carrier](AC01.step) · [Assembly](Rear.step) · [Installed view](../../renders/mountedO.png) · [Contact graph](../../results/ac-joints.csv)

![Rear view of the mounted MAIN and CUT controls](../../renders/rearO.png)

The two blocks in the old assembly represented B38, a pair of **external bench switches**. They were drawn at the ends of the harness with their coordinates fixed to the robot. They had neither a carrier nor mass or contact surfaces in the solver. The lab now shows the supported replacement across drive profiles. The O STEP, parts lists and archived tests still describe their original configurations. Apply this kit separately. The AC drive option combines the carrier with [AB fingers](../jaw/README.md), [AA control](../../electronics/edge/README.md) and the Y/Z changes.

## Fit and sequence

1. Machine AC01 in one piece from 6061-T6, nominal mass 60.32 g. X points forward, Y left, Z up from the keel underside. The carrier spans X −222 to −121, Y ±42 and Z 23 to 87 mm. The rear face is X −205. The 2 mm wall has two vertical 36.83 × 21.08 mm openings at Y ±20, Z 55 with R0.35 corners. Test a coupon with the actual switch first. Review cutter reach, interior corner relief, edge break and final finish with the shop.
2. With the supply disconnected, insert the switches from the rear. Confirm both clips seat against the inside wall and the guard ears clear both rocker positions. Verify contact pairs before fitting the harness. Attach six insulated disconnects from inside. Keep the other two MASTER blades isolated and protected.
3. Before the upper cooling plate goes on, remove B06 screws 4 and 8 at X −126 and Y ±36. Seat the two 2 mm feet on the bridge at Z 46. Install two AC02 M3×10 through the Ø3.4 holes, retaining nominal 5 mm engagement. Check thread depth, post material, driver access and preload. No hanging load on any wire.
4. Check the tray through its full withdrawal and verify service access. [Rigid envelopes](../../results/ac-rigid.csv) give a minimum 1.00 mm gap away from intended joints. [Jacket checks](../../results/ac-jackets.csv) compare 144 paths in each routing, including the Q probes, to carrier envelopes. The lower bounds subtract jacket radius and half the 0.08 mm sampling interval. Closest are W004 on O at 5.94 mm and W087 on AC at 4.55 mm. These are local nominal checks. They exclude slack motion, real splice bodies and the mating interfaces themselves.

## Terminal schedule

The original W-series B38 lists 12 V, below a fully charged 3S pack at 12.6 V. Provisionally select two [VAB1SW0B-AZW00-0 rockers](https://www.digikey.com/en/products/detail/carling-technologies/VAB1SW0B-AZW00-0/5114763) rated 15 A at 24 V DC. The [Carling V-series drawing](https://docs.rs-online.com/20da/0900766b8148d9a8.pdf) informs the case, blade pattern and paddle. Clip shape, travel, pin origins and terminal interiors remain estimates. Confirm circuit A against samples.

| Panel marking | Function | Blade pair | Harness |
|---|---|---|---|
| MAIN | MASTER feed | 3 → 2 | W004 → W005 |
| CUT | Actuator feed | 3 → 2 | W007 → W009 |
| CUT | Isolated status | 6 → 5 | W087 → W119 |

Use the Z loop assignment for AC. Never substitute a logic supply for the loop. [AC05 paths](../../results/ac-tails.csv) add 15.21 mm of centerline per lead to the X −143 datum. Allow separately for crimps and service. Extend power conductors continuously. The [TE 9-520183-2](https://www.te.com/en/product-9-520183-2.html) accepts 22–18 AWG. Do not crimp bare 30 AWG sense wire in it. Specify terminated pigtails with a qualified insulated transition to W087 and W119. Their splice geometry and strain relief remain open. Check disconnect retention on the nominal 0.78 mm tabs, dry-circuit performance, off-state isolation and warm resistance including both disconnects. The model allows 4 mΩ per loaded switch for O and 10 mΩ for AC. No safety or restart-inhibition rating is assumed.

## Why the assembly stays up

The two feet bear on the bridge. The bolts restrain overturning. The switch bezels and installed clip envelopes bear against opposite panel faces. All 29 solids have a continuous chain of nominal contacts to AC01. No positive-volume intersection was found at those contacts. Contact alone cannot prove retention.

The live robot uses a rigid child body with an assumed complete mass of 120 g, center at (−184, 0, 53) mm and rectangular inertia estimate. In a simulated reverse approach at 0.30 m/s the first wall contact was a guard ear. In a separate lift check, the robot fell 8.04 mm in 40 ms under 9.81 m/s². [Rear switches → Release carrier](http://127.0.0.1:8790/) plays a separate fixed-deck MuJoCo experiment at ⅛ speed. It removes the bolts and disconnects the harness. A free joint then lets the assembly pivot onto the bench with the mounting end still on the bridge. This is a recorded simulation with contact envelopes. It does not change drive power.

| [Solver checks](../../results/ac-gravity.json) | First bench contact | Maximum modeled penetration |
|---|---:|---:|
| Free, 62.5 µs | 89.4375 ms | 0.078 mm |
| Free, 31.25 µs | 89.46875 ms | 0.085 mm |
| Bolted, or free at zero gravity | None in 1 s | No displacement |

[Linear static analysis](../../results/ac-fea.csv) meshes AC01 from STEP with three tetrahedral refinements at E = 69 GPa and ν = 0.33. With ideal fixed feet, a downward 5 g equivalent at the seats gives 0.158 mm and 39.8 MPa peak von Mises on the finest mesh. A separate 10 N push gives 0.103 mm and 23.7 MPa. The combined case partially cancels bending and gives 0.077 mm and 20.2 MPa. These loads exclude impact, slip, fatigue, contact compliance and real clip forces. Measure the assembled mass, deflection and bolt retention before use.

Reproduce with `rear_cad.py`, `rear_study.py` and `mounted_fea.py` after preparing the O assembly and AB geometry. See the [drive comparison](../jaw/README.md) for the effect of adding mass.
