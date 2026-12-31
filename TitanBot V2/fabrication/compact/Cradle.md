# AH01 · Fit a motor on the bench

30 December 2026 · Printable prototype · Dimensions in mm

![Front left station before attaching the wheel](../../renders/cradleAH.png)

The [Adafruit 3777](https://www.adafruit.com/product/3777) is purchased. AH01 combines four supports, the upper clamp and its two foam pressure pads into one resin print with a solid roof. The old AD01 opening provided a wire passage. Both new motor leads leave beyond the end of the cradle. Two transverse M2.5 screws now use the mounting bores in the [supplier solid](../../vendor/adafruit/3777.step), Ø3 through an 18.6 wide case. The holes are 17.6 apart at 20.6 from the shaft axis toward the terminals.

## Sort before washing the prints

[Print the bench sheet](Motor-fit.pdf) at actual size. The four hole patterns and shaft centerlines are dimensioned from the chassis datum. Verify the 50 mm bar before use.

Keep each part in its named tray through washing, curing and inspection. Mark the corner and grade on the roof with a paint pen before mixing trays. Left and right are the robot's own, with the gripper at the front. The black disk faces inward and the two socket heads face the wheel. Check both conditions. The model assumes that the locating boss faces the robot's right on every gearbox.

| Station | Print | Dimensioned solid | Lower seat | Shaft height above keel underside |
| --- | --- | --- | --- | --- |
| Front left | [FL G2](AH01-FL-G2.stl) | [STEP](AH01-FL-G2.step) | [0.90](AH02-G2.dxf) | 15.10 |
| Front right | [FR G6](AH01-FR-G6.stl) | [STEP](AH01-FR-G6.step) | [1.00](AH02-G6.dxf) | 15.20 |
| Rear left | [RL G6](AH01-RL-G6.stl) | [STEP](AH01-RL-G6.step) | [1.00](AH02-G6.dxf) | 15.20 |
| Rear right | [RR G2](AH01-RR-G2.stl) | [STEP](AH01-RR-G2.step) | [0.90](AH02-G2.dxf) | 15.10 |

These grades reproduce the displayed build. Grade spacing is 0.025. Select from [loaded measurements](../saddle/README.md) and match the seat and roof together. A nominal print layer height cannot establish that tolerance. Use a finished laminate seat, measure the cured part at several points and match or finish the bearing faces. Stop for a rocking seat or a case that binds. Additional grades need a regenerated pair of files.

## Assembly order

1. Disconnect the pack. Remove the wheel, shaft accessories and optical disk from the work area. Start with a bare gearbox. Open **Compact V2 → Motor mount**, select your corner and choose **Play assembly**. The animation rotates each actual assembly to face the driver toward you. On the right pair the boss is on the screw head side. On the left pair it is on the nut side.
2. Place AH01 **flat roof down** with both socket heads facing the bench edge. Put the entire roof on the bench, with the edge parallel to the side of the cradle about 20 mm from the motor centerline. Hold it steady using the roof and fixed sidewalls. Keep the shaft and terminals free. Match the round Ø4 boss to the single flared channel. Lower the motor vertically, with the shaft under the short overhang and the terminals toward the diagonal braces. The guide has 0.20 nominal radial allowance. Check the flat case sits against the roof and verify daylight through both bores. **Sight bores** demonstrates this with a light behind the inboard cheek. If it jams, back out. Do not pull a misaligned case in with a screw.
3. Seat two [5 AF M2.5 nuts](https://www.accu.co.uk/hexagon-nuts/7886-HPN-M2-5-A2) in the inboard recesses. Slide four B62 nuts into the feet, parallel flats along the slot walls. Use temporary tape across the entries if needed. Remove the tape once the threads have started. Nut pockets resist rotation and can still drop loose hardware.
4. From the wheel side insert both [M2.5 × 30 full-thread screws](https://www.accu.co.uk/metric-cap-head-screws/642004-SSCF-M2-5-30-A2). Slide the screw nearest the roof through both cheeks without turning or pushing against resistance. Start it by one turn with a hand-held 2 mm hex driver. Leave 2.55 mm under its head. Start the other screw the same way before bringing either head into contact. If either catches, remove both and reseat the case. Snug alternately by hand. A 3 mm advance from first engagement represents 6⅔ turns. The model allows 1 mm beyond the M2.5 nut. Check that the plastic case has not distorted, the shaft turns freely and the nuts stay put under vibration. Establish a torque limit on a spare assembly.
5. Center the matched AH02 seat on the case while inverted. Offer up the keel, use the four existing holes and start all four retained M3 × 8 screws from beneath. Seat progressively in a cross pattern with a 2.5 mm hex key. Fit the disk and wheel last. Repeat the loaded corner-height check after final assembly and a hot dwell. Inspect for cracking, fastener relaxation, disk runout, side play and shifted wheel contact. Service one corner at a time.

![Light behind the inboard cheek shows two clear bores on FL](../../renders/boresAH.png)

## Check the fit before threading

![Tilt and lateral offset combined at the gearbox](../../renders/dryFitAH.png)

Open **Motor mount → Sight bores** and select **Try a bind**. The backlit view shows the nominal seated motor. The graph magnifies the remaining radial gap on the side toward the error, from screw entry on the left to the inboard wall on the right. At 0.20 mm offset, 0.20° tilt consumes the remaining 0.05 mm and the screw meets the motor bore before the far cheek. **Center** restores the nominal case. The two factory bores share this calculation. A green trace only covers a straight shank with a centered entry. The test excludes thread engagement, case rotation, debris, part tolerances and hand tremor.

With the nuts still out, slide both actual screws through together, then withdraw them. Both should move freely without displacing the gearbox. If the second sticks, remove the screws, clean the channel and reseat the boss against its datum. If the problem repeats, check the cured hole spacing and motor batch against the sheet. Reject the fit if the case must flex to align. The nut pockets cannot correct a bad fit.

## Getting the tool square

![Driver and bench clearance on FR](../../renders/toolAH.png)

Open **Tool access** in the motor animation. The [Wiha PicoFinish 42424](https://digicat.wiha.com/tools/screwdrivers/precision-screwdrivers/picofinish/hexagon-socket/picofinish-fine-screwdriver/42424) is a 2 mm hex driver with a 50 mm blade, 18 mm handle diameter and 150 mm overall length. Its handle envelope intersects a continuous flat bench by 0.40–0.50 mm at the screw nearest the roof. Do not tilt the driver to clear the bench. With the handle beyond the edge, the [swept tool checks](../../results/ah-tools.csv) give at least 1.60 mm around a 5 mm shank envelope and 45.95 mm around the assumed 50 mm diameter grip envelope. The modeled grip covers only the handle length. Check your knuckles, the actual tool and any bench lip or apron.

The [straight insertion study](../../results/ah-start.csv) assumes an axis centered at the entry and an adverse offset in the same plane as the tilt. At 0.20 mm motor offset the straight screw has only 0.05 mm left at the far end of the bore. At 0.20° of tilt it interferes by 0.034 mm. These are geometric limits before thread start. Check free passage through both holes on the cured print with the nuts removed before final assembly. Do not use screw torque to make the holes line up. A 0.30 mm offset is an out-of-tolerance test.

## Evidence and limits

The [insertion and tool checks](../../results/ah-fit.csv) use two handed front solids. The rear reflects X. The 3777 halves supply four coaxial half-bores. The ten sampled insertion positions on each side are clear. Reversing the boss produces about 18.57 mm³ of interference, an intentional negative control. Minimum nominal clearances are 0.15 at the cheek, 0.25 between screw major diameter and OEM bore, 1.6 around a Ø5 driver stem and 0.46 to the rotational encoder envelope. Check the actual driver handle, print shrinkage and OEM production lot. The animation uses straight nominal paths and one bit at a time. It does not simulate a person's grip or starting torque.

The [structural study](../../results/ah-fea.csv) uses independent meshes of the exported shapes, rigid nut seats and linear materials. The [Blu Lava Black data sheet](https://siraya.tech/pages/blu-tough-blu-lava-black-tds) lists 2.5 GPa tensile modulus and 1.15 g/cm³ cured density. The 1.5 GPa sensitivity case is an assumption. The 25, 75 and 125 N roof patches test service and overload sensitivity separately from transverse and bearing loads. Loads, mounting stiffness, print anisotropy and creep need measurements. The rigid driving simulation does not feed local resin bending back into the wheel positions. A thermal cycle and real loaded alignment test remain essential.

## Load comparison

The [320 motion histories](../../results/ag-reaction.csv) peak at 21.55 N vertical, 14.67 N lateral and 69.73 N estimated roof reaction with the old foam preload removed. The previous AG run reached 18.39 N laterally and ruled out relying on a 15 N side case. The final study uses 25 N for both the bearing and lateral checks.

At the finest mesh and 2.5 GPa modulus the 75 N roof case reaches 0.221 mm maximum displacement and 21.70 MPa local peak stress. At 125 N the largest displacement is 0.368 mm and the highest local stress is 36.17 MPa. The 1.5 GPa overload reaches 0.613 mm. These values are larger than the grade spacing. Even the 25 N roof case moves the loaded area by up to 0.048 mm. Verify loaded ride height under real wheel loads before accepting the shim grades.

The two finer meshes differ by less than 3% in loaded roof travel. Local peaks near fixed seats remain mesh sensitive. The direct sparse solver and the multigrid-preconditioned iterative solver agreed within 0.000001 mm on the first 30 original cases. Use the direct option to `cradle_fea.solve` for independent checks. A linear solve only tests the assumed restraints. It cannot establish fit after curing, creep life or resin thread pullout. The screws engage metal nuts.

Compared with the first closed-roof design at 16.31–16.41 cm³, tapering the rear webs reduces the finished resin volume to 11.57–11.65 cm³ per corner, about 13.3–13.4 g excluding supports. Each motor station now has 14 mounting items including the seat, all six screws and six nuts, versus 16 previously. This is a part-count reduction. We have no weighed chassis or vendor quote yet.

## Mass and mounting tradeoff

The [mount mass estimate](../../results/ah-mass.csv) excludes the four identical retained keel screws per station. It uses signed mesh volumes for the old clamp and CAD volumes for the replacement. The assumptions in g/cm³ are 1.01 for PA12, 1.41 for POM, 0.48 for foam before compression, 7.9 for steel, 1.15 for cured resin and 1.85 for G10. The compact parts list previously proposed a PA12 bridge and POM spacers without qualifying that assembly. Against that light proposal the keyed print, sheet and new metal fasteners add about 8.05 g per motor, or **32.2 g across the robot**. The 12 g added station allowance in the rigid replay covers this estimated increase. This comparison excludes the separate converter change and assumes the original fixed body mass remains a useful baseline. Weigh the completed robot and update the mass and inertia model before accepting travel predictions.
