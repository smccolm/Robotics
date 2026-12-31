# Compact V2 circuit boards

Reviewed 31 December 2026 against the installed Compact V2 geometry. The viewer has one stack per design. Repeated parts share their geometry, including both encoder boards, both motor drivers and all three servo taps.

## Fabrication plots

| ID | Qty | Function | Copper layers | Source under [exports/cam](../../exports/cam) |
| --- | ---: | --- | ---: | --- |
| AF01 | 1 | Control deck | 4 | Deck |
| AGL | 1 | Logic supply | 4 | AGL |
| AGS | 1 | Servo supply | 4 | AGS |
| AA01 | 1 | Servo distribution and control | 4 | edge |
| AK01 | 3 | Local servo bypass | 2 | AK |
| N01 | 1 | Current monitor | 2 | monitor |
| Q01 | 1 | Temperature probe connections | 2 | paired |
| Z02 | 1 | Interlock return | 2 | return |
| ENC | 2 | Axle encoders | 2 | encoder |

The deck uses its KiCad tracks and filled zones. The other routed boards use the copper contours and net attributes plotted by KiCad, including the inner planes. The Gerber jobs supply the stack thicknesses. Excellon locations cut every displayed layer. The inspector exposes drilled holes through mask and print for inspection. AGL and AGS each have 33 vias. The installed view fills the eight in the exposed thermal pad on each board. AA01 has 127 vias. The slider exaggerates gaps between layers. Surface color, finish, solder height and zero-thickness legend graphics are visualization choices.

**Resolve before fabrication.** Both copper layers in [Monitor-job.gbrjob](../../exports/cam/monitor/Monitor-job.gbrjob) specify 0.035 mm. TB-N01 in [make.csv](make.csv) requests 70 µm finished copper. The viewer uses the CAM dimensions. Confirm the finished weight and resistance target before ordering N01.

## Purchased boards

The slider separates the reconstructed contact surfaces, solder masks, markings and board body where present. The contact films are illustrative. The source material does not establish internal copper, unexposed traces, manufacturing tolerances or dielectric schedules for these modules.

| ID | Qty | Visible evidence and limits |
| --- | ---: | --- |
| B09 | 2 | [Pololu 2130](https://www.pololu.com/product/2130/resources) carrier outline, header positions and component feet from the installed STEP model. Passive end bands are estimated. |
| AV02 | 1 | [Pololu 2862](https://www.pololu.com/product/2862/resources) six header positions, mounting hole and package placement. Surface lands are reconstructed. |
| B56 | 1 | [Pololu 2849](https://www.pololu.com/product/2849/resources) installed motor converter with five header holes, two small bores and two mounting holes. Contact faces come from the model. |
| B10 | 1 | [Espressif DevKitC-1 v1.1 DXF](https://dl.espressif.com/dl/schematics/esp_idf/DXF_ESP32-S3-DevKitC-1_V1.1_20220429.dxf) via the project drill and pad tables. The installed variant uses the N16R8 external antenna module. |
| AQ | 1 | Controller radio with 40 castellations reconstructed from the fitted WROOM-1U footprint. |
| B14 | 1 | Installed camera carrier with 16 header positions, 0.90 mm plated bores and the tilted camera datum. |
| B14R | 1 | Camera radio on the back of B14. Antenna outline follows the installed illustration. |
| B15 | 1 | [HC-SR04](https://www.adafruit.com/product/3942) can locations and four fitted leads. Pad dimensions and print are estimated. |
| B13 | 1 | HM-10 assembly envelope and four fitted harness lands. The antenna is illustrative. [Module versions vary](https://www.martyncurrey.com/hm-10-bluetooth-4-0-ble-module-introduction/). Check pin order against the delivered unit. |

## Rebuild and verify

Run `python project.py compact-display` from the V2 directory after updating the matching CAM and CAD exports. The exporter packs drilled contours in `pcb.bin` and `cards.bin`. Blender and the browser apply the same installed transforms. The fixture tests compare both sides of the laminate against installed bounds, sample triangles around each drill, and check the plating bore separately on B14.

Start the lab again after rendering. It checks source files, geometry, transforms and Studio image hashes together. Run `node bench/compact_cards.cjs` against the local lab to check the sliders, links, images and seated meshes through the drive views. These are model checks. Electrical acceptance and incoming inspection still require hardware.
