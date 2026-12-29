# TitanBot exhibition

Explore the moving TitanBot from its Mecanum rollers up to the roof compass. Visitors can take the tour, move the camera and inspect recent readings. The exhibit is read-only, so a presenter can keep driving through the [operator console](../Network%20and%20Telemetry/README.md) during a demonstration.

## Set up the display

From the repository root, run

```sh
python Exhibition/start.py
```

The launcher opens [the exhibition](http://127.0.0.1:8780/) on this computer. It attaches to the [simulation](../Simulation/README.md) on port 8765 if one is running. Otherwise it starts the demo. The operator console can stay closed. **Ctrl+C** stops the exhibit and any simulator it started. An existing simulator stays running.

Use 64-bit Python 3.12, Node.js with npm and a browser with WebGL 2 for the 3D views. First setup needs internet access to install dependencies, prepare the CAD and download the two [pinned fonts](package-lock.json). Run `python Exhibition/start.py --setup-only` before going offline. After setup, the display serves its scripts, model and fonts locally. If the 3D scene cannot load, the exhibit falls back to a live 2D arena map.

For an unattended display, run `python Exhibition/start.py --kiosk` or open [kiosk mode](http://127.0.0.1:8780/?kiosk=1) on the running exhibit. Choose **Full screen** in the header. The four stops loop automatically. After 45 seconds without input, the exhibit returns to the tour if a visitor has paused it or explored another view.

| Option | Purpose |
| --- | --- |
| `--attach-only` | Wait for an independently managed simulator, including when it starts later. |
| `--sim-port 8766` | Select another local TitanBot instance. |
| `--port 8781` | Change the display port. |
| `--no-browser` | Start the service without opening a tab. |

## Explore the exhibit

- **Showcase · 1** — Drag to orbit and scroll or pinch to zoom. Choose a component marker or **Start tour** to see the drive, control deck, front sonar and navigation system. Each stop pairs a live measurement with a view of the corresponding parts. Use the arrow keys to move between stops and Escape to leave. Try the cutaway and exploded views.
- **Arena · 2** — Switch between the wide, overhead and follow cameras. Compare the planned course with the trail of actual simulated motion. Turn on the sonar beam to see where the nearest return comes from.
- **Telemetry · 3** — Choose speed, heading, sonar range or battery charge. Select 10, 30 or 60 seconds. Click the plot or choose **Hold readings**, then scrub through that interval and compare the four signed wheel speeds. **Return live** catches up. Holding the chart affects only this tab.

For a short demonstration, ask visitors to watch the wheel directions as the robot strafes, then find the same movement in the telemetry. The showcase keeps TitanBot centered and facing a fixed direction for inspection. The arena shows its position and heading in the simulation. The exploded spacing is illustrative. All values come from the model and share its [physics and sensor assumptions](../Simulation/README.md).

## Live data and checks

[host.py](host.py) binds to loopback. It serves a fixed list of assets and a same-origin WebSocket at `/live`. The [shared sampler](../Network%20and%20Telemetry/bridge.py) reads the simulator configuration and polls state at up to 25 Hz for all connected exhibit tabs. No drive or reset route is exposed. Sending application data to the socket closes that connection. The display marks lost signals, holds the last sample and reconnects automatically. Each tab builds its own recent history in simulation time from connection onward.

After setup, run the integration tests from the repository root in PowerShell.

```powershell
& "Network and Telemetry/.venv/Scripts/python.exe" -m unittest discover -s Exhibition -v
```

On macOS or Linux use `"Network and Telemetry/.venv/bin/python" -m unittest discover -s Exhibition -v`. Tests start temporary services and leave an active demonstration alone.

On 29 December 2026, the browser check covered the guided tour, model layers, camera changes and history inspection against a running TitanBot. Desktop and phone-sized previews were used to check layout. The integration tests cover the asset list, host and origin checks, command rejection, concurrent viewers and recovery after loss of the simulator.
