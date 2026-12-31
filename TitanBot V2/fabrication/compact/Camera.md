# Camera head and moving harness

30 December 2026 · AM prototype · Dimensions in mm

[Open the live camera study](http://127.0.0.1:8790/#pan) · [Installed head](AM02.step) · [Printable carrier](AM01.stl) · [Spline coupon](AM03.stl) · [Sweep data](../../results/am-sweep.csv)

![Camera side of the printed carrier](../../renders/cameraAM.png)

## What moves

AM01 combines the pan hub and the two board guides in a single print. Only the carrier, output spline, M2 retainer, camera and the flexible section of the two leads move. The deck plug and the servo case stay fixed. The gauge is used only to measure the fit and adds no mass to the robot. Estimated cured carrier mass is 2.87 g before finishing.

Select **Camera** to inspect the front, **See terminals** for the back, then **Sweep** to check travel. **Drive** takes its angle from the simulated controller output. The inset uses a perspective camera at the lens and an assumed 62° horizontal field of view. It is a synthetic 4:3 image. Field of view, focus, scene exposure, lag, radio throughput and tracking of the physical spindle have not been measured.

## Purchased board and measurement basis

B14 is [TinyTronics ESP32CAM with OV2640](https://www.tinytronics.nl/en/development-boards/microcontroller-boards/with-wi-fi/esp32-cam-wifi-and-bluetooth-board-with-ov2640-camera). Order the headerless version or remove the headers before fitting. The [Ai-Thinker module specification](https://static.distyparts.com/disty-files/datasheets/80/65/09/8065092-1597-1687-ND.pdf) gives a 27 × 40.5 mm outline. The [C277946 footprint and pin table](https://easyeda.com/api/products/C277946/components?version=6.4.19.5) and [mechanical reference](https://modules.easyeda.com/3dmodel/c8dd4b7f92dd458aad747d33d7c19b95) use a 40 mm outline. AM keeps the card-end datum and adds 0.5 at the antenna. Pad pitch is 2.54 and row spacing 22.86. The first row is 4.61 above the card end. A 1.0 mm PCB, 0.90 plated through bores and 1.50 lands are assumptions for this candidate. Verify them on the received board.

The module envelopes capture the measured card cage, radio shield and connector positions. Optical stack, antenna artwork, FPC routing, smaller passives and joint shapes are representative. No antenna tuning or exact sensor geometry is claimed. The card opening faces the base. Remove the board to service the slot. Keep the flash disabled for the existing logic-load model.

![Rear of the module showing the two wire landings](../../renders/terminalsAM.png)

## Fit and service sequence

1. Print [AM03](AM03.step) with the same process and orientation planned for [AM01](AM01.step). The notch identifies the closest fit. The three sockets use profile factors 1.009, 1.030 and 1.050 against the [Adafruit 1143 spline](../../vendor/adafruit/1143.step). Their depth is 3.10. Clear supports and fully cure before gauging. The middle socket is used in the current print. If it binds or slips, select and regenerate the profile before continuing.
2. Confirm B54 against the actual actuator tap and available depth. The M2 × 4 screw is a candidate. The model gives 3.08 penetration and 0.42 to the bottom of the spindle. Reject mismatched threads or a bottoming screw. Fit AM01 on a centered, unpowered spindle, then insert the screw **before** the board. The case has 0.40 nominal running clearance below the hub. Confirm free rotation and a seated screw by hand. The board will cover the axial tool path.
3. Identify the two lands by the printed legends and verify polarity before soldering. On the camera side with antenna up, the power pair is at lower left. It appears at lower right from the radio side. CAM.1 goes to 5 V (B14.8), CAM.2 goes to the adjacent GND above (B14.7). These numbers refer to C277946. Do not substitute the selectable VCC pin. The leads enter from the radio side. CAM1 and CAM2 measure 88.29 and 87.87 to the rear pad plane. Allow extra conductor through the board and crimp allowance before cutting. Strip to give a 1.15 bare transition behind the board, pass through the via, trim, solder and inspect both sides. Verify continuity and isolation before applying AK03 relief over the rear transitions. Keep compound clear of both guide lands.
4. Seat the OV2640 flex and close the latch. Use a 10 × 7.2 × 0.132 cut of 9472LE under the sensor on the card cage. Confirm the actual ribbon agrees without creasing. Spread each tip outward by about 1.25. Lower the prewired board through both slots, feeding the free tails behind the plate. Release the catches only after the bottom edge seats. Check the catches return, the lens faces forward and the board clears the screw. Each board edge has 0.20 nominal lateral clearance. Verify actual board thickness against the 1.56 guide slot.
5. Form the two bends outside the tool bridge, plug into CAM and check the complete travel by hand before powered trials. For removal unplug first, support the board, release both catches and lift vertically. Avoid pulling on the solder joints.

## Clearance and limits

The [fit report](../../results/am-fit.json) uses 289 poses at 0.25° spacing. For each pose, a scalar solve moves a bend while preserving each centerline length. Nominal minimum bend radius is 4.335, minimum between jackets is 0.592, nearest stationary wire is 5.304 away and the minimum sampled surface gap is 0.495. [Pairwise solid checks](../../results/am-contact.csv) and explicit booleans cover terminations where exposed metal and cast silicone intentionally touch. The centerline screen excludes 1.5 at the two ends and checks beyond 2.5 against the lead's own boot and conductor. These are sampled kinematics with a 1.10 jacket OD. The renderer interpolates 73 frames with less than 0.002 mm measured centerline difference at intermediate quarter degrees.

Verify the actual wire OD, supplier dynamic bend limit, conductor temperature, crimp and potting adhesion, pan current and travel with the loaded head. Cycle the actual cable pair and check abrasion and contact resistance. A geometrically feasible path does not establish that the cable will follow it unaided.

## What the operator can see

![Simulated lens at neutral with numbered obstacle 01](../../renders/viewAM.png)

Use the expand control on the inset to inspect the obstacle markers. Each mark at the bottom edge represents 50 mm of horizontal spacing on that face. The target graphics do not affect the collision geometry.

The [projection study](../../results/am-view.csv) uses the actual arena blocks and the two installed jaw envelopes. It sweeps 73 headings for each of three assumed fields. With a 62° horizontal field, the front target center is in the frame at neutral and the left target marked 04 enters at +36°. The level optical axis misses both jaws throughout the sweep. At the most favorable pose, the highest projected jaw corner still falls 9.65 mm below the lower field boundary at its depth. Even 75° leaves a 1.60 mm miss. In the static bench view, the bottom center ray meets the z = 0 plane about 274.5 mm forward of the lens. Height and chassis pitch change that reach in Drive. Target projections ignore possible obstruction and distortion.

Use this view for navigation only. The operator cannot confirm a pickup through this optical layout. Sight of the contact area requires a changed optical axis or a verified wider lens and a new fit test. The compact controller reports a PWM estimate. It has no shaft-angle feedback and this release supplies no live B14 video stream.

## Rail loading

[AM01 finite-element results](../../results/am-fea.csv) use three independent tetrahedral meshes of the print, rigid restraint below the base at the spline, Poisson ratio 0.36 and 2.5 GPa plus a 1.5 GPa sensitivity case. The [resin data sheet](https://siraya.tech/pages/blu-tough-blu-lava-black-tds) provides the reference modulus and density. Feed outward pressure into the two slot bottoms near the hooks. The spread load in the table is per rail. Side and lift loads are totals.

At 2.5 GPa the force per tip for 1.25 mm opening fell from 1.45 to 1.33 to 1.26 N across the three meshes. The finest mesh has 140,920 tetrahedra. Peak calculated equivalent stress during opening reached 15.34 MPa. With a 12 g assembly pressing one side at a nominal 5 g, maximum tip movement was 0.261 mm at 2.5 GPa and 0.435 mm at 1.5 GPa. A separate 2 N vertical pull gave 0.016 mm tip movement in the softer case.

These small-strain predictions exclude print defects, long-term creep, contact impact, cure shrinkage, notch sensitivity and repeated snap cycling. The fine and middle meshes differ by about 6% in the opening force and 11% in peak stress. Do not set a pass load from a mesh peak. Inspect the roots after each insertion on a coupon and repeat after thermal dwell. A cracking or non-returning hook rejects the part.

## Repeat the check

Run `python project.py compact` in the configured V2 environment for a complete regeneration. With the shipped meshes, `python pan_fit.py`, `python pan_vision.py`, `python pan_fea.py` and `python -m unittest -v test_pan` repeat the focused checks. The default direct solve preserves diagonal pivots on the restrained symmetric stiffness matrix and verifies residuals. For an independent multigrid-preconditioned conjugate gradient solve, pass `direct=False` to `pan_fea.build` with a different output path. The two methods agreed within 0.000001 mm in tip travel and 0.000001 MPa in local peak stress for all 18 cases on 30 December. On this workstation the direct solve took about 12 seconds with diagonal pivots. The original pivot strategy consumed over 15 minutes before it was stopped during the fine mesh.

With an idle local simulation at port 8790, Node, Playwright and Chromium, run `node bench/camera.cjs`. Set CHROME_PATH for a system Chrome installation. This replay operates the local simulator, including arming, a forward command, a stop and a reset. It checks five different lens frames, target pixels, control feedback and the small-screen layout. Screenshots go in the project cache. On 30 December the model predicted the center of 01 at (0.500, 0.544) at neutral and 04 at (0.100, 0.586) at +36°. The corresponding 15 × 11 pixel regions in the simulated image contained 55 and 38 pixels matching the target colors. These checks establish agreement with the rendered scene only.
