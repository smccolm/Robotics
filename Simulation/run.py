"""Local-only TitanBot simulator. Run with python run.py after setup."""

import argparse
import json
import threading
import time
import webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

from assembly import OUTPUT
from dynamics import BLOCKS, COUNT, HAND, LX, LY, RHO, STATIONS, radius
from session import ROUTE, Session

BASE = Path(__file__).resolve().parent
THREE = BASE / "node_modules/three"
ASSETS = {
    "/": (BASE / "index.html", "text/html"),
    "/style.css": (BASE / "style.css", "text/css"),
    "/app.js": (BASE / "app.js", "text/javascript"),
    "/view.js": (BASE / "view.js", "text/javascript"),
    "/assembly.bin": (OUTPUT, "application/octet-stream"),
    "/three.module.min.js": (THREE / "build/three.module.min.js", "text/javascript"),
    "/three.core.min.js": (THREE / "build/three.core.min.js", "text/javascript"),
    "/OrbitControls.js": (THREE / "examples/jsm/controls/OrbitControls.js", "text/javascript"),
}
CONFIG = dict(
    blocks=BLOCKS,
    route=ROUTE,
    count=COUNT,
    hands=HAND,
    lx=LX,
    ly=LY,
    rho=RHO,
    profile=[[s, radius(s)] for s in STATIONS],
)


class Engine:
    def __init__(self, demo):
        self.session = Session(demo)
        self.lock = threading.Lock()
        self.until = 0.0

    def loop(self):
        tick = time.monotonic()
        while True:
            now = time.monotonic()
            if now > self.until:
                time.sleep(0.05)
                tick = time.monotonic()
                continue
            if now < tick:
                time.sleep(tick - now)
                continue
            with self.lock:
                self.session.advance()
            tick = max(tick + 0.01, now - 0.05)


class Handler(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"

    def log_message(self, *args):
        pass

    def send_bytes(self, data, mime, status=200):
        self.send_response(status)
        self.send_header("Content-Type", mime)
        self.send_header("Content-Length", str(len(data)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.end_headers()
        try:
            self.wfile.write(data)
        except (BrokenPipeError, ConnectionResetError, ConnectionAbortedError):
            pass

    def send_json(self, value):
        self.send_bytes(json.dumps(value, allow_nan=False).encode(), "application/json")

    def do_GET(self):
        engine = self.server.engine
        if self.path in ASSETS:
            path, mime = ASSETS[self.path]
            self.send_bytes(path.read_bytes(), mime)
        elif self.path == "/config":
            self.send_json(CONFIG)
        elif self.path == "/state":
            with engine.lock:
                engine.until = time.monotonic() + 2
                data = engine.session.state()
            self.send_json(data)
        elif self.path == "/telemetry.csv":
            with engine.lock:
                data = engine.session.csv()
            self.send_bytes(data, "text/csv")
        else:
            self.send_error(404)

    def do_POST(self):
        host = self.headers.get("Host")
        if (
            self.path != "/command"
            or host not in self.server.hosts
            or self.headers.get("Origin", "http://" + host) != "http://" + host
            or self.headers.get_content_type() != "application/json"
        ):
            self.send_error(403)
            return
        try:
            size = int(self.headers.get("Content-Length", "0"))
            if not 0 < size < 256:
                raise ValueError
            message = json.loads(self.rfile.read(size))
            engine = self.server.engine
            with engine.lock:
                engine.session.command(message["action"], message.get("axes"))
        except (ValueError, TypeError, KeyError, OverflowError):
            self.send_error(400)
            return
        self.send_json({"ok": True})


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--port", type=int, default=8765)
    parser.add_argument("--manual", action="store_true", help="start stationary")
    parser.add_argument("--no-browser", action="store_true")
    args = parser.parse_args()
    for path, _ in ASSETS.values():
        if not path.exists():
            raise SystemExit(f"Missing {path.name}. Follow the setup steps in Simulation/README.md")
    with ThreadingHTTPServer(("127.0.0.1", args.port), Handler) as server:
        server.engine = Engine(not args.manual)
        server.hosts = {f"{name}:{server.server_port}" for name in ("127.0.0.1", "localhost")}
        threading.Thread(target=server.engine.loop, daemon=True).start()
        url = f"http://127.0.0.1:{server.server_port}/"
        print(f"TitanBot running at {url}  |  Ctrl+C to stop", flush=True)
        if not args.no_browser:
            webbrowser.open(url)
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            pass


if __name__ == "__main__":
    main()
