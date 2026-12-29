"""Serve the dashboard locally, or on a specified HTTPS interface with pairing."""

import argparse
import asyncio
import ipaddress
import os
from pathlib import Path
import re
import secrets
import ssl
import subprocess
import sys
import webbrowser

from aiohttp import web
from bridge import Bridge

BASE = Path(__file__).resolve().parent
SIM = BASE.parent / "Simulation"
THREE = SIM / "node_modules" / "three"
FILES = {
    "/": BASE / "index.html",
    "/console.css": BASE / "console.css",
    "/console.js": BASE / "console.js",
    "/plot.js": BASE / "plot.js",
    "/view.js": SIM / "view.js",
    "/assembly.bin": SIM / "assembly.bin",
    "/three.module.min.js": THREE / "build/three.module.min.js",
    "/three.core.min.js": THREE / "build/three.core.min.js",
    "/OrbitControls.js": THREE / "examples/jsm/controls/OrbitControls.js",
}
SECURITY = {
    "Cache-Control": "no-store",
    "X-Content-Type-Options": "nosniff",
    "Referrer-Policy": "no-referrer",
    "Content-Security-Policy": "default-src 'self'; frame-ancestors 'none'; object-src 'none'; "
    "base-uri 'none'; form-action 'self'; script-src 'self' 'nonce-{nonce}'",
}


def application(bridge, hosts, key=None):
    cookie = secrets.token_urlsafe(32)
    scheme = "https" if key else "http"

    @web.middleware
    async def protect(req, handler):
        host = req.headers.get("Host")
        if host not in hosts:
            raise web.HTTPForbidden()
        if req.method == "POST" or req.path == "/live":
            if req.headers.get("Origin") != f"{scheme}://{host}":
                raise web.HTTPForbidden()
        if (
            key
            and req.path not in ("/pair", "/console.css")
            and not secrets.compare_digest(
                req.cookies.get("__Host-Titan", "").encode(), cookie.encode()
            )
        ):
            if req.path == "/":
                return web.FileResponse(BASE / "pair.html", headers=SECURITY)
            raise web.HTTPUnauthorized()
        return await handler(req)

    async def pair(req):
        if not key:
            raise web.HTTPNotFound()
        code = (await req.post()).get("code", "")
        if not isinstance(code, str) or not secrets.compare_digest(code.encode(), key.encode()):
            await asyncio.sleep(0.4)
            raise web.HTTPForbidden(text="Pairing failed. Go back and enter the console key again.")
        result = web.HTTPSeeOther(location="/")
        result.set_cookie(
            "__Host-Titan", cookie, secure=True, httponly=True, samesite="Strict", path="/"
        )
        raise result

    async def static(req):
        path = FILES[req.path]
        if not path.is_file():
            raise web.HTTPNotFound()
        if req.path == "/":
            nonce = secrets.token_urlsafe(18)
            headers = dict(SECURITY)
            headers["Content-Security-Policy"] = SECURITY["Content-Security-Policy"].format(nonce=nonce)
            return web.Response(
                text=path.read_text(encoding="utf-8").replace("IMPORT_NONCE", nonce),
                content_type="text/html",
                headers=headers,
            )
        res = web.FileResponse(path, headers=SECURITY)
        if path.suffix == ".js":
            res.content_type = "text/javascript"
        return res

    app = web.Application(middlewares=[protect], client_max_size=2048)
    app.cleanup_ctx.append(bridge.running)
    app.on_shutdown.append(bridge.shutdown)
    for path in FILES:
        app.router.add_get(path, static)
    app.router.add_get("/live", bridge.socket)
    app.router.add_post("/pair", pair)
    app.router.add_get("/telemetry.csv", bridge.csv)
    return app


def settings(args, parser):
    try:
        addr = ipaddress.IPv4Address(args.listen)
    except ValueError:
        parser.error("Use one local IPv4 address.")
    if not 0 < args.port < 65536 or not 0 < args.sim_port < 65536 or args.sim_port == args.port:
        parser.error("Choose distinct valid ports.")
    if args.name and not re.fullmatch(r"[a-zA-Z0-9.-]+", args.name):
        parser.error("Use a DNS name without a scheme or port.")
    if addr.is_loopback and not (args.cert or args.key or args.name):
        return None, None, {f"{h}:{args.port}" for h in (str(addr), "localhost")}
    if not (
        addr.is_loopback
        or any(
            addr in ipaddress.ip_network(net)
            for net in ("192.168.0.0/16", "10.0.0.0/8", "172.16.0.0/12")
        )
    ):
        parser.error("Choose loopback or a specific private LAN address.")
    if not args.cert or not args.key:
        parser.error("LAN access needs --cert and --key for HTTPS.")
    context = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
    context.minimum_version = ssl.TLSVersion.TLSv1_2
    context.load_cert_chain(args.cert, args.key)
    token = os.environ.pop("TITANBOT_ACCESS_KEY", None)
    if not token:
        if not sys.stdout.isatty():
            parser.error("Set TITANBOT_ACCESS_KEY for unattended HTTPS startup.")
        token = secrets.token_urlsafe(24)
        print("Private dashboard pairing key (valid until restart):", token)
    if len(token) < 24:
        parser.error("Use at least 24 random characters for TITANBOT_ACCESS_KEY.")
    name = (args.name or str(addr)).lower()
    return context, token, {name if args.port == 443 else f"{name}:{args.port}"}


def simulator(port):
    import http.client
    import json
    import socket

    # Windows may time out before connect() reports refusal on a vacant port.
    with socket.socket() as probe:
        try:
            probe.bind(("127.0.0.1", port))
        except OSError:
            test = http.client.HTTPConnection("127.0.0.1", port, timeout=3)
            try:
                test.request("GET", "/state")
                state = json.loads(test.getresponse().read())
                if (
                    not isinstance(state, dict)
                    or not {"pose", "FL_rpm", "rollers", "stage"} <= state.keys()
                ):
                    raise ValueError
            except (OSError, http.client.HTTPException, ValueError):
                raise SystemExit(
                    f"Port {port} is occupied but did not return TitanBot state."
                ) from None
            finally:
                test.close()
            print("Connected to the existing simulation.", flush=True)
            return None
    subprocess.run([sys.executable, "start.py", "--setup-only"], cwd=SIM, check=True)
    python = SIM / (".venv/Scripts/python.exe" if os.name == "nt" else ".venv/bin/python")
    return subprocess.Popen([python, "run.py", "--no-browser", "--port", str(port)], cwd=SIM)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--port", type=int, default=8770)
    parser.add_argument("--sim-port", type=int, default=8765)
    parser.add_argument("--listen", default="127.0.0.1")
    parser.add_argument("--name", help="Dashboard DNS name on the certificate")
    parser.add_argument("--cert", help="HTTPS certificate chain PEM")
    parser.add_argument("--key", help="HTTPS private key PEM")
    parser.add_argument(
        "--attach-only", action="store_true", help="Wait for an independently run simulator"
    )
    parser.add_argument("--no-browser", action="store_true")
    args = parser.parse_args()
    context, key, hosts = settings(args, parser)
    proc = None if args.attach_only else simulator(args.sim_port)
    try:
        url = ("https://" + next(iter(hosts)) if key else f"http://{args.listen}:{args.port}") + "/"
        app = application(Bridge(args.sim_port), hosts, key)

        def ready(_):
            print("TitanBot remote console", url, flush=True)
            if not args.no_browser:
                webbrowser.open(url)

        web.run_app(
            app,
            host=args.listen,
            port=args.port,
            ssl_context=context,
            print=ready,
            access_log=None,
            shutdown_timeout=2,
        )
    finally:
        if proc and proc.poll() is None:
            proc.terminate()
            proc.wait(timeout=5)


if __name__ == "__main__":
    main()
