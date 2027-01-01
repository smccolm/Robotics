# Compact V2 · 4195 harness and board decision

Reviewed 31 December 2026. Prototype, awaiting physical qualification.

The deck carries fixed connections. Disconnects sit at the edge of the unit being replaced. The [wire schedule](connections.csv), [forming dimensions](checks/loom.csv), [assembly methods](Service.md), [socket quantities](checks/socket-order.csv) and [motion findings](Motion.md) belong together.

| Per robot | Previous J1 socket build | Current |
| --- | ---: | ---: |
| Custom boards | 16 | 13 |
| Distinct PCB artworks | 9 | 8 |
| Flexible lead segments | 137 | 93 |
| Modeled conductor paths | 11.893 m | 6.101 m |
| Direct socket contacts | 60 | 82 |
| Inline pairs on printed banks | 9 | 0 |
| Local ZH probe pairs | 0 | 5 |
| Crimps in the changed branches | 64 | 20 |
| Bank prints and fastening parts | 4 + 12 | 0 |

Current total includes 85 mm of bonded fine probe lead in addition to 6.016 m of modeled jackets and terminal trims. The previous comparison uses recorded lengths before revision. The [calculation](consolidation.py) checks the new totals against the live schedule and installed geometry. Production cuts require the actual crimp, stripping and service loop trials. The 175 schedule entries include ten on-board connections from AF01 to Q01.

## Why these eight layouts

| Quantity | Circuit | Decision |
| ---: | --- | --- |
| 1 | AF01 deck | Route all ten probe signals, supply and sampling links in copper. Keep the return path paired to each sensor. |
| 1 | AA01 servo | Power and control share one removal stroke. A failed switch or PWM controller can be replaced without replacing the deck. |
| 1 | N01 monitor | Separable current path, supported on two bosses. Keep the 35 µm wide SW and RAW traces. |
| 1 | Q01 paired ADC | Two five-pin input rows plus a four-pin bus row. All ten sensors stay attached to their own replaceable units. |
| 1 | Z02 permit | Independently replaceable hardware interlock. |
| 2 | AG01 power | One PCB design, separate logic and servo populations. Keep local heat sinks and filled vias off the large deck. |
| 2 | AX decoder | Same PCB at opposite ends. Use the nearest header. Transmit left first regardless of mounting orientation. |
| 4 | HA pickup | One per wheel to measure actual hub motion. Terminate through plated holes with local strain relief. |

Combining N01, Q01 or Z02 onto AF01 would make a fault on any of them a deck replacement. Combining the converters also couples replacement, thermal qualification and fabrication yield. Moving the bypass capacitors to the deck would remove their local connection across each actuator. Three leaded capacitors preserve that location while retiring all three AK01 boards. This trades three boards for three insulated inline component assemblies. The service spare includes the servo lead and capacitor.

## Component limits and cost

- [JST ZH](https://www.jst.com/wp-content/uploads/2025/06/eZH.pdf) top entry, 1.5 mm pitch, 0.70 mm drill. The B4B-ZR, ZHR-4 and SZH-002 combination serves all five probe and eight axle signal plugs. Check crimp OD on actual wire. The 38 AWG bead transitions to 30 AWG before crimping. Keep motor current on separate contacts.
- [SLW](https://suddendocs.samtec.com/catalog_english/ces.pdf) with [TSW-05](https://suddendocs.samtec.com/catalog_english/tsw_th.pdf) on N01 and Q01. The nominal 7.87 mm board gap gives 2.54 mm engagement. The 5.2 A two-position catalog figure exceeds the simulated 4.111 A target-region pack maximum. [SSQ with TSW-07](https://suddendocs.samtec.com/catalog_english/ssq_th.pdf) on AA01 has a 6.3 A two-position rating. Verify temperature, contact drop, actual current sharing and retention after cycling. Connector ratings do not establish system ampacity.
- [Murata RCER71E226MWK1H03B](https://www.digikey.com/en/products/detail/murata-electronics/RCER71E226MWK1H03B/4277777) radial 22 µF, 25 V X7R. Check effective capacitance under bias, inductance, lead bends, encapsulant and repeated flexing. The [transient sweep](checks/steps.json) spans 6–26.4 µF. The minimum 4.857 V is only 57 mV above the design limit. Scope all three actuator terminals at worst simultaneous load before release.
- [PCBWay](https://www.pcbway.com/orderonline.aspx) pricing is extrapolated from the [project panel comparison](../fabrication/compact/PCBWay.md). A single-artwork Hub panel replaces the mixed 0.8 mm panel. [Eight lots](lots.csv) total US$360.90 per five sets versus US$373.89 previously. Confirm edge rails, hole plating, new outline tiers and usable yield before ordering.
- [Sensitivity analysis](checks/cost-sensitivity.csv) estimates the change in total installed cost. At US$20/h and $1.50 per additional mated socket pair the illustrative saving is $6.71 per robot. At $3 per pair the new design costs $5.29 more. The break-even average is $2.34. These inputs are assumptions. Obtain supplier prices, assembly times and yield before claiming net savings.

The cost model charges 64 new through-hole solder operations at 8 seconds each, allows 45 extra seconds per sealed bypass and credits the removed crimps, inline pairs and fasteners. It treats the other materials and operations as unchanged. It excludes freight, tooling, taxes, scrap and inspection. The comparison is a constrained engineering choice. An absolute cost minimum has not been demonstrated.
