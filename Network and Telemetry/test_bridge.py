"""Transport tests use ephemeral loopback ports and never command a user's run."""

import asyncio
import csv
import io
import os
import secrets
import shutil
import ssl
import subprocess
import tempfile
import unittest
from pathlib import Path

import aiohttp
from aiohttp import web
from aiohttp.test_utils import TestServer

from bridge import Bridge, valid_command
from server import SIM, application


async def receive(ws, *kinds):
    async with asyncio.timeout(4):
        while True:
            packet = await ws.receive_json()
            if packet["type"] in kinds:
                return packet


async def command(ws, action, axes=None, frame=None):
    if frame is None:
        frame = (await receive(ws, "state"))["frame"]
    await ws.send_json(dict(action=action, axes=axes, frame=frame))
    return await receive(ws, "ack", "error")


class ConsoleTests(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        self.log = []
        self.online = True
        self.fake_state = {"pose": [0, 0, 0, 1, 0, 0, 0], "t_s": 0, "FL_rpm": 0, "paused": False}

        async def state(req):
            if not self.online:
                raise web.HTTPServiceUnavailable()
            return web.json_response(self.fake_state)

        async def config(req):
            return web.json_response({"blocks": []})

        async def control(req):
            data = await req.json()
            self.log.append(data)
            return web.json_response({"ok": True})

        fake = web.Application()
        fake.router.add_get("/state", state)
        fake.router.add_get("/config", config)
        fake.router.add_post("/command", control)
        self.upstream = TestServer(fake)
        await self.upstream.start_server()
        self.addAsyncCleanup(self.upstream.close)
        self.client = aiohttp.ClientSession()
        self.addAsyncCleanup(self.client.close)
        self.bridge = Bridge(self.upstream.port)
        self.url = await self.serve(self.bridge)

    async def serve(self, bridge, token=None, context=None):
        hosts = set()
        server = TestServer(application(bridge, hosts, token))
        await server.start_server(ssl=context)
        self.addAsyncCleanup(server.close)
        hosts.add(f"127.0.0.1:{server.port}")
        return str(server.make_url("/")).rstrip("/")

    async def connect(self):
        ws = await self.client.ws_connect(self.url + "/live", origin=self.url)
        self.addAsyncCleanup(ws.close)
        await receive(ws, "config")
        return ws

    async def test_driver_exclusion_stop_and_old_frame(self):
        a, b = await self.connect(), await self.connect()
        ack = await command(a, "drive", [0.4, 0, 0])
        self.assertEqual(ack["type"], "ack")
        seen = await receive(b, "state")
        while seen["control"] != "observer":
            seen = await receive(b, "state")
        self.assertEqual(seen["clients"], 2)
        self.assertIn("pilot", (await command(b, "drive", [0, 0.5, 0], seen["frame"]))["message"])
        self.assertEqual((await command(b, "stop", frame=-1))["type"], "ack")
        self.assertIn("expired", (await command(a, "drive", [0.4, 0, 0], seen["frame"]))["message"])
        self.assertEqual([x["action"] for x in self.log], ["drive", "stop"])

    async def test_disconnect_brakes(self):
        ws = await self.connect()
        await command(ws, "drive", [0, 1, 0])
        await ws.close()
        async with asyncio.timeout(1):
            while len(self.log) < 2:
                await asyncio.sleep(0.01)
        self.assertEqual(self.log[-1]["action"], "stop")

    async def test_expiry_without_disconnect(self):
        ws = await self.connect()
        frame = (await receive(ws, "state"))["frame"]
        await command(ws, "drive", [1, 0, 0], frame)
        await asyncio.sleep(0.4)
        self.assertEqual(self.log[-1]["action"], "stop")
        self.assertIsNone(self.bridge.driver)
        self.assertEqual((await command(ws, "drive", [0, 1, 0], frame))["type"], "error")

    async def test_input_validation(self):
        ws = await self.connect()
        for value in [
            None,
            [],
            {"action": "delete"},
            {"action": []},
            {"action": "pause", "frame": False},
        ]:
            self.assertFalse(valid_command(value))
        for axes in [
            [0, 0],
            ["1", 0, 0],
            [1.2, 0, 0],
            [True, 0, 0],
            [float("nan"), 0, 0],
            [0, 0, float("inf")],
        ]:
            result = await command(ws, "drive", axes, 1)
            self.assertEqual(result["type"], "error")
        self.assertFalse(self.log)

    async def test_upstream_loss_and_return(self):
        ws = await self.connect()
        await command(ws, "drive", [0, 0, 1])
        self.online = False
        await receive(ws, "offline")
        self.assertIsNone(self.bridge.driver)
        self.assertEqual(self.log[-1]["action"], "stop")
        self.online = True
        await receive(ws, "config")
        self.assertEqual((await receive(ws, "state"))["control"], "free")

    async def test_origin_and_host(self):
        with self.assertRaises(aiohttp.WSServerHandshakeError) as exc:
            await self.client.ws_connect(self.url + "/live", origin="https://other.invalid")
        self.assertEqual(exc.exception.status, 403)
        async with self.client.get(self.url + "/", headers={"Host": "other.invalid"}) as r:
            self.assertEqual(r.status, 403)
        async with self.client.get(self.url + "/bridge.py") as r:
            self.assertEqual(r.status, 404)

    @unittest.skipUnless(
        shutil.which("openssl"), "OpenSSL needed for the temporary HTTPS test certificate"
    )
    async def test_pairing_over_tls(self):
        with tempfile.TemporaryDirectory() as tmp:
            key = Path(tmp) / "key.pem"
            cert = Path(tmp) / "cert.pem"
            conf = Path(tmp) / "openssl.cnf"
            conf.write_text("[req]\ndistinguished_name=dn\n[dn]\n", encoding="ascii")
            await asyncio.to_thread(
                subprocess.run,
                [
                    "openssl",
                    "req",
                    "-config",
                    conf,
                    "-x509",
                    "-newkey",
                    "rsa:2048",
                    "-nodes",
                    "-days",
                    "1",
                    "-subj",
                    "/CN=127.0.0.1",
                    "-addext",
                    "subjectAltName=IP:127.0.0.1",
                    "-keyout",
                    key,
                    "-out",
                    cert,
                ],
                capture_output=True,
                check=True,
            )
            server_ssl = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
            server_ssl.load_cert_chain(cert, key)
            client_ssl = ssl.create_default_context(cafile=str(cert))
        password = secrets.token_urlsafe(24)
        url = await self.serve(Bridge(self.upstream.port), password, server_ssl)
        async with self.client.get(url + "/telemetry.csv", ssl=client_ssl) as resp:
            self.assertEqual(resp.status, 401)
        with self.assertRaises(aiohttp.WSServerHandshakeError) as denied:
            await self.client.ws_connect(url + "/live", origin=url, ssl=client_ssl)
        self.assertEqual(denied.exception.status, 401)
        async with self.client.post(
            url + "/pair",
            headers={"Origin": url},
            data={"code": password},
            allow_redirects=False,
            ssl=client_ssl,
        ) as resp:
            self.assertEqual(resp.status, 303)
            c = resp.cookies["__Host-Titan"]
            self.assertTrue(c["secure"] and c["httponly"])
            self.assertEqual(c["samesite"], "Strict")
        async with self.client.ws_connect(
            url + "/live", origin=url, ssl=client_ssl, headers={"Cookie": c.key + "=" + c.value}
        ) as ws:
            self.assertEqual((await command(ws, "drive", [0.2, 0, 0]))["type"], "ack")

    @unittest.skipUnless((SIM / "assembly.bin").is_file(), "Run Simulation/start.py --setup-only first")
    async def test_separate_mujoco_run(self):
        python = SIM / (".venv/Scripts/python.exe" if os.name == "nt" else ".venv/bin/python")
        proc = await asyncio.create_subprocess_exec(
            python,
            "run.py",
            "--port",
            "0",
            "--manual",
            "--no-browser",
            cwd=SIM,
            stdout=asyncio.subprocess.PIPE,
        )
        try:
            line = (await asyncio.wait_for(proc.stdout.readline(), 20)).decode()
            self.assertIn("http://127.0.0.1:", line)
            port = int(line.split("127.0.0.1:")[1].split("/")[0])
            self.bridge.url = f"http://127.0.0.1:{port}"
            ws = await self.connect()
            initial = (await receive(ws, "state"))["state"]
            self.assertAlmostEqual(initial["x_m"], 0, places=2)
            for _ in range(12):
                self.assertEqual((await command(ws, "drive", [0.6, 0, 0]))["type"], "ack")
            await command(ws, "stop")
            await asyncio.sleep(0.35)
            async with self.client.get(self.bridge.url + "/state") as r:
                final = await r.json()
            self.assertGreater(final["x_m"], 0.08)
            self.assertLess(final["speed_m_s"], 0.01)
            self.assertLess(final["range_m"], initial["range_m"])
            async with self.client.get(self.url + "/telemetry.csv") as r:
                rows = list(csv.DictReader(io.StringIO(await r.text())))
            self.assertGreater(len(rows), 5)
            self.assertIn("RR_ticks", rows[0])
            # Discard the frames queued during the braking measurement and CSV transfer.
            await ws.send_json({"ping": 1})
            await receive(ws, "pong")
            for action in ["pause", "resume", "reset", "demo"]:
                response = await command(ws, action)
                self.assertEqual(response["type"], "ack", response)
            self.assertTrue((await receive(ws, "state"))["state"]["demo"])
            await ws.close()
        finally:
            if proc.returncode is None:
                proc.terminate()
            await proc.wait()
