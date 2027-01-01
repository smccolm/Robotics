# Econobot · chassis study 02

Open [the self-contained Three.js preview](dist/index.html) in a WebGL 2 browser. Select **Profiles** to compare the four elevations, **Plan** for wheel centres, or a wheel in **Layout** to separate its drivetrain. The geometry is embedded in the viewer. It loads without a server.

Open [Mount](http://127.0.0.1:8792/?study=02#mount) and select any corner. Drag **Separate** to back out the screws, then lift the cover. Reverse to install. **Shaft slot** hides the selected wheel and coupling. **Bolts** shows the underside. **Housing only** isolates the printable part. The main E2 build, BOM and simulations remain unchanged.

[Threads](http://127.0.0.1:8792/?study=02&detail=M3#threads) opens with the screw just withdrawn from the nut. Drag **Loosen** left to tighten. This close-up uses the same fasteners and pockets as the full assembly. Its slider covers only the six turns of threaded travel and leaves the general assembly slider where you set it.

## Direct mount

The 3 mm aluminum plate rises 3 mm relative to study 01. Its top is now at Z19. The motor flats and gearbox feet sit directly on it, 5 mm below the shaft centreline. Each encoder cap has raised lettering extending 0.10 mm below that plane in Pololu's STEP. An underside-flat, top-side Ø9 × 0.30 mm recess at each station clears those markings. This adds a machining operation. Confirm the marking on a sample before ordering.

| Part | Per motor | Build |
|---|---:|---|
| [Open-bottom housing STEP](housing.step) · [STL in mm](housing.stl) | 1 | One resin solid with radiused flange roots, inverted U-slot and rear plug opening. Rotate the same print 180° for the opposite side. |
| [Accu SSB-M3-10-A2](https://www.accu.co.uk/socket-button-screws/8103-SSB-M3-10-A2) | 4 | M3 × 10 mm socket button head, 2 mm hex key, inserted from below. |
| [Accu HPN-M3-A2](https://www.accu.co.uk/hexagon-nuts/7888-HPN-M3-A2) | 4 | Hex nuts drop into 5.85 mm across-flat pockets from above. The pockets prevent rotation. The nuts can fall out if inverted before fastening. |

The [nut](M3-nut.step) and [button screw](M3x10-bolt.step) are CAD models of purchased hardware. Both have right-hand M3 × 0.5 mm helices. The model uses representative 60° profiles within the [internal 6H](https://amesweb.info/screws/metric-internal-thread-dimensions-chart.aspx) and [external 6g](https://amesweb.info/screws/metric-external-thread-dimensions-chart.aspx) diameter ranges. Major diameters of 3.04 and 2.94 mm respectively leave running clearance. Actual supplier thread dimensions and the thread start angles can vary. The model shows an unloaded fit, with no bolt stretch or contact preload.

The [plate STEP](baseplate.step) and housing share the same 29.10 × 22.75 mm hole pattern, Ø3.4 mm clearance. Support the vehicle with space for tools below. Place the motor first, lower the housing without the cable attached, seat the nuts and start all screws before tightening diagonally. Connect the rear lead last. The housing shields the gear train but is open at the shaft and connector.

## Geometry reviewed 1 January 2027

- The [Honda Canada Accord SE dimensions](https://www.honda.ca/-/media/Brands/Honda/Models/ACCORD/2025/PDF/2025-Honda-Accord-Specifications---EN_v2.pdf?rev=35debec14da04d8d94866bacaf88fcdd#page=3) supply the 2830/1600 wheelbase-to-track ratio. The existing 147.5 mm track fixes the scale.
- The supplied coupe side drawing places the nose, front axle, rear axle and tail at approximately 75, 172, 459 and 562 pixels. Only the relative front and rear overhangs come from those landmarks. The images have no common calibrated scale. The 186 mm width leaves about 1 mm each side beyond the outermost hardware in plan. The nose and tail curves are provisional.
- The 3 mm plate is a single CadQuery solid. Mass uses [PCBWay's 6061-T6 density](https://www.pcbway.com/rapid-prototyping/sheet-metal/metal/aluminum/Aluminum-6061/) of 2.73 g/cm³. The underside sits 16 mm above the nominal ground plane, with 14.35 mm under the heads. The plate thickness, wheel diameter and width are independent of the image scale.
- The [Nexus 14209](https://www.nexusrobot.com/product/48mm-steel-mecanum-wheels-set-2-left-2-right-basic-14209.html) wheels and [Pololu 5138](https://www.pololu.com/product/5138) motors use the vendor meshes in the [E2 release](../build/release.json). The [18076 coupling drawing](https://www.nexusrobot.com/wp-content/uploads/2017/05/18076.pdf) informs the nominal coupling geometry. The fastener and thrust ring models retain the assumptions in the [source review](../Review.md).

[Checks](checks.json) report conservative rotating wheel and hub envelopes, motor contact, set screw and shaft geometry, handedness, STL edge closure and nominal interference tests. The housing checks use one local motor frame, include eight vertical positions and a straight plug withdrawal envelope. Plate bores and rotating clearances are checked at all four corners. Dimensions are in millimetres. The build tests the shared nut and screw solids at 14 positions along their helical path. It also requires interference when the screw moves half a pitch without turning, so a plain clearance hole cannot pass. The slider shows supported removal, with the cable unplugged and the nuts upright. Resin shrinkage, actual preload, tool and finger access, strength, shaft load limits and vibration retention need physical validation. Print and trial-fit one station first.

## Rebuild

Run from the repository root with the existing [Python environment](../requirements.txt), cached vendor archives from [fetch_cad.py](../fetch_cad.py) and Three.js from the Simulation dependency lock.

```powershell
& '.\TitanBot V2\.venv\Scripts\python.exe' Econobot/preview/build.py
python -m http.server 8792 --bind 127.0.0.1 --directory Econobot/preview/dist
```

The HTTP server is optional. The local [profiles link](http://127.0.0.1:8792/#profiles) uses it. Pass `--web-only` when only the viewer code or styles changed. Full builds validate geometry and regenerate the shared scene.
