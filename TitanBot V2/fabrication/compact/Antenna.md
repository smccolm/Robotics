# AQ · Controller antenna fit

30 December 2026 · Compact AF · Dimensions in mm · No physical fit or RF measurements

[Inspect cable in the local lab](http://127.0.0.1:8790/#antenna) · [Full assembly](TitanBot-AF.zip) · [Deck](Deck.step) · [Buy](buy.csv) · [Harness](harness.csv)

![B12 from the mast on the left to B10 on the right](../../renders/coaxAQ.png)

The aerial, top plate and other leads are hidden in this view. The installed model retains them. The cable turns under the rear antenna mount. Lay the bow over the free space between the regulator bank and the processor. Keep the first section straight as it leaves each crimp.

## What to measure first

- **B10** is the ESP32-S3-DevKitC-1U-N16R8. Check the [v1.1 carrier](https://docs.espressif.com/projects/esp-dev-kits/en/latest/esp32s3/esp32-s3-devkitc-1/user_guide_v1.1.html) has a module with an external socket. A PCB antenna variant has no such connection. The [carrier DXF](https://dl.espressif.com/dl/schematics/esp_idf/DXF_ESP32-S3-DevKitC-1_V1.1_20220429.dxf) puts the first module land at Y 61.65. [WROOM-1U drawing, figures 10-2 and 10-3](https://documentation.espressif.com/esp32-s3-wroom-1_wroom-1u_datasheet_en.pdf#page=42) gives a 19.2 × 18 board and 1.27 contact pitch. The first land is 19.2 − 16.51 − 1.50 = 1.19 from the end. In the installed frame the end is at X 34.63 − 61.65 − 1.19 = −28.21. The socket center is at X −25.75, Y +6.00 using offsets 2.46 and 3.00. Check the notch, connector family and mated height on the received board. The 40 module joints and 44 header fillets illustrate exposed solder. Their profiles are estimates.
- **B12** is the [Adafruit 852](https://www.adafruit.com/product/852). We read the 150 dimension in the [C933 drawing](https://cdn-shop.adafruit.com/product-files/852/C933%20datasheet.jpg) from the back face of the bulkhead hex to the far edge of the Ø2.69 plug. That leaves 148.655 to its axis. Confirm this datum and measure the actual part relaxed. The assumed plug center height of 61.30, axial crimp reach of 5.50 and ferrule reach of 6.20 require inspection. At nominal length the straight sections are 10.63 and 6.25. **Only 0.05 remains beyond the assumed ferrule.** A longer sleeve needs a reroute. The 136.955 exposed jacket length excludes both fittings. Buy the finished cable.
- **B11** remains the [Adafruit 944](https://www.adafruit.com/product/944). Verify the RP-SMA mating pin, bulkhead flat, panel thickness, thread reach, locking hardware and aerial sweep. The drawing does not establish the shape of the ferrule or RF loss in this build.
- The [HUBER+SUHNER RG178 reference](https://www.hubersuhner.com/en/shop/product/cables/coaxial-cables/flexible/22510043/rg178-50-ohm-3-ghz-200-c-1-8-mm-fep-jacket) is a proxy. The model uses Ø1.9 and a minimum bend radius of 11.2 for a stationary installation. The reference lists 10 for static bends, 18 for repeated bends and 27 for dynamic use. Confirm the actual assembly limits with the supplier. Avoid flex cycling this bend.

![Assumed seated plug next to the shield relief](../../renders/socketAQ.png)

## Assembly and access

1. With the pack disconnected, inspect the socket under magnification and confirm the leads and sleeve lengths above. Install the bulkhead with the cable free to turn. Support the fitting as the nut is tightened. Check for twist.
2. Support the cover at installed height. Align the plug vertically, with its cable leaving toward the rear. Verify the metal bodies are concentric, and keep lateral load off the board connector. Follow the connector manufacturer's mating procedure. Stop if it rocks or needs force. Check for headroom around the real tool before proceeding.
3. Confirm a relaxed route at both ends. Check the clearance at the edge of the AF07 tray and over the regulator before closing. Observe the cable while fitting the fan and Bluetooth leads. A gap that closes when released is a failed trial. Check for cable movement during vibration and for any witness marks after disassembly.
4. For removal, support the roof and free the fan and Bluetooth leads. Use the matching extractor on the plug with a straight withdrawal. Do not pull on the cable or use the cover as a lever. Support the loose plug while raising the cover. Check the connector and seating force on a spare pair first. The lab lift preserves the bow as a rigid shape, which depends on that support.

## Simulated evidence

The first trial at the new endpoints intersected the servo regulator IC by 0.657, the tray by 0.450 and the regulator board by 0.121. The revised path uses five tangent circular bends and changes the sideways bow to fit each trial length.

| Check | Result | Limit of evidence |
| --- | --- | --- |
| [41 lengths from 145 to 155](../../results/aq-length.csv) | Smallest sampled jacket gap 1.090 to AF07 | Stress range in 0.25 steps. Supplier tolerances are unknown. |
| [147 lift positions](../../results/aq-lift.csv) | Smallest sampled jacket gap 1.090 | 145, 150 and 155 only. Lift 0 through 12 every 0.25. The harness moves with the supported roof. |
| Plug and crimp withdrawal | Swept bounding box clears the shield by 1.195 | Straight motion only. Concentric axial disengagement assumed. |
| Vertical cylinder beside shield | Ø4.0, 4.5 and 5.0 leave 0.54, 0.29 and 0.04. Ø5.5 and 6.0 intersect by 0.597 and 2.018 mm³ | Plug removed. This measures the space available to a tool, without establishing grip or finger access. |

The [scan](../../coax_fit.py) subtracts trial allowances of 0.50 for placement, 0.07 for centerline sampling, 0.15 for adjacent lead sampling and 0.06 for mesh error. The smallest residual is 0.310. These allowances have no measured distribution. The 0.05 sleeve margin is separate and much tighter. The lift screen compares the jacket with stationary parts, excluding the two disconnected looms and moving roof. The solid checks compare the nominal jacket and fittings for contact and volume overlap. The simplified socket represents external fit only. Contact springs, conductor continuity, retention, assembly forces and RF performance require physical tests. Record actual measurements and run the [combined radio trial](../../bench/CompactRadio.md) before relying on the link.

Rebuild the installed geometry with `project.py compact` in the project environment. Replay the clearance study with `python coax_fit.py` and the consistency checks with `python -m unittest test_coax`. The [viewer data](../../results/aq-feed.json) retains failed trial locations, the five tool checks and each route.
