# Econobot E2

[Studio](http://127.0.0.1:8791/) · [Assembly and remote setup](Build.md) · [Procurement](Research.md) · [Evidence and limits](Review.md)

![E2 installed](build/hero.png)

**Single-build prototype · 1 January 2027.** A side-loaded 5,000 mAh Li-ion power bank and a Wi-Fi camera replace the AA tray and passive divider. A socketed Pico WH runs the four encoder loops with its own radio off. The M5Stack camera hosts a local pilot page. The hardware has yet to be commissioned.

## What one build costs

Estimated installed mass is **650.81 g**. The installed CAD spans 154.05 × 183.94 × 126 mm including wheel hardware. Values below use Canadian dollars, individual-unit pricing and grams. Each row includes the previous rows in the final two columns.

| Subassembly | Goods | Landed share | Mass | Running cost | Running mass |
|---|---:|---:|---:|---:|---:|
| Frame | 6.70 | 29.12 | 109.36 | 29.12 | 109.36 |
| Four wheel and motor stations | 262.09 | 496.81 | 361.59 | 525.93 | 470.95 |
| Bank, charger, plug and gate | 87.25 | 130.08 | 111.01 | 656.01 | 581.95 |
| Drive controller | 39.48 | 78.75 | 35.40 | 734.76 | 617.35 |
| Video and radio | 29.40 | 48.43 | 17.41 | 783.19 | 634.76 |
| Wiring and protection | 55.72 | 93.09 | 16.05 | 876.28 | 650.81 |
| Crimper and USB lead | 17.90 | 49.41 | 0.00 | 925.69 | 650.81 |

**C$925.69** at the consumed Alpha Black rate. The [orders](build/orders.csv) total C$498.54 in goods, C$184 shipping, C$136 reserves, C$7.97 currency charges and C$99.18 in modeled BC tax. The printer is excluded. The charger, build tools and spare purchases are in the cost only. Rounding is per display.

**C$973.54** with a full litre of Alpha Black. There is C$26.46 of margin in that case. This is a planning budget. Eight SKUs have availability indications without confirmed counts. Prices, exchange, stock, import, tool access and delivery to Fort St John require confirmation. Hold the complete order pending the dock and power checks in [Build](Build.md). The [interactive ledger](http://127.0.0.1:8791/#ledger) can stress the exchange rate and extra charges.

## Try it

Run from this directory in the Robotics checkout using the existing simulation environment.

```powershell
& '..\TitanBot V2\.venv\Scripts\python.exe' studio.py --port 8791
```

Open [127.0.0.1:8791](http://127.0.0.1:8791/). The server only listens on loopback. The included assets need no Blender installation for playback. The browser modules come from the repository's Simulation dependency on Three.js 0.180.0. For a fresh clone, install the locked dependencies in [Simulation](../Simulation/) first.

| Studio view | What it does |
|---|---|
| [Studio](http://127.0.0.1:8791/#studio) | Eleven installed and isolated views. Open a 2400 × 1600 still to zoom. |
| [Inspect](http://127.0.0.1:8791/#inspect) | Orbit, section, switch to the reinforced mount and download the four [print designs](cad/). |
| [Service](http://127.0.0.1:8791/#service) | Choose Battery swap. Swing the gate clear, separate USB-C and slide the pack out. Installation reverses the motion. |
| [Drive](http://127.0.0.1:8791/#drive) | Use Course, Follow or Camera POV. W A S D translate, Q E turn and Space stops. The hardware remote opens separately after the device is commissioned. |
| [Harness](http://127.0.0.1:8791/#harness) | Follow any of the [30 wire routes](build/harness.csv). Toggle insulation to see the diode, series resistors and fuse. |
| [Electronics](http://127.0.0.1:8791/#electronics) | Inspect the camera, controller, sockets and [interface audit](build/circuits.json). |
| [Build ledger](http://127.0.0.1:8791/#ledger) | Inspect [orders](build/orders.csv), weights and [eight trials](build/trials.json). |

## Continuous operation

The simulation budgets 18 Wh nominal with 79% usable after conversion and reserve. It assumes 0.64 W control power and 1.45 W camera power with 3.2 W bursts. Forward and strafe at 0.19 m/s project **272 and 271 minutes** respectively. The 30 s drive course includes a full turn and projects 309 minutes. The measured quantity is simulated 5 V port energy. The charge indicator is an energy estimate. The controller does not read the bank’s state of charge. The trial cannot establish actual runtime, USB power retention at idle, wireless range or motor temperature limits.

See the [mechanical and electrical review](Review.md) for load assumptions, remaining limits and source links.
