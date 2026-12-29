# TitanBot

[Launch the local simulation](../Simulation/README.md) · [Assembly transforms](../Simulation/assembly.py) · [Drive tests](../Simulation/test_simulation.py)

[Projects](../README.md) · [CAD and measured meshes](parts.md#titanbot) · [14 lesson cues](videos.md#titanbot) · [Original BOM](https://github.com/TrueNorthMech/TitanBot/blob/811f1314258d096d35ee0950c2469369b3753ab2/Docs/BOM.md)

**Start with the mechanical design.** This four-wheel Mecanum platform has 14 lesson models, a prototype assembly, 24 STEP exports, 24 meshes and a flat base profile. The [tree](https://github.com/TrueNorthMech/TitanBot/tree/811f1314258d096d35ee0950c2469369b3753ab2) contains no drive firmware, PCB layout or wiring diagram. The [README](https://github.com/TrueNorthMech/TitanBot/blob/811f1314258d096d35ee0950c2469369b3753ab2/README.md) describes a broader intended structure. All four linked issues remained open on 29 December 2026.

## How to reconcile the files

The version split is visible inside the models. Both the master and [roof document](https://github.com/TrueNorthMech/TitanBot/blob/811f1314258d096d35ee0950c2469369b3753ab2/CAD/3D_Models/Ep%2014%20-%20TitanBot%20-%20Citadel%20Roof%20Deck.FCStd) store the text `v 2.4`. The [roof lesson at 10:13](https://www.youtube.com/watch?v=hk3n3e-N5is&t=613s) shows the matching text entry. Files for lessons 1–11 carry v2.5 in their filenames. The roof marking alone cannot identify every installed part.

The [V2.4 master](https://github.com/TrueNorthMech/TitanBot/blob/811f1314258d096d35ee0950c2469369b3753ab2/CAD/3D_Models/Master%20Assembly%20-%20V2.4%20Prototype.FCStd) stores 26 PartDesign bodies and internal references. Its saved XML has no nonempty external `XLink` file attributes. Editing a standalone v2.5 file should therefore be followed by an explicit comparison with the assembly. Body names include a battery, trunk and front motor mount. A body in the master does not guarantee a separate printable export.

| Work area | Evidence | First comparison |
|---|---|---|
| Base | [Part 1](https://www.youtube.com/watch?v=DssAKNBRShI&t=1409s) merges sketches. The [SVG](https://github.com/TrueNorthMech/TitanBot/blob/811f1314258d096d35ee0950c2469369b3753ab2/CAD/2D_Profiles/Ep%201%20-%20TitanBot%20-%20Mobility%20Base%20-%202D%20-%20v2.5.svg) page is approximately 247.298 × 144.849 mm. The STL spans 242.351 × 140 × 3 file units. | The page includes margin. Check feature distances before scaling. The drawing has four pairs of Ø3 circles at x = ±78.5 and ±86.5, y = ±25.5 in the sketch frame. Each same-side pair has 8 mm pitch. Compare the [shim](sparkbot.md#repeated-geometry-and-revision-conflicts). |
| Center structure | [Two pedestals](https://www.youtube.com/watch?v=INWWpSs0Jfc&t=908s) locate four speed sensors. [Two common rails](https://www.youtube.com/watch?v=07Mjo-Jxmyw&t=10s) receive the battery and control trays. | The pedestal, rails and logic tray each span 94 on the exported X axis. Confirm hole centers and slot pitch. Part count cannot be inferred from the number of STL files. |
| Battery access | The [tray end radius](https://www.youtube.com/watch?v=3kBoWbnahEI&t=1281s) addresses wheel clearance. The tray spans 114 × 64 × 8. | Sweep the wheel and pack removal paths through the fenders with the catch deflected. Use a dimensional dummy. |
| Decks | [Rear deck](https://www.youtube.com/watch?v=LC0mWSxZ6F8&t=18s) is for power and a Nano. [Forward deck](https://www.youtube.com/watch?v=sdpmSdS1Ohg&t=11s) leaves space for accessories. | Trace the conduit through both interfaces. Camera and gripper are future uses. Preserve access through the three-piece cowling. |
| Shell and compass | Front and rear fenders and doors have handed exports. [Doors](https://www.youtube.com/watch?v=rYPxXLC8NgI&t=25s) leave a USB path. The [roof](https://www.youtube.com/watch?v=hk3n3e-N5is&t=24s) centers the compass away from the motor leads. | Check plugs and screw access with the roof fitted. Measure heading error under changing motor load before using magnetic heading in a controller. |

**Tutorial correction.** The [profile](https://github.com/TrueNorthMech/.github/blob/cb6db8851628671acdbe26c82aed9630712f53ed/profile/README.md) points part 8 at `jA_yGPkA_4E`, unavailable during review. Use [part 8 v1.1](https://www.youtube.com/watch?v=Y7Qt73Ipba8). Its switch housing, PCB spacer, bracket shim and XT60 cradle match the four named export families.

## Which controller goes where?

| Source | What it establishes | What remains open |
|---|---|---|
| [Part 5 at 04:52](https://www.youtube.com/watch?v=apfADt7CrrE&t=292s) and [part 11 at 00:25](https://www.youtube.com/watch?v=rYPxXLC8NgI&t=25s) | An **Uno** is intended for the kinematic tray. USB access shapes the side panel. | Pin map, driver channel order, control loop, ownership of each sensor. |
| [Part 6 at 07:20](https://www.youtube.com/watch?v=LC0mWSxZ6F8&t=440s) and [BOM](https://github.com/TrueNorthMech/TitanBot/blob/811f1314258d096d35ee0950c2469369b3753ab2/Docs/BOM.md) | One **Nano** has holes on the rear deck beside a power hub and converter. BOM includes one Uno, two Nanos, a V1 shield, two radios and two joysticks. | Location of the second Nano, a transmitter assignment and radio packet format remain unconfirmed. |
| [README](https://github.com/TrueNorthMech/TitanBot/blob/811f1314258d096d35ee0950c2469369b3753ab2/README.md) and [power documentation issue](https://github.com/TrueNorthMech/TitanBot/issues/2) | README names a 2S Li-Po. BOM lists EVE 25P 18650 cells, HX-2S-JH20, LM2596S and an item described as a 2S Type-C LiPo charger. | Identify the physical pack, ratings, protection and charger documentation together. These names are insufficient for charging or wiring decisions. |
| [Cooling](https://github.com/TrueNorthMech/TitanBot/issues/1), [legacy assembly](https://github.com/TrueNorthMech/TitanBot/issues/3), [board migration](https://github.com/TrueNorthMech/TitanBot/issues/4) | Blower and HM-10 mount, Arduino integration, and ESP32-S3 N16R8 with two DRV8833s and PCA9685 are separate work items. | Keep the proposed board separate from the Arduino build. The issue describes a port, but no source firmware accompanies it here. |

## Handoff to a control engineer

Record the physical revision, a top-down wheel photo and an explicit sign convention before choosing a mixer. Use the table once for each board revision. No pin assignments have been inferred.

| Wheel seen from above | Roller slope | Driver and channel | Forward polarity | Encoder pin and count per turn |
|---|---|---|---|---|
| Front left | TBD | TBD | TBD | TBD |
| Front right | TBD | TBD | TBD | TBD |
| Rear left | TBD | TBD | TBD | TBD |
| Rear right | TBD | TBD | TBD | TBD |

Verify simulated forward, lateral, yaw and zero requests against that table. Test mixed requests for bounded outputs and preserved ratios. Check that stale commands return to zero. The [Sumobot failure case](sumobots.md#reproduced-command-behavior) gives a concrete regression to avoid. These are proposed checks for future firmware.
