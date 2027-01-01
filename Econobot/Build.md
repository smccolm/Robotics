# E2 assembly and commissioning

[Budget](README.md) · [Sources](Research.md) · [Service view](http://127.0.0.1:8791/#service) · [Test record](Review.md)

## Make a fit sample first

All CAD is in mm. +X is forward, +Y is left, +Z is up. The floor is Z0. One nominal wheel centre is (53, 73.75, 24). Mirror its position left/right and front/rear. The roller axes form an X when seen from above. Keep the purchased wheels assembled.

| Print | Quantity | Envelope mm | Total net g | Function |
|---|---:|---|---:|---|
| E01 [STEP](cad/E01.step) · [STL](cad/E01.stl) | 1 | 139.62 × 109.56 × 89 | 109.36 | Motor pockets, camera guide, bank rails and plug saddle |
| E02 [STEP](cad/E02.step) · [STL](cad/E02.stl) | 1 | 33.4 × 7.4 × 4.6 | 1.26 | Swing gate |
| E03 [STEP](cad/E03.step) · [STL](cad/E03.stl) | 4 | 28 × 17.6 × 6.3 | 13.45 | Counterbored motor bridge |
| E04 [STEP](cad/E04.step) · [STL](cad/E04.stl) | 4 | Ø12 × 2.4 | 1.14 | Wheel retainer thrust ring |

The STEP files preserve installed coordinates where possible. Rest the chosen face on the build plane in the slicer. Keep support marks away from the motor seats, hole lands, thrust faces and nut traps. Leave the open channels and side windows accessible for cleaning and inspection. Confirm build height and footprint after tilt and supports. Check a cured clamp, nut pocket and ring for fit before committing to a whole chassis. No resin thread carries the clamping load. Printed material under a screw can still crack or creep.

The 5329 mount coordinates are (−28.25, −3.25), (28.25, −3.25) and (28.25, 21.75) with support faces at Z64. The bought board's 3.3 mm holes leave very little positional freedom. Check them against the actual PCB before printing the complete E01. The maker drawing gives ±0.8 mm overall tolerance. Verify the 3 mm shaft flat and coupling position before fitting all four stations.

## Assembly order

1. Measure the actual A1653 and the USB plug before printing. Case datum is X ±18.4, Y −46 to +31 and Z10 to 35. Port is provisionally centred at X0, Y31, Z22.5. The plug nose ends at Y24.2, with an estimated 13.6 × 20.44 × 7.84 mm overmould behind it. Check socket offset, overmould and the free insertion stroke against [the CAD](module.py). Adjust the saddle and fixed plug together before printing if these dimensions differ. The bank must land against both shoulders without loading the plug. Check the 0.2 mm gate allowance after cure. Dry-fit the three pillar nuts, gate nut and eight motor nuts. All are M3.
2. Fit each Pololu motor between the rails with the SH outlet inboard. Lay the E03 across the can and fit two M3 × 18. Check the encoder board clears both rails. Retain the can without deforming it. Test axial and lateral retention on one station first.
3. Set each coupling screw against the shaft flat with the small end inboard. Align the wheel's inner hex to the 18076, seat the outer E04 and fit the M4 × 10 retainer. The model assumes 6.6 mm thread engagement in a 12 mm tap. Confirm the washer bears on a solid face, the hub seats fully, the screw does not bottom and the rollers turn freely. Check all four wheel hands before powering.
4. With power disconnected, fit the selected breakout pins to the 5329 underside. Each pair exits through its own housing. Feed power pairs through their guides before stripping. Place the far pair above the near pair. The Pico plugs in with its USB connector toward VIN. Bolt the board to the three pillars with M3 × 10 screws. Follow [this wire schedule](build/harness.csv), which gives installed centreline lengths. Allow for splice overlap, trimming and crimp depth.
5. Attach the Grove pigtail, slide the TimerCamera-X down the front guides with its lens forward and tuck the connector between the two legs. Secure around the upright backs at Z91.4 with a PLT2M-C0. Keep the camera USB access, lens and microphone clear. Cut the band for replacement. Use a second band through the printed saddle at Y44 to capture the power plug. Leave the metal tongue free. Neither tie should squeeze a battery.
6. Install E02 with one M3 × 10 screw and captive nut. Adjust for a smooth swing with friction. Confirm it stays closed during handling. The gate has no spring detent. Check for loosening before driving.
7. To change packs, stop, switch off at SW1 and support the chassis. Swing E02 outward 90°. Push at the exposed underside to disengage the USB-C connection, then slide the bank out between the right wheels. The plug and both supply leads remain in the robot. Charge the removed bank using the A2637 and the included USB-C lead. Keep the bank's built-in plug folded. Install with the USB-C socket toward the dock. Align by hand, seat against the stops, close the gate and verify that the bank cannot shift. Stop if engagement requires force. Never use the gate to force a connector home.

## Electrical interfaces

| Station | 5329 channel | A / B physical pads | A / B GPIO |
|---|---|---|---|
| Front left | M4 | 16 / 17 | 12 / 13 |
| Front right | M3 | 14 / 15 | 10 / 11 |
| Rear left | M1 | 1 / 2 | 0 / 1 |
| Rear right | M2 | 4 / 5 | 2 / 3 |

- The [motor connector](https://www.pololu.com/product/5138) order is 1 ground, 2 B, 3 A, 4 encoder Vcc, 5 M2 and 6 M1. Use one M20 pair per A/B pair, two pairs for all four 3V3 contacts, two for all four returns, one pair for UART and one for S1 V/G. Mark the unkeyed plugs. Pull-test spare crimps with the SN-28B before making the harness. Confirm conductor grip and insulation support.
- Only the fixed **5 V** [5968 lead](https://www.adafruit.com/product/5968) is specified. Confirm polarity, 5 V output and PD negotiation on the intact cable. Retain the USB-C end and its electronics. Verify that the controller is in the retained end before shortening the lead. Leave the battery sealed. Fit F1 inline on positive before VIN. Individually insulate and support splices. Test again before mating VIN. Verify under load and at idle. Reject any combination that negotiates above 5 V or shuts off unexpectedly.
- The [Kitronik board](https://resources.kitronik.co.uk/pdf/5329-Pico-robotics-board-datasheet.pdf) allows 3–10.8 V and recommends 6–10.8 V. This 5 V design needs a brownout test. Keep Pico wireless disabled. Verify switched S1 V with a meter. Red runs from S1 V through D1 with the stripe toward the camera. Black returns to S1 G. The camera has an internal battery and a bidirectional 5 V port. Verify reverse leakage, power sequencing and the voltage at the camera under streaming load. Check for resets or sustained discharge of the camera cell. Disconnect HY before using either programming USB port.
- On the [camera](https://docs.m5stack.com/en/unit/TimerCamera-X), yellow G4 is RX from GP4 via 4.7 kΩ R1, white G13 is TX to GP5 via 4.7 kΩ R2. Verify 3.3 V levels and confirm no unpowered rail is lifted by the link. The two resistors limit signal current and do not give galvanic isolation. There is no pack divider. The regulated output cannot report the remaining charge.

## Remote operation

1. With the Grove lead disconnected, connect the camera by USB. Run `platformio run -e timer` from Econobot. Flash the [camera project](platformio.ini) with `platformio run -e timer -t upload` only to the identified camera. Read the generated access point password via its USB serial monitor at 115200 baud. Keep the password private. No password is embedded in the source.
2. Load [commission.py](firmware/commission.py), [pinmap.py](firmware/pinmap.py), [receiver.py](firmware/receiver.py), [control.py](firmware/control.py) and [remote.py](firmware/remote.py) onto a Pico WH running MicroPython. Leave motor outputs disconnected initially. Run `import commission; commission.observe()` over the REPL and verify the 0x6C address and each encoder by hand. Never power the robot from two sources while testing.
3. After verifying polarity and encoder signs, run remote.py as main.py on the Pico. Test one motor at a time with wheels raised. Check the provisional MOTOR and ENCODER signs in remote.py against actual rotation. Confirm that straight, strafe and pivot agree with the studio. Test stop, signal loss and the physical switch before floor use.
4. Connect to **Econobot-E2** and browse to [192.168.4.1](http://192.168.4.1/). One station can join. Hold W A S D to translate or Q E to rotate. Release or press Space to stop. Touch controls use the same requests. The camera serves QVGA JPEG frames locally. The pilot page requires a fresh frame and Pico reply. The [studio drive](http://127.0.0.1:8791/#drive) is a separate simulation.
5. The camera stops requesting motion after 220 ms without a command. The Pico requires neutral at startup and stops on a 250 ms receive timeout, malformed input, loop overrun, reverse feedback or sustained missing encoder motion. A processor watchdog is included. A failed controller or stuck I²C bus can leave the external PWM chip driving. Keep the physical switch within reach. The hardware has no independent safety-rated drive cutoff.

## Regeneration

The optional [browser test](browser.cjs) runs with Node.js, Playwright and Chrome. Set CHROME_PATH to the local Chrome executable or use Playwright's installed Chromium. With the server running, execute `node browser.cjs` from this directory. It checks the eleven image sizes, section controls, immediate installation playback, battery swap, four live wheel rows, manual drive and stop, endpoint selection, both ledger totals and a mobile viewport. Captures go in the ignored cache.

The [release manifest](build/release.json) hashes the browser, simulator, numeric results, drawings, images and source. The model ties its mesh to the CAD, prices and construction scripts. Blender records the source scene hash. The server checks the sealed files before startup, refuses changed inputs during a run and disables browser caching. The 3D viewer checks the mesh hash. Restart after rebuilding. Do not copy a still or mesh independently between versions.

From this folder, use the existing Python environment or install [the dependencies](requirements.txt) in a separate environment. The first geometry build needs three STEP archives and one camera STL in the ignored cache. The downloader verifies archive hashes before reading the fixed STEP members. Blender 5.3.1 with Cycles generated the supplied images.

```powershell
$python = '..\TitanBot V2\.venv\Scripts\python.exe'
$env:OPENBLAS_NUM_THREADS = '1'
$env:OMP_NUM_THREADS = '1'
& $python fetch_cad.py
& $python mechanical.py
& $python model.py
& $python clearance.py
& $python simulation.py
& $python release.py --normals
& 'C:\Program Files\Blender Foundation\Blender 5.3\blender.exe' --background --factory-startup --python-exit-code 1 --python render.py -- final
& $python verify.py
& $python test_link.py
& $python -m platformio run -e timer
& $python release.py
& $python studio.py --port 8791
```

Stop on a failed step. If a supplier archive changes, review its geometry and refresh its cached tessellation before using it. Use [the studio](http://127.0.0.1:8791/) to inspect the installed views, separate both service operations, rotate the section plane view, trace an individual lead and test manual and automatic driving.
