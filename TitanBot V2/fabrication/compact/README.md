# TitanBot V2 · AF compact prototype

31 December 2026 · Digital design review · No physical build qualified

## Controller and servo lead inspection

Open **[Controller](http://127.0.0.1:8790/#view-controller)** to rotate the unplugged B10 board. [Studio](../../renders/controllerB10.png) shows the same geometry. **Antenna** shows the connected coax. The [buy list](buy.csv) specifies Espressif ESP32-S3-DevKitC-1U-N16R8, a 16 MB flash, 8 MB PSRAM board with an external antenna connector. See [Espressif’s v1.1 variant table](https://docs.espressif.com/projects/esp-dev-kits/en/latest/esp32s3/esp32-s3-devkitc-1/user_guide_v1.1.html).

The [v1.1 DXF](https://dl.espressif.com/dl/schematics/esp_idf/DXF_ESP32-S3-DevKitC-1_V1.1_20220429.dxf) supplies the board outline, 44 header holes, [141 top pads](../../sourcing/devkit-top.csv) outside the headers and radio module, and [package outlines](../../sourcing/devkit-outline.csv). Run `python devkit.py path/to/drawing.dxf` to repeat the extraction from the checked drawing. The mapping from drawing coordinates to installed millimeters is `X = 34.63 − v`, `Y = u − 12.7`. The top of the board is at Z = 58.65. The [schematic](https://dl.espressif.com/dl/schematics/SCH_ESP32-S3-DevKitC-1_V1.1_20220413.pdf) identifies the CP2102N bridge, SGM2212 regulator, two Micro-B ports and two switches. C13, C14, C15 and R14 have exposed pads. The [antenna study](Antenna.md) covers the 1U module and socket.

Package heights, port interiors, solder profiles, finish and printed markings are reconstructions. Check the purchased board revision and cable mating depth on hardware. The drawing gives pad positions but does not establish the production print artwork or every package profile. [Controller checks](../../test_coax.py) test package contact, interference, both port openings and board placement. Silicone and jacket flexibility remain unmeasured.

The **[servo tap](http://127.0.0.1:8790/#view-tap)** view shows the right jaw. In the [servo lead model](../../servo_exits.py) the supplier ribbon shape is replaced by separate jackets. A 0.9 mm sideways step can leave a pair of disks touching, so the [regression](../../test_az.py) checks end centers, areas and normals too. See the [assembly datum and wire preparation notes](../../electronics/ak/README.md) before making a trial harness.

**Current build** · [Wheel assemblies and post sections](Wheels.md) · [BD servo leads and fit gauge](Host.md) · [BA servo input and power leads](PowerEntry.md) · [AW drivers and sleep resistor placement](Drivers.md) · [AV sensors and assembly](Motion.md) · [AU01 cooling tray and logic sink](../../electronics/ag/Cooler.md) · [Tray STEP](AU01.step) · [Tray STL](AU01.stl) · [Regulator heat and link fit](../../electronics/ag/Heat.md) · [Connector fit and polarity](Connectors.md) · [AH01 motor cradles and assembly](Cradle.md) · [Download all four mounts](Motor-kit.zip) · [Print the A4 bench sheet](Motor-fit.pdf) · [AG01 power boards](../../electronics/ag/README.md) · [Live drive results](../../results/ag.json)

**Leave X36 and X41 empty on the deck.** Install the two B34 resistors directly on the Pololu drivers. Their legs make four of the 26 connections through both boards. [Assembly sequence and checks](Drivers.md) · [Inspect each pin](http://127.0.0.1:8790/#motor-drivers).

Use the deck marked **AF01 AV**. X53 has changed pin order. [Motion sensors](http://127.0.0.1:8790/#motion-sensors) shows the four connections, exploded stack and simulated register faults. Fit the screw, spacer and four links on the loose deck. Leave VDD, SA0 and X55 open.

In **Compact V2** open **Cooler** to lift the vented walls above the logic board. AU01 includes the upper plate and guides. Remove D027 from this build. The 1 g AU02 heat sink is purchased. The [thermal comparison](http://127.0.0.1:8790/#heat) includes loss of contact and restricted airflow.

In **Motor mount**, [identify the two holes](http://127.0.0.1:8790/#motor-holes) and try [centering the gearbox](http://127.0.0.1:8790/#motor-center) with the [optional reusable fork](AH06.stl). Remove the fork before fitting nuts. **Sight bores** checks the chosen station before adding nuts. **Tool access** places the handle beyond the edge of the workbench. **Power** exposes the two revised regulators on the same mounting pattern. **C4 + C5** shows the [AJ01 capacitor pair](../../electronics/ag/AJ.md). **Servo tap** and **Servo scope** show the [AK bypass boards and simulated load edges](../../electronics/ak/README.md). **Drive** uses AG01 and a 12 g added mass allowance per corner. The rigid drive replay passed 640/640 fit and stress runs, 704/704 ordinary missions and 320/320 reaction cases. All 96 injected faults latched with drive disabled. The 960 interruptions gave at most 2.637 mm of modeled token drop. The [previous power study](Drive.md) and original AF motion results below document the comparison build. These motion campaigns predate the two-way radio. The separate [AL tests](../../bench/Feedback.md) evaluate the compact firmware, delayed drive commands, return feedback and host timing.

[Full assembly STEP, zipped](TitanBot-AF.zip) · [Control deck subassembly](Deck.step) · [KiCad project](../../electronics/deck/Deck.kicad_pro) · [Schematic](../../exports/Deck.pdf) · [Procurement](buy.csv) · [Fabrication](make.csv)

![Compact chassis](../../renders/compactAF.png)

The AN camera revision changes the AM01 print, its installed angle and both CAM lead lengths. Keep the carrier and wire schedule together. The [loaded camera study](../../results/an-pickup.csv) repeats the compact 50 g carry and link loss across 32 simulated specimens. The earlier motion campaigns above retain their original configurations.

[Camera head and installation](Camera.md) · [AM02 installed STEP](AM02.step) · [AM01 print](AM01.stl) · [AM03 gauge](AM03.stl)

## What changed

| Measure | AE | AF |
| --- | ---: | ---: |
| Projection behind the 264 mm keel | 90 mm | 21 mm |
| Switch guard body | 126.64 g | 10.48 g |
| Upper plate or PCB with stiffener and seats | 176.53 g | 123.91 g estimated with unetched foils |
| Conductor paths including probes and coax | 14.063 m | 3.508 m |
| Separate bridge, controller, distribution and sonar interface pieces | 6 | 1 PCB |
| Named items in STEP | 1,992 | 2,434 |

[Mass assumptions and routing totals](../../results/af-comparison.json) cover only the indicated parts. The mass arithmetic uses 1.85 g/cm³ for the board and G10, charges the full area of two 70 µm and two 35 µm copper sheets, and uses 1.15 g/cm³ for cured guard resin. No complete robot mass has been measured. The count includes CAD subparts such as leads and seals. Use the procurement list for purchase quantities. The larger four-layer PCB saves assembly work but increases replacement cost if damaged. Obtain a panel quote before committing to a batch.

The controller drops 15.6 mm. Its two outer cable headers, carrier, four tall columns and eight screws disappear. The second pair of deck pillars returns at x = −126. Two panel-mounted PC-pin toggles replace the rear rockers, six receptacles and long supply loops to them. The 20 × 78 × 31 mm guard has four integral bosses, side protection and a divider. The two switches remain independently serviceable with desoldering. The switch assembly is still a prototype.

![Toggle deck](../../renders/controlsAF.png)

## Wiring and maintenance

### Installed wire inspection

[Probe locations and inspection order](../../bench/Harness.md) · [Blank measurement sheet](../../results/bc-worksheet.csv) · [Compare servo returns](http://127.0.0.1:8790/#servo-returns)

Check AA2.2 to J3.2 before completing AA1.1 to J1.1. Either ground can mask an open in the other after assembly. The [hidden faults list](../../results/bc-hidden.csv) also shows swaps and bridges concealed by common copper. Isolate power before inspection. Never apply an ohmmeter to the battery.

[Compact Studio](http://127.0.0.1:8790/#compact-studio) has 13 views. [Inspect the five J1 joints](http://127.0.0.1:8790/#host-leads) before installing the deck or servo plugs. Follow [the soldering order and gauge check](Host.md). The motor view isolates the front left drive. The bypass underside view hides the seal. [Wiring](http://127.0.0.1:8790/#compact-wiring) shows both ends of any lead, including the two factory pack leads. Use **A** or **B** to centre the camera on the relevant joint. To see the board connections, return to **Show harness** and select a net.

![Motor tabs with both soldered leads](../../renders/motorAZ.png)

**Servo power.** Fit AA01 before the tool bridge. [Check the pair and try the rejected sequence](http://127.0.0.1:8790/#servo-input). Trace VS from the servo converter to AA2.1, through the red lead to AA01 J3.1 and into U7. The switch output VOUT feeds J4.2, J5.2 and J6.2 through W043, W046 and W049 respectively. The servo and capacitor board call their local positive pin VS. Those local names and the old labels in the migration table do not imply a connection across the switch. The return conductors run separately to GND. AA4 ends at the external bias resistor, whose other end terminates on J2.1.

**Model checks, 31 December 2026.** [The audit](../../compact_audit.py) reads the Deck, Edge, Encoder and Paired netlists and a separate device pin table. It compares lead names, polarities, pin positions and fitted STEP contacts. [The schedule](terminations.csv) has one row per end. The [machine-readable results](../../results/az-check.json) identify the STEP and route revisions. The 88 additional solids include solder, cores, contacts and insulation. They describe the interfaces of existing assemblies and are included in the installed STEP.

The original endpoint screen missed three crossing pairs on the driver thermistors. A full solid check then found two more contacts at the logic regulator. P2A against P2B and Q2A against Q2B overlapped by 0.00000258 and 0.00000238 mm³, both below the old general volume threshold. All ten pairs now leave their probe face horizontally side by side. The narrowest nominal gap among the four driver pairs is 0.120 mm. This is a small design clearance to check under magnification. Each servo lead follows its own path from the back of the housing recess. The three short signal sections beside the taps retain their full round jackets and clear the AK boards by at least 0.478 mm. The [longer jacket spans](../../results/ba-solids.csv) are checked separately. Points within 1.5 mm of a terminal can be missed by the sampled clearance scan. The separate STEP check intersects the last 2.5 mm in each coordinate about each jacket cut with nearby parts. It also checks entire new terminations and both factory leads. The audit records contact at the probe face and embedding of factory cores in their own jacket. Other overlap exceeding 0.00001 mm³ or a mating gap above 0.0001 mm fails the check.

**Full jacket check.** Run `python wire_solids.py --all` after generating the installed STEP. The [full-length comparison](../../wire_solids.py) considers each lead against the other components. Bounding boxes eliminate separated pairs before a solid-to-solid distance and a common-volume check for possible contacts. The Compact build screened 172,620 unique pairs involving a jacket. Of those, 2,178 required detailed checks, including 122 jacket pairs. The separate end inspection ran 1,770 local comparisons across 144 ends. The [pair ledger](../../results/ba-solids.csv) lists nearby candidates and [its summary](../../results/ba-solids.json) ties the results to the STEP and wire revision. Separate jackets must have a positive gap above 0.000001 mm even if their estimated overlap volume is negligible. A zero gap to a component requires a named mating part, sleeve or camera strain relief. The rule permits limited embedding only in the factory core. The reported counts cover the static assembly. See the camera study for moving leads.

**Closest jacket** in Wiring isolates the selected lead and its nearest neighbour. The line connects the two surface points used for the dimension. The [spacing calculation](../../wire_spacing.py) considers all 2,556 unique jacket pairs. It skips a detailed shape measurement only if a lower bound from the boxes already exceeds both best distances. The [ranked distances and witness coordinates](../../results/ba-spacing.csv) show 0.120 mm at both P2 and Q2 and 1.8600 mm at AA2. The smallest gap overall is 0.120 mm across the probe pairs. Use these values to prioritise physical inspection. This check excludes conductor ends and metalwork, which have separate contact checks. Closest points can lie at more than one location.

**What still needs a build.** Metal inside supplier packages, solder wetting, screw pressure, insulation stiffness and lot tolerances cannot be inferred from a closed CAD interface. The molded blower and servo exits and factory plug internals are interface envelopes. J3 has [estimated internal geometry](PowerEntry.md). Measure the actual pin order, strip length, dimensions and strain relief on a sample before cutting a batch. The nominal jacket cutbacks in the model are geometry inputs.

Label both ends, disconnect power, and check each accessible harness conductor against the schedule before connecting the electronics. Check for unintended paths to adjacent contacts. Repeat after seating and moving the loom through its travel. Check shared returns against the schematic. Do not interpret continuity through an installed motor or capacitor as a harness short. Record measured resistance, test points, sample identifier and any change during flexing. This procedure draws on the point-to-point and post-installation checks in [NASA-STD-8739.4A, section 18](https://standards.nasa.gov/sites/default/files/standards/NASA/A/2/nasa-std-87394a_w_change_2.pdf#page=65). No aerospace qualification is claimed.

To repeat the audit on the supplied STEP archive, run `python compact_audit.py` in the V2 environment. To change a route, regenerate `compact_wires.py`, `compact_model.py`, `compact_assembly.py` and the audit in that order. Repeat the fit and electrical studies, update the service documents and motor kit, then render with `studio/compact.py`.

#### Connector map

[All 144 earlier routes](migration.csv) · [Harness](harness.csv) · [Printable A3 connector map](Pinout.pdf) · [Mating pin map](service.csv) · [All deck holes and nets](../../electronics/deck/contacts.csv) · [Nominal gaps below 0.65 mm](../../results/af-fit.csv)

![Deck with the upper modules and their leads removed](../../renders/wiringAF.png)

X points to the gripper, Y to the robot's left and Z up. Dimensions are in mm. The mating map uses the same X and Y axes on both sides. Turn the board over to install the seven lower headers. Use pin numbers and continuity when looking from the cable end. Do not follow jacket colour alone. The four motor housings interchange mechanically. Mark both ends FL, FR, RL or RR before crimping. The encoder and sonar housings also need distinct labels. Trace a net in the lab to see its board pads and flying connections. The PCB view projects all routed layers onto one face. Open the PCB in KiCad to inspect a single layer.

| Interface | Placement | Pin order starting at 1 |
| --- | --- | --- |
| Motor FL, FR, RL, RR | Under deck | A, B for the named motor |
| ENCF | Under deck | Right, ground, 3.3 V, left |
| ENCR | Under deck | Left, ground, 3.3 V, right |
| PING | Under deck | 5 V, buffered trigger, 5 V echo, ground |
| FAN | On top | Ground, 5 V, tach |
| CAM | On top | 5 V, ground |
| BLE | On top | 3.3 V, ground, controller RX from radio TX, controller TX to radio RX |
| AA1 | Short soldered ribbon | Ground, OE, SCL, SDA, 3.3 V |
| AA2, AA3, AA4 | AA2 to J3 screw terminals, AA3 and AA4 soldered | AA2 carries servo supply and return. AA3 sends LOOP. AA4 feeds the 10 kΩ resistor on the receiving board. |
| CH0, CH1, CH2 | Servo rows | Signal, switched VOUT, return. Pan, left jaw, right jaw respectively |

Center all four [0.81 mm tinned links](../../electronics/ag/Heat.md#fit-the-two-power-boards) on each AG01 before soldering either end. These links are part of the heat path. Keep the center motor converter on its own hardware.

The same-pitch plugs have no unique electrical coding. The XT30 remains the pack disconnect. The converter input pins use RAW for logic and ACT for the motor and servo converters. Each module has two ground connections. Outputs are V5, VM and VS respectively. No converter output feeds its own input. SW1 connects FUSED to SW before the INA260 monitor. Its output RAW feeds logic. SW2 interrupts the actuator branch and independently opens LOOP to RUN_OK. Check the actual lever direction at pins 2–3 and 5–6 before applying legends. The sonar return goes to R9 before the 3.3 V input. The R9/R5 divider, U5 decoupling, unused gate ties, two sleep pulldowns and receiving-end OE pull-up are retained.

Each of ten temperature beads keeps a short two-wire tail. NT0…NT9 land locally and route to QT0…QT9 beneath Q01. Use fine tinned through-links to J2…J11 in order. The ground planes carry their returns. These are sensor leads, not ten long bundles under the processor. The board routes consume 72 former wire records. Forty more use board copper and a pigtail. Twenty use local probe tails, and twelve stay external. The harness file lists 70 modelled runs plus two unchanged factory battery leads W001 and W002 in the [earlier schedule](../current/wires.csv). Nominal centreline length excludes strip and crimp allowances. Determine those from first articles.

## Build order for a fit trial

1. Print [AF02](AF02.stl) with a bore and wall coupon. Support the exterior, keep supports out of the switch shoulders and nut seats, wash and post-cure per the resin maker, then check flatness, through bores and the engraved legends. Use M3×20 through-bolts and captured-by-tool hex nuts. Do not tap the resin. The [regulator carrier](AF07.stl) and [monitor support](AF08.stl) prints are for fit. Use PEEK candidates for the hot and threaded parts until coupons establish a substitute.
2. Check a full-size drill template against the actual modules. Test the switch, XH, converted vertical headers and fine Q01 links on a coupon before ordering the four-layer board. Solder the low components, short links and bottom headers first. Leave the S3 out during continuity tests. Check the underside support seats and AF05 clearance around switch pins.
3. Install the regulator carrier and the three converter boards before the blower. Line up pins 2–5 under each converter. Verify the silk and measured output before mounting. The L and S footprints are interchangeable. Fit C4 and C5 from below with the negative leads on pad 2. Check power and ground continuity individually, including the local capacitors at the motor drivers. Verify pin 1 enable defaults for the supplied revisions. Fit the instrument and logic boards, terminate each local bead pair, then fit the permit and PWM boards. Fixed modules require solder service.
4. Prepare and test each [AK cable assembly](../../electronics/ak/README.md) on the bench before mounting the servos. With the battery disconnected, dress the harness while the upper board is supported in a fixture. Fold both encoder ribbons toward the battery centre and back, then install the front sonar loop. Bring motor pairs over their end bells. Connect the upper board to the lower modules before seating the posts. Keep all leads clear of roller travel, pillar seats and the battery slide. Confirm slack in person before undoing the posts or pulling any plug.
5. For service, isolate the pack, remove the fan and tool assemblies as needed and support the upper board. Unplug by the shells. The [straight unplugging study](Connectors.md#access-limits) checks the housing against neighboring parts and wires. The 8 mm lift study checks only available length. It does not establish tool access, connector withdrawal, latching, cable shape during lift or freedom from chafe. Prove those first on the unpowered jig. Reject a route that tugs its solder joint.
6. Fit the top modules and last plug-in controller. Exercise both jaws, pan and the full switch stroke without power before committing to clips or strain relief. Check header polarity, rail isolation, continuity and opens against the map. Keep the battery out pending review of fuse coordination, switch inrush, power-up faults and contact heating.

### Materials

The AF make list omits custom aluminium. The upper board replaces the metal bridge, the keel and gripper bridge use routed G10, and the proposed pillars use faced and tapped polymer stock. Fit and torque tests are required. The short switches use the four integral printed seats and one local G10 backing strip. The remaining 16 shims are 1.4 mm thick to maintain the original 3 mm grip stack on a 1.6 mm PCB. Cut them from the same stock.

Each of the four drive stations uses the new [Compact rim halves](Wheels.md) with integral filleted roller supports. The roller profile, hubcap, axles and wheel offsets retain the same datums. Legacy drawings still have their original material callouts. The AF make list proposes PEEK for former aluminium wheel internals and engineering polymers for other precision parts. These are sourcing alternatives for evaluation, not drop-in structural equivalents. Validate bearing retention, wear, spline torque, dimensional stability, thread pullout, temperatures, levelling and roller moulding before substitutions. Do not use general-purpose printing resin for loaded wheel internals.

## Verification record

- The [installed STEP](../../results/af-installed.json) was exported, reimported, checked for valid solids and matched against the viewer inventory. The displayed tessellation uses 16-bit coordinates local to each part, with less than 0.003 mm quantization error. Component and connector envelopes remain approximate. Nominal STEP checks do not certify every mating surface.
- The printable parts passed closed-edge, orientation, single connected component and volume checks. The [switch exercise](../../results/af-controls.json) samples each lever in half-degree steps from −12.5° through +12.5°. The guard clears the lever and static switch hardware in the nominal model.
- The [guard FEA](../../results/af-fea.csv) uses linear tetrahedra with clamped feet, E = 2,500 MPa and assumed ν = 0.35. The finest mesh gives 0.355 mm maximum movement under a 15 N sideways fence load and 0.028 mm at a 10 N downward switch load. The last refinement still shifts the lateral result about 8%. The [deck study](../../results/af-flex.csv) uses a separate 1.6 mm unperforated plate with E = 18 GPa, ν = 0.18, four pillar patches and no stiffener. Peak displacement is 0.216 mm under the fence load. These are separate static estimates. Neither resolves bolt preload, impact, material ageing or the coupled assembly.
- [DRC and schematic parity](../../results/af-drc.txt) and [ERC](../../results/af-erc.txt) report zero violations in KiCad. Symbols describe passive pin maps. These checks cannot verify component internals or actual module orientation. [Copper estimates](../../results/af-copper.csv) use 70 °C copper. The [positive supply screen](../../results/af-drop.csv) adds 10 mΩ per new switch and puts the same current through every supply segment. At 4.5 A it estimates 0.408 V of loss across those traces and contacts alone. Test batteries, return paths, terminals, switch DC inrush, dry contacts, shunt, transients and fuse behaviour before energising. A 5 A resistive rating does not qualify a 7 A fused assembly.
- **Antenna** shows the [B10 socket and B12 cable](Antenna.md). The 150 mm supplier dimension includes half the plug diameter. The revised centerline measures 148.655 mm with an 11.2 mm minimum radius. Measure the sleeve and actual bend limits before installation.
- The [clearance scan](../../results/af-fit.csv) compares finite jacket radii with STEP tessellations and other jackets sampled every 0.16 mm or closer. It found no negative sampled gaps. The closest listed gap is 0.103 mm at the W050 servo tail. The screen excludes 1.5 mm at termination centres, 0.7 mm at probe tails, and contact with the coax fittings themselves. The antenna study checks the latter with swept solids. This is a nominal static check. The camera also has a [moving cable study](Camera.md). Tiny probe separations, tight radii near crimps, plug access and pan movement need physical testing.
- The [paired fit and stress replay](../../results/af-new.csv) passed 640/640 runs. The [test plan](../../results/af-plan.csv) completed 704/704 ordinary cases. All 96 injected failures stopped with a latched fault, power off and torque disabled. Those cases did not complete their missions. [960 interrupted-grip calculations](../../results/af-cuts.csv) reached 2.62 mm maximum drop in the model window. A separate [128-run motor resistance sensitivity](../../results/af-resistive.csv) passed with 0.053, 0.050, 0.252 and 0.188 Ω added respectively to FL, FR, RL and RR. The motion model substitutes a 60 g rear module for AE's 190 g one and keeps the remaining inertial assumptions. It does not model all revised material choices, copper losses, switching, RF or thermal changes together. No physical success probability follows from these counts.

## Reproduction and sources

With the V2 Python environment, C++17 compiler and local titan-v2-tools:local KiCad image installed, run `python project.py compact` from TitanBot V2. It uses the checked-in AE assembly as a geometric source and the existing motion trials as reference. Regenerate photographs separately with `blender -b --factory-startup --python-exit-code 1 -P studio/compact.py`. Run `python -m unittest -v test_compact` for the focused checks.

Reviewed on 30 December 2026. The [C&K 7000 series drawing](https://assets.rs-online.com/v1698840112/Datasheets/c3cf0fc01fec167b6e59503708f02270.pdf) and [7201SYCQE listing](https://www.digikey.com/en/products/detail/c-k/SWITCH-7201SYCQE/13634) inform the toggle envelope, PCB pins and contact assumptions. [JST XH](https://www.jst-mfg.com/product/pdf/eng/eXH.pdf) specifies 1.6 mm boards, 2.5 mm pitch and a 9.8 mm installed height. Confirm connector handedness, contact range and jacket OD against actual samples. [Siraya Tech's Blu Lava Black data](https://siraya.tech/pages/blu-tough-blu-lava-black-tds) provides cured density and tensile modulus. [MISUMI CB screw sizes](https://us.misumi-ec.com/pdf/fa/2019/2019_US_2378.pdf) cover the M3×20 grip proposal. The part list is a candidate sourcing record. Prices, stock, local availability and custom manufacturing quotations remain open.
