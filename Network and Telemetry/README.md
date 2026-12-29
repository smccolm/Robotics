# TitanBot remote console

Control the [MuJoCo simulation](../Simulation/README.md) from a browser and follow the same robot from multiple screens. The dashboard renders the simulator's CAD, hub angles and passive rollers locally. It also has a top-down map for devices without WebGL 2.

## Start on the simulator computer

From the repository root, run

```sh
python "Network and Telemetry/start.py"
```

Open [the console on port 8770](http://127.0.0.1:8770/). The launcher installs [aiohttp](requirements.txt) in this folder's own virtual environment. It attaches to the existing simulator on port 8765, preserving the run. If that port is free, it prepares and starts the simulator, which requires Python 3.12, Node.js, npm and internet access for the first setup. Subsequent starts can run offline.

- **Ctrl+C** stops the console. It also stops a simulator that this launcher started. A previously running simulator stays open.
- **`--attach-only`** waits for an independently managed simulator. **`--no-browser`** suppresses the browser tab.
- **`--port 8771 --sim-port 8766`** runs a separate pair for experiments. Each console process coordinates its own clients. Use one console per simulator and avoid driving concurrently from the simulator's original page.

## Connect another device

The default listener is local to the simulator computer. Neither the launcher nor the dashboard configures a firewall, opens a public tunnel or starts an SSH server.

### Through an existing SSH connection

If the simulator host already accepts SSH, run this on the operator's computer, substituting its login and host name.

```sh
ssh -N -L 127.0.0.1:8770:127.0.0.1:8770 user@simulator-host
```

Keep the tunnel open and visit [the forwarded console](http://127.0.0.1:8770/) on that computer. Use the same port on both sides because the dashboard checks the browser's Host and Origin. In this mode SSH handles remote authentication. Anyone with access to the loopback listener can operate the simulation. See [OpenSSH local forwarding](https://man.openbsd.org/ssh.1#L).

### Direct HTTPS on a private LAN

For a phone or tablet, use a specific private IPv4 address on the simulator host and a TLS certificate that the client trusts. The certificate must cover the address or the DNS name given with `--name`. Replace the example address, name and file paths below. Run this **instead of** the default listener for the same simulator.

```sh
python "Network and Telemetry/start.py" --listen 192.168.1.50 --name titanbot.home.arpa --cert /path/to/fullchain.pem --key /path/to/private-key.pem --no-browser
```

1. Open the printed HTTPS URL on the client. The example name must resolve to the host on the LAN. Omit `--name` for a certificate covering the IP itself. The selected port must be reachable from the client.
2. Enter the random pairing key shown in the host terminal. Keep it private. For unattended HTTPS startup, supply **`TITANBOT_ACCESS_KEY`** through the environment using a random secret of at least 24 characters. Keep credentials and certificates outside the repo.
3. Pair each additional browser separately. Paired users have the same control rights. Restarting invalidates all session cookies. Reload the page to pair again. Never expose the unauthenticated simulator port directly to the network.

## Operate and monitor

| Action | Controls and behavior |
|---|---|
| Drive | Drag the joystick or hold **W / S** for forward and reverse, **A / D** for strafing, **Q / E** for rotation. Combine inputs. Throttle limits the manual request. Driving takes over from Auto demo. |
| Stop | Release the input, press **Space**, choose **Manual** or press **Stop**. Any connected console can stop the robot, including an observer. Pause freezes simulated time and retains the current pose. |
| Start a run | Auto demo follows the simulator's ten targets. Reset returns to the origin in Manual. Both new-run actions ask for confirmation because they clear the simulation log for all clients. |
| Inspect | Drag the 3D view to orbit and scroll to zoom. The buttons recenter, show the sonar fan, hide exterior panels or expand the view. Map shows the current pose, sonar, recent trail and planned route. |
| Monitor | Select a graph for speed, current, range or yaw rate over the last 15, 30 or 60 simulated seconds. Hover for a value. Wheels shows signed RPM, drive duty and encoder ticks. Sensors includes acceleration, odometry error and power. |
| Check the connection | Select **Live** to see browser round trip, simulator request time, received updates per second, viewer count and drive access. Offline values are the last received sample. Controls recover when fresh data returns. |
| Export | **Export CSV** downloads the simulator's rolling 20 Hz log, up to ten simulated minutes. Charts use samples received by this tab since it connected. The CSV can contain earlier data. |

## How the connection works

[The server](server.py) serves an allowlist of files, including the existing [Three.js viewer](../Simulation/view.js) and locally generated mesh. [The bridge](bridge.py) requests `/state` from the simulator at a target of 25 Hz while consoles are connected. The simulator remains responsible for physics, the autonomous pilot, braking, sensors and CSV retention. No commands reach physical hardware.

- **`/live`** is a same-origin WebSocket. Each connection receives `config` followed by `state` messages with a frame ID, simulator state, control status, connected client count and upstream response time. A connection can also receive `offline`, `ack`, `error` and `pong`.
- The controller sends an action and the most recently received frame number. Drive includes three normalized axes in the order forward, left and counterclockwise yaw. Frames older than 250 ms are rejected. Stop is always accepted for forwarding and invalidates previous frames.
- Manual movement grants the sending console exclusive drive access while held. The UI releases on focus loss. The bridge sends Stop on driver disconnect or when it observes 200 ms without a refresh. TitanBot independently expires manual drive after 200 ms of simulation time. Auto demo runs independently of manual drive ownership.
- A broken simulator link disables control and triggers retries. No queued drive request is replayed on reconnect. The dashboard reads only from the configured loopback port. HTTPS mode requires a pairing cookie for both the socket and CSV.

The implementation uses [aiohttp WebSocketResponse](https://docs.aiohttp.org/en/stable/web_reference.html#aiohttp.web.WebSocketResponse) with same-origin checks, bounded messages and a command rate limit. See [OWASP WebSocket security guidance](https://cheatsheetseries.owasp.org/cheatsheets/WebSocket_Security_Cheat_Sheet.html) for background.

## Verification · 29 December 2026

After setup, from this folder run `.venv\Scripts\python.exe -m unittest -v` on Windows or `.venv/bin/python -m unittest -v` on Linux. [Eight integration tests](test_bridge.py) use temporary loopback ports. The TLS case needs OpenSSL to create a temporary certificate, and the isolated physics test needs the simulator setup. Missing prerequisites are reported as skips.

On Windows, all eight passed, including two-client ownership, observer Stop, stale input, disconnect, timeout, reconnection, TLS pairing and CSV export from a separate MuJoCo run. Desktop and phone-width browser checks covered the UI. A manual 65% forward input in the isolated simulation moved the chassis about 0.34 m and reduced front range from 65.3 cm to 31.8 cm. Release brought speed back to zero. TLS was tested on loopback. A physical second device, a site's DNS and its firewall were outside this check.
