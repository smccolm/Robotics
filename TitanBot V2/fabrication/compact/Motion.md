# Motion carrier on AF01 AV

Design review, 31 December 2026 · [Interactive stack and sensor traces](http://127.0.0.1:8790/#motion-sensors)

**Use the board marked AF01 AV.** Earlier AF01 boards have a different X53 pin order and no H23 mounting hole. Do not plug this carrier into an earlier deck. The former separate gyro and compass models did not establish a match between purchased boards, contacts and firmware. One [Pololu MinIMU-9 v6, #2862](https://www.pololu.com/product/2862) now replaces both. It uses four short tinned links and one screw through a common insulating support. X55 remains a set of test pads. Leave it empty.

![Simulated motion sensor stack and telemetry](../../renders/sensorAV.png)

## Fit on the bench

Work on the loose, unpowered deck before fitting the ESP32 or mounting the deck on the chassis. Check the [parts list](buy.csv) entries AV02 through AV05. All dimensions below are in millimetres.

1. Print one [AV01 spacer](AV01.stl) in the specified insulating resin. Check the cured height of 2.50 on a flat surface. Check that all four Ø1.52 passages and the Ø2.50 clearance hole are open. Reject a bowed, cracked or binding spacer.
2. Place the long leg over H23 and the crossbar over X53. Set AV02 component side up. The isolated mounting hole and the four in-line connections must align simultaneously. Use the [supplier drawing](https://www.pololu.com/file/0J1977/minimu-9-v6-gyro-accelerometer-and-compass-dimensions.pdf) to identify the underside labels. Check pin 1 against CL on the deck. Leave the fifth in-line hole VDD and the offset SA0 hole empty.
3. Dry fit four straight pieces of AV05 [Belden 8021 000100](https://www.digikey.com/en/products/detail/belden-inc/8021-000100/7006801), 22 AWG solid tinned copper, with trim allowance. They should slide freely through the carrier, spacer and deck. If a post binds, withdraw it and check board revision, pitch and print distortion. Never pull the stack into alignment with the screw.
4. Insert AV03 [M2 × 8 nylon screw](https://www.accu.co.uk/slotted-cheese-head-screws/427411-SFE-M2-8-N) from above. Hold AV04 [4 AF nylon nut](https://www.accu.co.uk/hexagon-nuts/422468-HPN-M2-N) below. Seat by hand with a fitting slot driver. Check flat seating and no board bow. No installation torque has been qualified.
5. Tack opposite ends of the row, check alignment, solder the remaining joints and inspect all eight fillets under magnification. Keep heat off the resin and nylon. Target finished link length 6.60, projecting about 0.74 at each end. Check continuity to the specified nets, adjacent shorts and isolation of unused holes from the deck. For removal, desolder the four links completely and support the loose carrier while releasing the nut.

| X53 | Module | Deck net | X | Y |
| --- | --- | --- | ---: | ---: |
| 1 | SCL | SCL | −30.63 | 29.50 |
| 2 | SDA | SDA | −33.17 | 29.50 |
| 3 | GND | GND | −35.71 | 29.50 |
| 4 | VIN | V33 | −38.25 | 29.50 |
| Open | VDD | No post | −40.79 | 29.50 |
| Open | SA0 | No post | −35.71 | 26.96 |

VIN receives 3.3 V. Leave the regulated VDD output open. SA0 uses the carrier pull-up. The [Pololu schematic](https://www.pololu.com/file/0J1976/minimu-9-v6-schematic.pdf) adds 10 kΩ on each VIN-side I²C line. With R6 and R7 at 3.3 kΩ, this gives 2.48 kΩ per line before other modules and the low-side translator are included. Measure the populated bus rise time, low level and current at the furthest device before relying on it.

## Geometry and evidence

[Pololu's supplier STEP](https://www.pololu.com/file/0J1978/minimu-9-v6-gyro-accelerometer-and-compass.step) is stored as [2862.step](../../vendor/pololu/2862.step). SHA-256 with LF endings is `9c1fcc8f9904387e8d0bb1263f9c29e5ce9db7b1b80da619739bd252c865edce`. The [model generator](../../imu_mount.py) separates the 1.016 board from 19 package envelopes and rotates the assembly −90° about Z. Pad metal, solder shape, colors, slot details and thread fits are modeled estimates. Check the actual hardware.

The [exported solid check](../../results/av-fit.json) found 1.42 clearance to the controller socket, 0.951 from screw head to nearest package and 1.765 from the modeled Ø3.8 driver to the controller. The nut tool envelope of Ø7 clears the battery guide by just 0.30. Assemble before installing the deck. Nominal screw protrusion is 1.284. The [link check](../../results/av-pins.csv) gives 0.188 radial play at the carrier and 0.205 at the deck. These are centered fits. Supplier hole location, board edge tolerance, drill variation, cure shrinkage, tool access and hand placement still matter.

## What the packets mean

The compact build checks both IDs before configuring their respective devices. The [poller](../../src/motion.h) reads [LSM6DSO](https://www.st.com/resource/en/datasheet/lsm6dso.pdf) at 0x6B, ID 0x6C, gyro 52 Hz and ±250°/s. Multiply Z counts by 0.00875 for °/s. Acceleration is disabled. [LIS3MDL](https://www.st.com/resource/en/datasheet/lis3mdl.pdf) at 0x1E, ID 0x3D, runs at 20 Hz and ±4 gauss. Divide X and Y counts by 68.42 for µT. Values use the carrier axes. The drive firmware uses these measurements for telemetry only. The separate [drive demo](Wheels.md#drive-demo) uses simulated AP03 samples to steer its virtual operator.

The 50 ms poll follows control and radio output. A configuration check must precede it by at most 25 ms. Each channel discards its first complete read at startup or after a failed transfer. Range, ready, overrun and expiry checks set the AP03 validity bits. Ignore invalid fields, including numeric zeros. The shared sensor timestamp denotes the poll, not the physical conversion instant. A device that loses configuration needs reinitialization.

[Eight simulated cases](../../results/av-sensors.json) exercise the compiled C++ code through simulated registers and the AP03 serializer. The [transaction log](../../results/av-i2c.csv) shows up to 207 ideal SCL cycles on a normal sample tick, 2.07 ms at 100 kHz. This excludes stretching, timeouts, other bus traffic, controller overhead and task jitter. A 60 µT in-range bias passes digital checks. Log stationary and rotating data with motors, radio and servos off and on, check orientation against known turns and scope the shared bus under load before using the data for navigation.

Run `python imu_fit.py`, `python imu_trials.py` and `python -m unittest test_imu` after rebuilding the compact deck. No sensor, printed part or complete robot was bench tested in this revision.
