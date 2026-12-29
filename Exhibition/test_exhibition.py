"""End-to-end checks with a disposable simulator and genuine WebSocket clients."""

import asyncio
import unittest

import aiohttp
from aiohttp import web
from aiohttp.test_utils import TestServer

from host import ASSETS, application


class ExhibitionTests(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        self.online = True
        self.tick = 0
        self.writes = []
        self.route = [[1, 0, 0]]

        async def config(request):
            return web.json_response({"blocks": [], "route": self.route})

        async def state(request):
            if not self.online:
                raise web.HTTPServiceUnavailable()
            self.tick += 1
            return web.json_response(
                {
                    "t_s": self.tick * 0.04,
                    "FL_rpm": self.tick,
                    "paused": False,
                    "pose": [0, 0, 0.03, 1, 0, 0, 0],
                }
            )

        async def command(request):
            self.writes.append(await request.json())
            return web.json_response({"ok": True})

        sim = web.Application()
        sim.router.add_get("/config", config)
        sim.router.add_get("/state", state)
        sim.router.add_post("/command", command)
        upstream = TestServer(sim)
        await upstream.start_server()
        self.addAsyncCleanup(upstream.close)
        hosts = set()
        exhibit = TestServer(application(upstream.port, hosts))
        await exhibit.start_server()
        self.addAsyncCleanup(exhibit.close)
        hosts.add(f"127.0.0.1:{exhibit.port}")
        self.url = str(exhibit.make_url("/")).rstrip("/")
        self.client = aiohttp.ClientSession()
        self.addAsyncCleanup(self.client.close)

    def connect(self):
        return self.client.ws_connect(self.url + "/live", origin=self.url)

    async def test_assets_and_command_isolation(self):
        for path in ASSETS:
            with self.subTest(path=path):
                async with self.client.get(self.url + path) as response:
                    self.assertEqual(response.status, 200)
                    self.assertTrue(await response.content.read(1))
        for path in ("/host.py", "/server.py", "/telemetry.csv", "/state"):
            async with self.client.get(self.url + path) as response:
                self.assertEqual(response.status, 404)
        async with self.client.post(self.url + "/command", json={"action": "reset"}) as response:
            self.assertEqual(response.status, 404)
        self.assertEqual(self.writes, [])

    async def test_rejects_foreign_origin_and_host(self):
        async with self.client.get(self.url, headers={"Host": "example.org"}) as response:
            self.assertEqual(response.status, 403)
        with self.assertRaises(aiohttp.WSServerHandshakeError) as error:
            await self.client.ws_connect(self.url + "/live", origin="http://example.org")
        self.assertEqual(error.exception.status, 403)

    async def test_viewer_cannot_drive_or_interrupt_another_viewer(self):
        async with asyncio.timeout(4), self.connect() as viewer, self.connect() as sender:
            self.assertEqual((await viewer.receive_json())["type"], "config")
            before = await viewer.receive_json()
            self.assertEqual((await sender.receive_json())["type"], "config")
            frame = await sender.receive_json()
            await sender.send_json({"action": "drive", "axes": [1, 0, 0], "frame": frame["frame"]})
            while (message := await sender.receive()).type == aiohttp.WSMsgType.TEXT:
                pass
            self.assertEqual(message.type, aiohttp.WSMsgType.CLOSE)
            self.assertEqual(message.data, 1008)
            after = await viewer.receive_json()
            self.assertGreater(after["state"]["t_s"], before["state"]["t_s"])
            self.assertGreater(after["state"]["FL_rpm"], before["state"]["FL_rpm"])
        self.assertEqual(self.writes, [])

    async def test_offline_and_recovery_on_same_socket(self):
        async with asyncio.timeout(4), self.connect() as viewer:
            self.assertEqual((await viewer.receive_json())["type"], "config")
            first = await viewer.receive_json()
            self.online = False
            while (await viewer.receive_json())["type"] != "offline":
                pass
            self.route = [[0, 0, 1]]
            self.online = True
            while (packet := await viewer.receive_json())["type"] == "offline":
                pass
            self.assertEqual(packet["config"]["route"], self.route)
            self.assertGreater((await viewer.receive_json())["frame"], first["frame"])
        self.assertEqual(self.writes, [])


if __name__ == "__main__":
    unittest.main()
