"""Read-only visitor display for a local TitanBot simulation."""

import argparse
from pathlib import Path
import sys
import webbrowser

from aiohttp import web

BASE = Path(__file__).resolve().parent
sys.path.insert(0, str(BASE.parent / "Network and Telemetry"))
from bridge import Bridge  # noqa: E402
from server import FILES, THREE, simulator  # noqa: E402

ASSETS = {
    name: FILES[name]
    for name in (
        "/view.js",
        "/assembly.bin",
        "/three.module.min.js",
        "/three.core.min.js",
        "/OrbitControls.js",
    )
}
ASSETS["/RoomEnvironment.js"] = THREE / "examples/jsm/environments/RoomEnvironment.js"
ASSETS["/"] = BASE / "index.html"
for asset in ("exhibit.css", "exhibit.js", "stage.js", "signals.js"):
    ASSETS["/" + asset] = BASE / asset
for font in ("inter", "space-grotesk"):
    ASSETS[f"/{font}.woff2"] = (
        BASE / f"node_modules/@fontsource-variable/{font}/files/{font}-latin-wght-normal.woff2"
    )


def application(sim_port, hosts):
    feed = Bridge(sim_port)

    async def asset(req):
        res = web.FileResponse(
            ASSETS[req.path],
            headers={
                "Cache-Control": "no-cache",
                "X-Content-Type-Options": "nosniff",
                "Content-Security-Policy": "frame-ancestors 'none'; object-src 'none'; base-uri 'none'",
            },
        )
        if req.path.endswith(".js"):
            res.content_type = "text/javascript"
        return res

    async def listen(req):
        if req.headers.get("Origin") != "http://" + req.host:
            raise web.HTTPForbidden()
        # Subscribe to the shared sampler without exposing any dashboard command handlers.
        ws = web.WebSocketResponse(heartbeat=12, max_msg_size=512, compress=False)
        await ws.prepare(req)
        feed.clients.add(ws)
        try:
            async for _ in ws:
                await ws.close(code=1008, message=b"Read-only exhibit")
                break
        finally:
            feed.clients.discard(ws)
        return ws

    @web.middleware
    async def local(req, handler):
        if req.headers.get("Host") not in hosts:
            raise web.HTTPForbidden()
        return await handler(req)

    app = web.Application(middlewares=[local])
    app.cleanup_ctx.append(feed.running)
    app.on_shutdown.append(feed.shutdown)
    for path in ASSETS:
        app.router.add_get(path, asset)
    app.router.add_get("/live", listen)
    return app


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--port", type=int, default=8780)
    parser.add_argument("--sim-port", type=int, default=8765)
    parser.add_argument("--attach-only", action="store_true")
    parser.add_argument("--no-browser", action="store_true")
    parser.add_argument(
        "--kiosk", action="store_true", help="Start the tour and return to it after idle time"
    )
    args = parser.parse_args()
    if not (0 < args.port < 65536 and 0 < args.sim_port < 65536) or args.port == args.sim_port:
        parser.error("Choose two different ports between 1 and 65535.")
    for path in ASSETS.values():
        if not path.is_file():
            raise SystemExit(f"Missing {path.name}. Run python Exhibition/start.py --setup-only")
    hosts = {f"{name}:{args.port}" if args.port != 80 else name for name in ("127.0.0.1", "localhost")}
    url = f"http://127.0.0.1:{args.port}/" + ("?kiosk=1" if args.kiosk else "")

    def ready(_):
        print("TitanBot exhibition", url, flush=True)
        if not args.no_browser:
            webbrowser.open(url)

    process = None if args.attach_only else simulator(args.sim_port)
    try:
        web.run_app(
            application(args.sim_port, hosts),
            host="127.0.0.1",
            port=args.port,
            print=ready,
            access_log=None,
            shutdown_timeout=2,
        )
    finally:
        if process and process.poll() is None:
            process.terminate()
            process.wait(timeout=5)


if __name__ == "__main__":
    main()
