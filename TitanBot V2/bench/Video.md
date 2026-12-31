# B14 forward video

30 December 2026 · AO · Compiled and simulated · No board flashed or measured

The radio results on this page use the earlier AL controller schedule. See the [AP comparison](CompactRadio.md) for the current compact firmware with the same camera.

[Open the lab](http://127.0.0.1:8790/#pan) · [Camera installation](../fabrication/compact/Camera.md) · [Board firmware](../src/b14/main.cpp) · [Viewer](../web/b14.html) · [Build record](../results/firmware-camera.json)

![The actual viewer running with synthetic frames in the lab](../renders/videoAO.png)

## Try the receiver without hardware

Choose **Camera → Video link**. Sweep the pan, change jaw position and compare the link settings. A late or missing image clears the display. Switching to **Short link** resumes delivery. Pause stops polling. Rotate corrects an inverted installation on the local screen. These actions cannot operate motors.

The lab embeds exactly the HTML stored in the firmware. It encodes pixels from the simulated lens on demand and injects delay or signal loss. Browser policy disables network fetches in this embedded view. Real B14 serves the same page directly at its AP address. It obtains JPEGs from the sensor. The lab image is synthetic even if there is a physical camera nearby.

## Hardware arrangement

| Connection | Purpose |
| --- | --- |
| S3, channel 6, 192.168.4.1 | Existing single-station control AP. Keep the control computer on this network. No change to motion packets or watchdogs. |
| B14, channel 1, 192.168.9.1 | Dedicated single-station video AP. Use a second screen such as a phone. Stay connected even if the phone reports no internet service. |
| CAM.1 → B14.8 | 5 V at the lower power pad using the [board datum and wire schedule](../fabrication/compact/Camera.md). |
| CAM.2 → B14.7 | Return at the adjacent GND pad above 5 V. Keep the selectable VCC pin free. |

The camera is [TinyTronics 002132](https://www.tinytronics.nl/en/development-boards/microcontroller-boards/with-wi-fi/esp32-cam-wifi-and-bluetooth-board-with-ov2640-camera). Verify the received variant against the [AI-Thinker pin map](https://github.com/espressif/arduino-esp32/blob/2.0.17/libraries/ESP32/examples/Camera/CameraWebServer/camera_pins.h) and [PlatformIO board](https://docs.platformio.org/en/latest/boards/espressif32/esp32cam.html). This firmware expects a classic ESP32 with 4 MB flash, working PSRAM and an OV2640. The motor controller uses a different ESP32-S3. There is no added robot-side wire, machining or camera interface board.

### Program on the bench before installing

1. Keep the robot pack disconnected. Inspect the unpowered bare camera, flex seating and polarity. Use an independent regulated, current-limited 5 V bench supply. Watch voltage directly across B14's 5 V and GND lands. Keep CAM unplugged from the deck during this test.
2. A service cable option is [Adafruit 954](https://www.adafruit.com/product/954) with 3.3 V logic. On a headerless board use temporary service leads. Connect black to GND, green TX to U0R and white RX to U0T. Insulate the unused red supply lead. Use a common return. Never put 5 V logic on the UART.
3. Build with `python project.py camera` from the configured V2 directory. This rebuilds the B14 binary, checks the embedded viewer, reruns the load and radio studies and tests the result. It performs no upload. The existing `compact_3v3` binary remains the drive firmware. Keep the two targets separate.
4. For a physical trial, use the [ESP32 serial boot procedure](https://docs.espressif.com/projects/esptool/en/latest/esp32/advanced-topics/boot-mode-selection.html). With the board isolated, hold IO0 low through reset to enter the loader. Select the actual camera serial port. For example, in PowerShell with the V2 environment activated, use the commands below after replacing COM7. Manual reset may be necessary with a three-wire console.
5. Disconnect the IO0 strap for normal operation and reset. IO0 supplies the camera clock. Open the serial console at 115200. Expect a TitanCam suffix and a unique WPA2 key. The board stores its key in NVS so battery swaps do not require removal. The console prints it on every startup. Treat the port and logs as private. Erasing the camera's NVS will discard its key.
6. Connect a separate phone to TitanCam and visit `http://192.168.9.1/`. Keep this isolated network local. The image transport is plain HTTP within the AP. There is no cloud connection, video storage, routing to the control AP or motor command endpoint. Retain line of sight and the independent cutoff. Loss of video does not stop the drive controller.
7. With the board powered down, remove all temporary leads and inspect the pads before [fitting AM01](../fabrication/compact/Camera.md). Seat the hub screw first. Keep the two routed power leads and their strain relief. Repeat the pan and voltage checks after installation.

```powershell
$env:PLATFORMIO_CORE_DIR = Join-Path (Get-Location) ".tools/pio"
python -m platformio run -e camera_b14 -t upload --upload-port COM7
python -m platformio device monitor -p COM7 -b 115200
```

## How frames are kept fresh

The [Espressif camera driver](https://github.com/espressif/esp32-camera) runs at 320 × 240, 20 MHz XCLK, JPEG, two PSRAM buffers and latest-frame acquisition. The flash LED stays off. An initialization error, missing PSRAM or mismatched sensor stops startup. The firmware requests a 20 MHz Wi-Fi channel and 8.5 dBm maximum transmit power using the [ESP32 Wi-Fi API](https://docs.espressif.com/projects/esp-idf/en/stable/esp32/api-reference/network/esp_wifi.html). Neither setting establishes the actual radiated power or isolation between the two radios.

- The board serves only the viewer and `GET /frame.jpg`. A request less than 105 ms after the preceding admitted request gets a rate-limit response. The [capture gate](../src/b14/frame.h) checks both JPEG markers, dimensions, byte count and the driver's microseconds-since-boot timestamp. Missing, future, repeated and over-150 ms captures are discarded. Buffers are returned on success and failure.
- A frame over 4,608 bytes is discarded. On oversize the OV2640 quality setting moves up two steps toward greater compression, from 24 to at most 50. Sixteen consecutive frames under 3,000 bytes recover one step of detail. High noise or detail can still leave the operator without a picture. The board will not substitute a previous image.
- The viewer allows one request at a time. The next starts after at least 125 ms or four times the last request and decode duration, whichever is longer. Timing starts before the request. Reported capture age plus this full duration is conservative because it can count capture time twice. It excludes sensor exposure before the driver's timestamp, browser stalls and panel latency. The viewer checks age every 25 ms and blanks at a calculated 300 ms. This is a software threshold, with no hard real-time guarantee. Check actual glass-to-glass delay on hardware.
- The client checks the boot identifier, sequence of capture times, reported age, byte count, decode and dimensions. It discards late completions across pause, backgrounding and resets. An isolated browser test rejected repeats, stale timestamps, delayed transfers, malformed images, excess bytes, missing timing and HTTP 503, then recovered. It used loopback HTTP and real browser decoding. It did not exercise ESP32 radio silicon.

## Electrical and radio results

The [module specification](https://d229kd5ey79jzj.cloudfront.net/1205/ESP32-CAM%20Product%20Specification.pdf) lists 180 mA at 5 V with the flash off and 310 mA at full light. Neither figure establishes peak demand for this firmware. The reference deck load assigns 28% of 1.54 A to B14. The [independent load sweep](../results/ao-power.csv) holds the remaining 1.1088 A fixed. It applies camera current across the actual CAM terminals and includes the corresponding change in converter input power. It repeats the adverse AG contact, foil and source case across nine load levels, four pack voltages and nine regulator combinations. Each row takes the extremes over four servo load splits.

At 11.2–12.6 V open circuit, the 500 mA case gave at least 4.854 V at B14 and up to 3.76 A at the pack. The 650 mA case gave at least 4.839 V. All 27 combinations at each of those loads cleared the DC screen. At a hypothetical 1.4 A, nine combinations tripped. At 2 A the modeled camera supply reached 4.705 V. The low 10.8 V cases remain in the file. This is a static calculation. Scope boot, radio bursts and regulator heating before accepting any physical unit.

The [browser sample](../results/ao-frames.csv) uses 13 headings at three jaw positions. In these synthetic scenes the browser's 0.84 JPEG quality produced 9,348–11,239 bytes and 0.32 produced 3,475–4,519 bytes. Downsampling to 160 × 120 at 0.75 yielded 2,723–3,476 bytes. Retaining 320 × 240 preserves the pixel grid. During a separate simulated 50 g carry, the decoded 0.32 image was 4,223 bytes. Its lower half contained 7,776 matching token pixels and more than 3,800 matching pixels for each finger. Color masks verify that these features survive compression. They do not measure an operator's recognition accuracy. Browser quality values have no direct conversion to OV2640 settings.

The [paired radio study](../results/ao-radio.csv) uses 320 seeds, two distances and 25 modes per distance including video off. The [radio summary](../results/ao-radio.json) records all outcomes. It uses the actual native command receiver and Python pilot from the [two-way feedback study](Feedback.md). Each attempt starts from idle and permits a single arm request. A held run maintains control for ten seconds after operator acknowledgment. An unacknowledged arm, pilot stop or timeout counts as failure.

The [model](../video_study.py) estimates each transfer from payload goodput plus 750 bytes and 4–12 ms turnaround. It applies the listed extra dB loss during overlapping video transmissions at both control receivers. The penalties are sensitivity assumptions. Their values cannot be inferred from the selected channels alone. Traffic outside those intervals, retransmission patterns, beacons on the camera AP, interfering neighbors and the user's position need measurements. A simulated demand schedule covers 12 seconds even when a controller stops earlier.

| 5 m assumption | Unpaced large JPEG | Backoff alone | 1,100-byte pieces every 14 ms | Smaller JPEG with backoff |
| --- | ---: | ---: | ---: | ---: |
| 2 Mbps, 18 dB overlap | 301 | 311 | 170 | 315 |
| 1 Mbps, 18 dB overlap | 2 | 47 | 2 | 315 |

Splitting one image into short writes can repeatedly disrupt feedback, depending on phase. The selected viewer sends one complete image per request with backoff. The dense scene test uses a 24 KiB raw frame and the maximum 4,608-byte accepted size for capped traffic. If compression fails, the real viewer will show no image. This study measures control retention only. A held result cannot establish simultaneous delivery of usable video.

### Fresh seeds with 0–7 ms additional scheduling jitter

[10,400 further attempts](../results/ao-holdout.csv) cover 400 fresh seeds for each condition and distance. The two columns at each distance compare the selected 125 ms minimum request period with a 180 ms alternative. The baseline has video off.

| Goodput and assumed loss on overlap | 5 m, 125 | 5 m, 180 | 8 m, 125 | 8 m, 180 |
| --- | ---: | ---: | ---: | ---: |
| Video off | 400 | — | 393 | — |
| 12 Mbps, 6 dB | 400 | 400 | 390 | 391 |
| 6 Mbps, 18 dB | 398 | 399 | 375 | 381 |
| 6 Mbps, 18 dB, dense | 397 | 400 | 366 | 382 |
| 2 Mbps, 18 dB | 396 | 396 | 339 | 359 |
| 1 Mbps, 18 dB | 394 | 390 | 322 | 314 |
| 2 Mbps, 30 dB | 393 | 393 | 331 | 348 |

The slower alternative improves several 8 m cases and still falls short of 90% on the weak link. The selected period allows more frequent updates and a similar worst-case result at 5 m. Treat 5 m as a **bench test distance**, with no qualified range yet. No physical success probability follows from these counts.

## Verification and bench measurements

Use the existing [bench procedure](README.md) with a restrained robot and accessible independent cutoff. First confirm orientation, near and far focus and pan travel with the actuator supply isolated. Then repeat loaded tests with a clear area and an observer. Compare camera power off, AP idle and streaming at the same positions. Observe both radios while testing pause, reconnect, an interrupted camera supply and controller link loss. Log sensor lot, voltage at the header, trace and telemetry times, receiver distance, heading, obstructions, payload bytes, frame gaps and motor stops. Record an external clock and the screen together to assess end-to-end age. Reject stale pictures, resets, poor visibility, control gaps and unexpected motion. The camera can remain powered when actuator power is cut.

Use `python -m unittest -v test_video` for the local checks. With the lab running, Node, Playwright and Chromium available, run `node bench/video.cjs` and `node bench/camera.cjs`. The latter arms and drives the local simulator only. Set CHROME_PATH if needed and TITAN_PORT for an alternate loopback port. To repeat the browser workload on a new renderer, use `node bench/video.cjs --record` followed by `python project.py camera`. Keep the recorded browser and actual module measurements separate. No hardware capture is part of this release.
