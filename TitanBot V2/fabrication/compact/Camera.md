# Pan camera, pickup view and moving harness

30 December 2026 · AN revision of AM01 · Dimensions in mm

[Open the live camera study](http://127.0.0.1:8790/#pan) · [Installed head](AM02.step) · [Printable carrier](AM01.stl) · [Spline coupon](AM03.stl) · [Sweep data](../../results/am-sweep.csv)

![Camera side of the printed carrier](../../renders/cameraAM.png)

## What moves

AM01 combines the pan hub and the two board guides in a single print. Only the carrier, output spline, M2 retainer, camera and the flexible section of the two leads move. The deck plug and the servo case stay fixed. The gauge is used only to measure the fit and adds no mass to the robot. The board and sensor lean forward together, aiming the optical axis 22.5° down. The flex stays on the board. Estimated cured carrier mass is 2.97 g before finishing.

Select **Camera** to inspect the front, **See terminals** for the back, then **Sweep** to check travel. **Drive** takes its angle from the simulated controller output. The inset uses a perspective camera at the lens and an assumed 62° horizontal field of view. It is a synthetic 4:3 image. Field of view, focus, scene exposure, lag, radio throughput and tracking of the physical spindle have not been measured.

## Purchased board and measurement basis

B14 is [TinyTronics ESP32CAM with OV2640](https://www.tinytronics.nl/en/development-boards/microcontroller-boards/with-wi-fi/esp32-cam-wifi-and-bluetooth-board-with-ov2640-camera). Order the headerless version or remove the headers before fitting. The [Ai-Thinker module specification](https://static.distyparts.com/disty-files/datasheets/80/65/09/8065092-1597-1687-ND.pdf) gives a 27 × 40.5 mm outline. The [C277946 footprint and pin table](https://easyeda.com/api/products/C277946/components?version=6.4.19.5) and [mechanical reference](https://modules.easyeda.com/3dmodel/c8dd4b7f92dd458aad747d33d7c19b95) use a 40 mm outline. AM keeps the card-end datum and adds 0.5 at the antenna. Pad pitch is 2.54 and row spacing 22.86. The first row is 4.61 above the card end. A 1.0 mm PCB, 0.90 plated through bores and 1.50 lands are assumptions for this candidate. Verify them on the received board.

The module envelopes capture the measured card cage, radio shield and connector positions. Optical stack, antenna artwork, FPC routing, smaller passives and joint shapes are representative. No antenna tuning or exact sensor geometry is claimed. The card opening faces the base. Remove the board to service the slot. Keep the flash disabled for the existing logic-load model.

![Rear of the module showing the two wire landings](../../renders/terminalsAM.png)

## Fit and service sequence

1. Print [AM03](AM03.step) with the same process and orientation planned for [AM01](AM01.step). The notch identifies the closest fit. The three sockets use profile factors 1.009, 1.030 and 1.050 against the [Adafruit 1143 spline](../../vendor/adafruit/1143.step). Their depth is 3.10. Clear supports and fully cure before gauging. The middle socket is used in the current print. If it binds or slips, select and regenerate the profile before continuing.
2. Confirm B54 against the actual actuator tap and available depth. The M2 × 4 screw is a candidate. The model gives 3.08 penetration and 0.42 to the bottom of the spindle. Reject mismatched threads or a bottoming screw. Fit AM01 on a centered, unpowered spindle, then insert the screw **before** the board. The case has 0.40 nominal running clearance below the hub. Confirm free rotation and a seated screw by hand. The board will cover the axial tool path.
3. Identify the two lands by the printed legends and verify polarity before soldering. On the camera side with antenna up, the power pair is at lower left. It appears at lower right from the radio side. CAM.1 goes to 5 V (B14.8), CAM.2 goes to the adjacent GND above (B14.7). These numbers refer to C277946. Do not substitute the selectable VCC pin. The leads enter from the radio side. CAM1 and CAM2 measure 87.60 and 90.30 to the rear pad plane. Allow extra conductor through the board and crimp allowance before cutting. Strip to give a 1.15 bare transition behind the board, pass through the via, trim, solder and inspect both sides. Verify continuity and isolation before applying AK03 relief over the rear transitions. Keep compound clear of both guide lands.
4. Seat the OV2640 flex and close the latch. Use a 10 × 7.2 × 0.132 cut of 9472LE under the sensor on the card cage. Confirm the actual ribbon agrees without creasing. Spread each tip outward by about 1.25. Slide the prewired board **down and aft** along both tilted slots while feeding the free tails behind the plate. For each 10 mm down, move 4.14 mm toward the rear. A vertical push will jam the guides. Release the catches only after the bottom edge seats. Check the catches return, the lens faces forward and down and the board clears the screw. The modeled gap to the retainer is 2.60. The swept edge clearance is 0.20 and the component envelope clears the guides by 0.39. Verify actual board thickness against the 1.56 guide slot.
5. Form the two bends outside the tool bridge, plug into CAM and check the complete travel by hand before powered trials. For removal unplug first, support the board, release both catches and slide the board up and forward along the guides. Avoid pulling on the solder joints.

## Clearance and limits

The [fit report](../../results/am-fit.json) uses 289 poses at 0.25° spacing. For each pose, a scalar solve moves a bend while preserving each centerline length. A diagonal rise around the tool bridge trims 17.91 mm from the initial tilted-head trial and keeps the complete harness at 3,514.18 mm. Nominal minimum bend radius is 4.223, minimum between jackets is 1.042, nearest stationary wire is 4.582 away and the minimum sampled surface gap is 0.492. The rotating parts reach 19.90 from the spindle. [Pairwise solid checks](../../results/am-contact.csv) and explicit booleans cover terminations where exposed metal and cast silicone intentionally touch. The centerline screen excludes 1.5 at the two ends and checks beyond 2.5 against the lead's own boot and conductor. These are sampled kinematics with a 1.10 jacket OD. The renderer interpolates 73 frames with less than 0.002 mm measured centerline difference at intermediate quarter degrees.

Verify the actual wire OD, supplier dynamic bend limit, conductor temperature, crimp and potting adhesion, pan current and travel with the loaded head. Cycle the actual cable pair and check abrasion and contact resistance. A geometrically feasible path does not establish that the cable will follow it unaided.

## What the operator can see

![Simulated lens at neutral with numbered obstacle 01](../../renders/viewAM.png)

Use the expand control on the inset to inspect the obstacle markers. Each mark at the bottom edge represents 50 mm of horizontal spacing on that face. The target graphics do not affect the collision geometry.

The [pitch study](../../results/an-pitch.csv) compares the old level camera with 52 tilted positions in half-degree increments. Each score is the smallest edge margin among pad vertices at five jaw positions with the camera centered, marker 01 at center pan and marker 04 at +36°. At an assumed 62° horizontal field, even the closest pad vertex in the old layout was 56.6 pixels out of frame. A 22.5° pitch maximized the worst margin at all four fields tested. At 62° it leaves 18.9 pixels inside the image at 320 × 240. At 54° only 0.77 pixels remain. At 50° the best score is −13.08 pixels. These scores cover specific poses. A pan toward the side takes a jaw out of view.

The [first-hit test](../../results/an-sight.csv) casts rays to 84 points per inward pad face at five jaw positions. It checks the installed triangles and bounds cable obstruction separately. At neutral pan and 62°, all 840 points are visible with empty jaws, including at each of the two ±2° aim errors. At 54° and −2°, 832 remain visible. At 50° and −2°, 778 remain. The [marker study](../../results/am-view.csv) projects the four arena faces through 73 pan angles. The center ray along the bottom edge meets the bench plane about 112 mm forward of the lens at 62°. Chassis pitch and height change this in Drive.

### Focus and lens choice

The [OV2640 data sheet](https://dl.espressif.com/dl/schematics/Camera_OV2640.pdf) gives 2.2 µm pixels. The estimate uses a 1600 × 1200 crop, 3.52 mm wide. [SunFounder](https://docs.sunfounder.com/projects/esp-cam-kit/en/latest/component_camera.html) lists f/2.4 and a 68° field for its module. [Arducam](https://www.arducam.com/blog/esp32-machine-vision-learning-guide/) lists 65° for a stock camera. Neither specifies the optics supplied with [B14, product 002132](https://www.tinytronics.nl/en/development-boards/microcontroller-boards/with-wi-fi/esp32-cam-wifi-and-bluetooth-board-with-ov2640-camera). A 65° diagonal field would imply about 54° horizontally for a rectilinear 4:3 image. Check which axis a vendor quotes.

The [48 thin-lens cases](../../results/an-focus.csv) estimate blur disk diameter in pixels at 320 × 240. For a 62° horizontal field at infinity, the equivalent focal length is 2.93 mm. The nearest pad is 52.5 mm deep along the optical axis. Markers 01 and 04 are 619 and 663 mm deep at their respective headings.

| Focus assumption at f/2.4 | Effective horizontal field | Near pad | 01 | 04 | Worst frame margin |
| --- | ---: | ---: | ---: | ---: | ---: |
| Infinity | 62.0° | 6.19 | 0.53 | 0.49 | 18.89 px |
| 100 mm | 60.5° | 3.03 | 2.81 | 2.84 | 15.84 px |
| 60 mm | 59.5° | 0.82 | 5.14 | 5.18 | 13.70 px |

Balancing near and far blur gives 97.3 mm in this model, with about 0.091 mm of image distance change. The stock lens may have a fixed or glued barrel. The animation's focus selector explores sensitivity. It does not command an autofocus motor. With a 54° lens focused at 100 mm, the effective field shrinks to 52.4° and the worst point is cropped by 4.06 pixels.

Before printing a batch, place a ruler and contrast targets at the three working depths, record the actual 4:3 output with the flash off and measure field, edge crop and readability. Repeat through jaw travel. The depth-based preview can bleed at object edges and omits distortion, sensor processing, compression and motion blur. The original deck model assigns 28% of the logic current to the camera, or 431.2 mA at the 1.54 A stress point. The [B14 link study](../../bench/Video.md) replaces only this share with an independent load sweep. The simulation uses controller PWM estimates and a synthetic scene. **Video link** in Camera exercises the [onboard viewer](../../bench/Video.md) with those synthetic frames. There is no physical shaft feedback or measured camera stream.

### Pickup with the camera centered

![Simulated 50 g token held after support removal](../../renders/pickupAN.png)

In **Drive**, select **Jaws checked** and **50 g pickup**. The script centers the pan, closes the simulated fingers on a free body, withdraws its support at 600 ms and interrupts the radio at 3,600 ms. Watch the upper stripe, jaw readings and link state. Use **Reset** to repeat.

All [32 simulated carries](../../results/an-pickup.csv) reached timeout at 3,750 ms. In 40 ms samples after tray withdrawal through 3,600 ms the largest observed downward displacement relative to the chassis was 0.348 mm. At 62° the worst projected stripe margin was +62.39 pixels. Even the most favorable stripe corner with the old level camera was 69.47 pixels out of frame. These are geometric projections without an occlusion test on the moving token. The [first run](../../results/an-token.csv) continues through loss of control to 4,080 ms, by which point the token had moved down 0.777 mm. The contact column records obstacle contact. Peak currents in this file are sampled telemetry. Use the separate scope study for fast electrical events. No hardware trials have been run.

## Rail loading

[AM01 finite-element results](../../results/am-fea.csv) use three independent tetrahedral meshes of the print, rigid restraint below the base at the spline, Poisson ratio 0.36 and 2.5 GPa plus a 1.5 GPa sensitivity case. The [resin data sheet](https://siraya.tech/pages/blu-tough-blu-lava-black-tds) provides the reference modulus and density. Feed outward pressure into the two slot bottoms near the hooks. The spread load in the table is per rail. Side and lift loads are totals.

At 2.5 GPa the force per tip for 1.25 mm opening fell from 1.46 to 1.34 to 1.26 N across the three meshes. The finest mesh has 139,538 tetrahedra. Peak calculated equivalent stress during opening reached 15.88 MPa. With a 12 g assembly pressing one side at a nominal 5 g, maximum tip movement was 0.264 mm at 2.5 GPa and 0.439 mm at 1.5 GPa. A separate 2 N pull along the guides gave 0.020 mm tip movement in the softer case.

These small-strain predictions exclude print defects, long-term creep, contact impact, cure shrinkage, notch sensitivity and repeated snap cycling. The fine and middle meshes differ by about 6% in the opening force and 5% in peak stress. Do not set a pass load from a mesh peak. Inspect the roots after each insertion on a coupon and repeat after thermal dwell. A cracking or non-returning hook rejects the part.

## Repeat the check

Run `python project.py compact` in the configured V2 environment for a complete regeneration. With the shipped meshes, `python pan_fit.py`, `python pan_vision.py`, `python pan_fea.py`, `python pan_pickup.py` and `python -m unittest -v test_pan` repeat the focused checks. The default direct solve preserves diagonal pivots on the restrained symmetric stiffness matrix and verifies residuals. For an independent multigrid-preconditioned conjugate gradient solve, pass `direct=False` to `pan_fea.build` with a different output path. The two methods agreed within 0.000001 mm in tip travel and 0.000001 MPa in local peak stress for all 18 cases on 30 December. On this workstation the direct solve took about 12 seconds with diagonal pivots. The original pivot strategy consumed over 15 minutes before it was stopped during the fine mesh.

With an idle local simulation at port 8790, Node, Playwright and Chromium, run `node bench/camera.cjs`. Set CHROME_PATH for a system Chrome installation. This replay operates the local simulator, including arming, a forward command, a stop and a reset. It checks five different lens frames, target pixels, control feedback and the small-screen layout. Screenshots go in the project cache. On 30 December the model predicted the center of 01 at (0.500, 0.0825) at neutral and 04 at (0.0803, 0.1295) at +36°. The corresponding 15 × 11 pixel regions in the simulated image contained 64 and 42 pixels matching the target colors. The replay also checked the focus preview, visible token and both fingers, independent jaw angles, timeout, manual jaw command and pan feedback. These checks establish agreement with the rendered scene only.
