# Mechanical library

[Projects](../README.md) · [Video notes](videos.md) · [Measurements CSV](../catalog/meshes.csv) · [Method](review.md)

Open the model or mesh at its reviewed commit. Spans are maximum minus minimum along the stored X, Y and Z axes, in **file units**. STL carries no unit field. The values describe the mesh in its exported orientation. Check the intended scale and mating surfaces in the native design.

The last column counts edges used by exactly one triangle and by more than two triangles, respectively. A dash means both counts are zero. Inspect flagged files for open surfaces or coincident geometry. This test alone cannot certify a solid.

[TitanBot](#titanbot) · [Bluetooth](#bluetooth-sumobot) · [G4](#g4-tethered-sumobot) · [Tethered](#tethered-sumobot) · [Shooter](#vex-shooter) · [Pipe Layer](#vex-pipe-layer)

## TitanBot

[Ep 1 - TitanBot - Mobility Base - 2D - v2.5.svg](https://github.com/TrueNorthMech/TitanBot/blob/811f1314258d096d35ee0950c2469369b3753ab2/CAD/2D_Profiles/Ep%201%20-%20TitanBot%20-%20Mobility%20Base%20-%202D%20-%20v2.5.svg) · [Master Assembly - V2.4 Prototype.FCStd](https://github.com/TrueNorthMech/TitanBot/blob/811f1314258d096d35ee0950c2469369b3753ab2/CAD/3D_Models/Master%20Assembly%20-%20V2.4%20Prototype.FCStd)

| Lesson | FreeCAD | STEP exports |
|---|---|---|
| [01](https://www.youtube.com/watch?v=DssAKNBRShI&t=1409s) | [Mobility platform](https://github.com/TrueNorthMech/TitanBot/blob/811f1314258d096d35ee0950c2469369b3753ab2/CAD/3D_Models/Ep%201%20-%20TitanBot%20-%20Mobility%20Base%20-%20v2.5.FCStd) | [Mobility Base - v2.5](https://github.com/TrueNorthMech/TitanBot/blob/811f1314258d096d35ee0950c2469369b3753ab2/CAD/3D_Models/STEP/Ep%201%20-%20TitanBot%20-%20Mobility%20Base%20-%20v2.5.step) |
| [02](https://www.youtube.com/watch?v=INWWpSs0Jfc&t=908s) | [Rail pedestal](https://github.com/TrueNorthMech/TitanBot/blob/811f1314258d096d35ee0950c2469369b3753ab2/CAD/3D_Models/Ep%202%20-%20TitanBot%20-%20Rail%20Pedestal%20-%20v2.5.FCStd) | [Rail Pedestal - v2.5](https://github.com/TrueNorthMech/TitanBot/blob/811f1314258d096d35ee0950c2469369b3753ab2/CAD/3D_Models/STEP/Ep%202%20-%20TitanBot%20-%20Rail%20Pedestal%20-%20v2.5.step) |
| [03](https://www.youtube.com/watch?v=07Mjo-Jxmyw&t=1055s) | [Vertical frame rail](https://github.com/TrueNorthMech/TitanBot/blob/811f1314258d096d35ee0950c2469369b3753ab2/CAD/3D_Models/Ep%203%20-%20TitanBot%20-%20Vertical%20Frame%20Rail%20-%20v2.5.FCStd) | [Vertical Frame Rail - v2.5](https://github.com/TrueNorthMech/TitanBot/blob/811f1314258d096d35ee0950c2469369b3753ab2/CAD/3D_Models/STEP/Ep%203%20-%20TitanBot%20-%20Vertical%20Frame%20Rail%20-%20v2.5.step) |
| [04](https://www.youtube.com/watch?v=3kBoWbnahEI&t=1281s) | [Battery tray](https://github.com/TrueNorthMech/TitanBot/blob/811f1314258d096d35ee0950c2469369b3753ab2/CAD/3D_Models/Ep%204%20-%20TitanBot%20-%20Battery%20Tray%20-%20v2.5.FCStd) | [Battery Tray - v2.5](https://github.com/TrueNorthMech/TitanBot/blob/811f1314258d096d35ee0950c2469369b3753ab2/CAD/3D_Models/STEP/Ep%204%20-%20TitanBot%20-%20Battery%20Tray%20-%20v2.5.step) |
| [05](https://www.youtube.com/watch?v=apfADt7CrrE&t=292s) | [Kinematic control tray](https://github.com/TrueNorthMech/TitanBot/blob/811f1314258d096d35ee0950c2469369b3753ab2/CAD/3D_Models/Ep%205%20-%20TitanBot%20-%20Kinematic%20Control%20Tray%20-%20v2.5.FCStd) | [Kinematic Control Tray - v2.5](https://github.com/TrueNorthMech/TitanBot/blob/811f1314258d096d35ee0950c2469369b3753ab2/CAD/3D_Models/STEP/Ep%205%20-%20TitanBot%20-%20Kinematic%20Control%20Tray%20-%20v2.5.step) |
| [06](https://www.youtube.com/watch?v=LC0mWSxZ6F8&t=440s) | [Vetronics deck](https://github.com/TrueNorthMech/TitanBot/blob/811f1314258d096d35ee0950c2469369b3753ab2/CAD/3D_Models/Ep%206%20-%20TitanBot%20-%20Vetronics%20Deck%20-%20v2.5.FCStd) | [Vetronics Deck - v2.5](https://github.com/TrueNorthMech/TitanBot/blob/811f1314258d096d35ee0950c2469369b3753ab2/CAD/3D_Models/STEP/Ep%206%20-%20TitanBot%20-%20Vetronics%20Deck%20-%20v2.5.step) |
| [07](https://www.youtube.com/watch?v=sdpmSdS1Ohg&t=349s) | [Accessory deck](https://github.com/TrueNorthMech/TitanBot/blob/811f1314258d096d35ee0950c2469369b3753ab2/CAD/3D_Models/Ep%207%20-%20TitanBot%20-%20Accessory%20Deck%20-%20v2.5.FCStd) | [Accessory Deck - v2.5](https://github.com/TrueNorthMech/TitanBot/blob/811f1314258d096d35ee0950c2469369b3753ab2/CAD/3D_Models/STEP/Ep%207%20-%20TitanBot%20-%20Accessory%20Deck%20-%20v2.5.step) |
| [08](https://www.youtube.com/watch?v=Y7Qt73Ipba8&t=91s) | [Integration hardware v1.1](https://github.com/TrueNorthMech/TitanBot/blob/811f1314258d096d35ee0950c2469369b3753ab2/CAD/3D_Models/Ep%208%20-%20TitanBot%20-%20Integration%20Hardware%20-%20v2.5.FCStd) | [Integration Hardware - v2.5-Gearbox Bracket Shim](https://github.com/TrueNorthMech/TitanBot/blob/811f1314258d096d35ee0950c2469369b3753ab2/CAD/3D_Models/STEP/Ep%208%20-%20TitanBot%20-%20Integration%20Hardware%20-%20v2.5-Gearbox%20Bracket%20Shim.step) · [Integration Hardware - v2.5-PCB Clearance Spacer](https://github.com/TrueNorthMech/TitanBot/blob/811f1314258d096d35ee0950c2469369b3753ab2/CAD/3D_Models/STEP/Ep%208%20-%20TitanBot%20-%20Integration%20Hardware%20-%20v2.5-PCB%20Clearance%20Spacer.step) · [Integration Hardware - v2.5-Switch Adapter Housing](https://github.com/TrueNorthMech/TitanBot/blob/811f1314258d096d35ee0950c2469369b3753ab2/CAD/3D_Models/STEP/Ep%208%20-%20TitanBot%20-%20Integration%20Hardware%20-%20v2.5-Switch%20Adapter%20Housing.step) · [Integration Hardware - v2.5-XT60 Retention Cradle](https://github.com/TrueNorthMech/TitanBot/blob/811f1314258d096d35ee0950c2469369b3753ab2/CAD/3D_Models/STEP/Ep%208%20-%20TitanBot%20-%20Integration%20Hardware%20-%20v2.5-XT60%20Retention%20Cradle.step) |
| [09](https://www.youtube.com/watch?v=piCkqwuRAwg&t=447s) | [Sensor mounts](https://github.com/TrueNorthMech/TitanBot/blob/811f1314258d096d35ee0950c2469369b3753ab2/CAD/3D_Models/Ep%209%20-%20TitanBot%20-%20Sensor%20Mounts%20-%20v2.5.FCStd) | [Sensor Mounts - v2.5-Current Sense Cradle](https://github.com/TrueNorthMech/TitanBot/blob/811f1314258d096d35ee0950c2469369b3753ab2/CAD/3D_Models/STEP/Ep%209%20-%20TitanBot%20-%20Sensor%20Mounts%20-%20v2.5-Current%20Sense%20Cradle.step) · [Sensor Mounts - v2.5-Ultrasonic Sensor Bezel](https://github.com/TrueNorthMech/TitanBot/blob/811f1314258d096d35ee0950c2469369b3753ab2/CAD/3D_Models/STEP/Ep%209%20-%20TitanBot%20-%20Sensor%20Mounts%20-%20v2.5-Ultrasonic%20Sensor%20Bezel.step) |
| [10](https://www.youtube.com/watch?v=nZj4mN6b92s&t=1307s) | [Rear fenders](https://github.com/TrueNorthMech/TitanBot/blob/811f1314258d096d35ee0950c2469369b3753ab2/CAD/3D_Models/Ep%2010%20-%20TitanBot%20-%20Rear%20Fender%20Panel%20-%20v2.5.FCStd) | [Rear Fender Panel - v2.5-Left](https://github.com/TrueNorthMech/TitanBot/blob/811f1314258d096d35ee0950c2469369b3753ab2/CAD/3D_Models/STEP/Ep%2010%20-%20TitanBot%20-%20Rear%20Fender%20Panel%20-%20v2.5-Left.step) · [Rear Fender Panel - v2.5-Right](https://github.com/TrueNorthMech/TitanBot/blob/811f1314258d096d35ee0950c2469369b3753ab2/CAD/3D_Models/STEP/Ep%2010%20-%20TitanBot%20-%20Rear%20Fender%20Panel%20-%20v2.5-Right.step) |
| [11](https://www.youtube.com/watch?v=rYPxXLC8NgI&t=25s) | [Citadel doors](https://github.com/TrueNorthMech/TitanBot/blob/811f1314258d096d35ee0950c2469369b3753ab2/CAD/3D_Models/Ep%2011%20-%20TitanBot%20-%20Citadel%20Door%20Panels%20-%20v2.5.FCStd) | [Citadel Door Panels - v2.5-Left](https://github.com/TrueNorthMech/TitanBot/blob/811f1314258d096d35ee0950c2469369b3753ab2/CAD/3D_Models/STEP/Ep%2011%20-%20TitanBot%20-%20Citadel%20Door%20Panels%20-%20v2.5-Left.step) · [Citadel Door Panels - v2.5-Right](https://github.com/TrueNorthMech/TitanBot/blob/811f1314258d096d35ee0950c2469369b3753ab2/CAD/3D_Models/STEP/Ep%2011%20-%20TitanBot%20-%20Citadel%20Door%20Panels%20-%20v2.5-Right.step) |
| [12](https://www.youtube.com/watch?v=9tG4fNEaoJc&t=12s) | [Front fenders](https://github.com/TrueNorthMech/TitanBot/blob/811f1314258d096d35ee0950c2469369b3753ab2/CAD/3D_Models/Ep%2012%20-%20TitanBot%20-%20Front%20Fender%20Panels.FCStd) | [Front Fender Panels-Left](https://github.com/TrueNorthMech/TitanBot/blob/811f1314258d096d35ee0950c2469369b3753ab2/CAD/3D_Models/STEP/Ep%2012%20-%20TitanBot%20-%20Front%20Fender%20Panels-Left.step) · [Front Fender Panels-Right](https://github.com/TrueNorthMech/TitanBot/blob/811f1314258d096d35ee0950c2469369b3753ab2/CAD/3D_Models/STEP/Ep%2012%20-%20TitanBot%20-%20Front%20Fender%20Panels-Right.step) |
| [13](https://www.youtube.com/watch?v=pQqxQOr9txY&t=641s) | [Forward cowling](https://github.com/TrueNorthMech/TitanBot/blob/811f1314258d096d35ee0950c2469369b3753ab2/CAD/3D_Models/Ep%2013%20-%20TitanBot%20-%20Forward%20Cowling%20Assembly.FCStd) | [Forward Cowling Assembly-Grille](https://github.com/TrueNorthMech/TitanBot/blob/811f1314258d096d35ee0950c2469369b3753ab2/CAD/3D_Models/STEP/Ep%2013%20-%20TitanBot%20-%20Forward%20Cowling%20Assembly-Grille.step) · [Forward Cowling Assembly-Hood](https://github.com/TrueNorthMech/TitanBot/blob/811f1314258d096d35ee0950c2469369b3753ab2/CAD/3D_Models/STEP/Ep%2013%20-%20TitanBot%20-%20Forward%20Cowling%20Assembly-Hood.step) · [Forward Cowling Assembly-Windshield](https://github.com/TrueNorthMech/TitanBot/blob/811f1314258d096d35ee0950c2469369b3753ab2/CAD/3D_Models/STEP/Ep%2013%20-%20TitanBot%20-%20Forward%20Cowling%20Assembly-Windshield.step) |
| [14](https://www.youtube.com/watch?v=hk3n3e-N5is&t=24s) | [Roof and compass cap](https://github.com/TrueNorthMech/TitanBot/blob/811f1314258d096d35ee0950c2469369b3753ab2/CAD/3D_Models/Ep%2014%20-%20TitanBot%20-%20Citadel%20Roof%20Deck.FCStd) | [Citadel Roof Deck](https://github.com/TrueNorthMech/TitanBot/blob/811f1314258d096d35ee0950c2469369b3753ab2/CAD/3D_Models/STEP/Ep%2014%20-%20TitanBot%20-%20Citadel%20Roof%20Deck.step) · [GY271 Restraint Cap](https://github.com/TrueNorthMech/TitanBot/blob/811f1314258d096d35ee0950c2469369b3753ab2/CAD/3D_Models/STEP/Ep%2014%20-%20TitanBot%20-%20GY271%20Restraint%20Cap.step) |

| STL | X × Y × Z | Triangles | Edges 1 / 3+ |
|---|---:|---:|---:|
| [Ep 1 · Mobility Base](https://github.com/TrueNorthMech/TitanBot/blob/811f1314258d096d35ee0950c2469369b3753ab2/STLs/Ep%201%20-%20TitanBot%20-%20Mobility%20Base.stl) | 242.351 × 140 × 3 | 11,468 | — |
| [Ep 2 · Rail Pedestal](https://github.com/TrueNorthMech/TitanBot/blob/811f1314258d096d35ee0950c2469369b3753ab2/STLs/Ep%202%20-%20TitanBot%20-%20Rail%20Pedestal.stl) | 94 × 19 × 13.87 | 5,460 | — |
| [Ep 3 · Vertical Frame Rail](https://github.com/TrueNorthMech/TitanBot/blob/811f1314258d096d35ee0950c2469369b3753ab2/STLs/Ep%203%20-%20TitanBot%20-%20Vertical%20Frame%20Rail.stl) | 94 × 85 × 10 | 7,172 | — |
| [Ep 4 · Battery Tray](https://github.com/TrueNorthMech/TitanBot/blob/811f1314258d096d35ee0950c2469369b3753ab2/STLs/Ep%204%20-%20TitanBot%20-%20Battery%20Tray.stl) | 114 × 64 × 8 | 1,556 | — |
| [Ep 5 · Kinematic Control Tray](https://github.com/TrueNorthMech/TitanBot/blob/811f1314258d096d35ee0950c2469369b3753ab2/STLs/Ep%205%20-%20TitanBot%20-%20Kinematic%20Control%20Tray.stl) | 94 × 64 × 11 | 9,680 | — |
| [Ep 6 · Vetronics Deck](https://github.com/TrueNorthMech/TitanBot/blob/811f1314258d096d35ee0950c2469369b3753ab2/STLs/Ep%206%20-%20TitanBot%20-%20Vetronics%20Deck.stl) | 75.68 × 94 × 30 | 8,042 | — |
| [Ep 7 · Accessory Deck](https://github.com/TrueNorthMech/TitanBot/blob/811f1314258d096d35ee0950c2469369b3753ab2/STLs/Ep%207%20-%20TitanBot%20-%20Accessory%20Deck.stl) | 66.5 × 94 × 30 | 6,410 | — |
| [Ep 8 · Gearbox Bracket Shim](https://github.com/TrueNorthMech/TitanBot/blob/811f1314258d096d35ee0950c2469369b3753ab2/STLs/Ep%208%20-%20TitanBot%20-%20Gearbox%20Bracket%20Shim.stl) | 15 × 5 × 1 | 228 | — |
| [Ep 8 · PCB Clearance Spacer](https://github.com/TrueNorthMech/TitanBot/blob/811f1314258d096d35ee0950c2469369b3753ab2/STLs/Ep%208%20-%20TitanBot%20-%20PCB%20Clearance%20Spacer.stl) | 5.988 × 5.994 × 2.5 | 244 | — |
| [Ep 8 · Switch Adapter Housing](https://github.com/TrueNorthMech/TitanBot/blob/811f1314258d096d35ee0950c2469369b3753ab2/STLs/Ep%208%20-%20TitanBot%20-%20Switch%20Adapter%20Housing.stl) | 18 × 25.401 × 22 | 404 | — |
| [Ep 8 · XT60 Retention Cradle](https://github.com/TrueNorthMech/TitanBot/blob/811f1314258d096d35ee0950c2469369b3753ab2/STLs/Ep%208%20-%20TitanBot%20-%20XT60%20Retention%20Cradle.stl) | 58 × 12.5 × 23 | 1,296 | — |
| [Ep 9 · Current Sense Cradle](https://github.com/TrueNorthMech/TitanBot/blob/811f1314258d096d35ee0950c2469369b3753ab2/STLs/Ep%209%20-%20TitanBot%20-%20Current%20Sense%20Cradle.stl) | 29.5 × 16 × 9 | 368 | — |
| [Ep 9 · Ultrasonic Sensor Bezel](https://github.com/TrueNorthMech/TitanBot/blob/811f1314258d096d35ee0950c2469369b3753ab2/STLs/Ep%209%20-%20TitanBot%20-%20Ultrasonic%20Sensor%20Bezel.stl) | 46.569 × 32.66 × 30 | 3,112 | — |
| [Ep 10 · Rear Fender Panel - Left](https://github.com/TrueNorthMech/TitanBot/blob/811f1314258d096d35ee0950c2469369b3753ab2/STLs/Ep%2010%20-%20TitanBot%20-%20Rear%20Fender%20Panel%20-%20Left.stl) | 88.5 × 85 × 12 | 3,024 | — |
| [Ep 10 · Rear Fender Panel - Right](https://github.com/TrueNorthMech/TitanBot/blob/811f1314258d096d35ee0950c2469369b3753ab2/STLs/Ep%2010%20-%20TitanBot%20-%20Rear%20Fender%20Panel%20-%20Right.stl) | 88.5 × 85 × 12 | 3,024 | — |
| [Ep 11 · Citadel Door Panels - Left](https://github.com/TrueNorthMech/TitanBot/blob/811f1314258d096d35ee0950c2469369b3753ab2/STLs/Ep%2011%20-%20TitanBot%20-%20Citadel%20Door%20Panels%20-%20Left.stl) | 64 × 41.4 × 12 | 2,672 | — |
| [Ep 11 · Citadel Door Panels - Right](https://github.com/TrueNorthMech/TitanBot/blob/811f1314258d096d35ee0950c2469369b3753ab2/STLs/Ep%2011%20-%20TitanBot%20-%20Citadel%20Door%20Panels%20-%20Right.stl) | 64 × 41.4 × 12 | 2,672 | — |
| [Ep 12 · Front Fender Panel - Left](https://github.com/TrueNorthMech/TitanBot/blob/811f1314258d096d35ee0950c2469369b3753ab2/STLs/Ep%2012%20-%20TitanBot%20-%20Front%20Fender%20Panel%20-%20Left.stl) | 85.95 × 85 × 12 | 4,486 | — |
| [Ep 12 · Front Fender Panel - Right](https://github.com/TrueNorthMech/TitanBot/blob/811f1314258d096d35ee0950c2469369b3753ab2/STLs/Ep%2012%20-%20TitanBot%20-%20Front%20Fender%20Panel%20-%20Right.stl) | 85.95 × 85 × 12 | 4,486 | — |
| [Ep 13 · Forward Cowling Assembly-Grille](https://github.com/TrueNorthMech/TitanBot/blob/811f1314258d096d35ee0950c2469369b3753ab2/STLs/Ep%2013%20-%20TitanBot%20-%20Forward%20Cowling%20Assembly-Grille.stl) | 100 × 19 × 3 | 1,672 | — |
| [Ep 13 · Forward Cowling Assembly-Hood](https://github.com/TrueNorthMech/TitanBot/blob/811f1314258d096d35ee0950c2469369b3753ab2/STLs/Ep%2013%20-%20TitanBot%20-%20Forward%20Cowling%20Assembly-Hood.stl) | 100 × 62 × 3 | 2,212 | — |
| [Ep 13 · Forward Cowling Assembly-Windshield](https://github.com/TrueNorthMech/TitanBot/blob/811f1314258d096d35ee0950c2469369b3753ab2/STLs/Ep%2013%20-%20TitanBot%20-%20Forward%20Cowling%20Assembly-Windshield.stl) | 100 × 34.5 × 3 | 2,092 | — |
| [Ep 14 · Citadel Roof Deck-GY-271 Restraint Cap](https://github.com/TrueNorthMech/TitanBot/blob/811f1314258d096d35ee0950c2469369b3753ab2/STLs/Ep%2014%20-%20TitanBot%20-%20Citadel%20Roof%20Deck-GY-271%20Restraint%20Cap.stl) | 22 × 23 × 7 | 48 | — |
| [Ep 14 · Citadel Roof Deck](https://github.com/TrueNorthMech/TitanBot/blob/811f1314258d096d35ee0950c2469369b3753ab2/STLs/Ep%2014%20-%20TitanBot%20-%20Citadel%20Roof%20Deck.stl) | 100 × 76 × 8.5 | 11,574 | — |

## Bluetooth Sumobot

**Blender**  [Sumobot BlueTooth Module.blend](https://github.com/lead-harmony-lab/Bluetooth-Sumobot/blob/7d8e8bc482a4e9a7af41832b26f4a0041aca9887/3D%20Model%20%28Blender%20%26%20STL%29/Sumobot%20BlueTooth%20Module.blend) · [Wheel Hub.blend](https://github.com/lead-harmony-lab/Bluetooth-Sumobot/blob/7d8e8bc482a4e9a7af41832b26f4a0041aca9887/3D%20Model%20%28Blender%20%26%20STL%29/Wheel%20Hub.blend)

| STL | X × Y × Z | Triangles | Edges 1 / 3+ |
|---|---:|---:|---:|
| [Battery Box](https://github.com/lead-harmony-lab/Bluetooth-Sumobot/blob/7d8e8bc482a4e9a7af41832b26f4a0041aca9887/3D%20Model%20%28Blender%20%26%20STL%29/Battery%20Box.stl) | 59.998 × 18.178 × 32.4 | 2,420 | — |
| [Lid 1](https://github.com/lead-harmony-lab/Bluetooth-Sumobot/blob/7d8e8bc482a4e9a7af41832b26f4a0041aca9887/3D%20Model%20%28Blender%20%26%20STL%29/Lid%201.stl) | 111 × 70.7 × 3 | 21,727 | **1 / 3** |
| [Lid 2](https://github.com/lead-harmony-lab/Bluetooth-Sumobot/blob/7d8e8bc482a4e9a7af41832b26f4a0041aca9887/3D%20Model%20%28Blender%20%26%20STL%29/Lid%202.stl) | 103.134 × 51 × 3 | 11,618 | **0 / 1** |
| [Project Box](https://github.com/lead-harmony-lab/Bluetooth-Sumobot/blob/7d8e8bc482a4e9a7af41832b26f4a0041aca9887/3D%20Model%20%28Blender%20%26%20STL%29/Project%20Box.stl) | 111 × 122 × 34.9 | 41,240 | **3 / 9** |
| [Sumobot Body](https://github.com/lead-harmony-lab/Bluetooth-Sumobot/blob/7d8e8bc482a4e9a7af41832b26f4a0041aca9887/3D%20Model%20%28Blender%20%26%20STL%29/Sumobot%20Body.stl) | 129.721 × 125 × 50 | 1,332 | — |
| [Sumobot Motor Mounting Plate](https://github.com/lead-harmony-lab/Bluetooth-Sumobot/blob/7d8e8bc482a4e9a7af41832b26f4a0041aca9887/3D%20Model%20%28Blender%20%26%20STL%29/Sumobot%20Motor%20Mounting%20Plate.stl) | 106.8 × 116 × 3 | 828 | — |
| [Switch Mount](https://github.com/lead-harmony-lab/Bluetooth-Sumobot/blob/7d8e8bc482a4e9a7af41832b26f4a0041aca9887/3D%20Model%20%28Blender%20%26%20STL%29/Switch%20Mount.stl) | 14.5 × 19.5 × 9.652 | 320 | — |
| [Wheel Hub](https://github.com/lead-harmony-lab/Bluetooth-Sumobot/blob/7d8e8bc482a4e9a7af41832b26f4a0041aca9887/3D%20Model%20%28Blender%20%26%20STL%29/Wheel%20Hub.stl) | 34 × 34 × 24 | 2,480 | — |

## G4 Tethered Sumobot

| STL | X × Y × Z | Triangles | Edges 1 / 3+ |
|---|---:|---:|---:|
| [Tamiya 70168 Double Gearbox](https://github.com/TrueNorthMech/G4-Tethered-Sumobot/blob/bfc35597a93b6bf3ce2e977e82887baa32aa2bf5/Tamiya%2070168%20Double%20Gearbox.stl) | 66 × 69.42 × 23 | 34,922 | **0 / 84** |

## Tethered Sumobot

**Blender**  [new battery box3.blend](https://github.com/lead-harmony-lab/Tethered-Sumobot/blob/9ea9a2de0b2c42884dec38e3cd41944bc6b39022/new%20battery%20box3.blend)

| STL | X × Y × Z | Triangles | Edges 1 / 3+ |
|---|---:|---:|---:|
| [4XAA box](https://github.com/lead-harmony-lab/Tethered-Sumobot/blob/9ea9a2de0b2c42884dec38e3cd41944bc6b39022/4XAA%20box.stl) | 87 × 64 × 18 | 34,916 | **0 / 2** |
| [4XAA lid](https://github.com/lead-harmony-lab/Tethered-Sumobot/blob/9ea9a2de0b2c42884dec38e3cd41944bc6b39022/4XAA%20lid.stl) | 82.922 × 64 × 3 | 23,428 | **0 / 1** |
| [4XAA tray](https://github.com/lead-harmony-lab/Tethered-Sumobot/blob/9ea9a2de0b2c42884dec38e3cd41944bc6b39022/4XAA%20tray.stl) | 63 × 60 × 17 | 1,770 | — |

## VEX Shooter

**Blender**  [2019 Ball Thrower.blend](https://github.com/TrueNorthMech/Vex_2019_Shooter/blob/276f8755dc49f071ebc9921129b7852225cb6af0/Blender%20Files/2019%20Ball%20Thrower.blend) · [Ball Bin5.blend](https://github.com/TrueNorthMech/Vex_2019_Shooter/blob/276f8755dc49f071ebc9921129b7852225cb6af0/Blender%20Files/Ball%20Bin5.blend) · [Bearing Rail.blend](https://github.com/TrueNorthMech/Vex_2019_Shooter/blob/276f8755dc49f071ebc9921129b7852225cb6af0/Blender%20Files/Bearing%20Rail.blend) · [VEX Gear.blend](https://github.com/TrueNorthMech/Vex_2019_Shooter/blob/276f8755dc49f071ebc9921129b7852225cb6af0/Blender%20Files/VEX%20Gear.blend) · [VEX Wire Connector Cradle.blend](https://github.com/TrueNorthMech/Vex_2019_Shooter/blob/276f8755dc49f071ebc9921129b7852225cb6af0/Blender%20Files/VEX%20Wire%20Connector%20Cradle.blend) · [Weight tray.blend](https://github.com/TrueNorthMech/Vex_2019_Shooter/blob/276f8755dc49f071ebc9921129b7852225cb6af0/Blender%20Files/Weight%20tray.blend)

| STL | X × Y × Z | Triangles | Edges 1 / 3+ |
|---|---:|---:|---:|
| [Ball Bin Bottom](https://github.com/TrueNorthMech/Vex_2019_Shooter/blob/276f8755dc49f071ebc9921129b7852225cb6af0/STL%20Files/Ball%20Bin%20Bottom.stl) | 192 × 95.5 × 63.753 | 2,306 | — |
| [Ball Bin Lid](https://github.com/TrueNorthMech/Vex_2019_Shooter/blob/276f8755dc49f071ebc9921129b7852225cb6af0/STL%20Files/Ball%20Bin%20Lid.stl) | 11 × 89 × 63.146 | 732 | **0 / 10** |
| [Ball Bin Top 1](https://github.com/TrueNorthMech/Vex_2019_Shooter/blob/276f8755dc49f071ebc9921129b7852225cb6af0/STL%20Files/Ball%20Bin%20Top%201.stl) | 178.555 × 96.5 × 5 | 7,082 | — |
| [Ball Paddle](https://github.com/TrueNorthMech/Vex_2019_Shooter/blob/276f8755dc49f071ebc9921129b7852225cb6af0/STL%20Files/Ball%20Paddle.stl) | 78.975 × 47.287 × 79 | 1,214 | — |
| [Ball Ramp A 4](https://github.com/TrueNorthMech/Vex_2019_Shooter/blob/276f8755dc49f071ebc9921129b7852225cb6af0/STL%20Files/Ball%20Ramp%20A%204.stl) | 74.85 × 71.782 × 68.808 | 2,272 | — |
| [Ball Ramp Gear 1](https://github.com/TrueNorthMech/Vex_2019_Shooter/blob/276f8755dc49f071ebc9921129b7852225cb6af0/STL%20Files/Ball%20Ramp%20Gear%201.stl) | 122.256 × 26.753 × 108.646 | 7,757 | **0 / 161** |
| [Drum 1](https://github.com/TrueNorthMech/Vex_2019_Shooter/blob/276f8755dc49f071ebc9921129b7852225cb6af0/STL%20Files/Drum%201.stl) | 154.195 × 73.844 × 149.729 | 14,696 | **0 / 1** |
| [Dump - Side A 1](https://github.com/TrueNorthMech/Vex_2019_Shooter/blob/276f8755dc49f071ebc9921129b7852225cb6af0/STL%20Files/Dump%20-%20Side%20A%201.stl) | 74.442 × 99.677 × 3 | 706 | **4 / 1** |
| [Dump - Side B 1](https://github.com/TrueNorthMech/Vex_2019_Shooter/blob/276f8755dc49f071ebc9921129b7852225cb6af0/STL%20Files/Dump%20-%20Side%20B%201.stl) | 2.73 × 81.541 × 115.36 | 862 | — |
| [Dump Conveyer 1](https://github.com/TrueNorthMech/Vex_2019_Shooter/blob/276f8755dc49f071ebc9921129b7852225cb6af0/STL%20Files/Dump%20Conveyer%201.stl) | 158.772 × 143.177 × 127.203 | 4,664 | — |
| [Dump Motor Bracket 1](https://github.com/TrueNorthMech/Vex_2019_Shooter/blob/276f8755dc49f071ebc9921129b7852225cb6af0/STL%20Files/Dump%20Motor%20Bracket%201.stl) | 59.838 × 63.633 × 62.3 | 3,176 | — |
| [Dump NEW](https://github.com/TrueNorthMech/Vex_2019_Shooter/blob/276f8755dc49f071ebc9921129b7852225cb6af0/STL%20Files/Dump%20NEW.stl) | 136.675 × 172.764 × 115.784 | 1,276 | **2 / 2** |
| [Gearbox Bottom 4](https://github.com/TrueNorthMech/Vex_2019_Shooter/blob/276f8755dc49f071ebc9921129b7852225cb6af0/STL%20Files/Gearbox%20Bottom%204.stl) | 100 × 116.028 × 38.19 | 4,296 | — |
| [Gearbox Bottom NEW](https://github.com/TrueNorthMech/Vex_2019_Shooter/blob/276f8755dc49f071ebc9921129b7852225cb6af0/STL%20Files/Gearbox%20Bottom%20NEW.stl) | 118 × 114.932 × 23.56 | 4,032 | — |
| [Gearbox Limit Sensor Bracket NEW](https://github.com/TrueNorthMech/Vex_2019_Shooter/blob/276f8755dc49f071ebc9921129b7852225cb6af0/STL%20Files/Gearbox%20Limit%20Sensor%20Bracket%20NEW.stl) | 50.993 × 34.442 × 15.3 | 868 | — |
| [Gearbox Rotary Trigger](https://github.com/TrueNorthMech/Vex_2019_Shooter/blob/276f8755dc49f071ebc9921129b7852225cb6af0/STL%20Files/Gearbox%20Rotary%20Trigger.stl) | 37.44 × 34.028 × 7.495 | 176 | — |
| [Gearbox Top 3](https://github.com/TrueNorthMech/Vex_2019_Shooter/blob/276f8755dc49f071ebc9921129b7852225cb6af0/STL%20Files/Gearbox%20Top%203.stl) | 100 × 86.562 × 7 | 2,416 | — |
| [Gearbox Top NEW](https://github.com/TrueNorthMech/Vex_2019_Shooter/blob/276f8755dc49f071ebc9921129b7852225cb6af0/STL%20Files/Gearbox%20Top%20NEW.stl) | 118 × 89.778 × 7 | 2,416 | — |
| [Interface Plate](https://github.com/TrueNorthMech/Vex_2019_Shooter/blob/276f8755dc49f071ebc9921129b7852225cb6af0/STL%20Files/Interface%20Plate.stl) | 124.925 × 23.114 × 174.743 | 8,040 | — |
| [Outer Shell LId](https://github.com/TrueNorthMech/Vex_2019_Shooter/blob/276f8755dc49f071ebc9921129b7852225cb6af0/STL%20Files/Outer%20Shell%20LId.stl) | 130 × 7 × 130 | 3,308 | — |
| [Rail 6](https://github.com/TrueNorthMech/Vex_2019_Shooter/blob/276f8755dc49f071ebc9921129b7852225cb6af0/STL%20Files/Rail%206.stl) | 159.449 × 20.25 × 65.881 | 4,028 | — |
| [Rail Metal](https://github.com/TrueNorthMech/Vex_2019_Shooter/blob/276f8755dc49f071ebc9921129b7852225cb6af0/STL%20Files/Rail%20Metal.stl) | 159.449 × 6.35 × 65.881 | 1,952 | — |
| [Ram 4](https://github.com/TrueNorthMech/Vex_2019_Shooter/blob/276f8755dc49f071ebc9921129b7852225cb6af0/STL%20Files/Ram%204.stl) | 104.675 × 50.35 × 31.592 | 4,454 | — |
| [Ram Cover 1](https://github.com/TrueNorthMech/Vex_2019_Shooter/blob/276f8755dc49f071ebc9921129b7852225cb6af0/STL%20Files/Ram%20Cover%201.stl) | 102.642 × 31.819 × 43.592 | 1,768 | **1 / 27** |
| [Ring Holes 3](https://github.com/TrueNorthMech/Vex_2019_Shooter/blob/276f8755dc49f071ebc9921129b7852225cb6af0/STL%20Files/Ring%20Holes%203.stl) | 98 × 1 × 98 | 2,484 | — |
| [Weight Tray 2](https://github.com/TrueNorthMech/Vex_2019_Shooter/blob/276f8755dc49f071ebc9921129b7852225cb6af0/STL%20Files/Weight%20Tray%202.stl) | 78.8 × 80.5 × 18.33 | 1,776 | — |

## VEX Pipe Layer

**Blender**  [Bearing Guide11.blend](https://github.com/TrueNorthMech/Vex_2018_PipeLayer/blob/bd3520ee2e7ab29ab6e37c1efc599cd8eb246a89/Blender%20Files/Bearing%20Guide11.blend) · [Cuff Mount2.blend](https://github.com/TrueNorthMech/Vex_2018_PipeLayer/blob/bd3520ee2e7ab29ab6e37c1efc599cd8eb246a89/Blender%20Files/Cuff%20Mount2.blend) · [VEX 5M Wheel Bearing Mount.blend](https://github.com/TrueNorthMech/Vex_2018_PipeLayer/blob/bd3520ee2e7ab29ab6e37c1efc599cd8eb246a89/Blender%20Files/VEX%205M%20Wheel%20Bearing%20Mount.blend) · [VEX Battery Box1.blend](https://github.com/TrueNorthMech/Vex_2018_PipeLayer/blob/bd3520ee2e7ab29ab6e37c1efc599cd8eb246a89/Blender%20Files/VEX%20Battery%20Box1.blend) · [VEX Claw.blend](https://github.com/TrueNorthMech/Vex_2018_PipeLayer/blob/bd3520ee2e7ab29ab6e37c1efc599cd8eb246a89/Blender%20Files/VEX%20Claw.blend) · [rotating cuff.blend](https://github.com/TrueNorthMech/Vex_2018_PipeLayer/blob/bd3520ee2e7ab29ab6e37c1efc599cd8eb246a89/Blender%20Files/rotating%20cuff.blend)

| STL | X × Y × Z | Triangles | Edges 1 / 3+ |
|---|---:|---:|---:|
| [BG boom spacer](https://github.com/TrueNorthMech/Vex_2018_PipeLayer/blob/bd3520ee2e7ab29ab6e37c1efc599cd8eb246a89/STL%20files/BG%20boom%20spacer.stl) | 14 × 79 × 3 | 9,248 | — |
| [BG center slide](https://github.com/TrueNorthMech/Vex_2018_PipeLayer/blob/bd3520ee2e7ab29ab6e37c1efc599cd8eb246a89/STL%20files/BG%20center%20slide.stl) | 63.4 × 44 × 19.289 | 1,992 | — |
| [BG front bracket1](https://github.com/TrueNorthMech/Vex_2018_PipeLayer/blob/bd3520ee2e7ab29ab6e37c1efc599cd8eb246a89/STL%20files/BG%20front%20bracket1.stl) | 47.877 × 122 × 87.031 | 5,132 | **0 / 6** |
| [BG hub](https://github.com/TrueNorthMech/Vex_2018_PipeLayer/blob/bd3520ee2e7ab29ab6e37c1efc599cd8eb246a89/STL%20files/BG%20hub.stl) | 19 × 12 × 19 | 640 | — |
| [BG mount](https://github.com/TrueNorthMech/Vex_2018_PipeLayer/blob/bd3520ee2e7ab29ab6e37c1efc599cd8eb246a89/STL%20files/BG%20mount.stl) | 48 × 42 × 13.23 | 1,412 | — |
| [BG truck2](https://github.com/TrueNorthMech/Vex_2018_PipeLayer/blob/bd3520ee2e7ab29ab6e37c1efc599cd8eb246a89/STL%20files/BG%20truck2.stl) | 27 × 62.6 × 23.71 | 552 | — |
| [Bearing Guide Path1](https://github.com/TrueNorthMech/Vex_2018_PipeLayer/blob/bd3520ee2e7ab29ab6e37c1efc599cd8eb246a89/STL%20files/Bearing%20Guide%20Path1.stl) | 63.4 × 18.75 × 8 | 1,664 | — |
| [Cuff Bottom](https://github.com/TrueNorthMech/Vex_2018_PipeLayer/blob/bd3520ee2e7ab29ab6e37c1efc599cd8eb246a89/STL%20files/Cuff%20Bottom.stl) | 99 × 159 × 25 | 6,060 | — |
| [Cuff Mount2](https://github.com/TrueNorthMech/Vex_2018_PipeLayer/blob/bd3520ee2e7ab29ab6e37c1efc599cd8eb246a89/STL%20files/Cuff%20Mount2.stl) | 65.1 × 65.1 × 35.55 | 4,268 | — |
| [Cuff Top](https://github.com/TrueNorthMech/Vex_2018_PipeLayer/blob/bd3520ee2e7ab29ab6e37c1efc599cd8eb246a89/STL%20files/Cuff%20Top.stl) | 99 × 159 × 12.1 | 4,492 | — |
| [Rotating Cuff Bottom1](https://github.com/TrueNorthMech/Vex_2018_PipeLayer/blob/bd3520ee2e7ab29ab6e37c1efc599cd8eb246a89/STL%20files/Rotating%20Cuff%20Bottom1.stl) | 99 × 159 × 28 | 5,036 | — |
| [Rotating Cuff Top](https://github.com/TrueNorthMech/Vex_2018_PipeLayer/blob/bd3520ee2e7ab29ab6e37c1efc599cd8eb246a89/STL%20files/Rotating%20Cuff%20Top.stl) | 99 × 159 × 9.1 | 4,228 | — |
| [VEX 4M Wheel Bearng Mount 2](https://github.com/TrueNorthMech/Vex_2018_PipeLayer/blob/bd3520ee2e7ab29ab6e37c1efc599cd8eb246a89/STL%20files/VEX%204M%20Wheel%20Bearng%20Mount%202.stl) | 38 × 38 × 8.05 | 2,672 | — |
| [VEX Battery Box Lid](https://github.com/TrueNorthMech/Vex_2018_PipeLayer/blob/bd3520ee2e7ab29ab6e37c1efc599cd8eb246a89/STL%20files/VEX%20Battery%20Box%20Lid.stl) | 63.5 × 95.6 × 7 | 10,334 | — |
| [VEX Battery Box1](https://github.com/TrueNorthMech/Vex_2018_PipeLayer/blob/bd3520ee2e7ab29ab6e37c1efc599cd8eb246a89/STL%20files/VEX%20Battery%20Box1.stl) | 88.9 × 139.6 × 42.187 | 7,392 | — |
| [VEX Wheel Bracket](https://github.com/TrueNorthMech/Vex_2018_PipeLayer/blob/bd3520ee2e7ab29ab6e37c1efc599cd8eb246a89/STL%20files/VEX%20Wheel%20Bracket.stl) | 21.05 × 76.1 × 38 | 4,082 | — |
| [claw bottom1](https://github.com/TrueNorthMech/Vex_2018_PipeLayer/blob/bd3520ee2e7ab29ab6e37c1efc599cd8eb246a89/STL%20files/claw%20bottom1.stl) | 60.393 × 9.588 × 3.313 | 1,282 | — |
| [claw top1](https://github.com/TrueNorthMech/Vex_2018_PipeLayer/blob/bd3520ee2e7ab29ab6e37c1efc599cd8eb246a89/STL%20files/claw%20top1.stl) | 60.393 × 9.588 × 9.287 | 1,676 | — |
| [45 degree bracket](https://github.com/TrueNorthMech/Vex_2018_PipeLayer/blob/bd3520ee2e7ab29ab6e37c1efc599cd8eb246a89/images/45%20degree%20bracket.stl) | 80.432 × 29.592 × 3 | 1,582 | **0 / 4** |
