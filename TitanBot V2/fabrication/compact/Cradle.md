# AH01 · Fit a motor on the bench

31 December 2026 · Printable prototype · Dimensions in mm

![Front left station before attaching the wheel](../../renders/cradleAH.png)

The [Adafruit 3777](https://www.adafruit.com/product/3777) is purchased. AH01 combines four supports, the upper clamp and its two foam pressure pads into one resin print with a solid roof. The old AD01 opening provided a wire passage. Both new motor leads leave beyond the end of the cradle. Two transverse M2.5 screws now use the mounting bores in the [supplier solid](../../vendor/adafruit/3777.step) from [Adafruit CAD](https://github.com/adafruit/Adafruit_CAD_Parts/blob/main/3777%20TT%20Motor/3777%20TT%20Motor.step), Ø3 through an 18.6 wide case. The holes are 17.6 apart at 20.6 from the shaft axis toward the terminals.

[Identify the holes](http://127.0.0.1:8790/#motor-holes) from the driver side. Look for the pair **between the shaft and the metal motor can**. The other Ø3 opening is 14 mm beyond the shaft, through a 2.8 mm tab. The cradle has no matching screw seats there. Leave it free. The [geometry test](../../test_aj.py) measures all six cylindrical faces across the two halves of the supplier model. Check the delivered lot against those dimensions.

## Sort before washing the prints

[Print the five-page guide](Motor-fit.pdf) at actual size. Page one sorts the parts, page two shows where to stop the screws and page three covers the optional AH05 holder. Cut out the page four cards and put one by each dry tray. Page five identifies the two mounting holes and covers the optional AH06 centering fork. With the roof down and heads toward you the shaft is on your left for FL and RR. The round locating boss is on the far side for FL and RL. Use both cues to distinguish the four positions. The four hole patterns and shaft centerlines are dimensioned from the chassis datum. Verify the 50 mm bar before use.

If an unmarked part leaves its tray, use **Motor mount → Check a loose cradle**. Put the closed roof down and turn the round screw openings toward you. The hexagonal nut recesses should be on the far side. Find the long overhang above the shaft and look inside for the flared slot. Choose both sides in the checker. It flags a wrong corner while keeping the intended corner selected. The table follows the geometry of the four [exported solids](../../test_ag.py).

| Long overhang | Flared slot | Corner |
| --- | --- | --- |
| Left | Far wall | Front left |
| Right | Near wall | Front right |
| Right | Far wall | Rear left |
| Left | Near wall | Rear right |

Check the part against its tray card and measure the grade separately. Two prints of the same corner at different heights would give the same answer here. If the slot is unclear, inspect the cured surface and compare it to the drawing before lowering the motor.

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
2. Place AH01 **flat roof down** with both socket heads facing the bench edge. Put the entire roof on the bench, with the edge parallel to the side of the cradle about 20 mm from the motor centerline. Hold it steady using the roof and fixed sidewalls. Keep the shaft and terminals free. Match the round Ø4 boss to the single flared channel. Lower the motor vertically, with the shaft under the short overhang and the terminals toward the diagonal braces. The guide has 0.20 nominal radial allowance. For help centering, try [AH06](#using-the-optional-centering-fork). Check the flat case sits against the roof and verify daylight through both bores. **Sight bores** demonstrates this with a light behind the inboard cheek. If it jams, back out. Do not pull a misaligned case in with a screw.
3. Leave all nuts out. Slide the two [M2.5 × 30 screws](https://www.accu.co.uk/metric-cap-head-screws/642004-SSCF-M2-5-30-A2) in from the wheel side by hand, starting nearest the roof. Leave the first in while checking the second. Both tips should emerge without turning the screws or moving the case. If using AH06, lift it straight out now and check that both edges are intact. **Check both tips** shows the inboard view. If either binds, remove both and reseat the motor.
4. Select **Clear nut seats**. Pull each screw back until there is about 4 mm under its head. The shanks still pass through both walls and the motor. Check both nut seats are clear. The nominal tip is now 1 mm short of the nut. Use the position of the actual tip as the deciding check.
5. Seat one [5 AF M2.5 nut](https://www.accu.co.uk/hexagon-nuts/7886-HPN-M2-5-A2) in the recess nearest the roof. Use a small strip of removable tape on its outer face, leaving a tail to center the nut. Alternatively use the [AH05 holder](#holding-the-nut-during-the-first-turn) shown in the animation. Leave the other hand free for the driver. Push the screw forward gently to contact. With a hand-held 2 mm hex driver, start just one turn, leaving about 2.55 mm under the head. Repeat with the other nut. If either catches, stop and reseat. Remove the holder immediately after each first turn. Remove any tape before either tip protrudes. The pockets resist rotation but do not retain loose nuts.
6. Bring the two heads into contact by hand. A 3 mm advance from first engagement represents 6⅔ turns. The model allows 1 mm beyond the M2.5 nut. Check the case for distortion and the shaft for free rotation. Establish a torque limit on a spare assembly and check for loosening under vibration.
7. Slide the four B62 M3 nuts into the feet one at a time, with the flats parallel to the slot walls. Use removable tape over each opening until all four keel screws have started. Remove the tape before fitting the disk and wheel. Center the matched AH02 seat on the case while inverted. Offer up the keel, use the four existing holes and start all four retained M3 × 8 screws from beneath. Seat progressively in a cross pattern with a 2.5 mm hex key. Fit the disk and wheel last. Repeat the loaded corner-height check after final assembly and a hot dwell. Inspect for cracking, fastener relaxation, disk runout, side play and shifted wheel contact. Service one corner at a time.

![Light behind the inboard cheek shows two clear bores on FL](../../renders/boresAH.png)

Choose **Trace motor plug** to follow the selected corner to the underside of the deck. Verify that pin 1 goes to that motor’s A tab and pin 2 goes to B. Use **Inspect motor mount** to return to the same station. [Check the label and pin order](Connectors.md) even when the plug fits. For example, both the front right and camera leads may reach the front left header.

With the **robot upright**, A is the upper tab for FL and RL and the lower tab for FR and RR. These positions reverse while the cradle is upside down on the bench. A and B are names in this design. Mark and meter the actual leads and verify motor direction separately.

The [installed model check](../../results/as-motors.csv) fits circles to the exported screw heads, both walls and the gearbox bores at each corner. It checks all eight axes against the corresponding nut centers and verifies an 18.6 mm case span. The columns at the right identify the nearby tab at that height. The conductors terminate on the motor tabs. The mounting bolts have no electrical function. Small offsets in this table reflect mesh precision. Check the physical fits below.

## Check the fit before threading

| Both screws passed by hand | Both retracted for nut insertion |
| --- | --- |
| ![Both tips project beyond the empty pockets](../../renders/tipsAH.png) | ![Screw tips recessed with shanks still through the gearbox](../../renders/parkAH.png) |

![Inverted gearbox with a predicted bind at the upper hole](../../renders/dryFitAH.png)

Open **Motor mount → Sight bores** and select **Try a bind**. The roof is on the bench, so its screw is the lower of the two. At 0.20 mm offset, 0.20° tilt consumes the remaining 0.05 mm and both screws meet the motor bores before the far cheek. **Center** restores nominal alignment.

Choose **Second binds**. The lower screw passes. The upper one hits the motor. The backlights change color to show predicted fit while the model stays at its nominal dimensions. Each numerical reading gives the minimum radial clearance along that path. The graph shows the tighter path, from the outer wall at left to the nut side at right.

- **Roof hole offset** measures the displacement of the first cradle hole from the corresponding gearbox bore along the line joining the two screws. Positive is toward the feet.
- **Spacing error** is cradle spacing minus gearbox spacing. Measure center to center on both parts. For equal holes, two equal snug gauge pins measured across their outer edges give the spacing after subtracting one pin diameter. Use the same method on both parts.
- **Screw tilt** assumes a centered entry at the head seat and points each screw away from its bore center. The far end of the motor bore is 23.95 mm from entry. The inboard cradle wall extends to 27 mm.

In this example, 0.10 mm offset and a +0.15 mm spacing error put the second hole 0.25 mm out of line. At 0.10° tilt the first screw has 0.108 mm clearance in the motor and 0.103 mm at the far wall. The second overlaps the motor by 0.042 mm radially. The [48 solid gauge checks](../../results/ah-pair.csv) include positive and negative deviations and each physical orientation of the [3777 model](../../vendor/adafruit/3777.step). They test the motor against shifted Ø2.50 gauge axes. The wall calculation assumes nominal Ø2.80 holes in the cradle. These deviations are trial values. No cured part or actual motor lot has been measured. The screen excludes burrs, case rotation, pilot engagement and hand tremor. The next check adds a sideways miss at entry.

### Check the locating boss before reaching for a tool

The key keeps the gearbox facing the right way. Its 4.40 mm slot gives the nominal 4 mm boss room to move along the length of the motor. A seated roof alone cannot center the two mounting holes. With the pack disconnected and both screws out, place the roof flat on the bench, put a light behind the nut pockets, and gently center the two circular openings together. Hold the gearbox by the case, clear of the shaft and leads. If one opening clears while the other stays clipped, check rotation and hole spacing. Never wedge the case against one end of the slot to hold it still.

Try [Motor mount → Sight bores](http://127.0.0.1:8790/#motor-fit) and choose **At slot edge**. A straight screw misses the entry center by 0.06 mm in the opposite direction from a 0.20 mm gearbox shift. It clears both printed walls, then catches the motor. **Reseat gearbox** changes only the gearbox shift to zero. **Center all** also removes the other errors. The plot combines opposing offsets to show the tightest side. The model stays at nominal dimensions. The numbers explain why a seemingly aligned screw can catch. They are not targets for hand placement.

![A straight but offset screw catches the motor at the end of the locating slot](../../renders/slotAH.png)

| Case shift | Screw offset | Printed wall gap | Motor gap | Dry pass |
| ---: | ---: | ---: | ---: | --- |
| 0 | 0 | 0.15 | 0.25 | Both clear |
| +0.20 | 0 | 0.15 | 0.05 | Little margin |
| +0.20 | −0.06 | 0.09 | −0.01 | Both bind |
| 0 | −0.06 | 0.09 | 0.19 | Both clear |

The [30 December 2026 fit check](../../cradle_register.py) imports the four exported AH01 STEP files and positions the [purchased gearbox](https://www.adafruit.com/product/3777) using the [vendor solid](../../vendor/adafruit/3777.step). At each corner the nominal case fits when translated 0.20 mm in either direction. At 0.21 mm it intersects the print. [80 records](../../results/ah-register.csv) include eight blocked case positions and 72 straight Ø2.50 probe paths across the remaining positions. Sixteen probe paths intersected the motor bore. The CSV reports zero distance and positive intersection volume on interference. The signed gaps above come from the circular sections. These deliberately selected cases do not predict an assembly yield.

### Using the optional centering fork

One [AH06 print](AH06.stl) serves both grades and all four cradles. [STEP](AH06.step) · [Play alignment](http://127.0.0.1:8790/#motor-center) · [A4 page 5](Motor-fit.pdf#page=5) · [Solid checks](../../results/ah-fork.csv). The two faces of the V touch the round locating boss. The blade runs between the existing slot walls. Remove the fork before fitting nuts. It adds no parts to the vehicle.

1. Print in the same trial resin as the cradle. Put supports on the grip and keep them off the blade and the 120° V. Wash and post-cure to the [resin maker's instructions](https://siraya.tech/pages/blu-tough-blu-lava-black-tds). Measure the straight blade in several places. The design is 4.20 wide by 1.60 thick in a 4.40 slot. Try the cured tool in each empty slot. Stop for a tight slide, chipped edges or a rocking blade.
2. Seat the unpowered gearbox as in step 2 above. Bring the V down the open slot. Use one hand to steady the ribbed grip and case. Gently shift the case until both faces touch. If it sticks, lift the fork out and inspect the seat. Never drive the fork in. Choose **Stuck** in the viewer to see the stop at first contact.
3. Slide both screws by hand with the other hand. The roof screw is lower on the bench. With both tips through, lift the fork out and inspect it. Choose **Clear nut seats** to continue. If this needs another hand, put the fork aside and use the backlight method. Count the interruption in the [trial record](../../bench/motor-template.csv).

**Comparison on 31 December 2026.** Use **Test fork play**, then **At slot edge**. With a 0.06 entry miss opposite the case shift and zero tilt, the nominal slot edge gives −0.01 radial clearance in the motor. With a square blade touching both V faces, the case can still be off by half the difference in widths, or 0.10. At that limit both motor and print clear each screw by 0.09. The animation shows a centered tool. A slot that prints wider, a narrow blade, a tilted grip or unequal V faces can lose the margin. For instance, a 4.50 slot and 4.10 blade leave 0.20 of play each way even if the tool stays square.

[The CAD study](../../cradle_fork.py) checks the actual AH06 export, the four AH01 exports and the [3777 supplier model](../../vendor/adafruit/3777.step). The 100 rows comprise 16 travel checks, 20 sampled contacts, eight forced jams, 16 blade offsets, eight displaced contacts and 32 screw checks. Both screws clear the swept tool by at least 5.19. A 0.11 blade offset intersects the wall at all four stations. Pushing to full depth with the case stuck at either edge intersects the boss by about 0.111 mm³. A real operator should stop well before that. The model assumes rigid parts, square insertion and frictionless sliding. It cannot establish whether a person can hold alignment, how much force a real part needs or whether the V will chip. Inspect the actual fit before relying on the tool.

### Checking a cured fork and screw angle

In [Motor mount](http://127.0.0.1:8790/#motor-center) open **Check the printed fork**. Measure the straight part of this slot and the same blade at several heights. Use the midpoint of each observed range and one common uncertainty **u** that covers the larger half-range plus measurement error. Changing corners clears the slot measurement. Verify the uncertainty still covers the new measurements. If the smallest plausible slot could touch the largest blade or a nominal Ø4 boss, stop and investigate the fit.

For straight parallel walls and a square tool touching both sides of the boss, the remaining lateral play per side can reach **(slot − blade) / 2 + u**. The width check assumes the fork holds this position, correct bore spacing and a 0.06 mm sideways entry error in the opposite direction. The [calculator](../../web/cradle_motion.js) finds the tilt at which the worst radial gap first closes on either screw. It includes both the lateral drift and the enlarged projected screw radius. **Sight bores** updates this angle for the selected errors. The plotted part stays at nominal geometry.

| Slot / blade | ± bound on each | Offset bound | First contact |
| --- | ---: | ---: | --- |
| 4.40 / 4.20 | 0 | 0.100 | 0.191° at far wall |
| 4.40 / 4.20 | 0.02 | 0.120 | 0.167° at motor |
| 4.40 / 4.20 | 0.09 | 0.190 | Possible contact even straight |
| 4.40 / 4.20 | 0.10 | — | Blade itself may bind |

The [browser test](../../bench/centering.cjs) checks the first-contact calculation against an independent expression. For radial play C, screw radius r, depth L and tilt a, contact occurs when (C + r) cos(a) − L sin(a) = r. Use the smaller angle for the wall at 27 mm and both bores at 23.95 mm. The 31 December 2026 comparison covered 16,464 combinations with maximum numerical disagreement below 0.000000003°. This checks the solver on the same ideal geometry.

These are simulated sensitivity examples. The angles explain why hand pressure can hide a bind. Do not try to hold a fraction of a degree by eye. Rest the roof on the bench, use backlight and let both screws slide with fingertip pressure before applying a tool. The calculation excludes wear, jaw asymmetry, tilted blade, actual boss variation and hand forces. Record a real dry fit separately for each corner.

### Telling a crooked start from a bad fit

Select **Side slip** in **Sight bores**. Even if the gearbox is square, a screw can start against one side of the entrance and hit the opposite cheek of the cradle before the tip emerges. Take the driver away. Support the head loosely, look along the bore, re-center and slide the screw in without turning. Try the roof screw first, leave it loose and repeat on the foot side. If the second screw still catches, recheck the locating boss, flat seat and both hole centers before trying to thread anything.

[96 additional solid checks](../../results/ah-hand.csv) on 30 December 2026 used the [Adafruit 3777](https://www.adafruit.com/product/3777) [STEP](../../vendor/adafruit/3777.step) and both printed walls of each corner. They test an error perpendicular to the line joining the screws, measured from the center of the entry hole. We leaned the screw in the most adverse direction for each solid separately. The graph shows the minimum possible radial gap at each section. Its limiting directions can differ along a single path.

| Example | Printed far wall | Motor bore | Outcome |
| --- | ---: | ---: | --- |
| Aligned holes, 0.2° tilt, 0.08 mm sideways | −0.024 mm | +0.086 mm | Both screws can catch the far wall |
| Same tilt, 0.04 mm sideways | +0.016 mm | +0.126 mm | Both pass in ideal geometry |
| +0.10 mm roof error and +0.10 mm spacing, 0.1° tilt, centered entry | +0.103 mm | +0.008 mm at foot | Little room for the second screw |
| Same errors and tilt, 0.08 mm sideways | +0.023 mm | −0.007 mm at foot | Only the second hits the gearbox |

These are sensitivity examples. No installer is expected to set a screw by hundredths of a millimeter. The bench criterion is two freely sliding screws before fitting either nut. Record the first catch and any reseating in the [physical trial](../../bench/README.md#ah-motor-mounting-and-assembly-access).

If the two screws do not pass freely together, clean the channel and reseat the boss. If it happens again, check the cured hole spacing and the motor batch against the drawing. Reject a fit that requires the case to flex. The nut pockets cannot correct a bad fit.

The [assembly sequence check](../../results/ah-sequence.csv) places the purchased gearbox at each corner by rotation, including the rear pair. The model samples six lowering positions per corner and sweeps the fasteners along their insertion axes. Two 2.5 mm shanks can occupy the holes together. Retracting by 4 mm leaves 1 mm to each incoming nut. The four M3 nut paths then clear the installed cross hardware by at least 2.36 mm using bounding boxes around the moving nuts. These are nominal distances. The check assumes straight insertion and a steady hand. Dry-test the actual screws and nuts on a cured cradle before committing to a batch.

### When the screws pass but a thread will not start

The [AH04 nut specification](https://www.accu.co.uk/hexagon-nuts/7886-HPN-M2-5-A2) checked 30 December 2026 gives 4.82–5.00 mm across the flats and 1.75–2.00 mm thickness. In a nominal 5.24 mm pocket, a centered nut can move 0.12–0.21 mm toward a supporting flat before contact. Gravity can put it off center even when the motor is seated perfectly. Use the tape tail to nudge it back toward the screw axis. A dry pass checks the bores only. Stop if the first turn needs force. Check the loose nut on the matching screw away from the motor, then inspect the pocket for debris and shrinkage. The one-turn starting gap assumes a nominal 30 mm screw and a seated nut. Head contact and thread feel take precedence over a ruler reading.

## Holding the nut during the first turn

![Low pilot supporting a nut before the first turn](../../renders/setterAH.png)

AH05 is an **optional bench tool**. Two holes in its grip identify G2 and six identify G6. Each tool serves two motors. Neither travels on the robot. The grip rests on the same surface as the inverted motor cradle so the hand can slide the nut toward the screw. The operator still has to line up the flats and correct lateral error.

| Stations | Print with finishing stock | Finished reference | Height to top of bare pilot, low | Height, high |
| --- | --- | --- | ---: | ---: |
| FL and RR | [G2 blank](AH05-G2-blank.stl) | [G2 STEP](AH05-G2.step) | 9.575 | 27.175 |
| FR and RL | [G6 blank](AH05-G6-blank.stl) | [G6 STEP](AH05-G6.step) | 9.475 | 27.075 |

Select **Check the holder height** in the [live motor view](http://127.0.0.1:8790/#motor-fit). Enter both heights and your measurement uncertainty in millimeters. Switching corners clears those readings. Use the [bench trial record](../../bench/motor-template.csv) to compare this method with the tape tab under the [same conditions](../../bench/README.md#ah-motor-mounting-and-assembly-access).

1. Print one blank for each grade used. Use an open side for supports, clear the marker holes and leave the pilot and flats undamaged. Cure before fitting. The blank adds 0.15 to each bearing surface. The finished STL is a reference. Measure the pilot, nominally Ø1.82 with 0.80 projection and a 0.12 lead chamfer. Reject a bent or chipped tip.
2. On a flat reference surface measure to the **top of the cylindrical part** of the bare pin, behind its chamfer. Finish each bearing face flat until the corresponding reading is within ±0.020 of the table value. Include instrument uncertainty. Check both orientations again for rocking. If that cannot be verified, use the tape tab directly.
3. With both screws retracted to the 4 mm stop, choose **Start roof nut**. Set a nut on the low pilot, one flat down. Keep the tool level and slide it toward the seat. If the nut catches or slips, withdraw it. Check the actual pilot, the seat and orientation. Never drive the holder in with the screw.
4. Keep light pressure on the holder while starting the screw one turn. **Withdraw the tool straight back before continuing.** Choose **Start foot nut**, flip the empty holder onto its opposite face, reload and repeat. Check the pilot is intact. Only then bring the two heads to contact.

### Why the two heights matter

The two cradle grades change the screw heights by 0.10. The nominal diametral play inside a nut lets its center settle below the pin. AH05 places the pilot axis 0.065 above the bolt axis to compensate. The [Accu nut limits](https://www.accu.co.uk/hexagon-nuts/7886-HPN-M2-5-A2) and the [EMUGE 6H table](https://clinetool.com/wp-content/uploads/2020/02/ISO-Metric-Threads.pdf) give the dimensional cases used here, checked 30 December 2026. The 2.013–2.138 minor diameter is a 6H assumption. Verify the actual nut and any thread-entry chamfer.

For a horizontal, settled nut the vertical center error is the height of the pilot top above the screw axis minus half the nut minor diameter. Compare that displacement with half the difference between the 5.24 pocket and the nut across flats. Also require the pin to clear the inside diameter when the screw centers the nut.

| Case | Positive vertical entry and centering margins |
| --- | ---: |
| Shared height, nominal print, both grades and both extremes of each nut dimension | 5 of 8 |
| Grade matched, nominal print | 8 of 8 |
| Shared tool, ±0.05 height and ±0.04 diameter including zero | 42 of 72 |
| Grade matched, same print error grid | 58 of 72 |
| Grade matched, finished, both signs of 0.020 residual height error at each grid point | 144 of 144 |

[Unfinished comparison](../../results/ah-setter-limits.csv) · [Finishing sensitivity](../../results/ah-setter-finish.csv) · [Insertion envelopes](../../results/ah-setter.csv)

The finishing study needs 0.06–0.24 total removal on each bearing face. The smallest calculated pocket margin is only 0.006. Cured pocket dimensions, burrs, tilted nuts, damaged threads, loose grip, bench debris and lateral placement can consume that. These are geometry cases. They do not establish assembly yield or a person's ability to start threads. Test both nuts with the actual hardware before relying on the tool.

With centered nuts, the [CAD check](../../cradle_setter.py) sweeps the grip, neck and pilot through 11 mm of travel at each corner. It checks the second insertion with the first nut and screw engaged. The minimum modeled clearance to the surrounding parts is 0.405. One turn leaves 0.50–0.75 between screw and pilot. A third turn with the holder still inserted would overlap by 0.15–0.40. The animation uses the finished printable geometry, aligned nuts and a nominal 2 mm nut thickness. It omits handling the loose nut and flipping the withdrawn holder.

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
