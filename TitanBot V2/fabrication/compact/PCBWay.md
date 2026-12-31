# PCBWay options for Compact V2

Reviewed 31 December 2026 against revision `8d36bfa`. [Calculator results for 34 lots](../../results/pcbway-options.csv) · [Board inventory](Boards.md) · [Build list](make.csv)

**Keep the four-layer routing for the first cost reduction.** Price one shared converter PCB, then qualify standard copper on the deck and converter separately. Five four-layer decks with standard copper cost $112.22 in the calculator, less than the $203.57 for five two-layer decks with heavy copper. The two-layer deck would also require a new layout.

## What the numbers cover

I used [PCBWay’s Standard PCB calculator](https://www.pcbway.com/orderonline.aspx) in USD. Prices are **per lot of bare boards**. They exclude shipping, duties, taxes, components, assembly, stencil, special tolerances and any adjustments after file review. No design files were submitted. These estimates are for comparing options. PCBWay has yet to review the designs.

I used single pieces unless marked as panels, FR-4, green mask, white legend, lead-free HASL, tented ordinary vias and no expedited service. The CSV records the selected material, track/space class, hole class, via-in-pad option and build time. Hole class 0.30 means 0.30 mm and above. The 1.60 mm calculator option approximates the 1.570 mm servo board and 1.5748 mm regulators. Verify actual finished thickness, copper, flatness, hole tolerances and assembly finish with the supplier. The calculator's oz entries are nominal copper classes. The drawings still specify finished µm.

The [installed design](Boards.md) uses 12 custom PCBs from nine sets of artwork per robot. This comparison excludes purchased modules. Five robots need five each of AF01, AA01, AGL, AGS, N01, Q01 and Z02, ten encoder boards and fifteen servo taps.

## Control deck and servo controller

| Bare board and copper from top to bottom | Five | Ten | Status |
| --- | ---: | ---: | --- |
| 100 × 100 mm benchmark, 1/1 oz | $5.00 | $19.22 | Small-board reference |
| 100 × 100 mm benchmark, 1/1/1/1 oz | $32.20 | $56.95 | Small-board reference |
| AF01, 2/1/1/2 oz | $334.41 | $394.97 | Current copper classes |
| AF01, 1/1/1/1 oz | $112.22 | $141.44 | Recheck power and temperature |
| AF01, 2/2 oz | $203.57 | $239.78 | Reroute |
| AF01, 1/1 oz | $56.70 | $75.76 | Reroute and recheck power |
| AA01, 1/1/1/1 oz | $32.20 | $56.95 | Current copper classes |
| AA01, 1/1 oz | $5.00 | $19.22 | Reroute power and ground |

**AF01, 285 × 86 mm.** The 100 mm offer cannot cover the deck. Standard outer copper would save $222.19 per five. Moving from that version to two layers saves another $55.52. In the [KiCad layout](../../electronics/deck/Deck.kicad_pcb), In1 is the ground plane and In2 carries 217 of 541 routed segments. The existing [DC comparison](../../results/as-copper.csv) at 11.4 V gave minimum servo voltages of 4.882 V with 35 µm faces and 4.894 V with 70 µm. The 12 mV difference makes this a promising experiment. Both versions tripped all nine 10.8 V cases. Check hot voltage drop, load steps, temperature and connector fit before changing the specification.

PCBWay publishes [regular four-layer stacks](https://www.pcbway.com/multi-layer-laminated-structure.html) for both deck copper combinations. The plotted inner layers cover approximately 96% and 8% of the outline before drilling. Ask PCBWay to review copper balance, bow and twist on this long structural deck. Confirm the proposed dielectrics and [finished connector holes](Connectors.md) against an actual stack drawing. A nominal 1.6 mm selection alone does not establish the fit.

**AA01, 25.4 × 62.23 mm.** Keep four layers. The [servo board](../../electronics/edge/Edge.kicad_pcb) uses 127 vias, a ground plane and a 3.3 V plane. The $27.20 saving per five would have to cover rerouting and verifying the power returns, servo disturbances and logic noise.

## Logic and servo converters

**Quote one common AG01 bare board with two assembly variants.** The [AGL](../../exports/cam/AGL) and [AGS](../../exports/cam/AGS) Gerbers have matching drawing commands for all four copper layers, both masks, the paste layer, profile and drill pattern after stripping comments and attributes. The top legends differ. Use a common legend with a permanent assembly mark for logic or servo. Keep separate population lists, verify R1 (40.2 or 42.2 kΩ), mark the measured output and test each board before installation. The two [nominal outputs](../../electronics/ag/README.md) are 5.02 and 5.22 V.

| 20.32 × 17.78 mm, via-in-pad selected | Five | Ten | What the price represents |
| --- | ---: | ---: | --- |
| Four layers, 1/2/2/1 oz, 6/6 mil | $427.42 | $428.85 | Price comparison only, gap conflict below |
| Four layers, 1/1/1/1 oz, 5/5 mil | $130.39 | $151.90 | Lighter inner copper, requires qualification |
| Two layers, 1/1 oz, 5/5 mil | $112.98 | $117.45 | New layout, retains via-in-pad |

**The exact current design needs manual review.** Both converter jobs allow 0.13 mm clearance. Measuring different nets in the top Gerber with the project's [plot reader](../../compact_cards.py) gives about 0.148 mm between GND and FB, below 6 mil (0.1524 mm). Inner-layer gaps measure about 0.200 mm or more. The form disables 2 oz inner copper at 5/5 mil and offers it at 6/6 mil. Ask whether PCBWay will accept separate outer and inner rules. If necessary, adjust the top gap with margin, replot and run clearance checks. Do not submit the present files as 6/6 mil.

Keep the eight 0.20 mm thermal vias under each module filled, planarized and copper capped. I checked the drills against solder mask openings and found eight exposed vias on each converter and none on the other custom designs. Confirm this precise treatment and price with PCBWay under [via-in-pad processing](https://www.pcbway.com/pcb_prototype/PCB_Via_in_Pad.html). Ordinary tenting cannot substitute for a planar solder pad.

A shared ten-piece lot at standard copper saves $108.88 against two five-piece lots at the same copper weight. A further move to two layers saves only $34.45 per ten. First test the four-layer option against the [thermal study](../../electronics/ag/Heat.md), switching noise, peak servo demand and hot output drop. Thinning both inner planes changes heat spreading and current distribution. Check the real assembly under load before releasing a substitute.

## Two-layer designs and shipping

- **N01, 20 × 20 mm.** Five 2 oz monitors cost $137.85 and ten cost $138.45. Consider ten after validation. Five 1 oz boards cost $5, but the current layout [models at 6.861 mΩ](Boards.md#n01-current-path) against a 6.5 mΩ budget. Keep 70 µm on each face (6.180 mΩ modeled). A future 35 µm layout would need to reduce copper resistance from 1.361 to at most 1.000 mΩ, about 27%, under the same assumptions. Investigate shorter, wider current paths and verify hot four-wire resistance across the assembled monitor.
- **Q01, Z02 and ENC.** Five probe boards, five returns and ten encoder boards cost $5 + $5 + $18.69 = $28.69 separately. Five hypothetical 100 × 100 mm panels with these three designs and two copies of ENC cost $67.38 with defective units disallowed. Keep separate lots and use [combined shipping](https://www.pcbway.com/helpcenter/shoppingcart/How_to_combine_shipping_with_many_orders_.html).
- **AK01.** Keep the 5.4 × 6.2 mm taps on their own 0.8 mm panel. Five assumed 50 × 50 mm customer panels cost $30.89 with defective units disallowed, or $23.11 if accepted. Budget at least three usable taps per panel. Confirm a [breakaway layout](https://www.pcbway.com/pcb_prototype/PCB_Panel_Creation.html) that clears the [cable lands](../../electronics/ak/README.md). Neither panel example has a production drawing.

## Buying for a single prototype

With the shared four-layer 1 oz converter and four-layer 1 oz deck, five pieces of each design and five AK01 panels cost **$458.55**. Five common converters and five encoder boards cover two complete robots with one spare of each of those boards. Increasing only those two lots to ten adds $21.51 and $13.69 respectively. That extra **$35.20** supplies bare boards for five builds in total, assuming three usable taps per panel. Purchase decisions should account for the risk of revisions after the first build.

## Five-robot budget comparison

All scenarios include $197.43 for N01, Q01, Z02, ENC and the assumed AK01 panels. The first two use the converter pricing proxy above. The next three assume new electrical qualifications succeed. Engineering work, scrap and assembly cost are excluded.

| Scenario | Deck | Converters | Servo board | Bare boards for five robots |
| --- | ---: | ---: | ---: | ---: |
| Current copper classes, separate converter orders | $334.41 | $854.84 | $32.20 | $1,418.88 |
| Current copper classes, common converter order | $334.41 | $428.85 | $32.20 | $992.89 |
| Common converter with 1 oz planes | $334.41 | $151.90 | $32.20 | $715.94 |
| Also use a four-layer 1 oz deck | $112.22 | $151.90 | $32.20 | **$493.75** |
| Reroute all four-layer designs to two layers, retain 2 oz N01 | $56.70 | $117.45 | $5.00 | $376.58 |

The full two-layer redesign buys another **$117.17 per five robots** relative to the four-layer cost target. Resolve the converter spacing, stack and assembly quotation first. A single redesign or rework cycle could consume that saving.
