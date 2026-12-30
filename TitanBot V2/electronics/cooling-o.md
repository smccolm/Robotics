# O drive cooling and loss of feedback

**30 December 2026 · Simulation only · Hold powered release**

A fan can spin at full speed against an obstructed duct. A working temperature sensor can be too far from the heat source. Both effects matter here. The B18 breakout is approximately 30 mm from each driver board center. There is no measured relationship between its temperature and the hottest package. The 67 °C screen is a design target for modeled hot spots. It cannot establish semiconductor junction safety.

## Controller

The [firmware](../src/main.cpp) and [native rig](../native.cpp) share [pulse and conversion checks](../src/cooling.h) and [the stop and rearm rules](../src/control.h). They apply to the metered O profile with transition mode 10. Earlier controls remain available for comparison. The [lab](http://127.0.0.1:8790/) defaults to a spinning blower with 500 ms of startup history. The fault experiment also starts it from rest.

* B20 is the [CBM-5015BF-045-348-20](https://www.digikey.com/en/products/detail/same-sky-formerly-cui-devices/CBM-5015BF-045-348-20/19524664). The [blower drawing](https://www.sameskydevices.com/product/resource/cbm-50bf.pdf#page=6) and [existing installation](../fabrication/ACM-01.md) give the tach interface. Verify two falling edges per turn at 4,500 rpm and the R8 pull-up at GPIO21. Require two successive windows of at least 200 ms each in the range 110–190 Hz. A gap over 30 ms or an implausible edge count clears the speed qualification. Inspect edge timing under real interrupt and I²C traffic.
* B18 is a [SparkFun SEN-13314](https://www.sparkfun.com/sparkfun-digital-temperature-sensor-breakout-tmp102.html) at 0x49. The [TI TMP102 data sheet, revision I, sections 6.4.3–4 and 6.5.3](https://www.ti.com/lit/ds/symlink/tmp102.pdf#page=15) describes shutdown and single conversions. Configure 0x6180, request 0xE180 every 100 ms, require the busy state, then read completion at 20–50 ms. Ignore the changing AL bit. Require normal 12-bit format, a physically plausible word and age at most 150 ms from request. A repeated temperature can be valid. A device reporting fresh status with a stuck temperature value remains a possible failure.
* Estimate hot spot temperature as `reading + max(0, reading − baseline)`. The baseline starts at 36 °C and tracks the lowest valid sample. It persists through STOP and rearming. Power cycling loses this history. Admission at ARM and each 60 s boundary requires an estimate at or below 58.5 °C. Cut off at an estimate of 61 °C or raw reading of 65 °C. This provisional doubling assumes a cold start and roughly half the hot spot rise reaching the probe. Lag and bias can consume the remaining reserve.
* Trips 11, 12 and 13 identify tach, probe and rise faults. Trip 9 includes the raw temperature cutoff and refused hot 60 s block. The drive drops its outputs, ends braking and requires a new neutral ARM after recovery. [Telemetry](../capture.py) retains `cool_req`, `rpm`, `cool_ok`, `temp_ok` and `rise_C`. The last field is the absolute estimated temperature. Older logs lack these fields.

## Fault replay

Run `python cooling_watch.py` for the [1,080 combinations](../results/cooling-faults.csv) and [event traces](../results/cooling-events.csv). Each of nine conditions uses three speeds, 20 onset offsets and two edge phases with variable tick spacing and wrapped time. Maximum delay from the first affected sample was 32 ms for interrupted tach feedback, 352 ms for coasting after loss of fan power, 500 ms for low speed, 121 ms for extra edges, 95 ms for stuck conversion, 75 ms for failed probe communication and 117 ms for a hot sample. The slowest initial qualification took 888 ms. These are simulated observations, excluding actuator delay. The short inlet case is a negative control with normal pulses and fixed temperature.

In the [separate thermal replay](../results/cooling-obstruction.csv), the rotor runs at 4,500 rpm. The blocked case retains 12% open inlet area. The common model uses 36 °C ambient, 9 J/K, 4.5% airflow effectiveness, an 8 s probe time constant and −1 °C bias. A fixed external heat load represents 1.38 A on the 3.3 V motor converter at 85% efficiency, 0.12 A servo, 0.90 A logic and a bridge term of 0.39 times motor current squared. This isolates the cutoff from the motion waveform.

| Inlet | Fraction of hot spot rise sensed | Rule | Stop | Hot spot | Probe |
|---|---:|---|---:|---:|---:|
| Blocked | 50% | Earlier | 480 s | 84.3 °C | 59.1 °C |
| Blocked | 50% | O rise | 120 s | 60.9 °C | 46.8 °C |
| Blocked | 25% | O rise | 480 s | **84.3 °C** | 47.0 °C |
| Blocked | 100% | O rise | 60 s | 50.4 °C | 47.7 °C |
| Clear | 100% | O rise | 68.12 s | 50.3 °C | 48.0 °C |

The 50% case stops at the second block boundary. The 25% case exceeds the screen. A clear inlet and fully responsive probe can also stop a cool drive. Changing one threshold cannot resolve unknown placement. The original twenty-block pauses in [the system report](../fabrication/integrated/README.md) use the earlier schedule.

The [P alternative](thermal/README.md) puts one probe on each of the five modeled heat sources and tests loss of contact separately from broken wiring.

## Driver bond comparison

Run `python integrated_bom.py` and `python deck_heat.py`. The [D021 drawing](../fabrication/integrated/make.csv) retains two 14 × 7 × 1 mm footprints. B75 is a prototype coupon candidate, [MG Chemicals 8349TFM-45ML at DigiKey](https://www.digikey.com/en/products/detail/mg-chemicals/8349TFM-45ML/25557549). Its [September 2025 data sheet](https://mgchemicals.com/downloads/tds/tds-8349TFM.pdf#page=2) lists 0.9 W/(m·K) at 25 °C and 80 °C glass transition. The [8329TCM alternative](https://mgchemicals.com/downloads/tds/tds-8329tcm-2parts.pdf#page=2) offers higher conductivity but lower glass transition. Glass transition alone cannot establish service life.

The [model](../deck_heat.py) uses two 1.5 J/K driver board nodes and the shared D002 aluminum deck. The drawn volume and approximate [6061 properties](https://online.kaiseraluminum.com/depot/PublicProductInformation/Document/1025/Kaiser_Aluminum_6061_Rod_and_Bar.pdf#page=2) of 2,700 kg/m³ and 896 J/(kg·K) give 158.17 J/K. Assumptions include 90% filled area, 12 K/W extra board and contact resistance, 0.12 W/K deck cooling, 0.50 W parasitic heat and a 70/30 bridge split. The rear converter node retains 9 J/K and forced air. The board and deck solution uses a matrix exponential for each constant load interval. The test repeats the 60 s schedule twenty times without rest. It is a separate thermal comparison with a one-second admission screen, independent of the controller replay above.

In [640 shared cases per configuration](../results/o-bond.csv), changing the bond conductivity from an assumed 0.20 to 0.90 W/(m·K) reduces the peak modeled board temperature from 78.0 to 55.6 °C. The peak across all nodes is 58.6 °C with the candidate bond. With worse board and deck heat transfer only 327/640 remain within 67 °C. Combined stresses leave 309/640. Under nominal heat transfer with +1 °C bias and 8 s lag, 636/640 meet the uninterrupted screen at half response and **0/640** at full response. [Per-second histories](../results/o-bond-trace.csv) share the highest ambient case. None of these fractions measures field reliability.

Verify the footprint, dielectric separation, bond thickness, voids, thermal cycling and access to the [Pololu 2130 underside sense links](https://www.pololu.com/product/2130) on coupons. Reject any conductive contact to the deck. Inspect both driver packages and the three converters independently. The [DRV8833 internal shutdown](https://www.ti.com/lit/ds/symlink/drv8833.pdf) cannot validate external board temperatures. Follow the [fixture protocol](../bench/README.md#o-thermal-measurements) before considering any release. If the location cannot bound both drivers and converters, use dedicated local sensing and repeat the comparison.
