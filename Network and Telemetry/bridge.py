"""A single loopback connection to TitanBot shared by remote WebSocket clients."""

import asyncio
import contextlib
import json
import math
import time
from collections import deque

import aiohttp
from aiohttp import web

PERIOD = 0.04
STALE = 0.25
DRIVE_TIMEOUT = 0.20
ACTIONS = {"drive", "stop", "pause", "resume", "demo", "reset"}
CONFIGURED = web.ResponseKey("configured", bool)


def valid_command(msg):
    if not isinstance(msg, dict) or not isinstance(msg.get("action"), str):
        return False
    if msg["action"] not in ACTIONS:
        return False
    if msg["action"] == "stop":
        return True
    if type(msg.get("frame")) is not int:
        return False
    if msg["action"] == "drive":
        axes = msg.get("axes")
        return (
            isinstance(axes, list)
            and len(axes) == 3
            and all(type(v) in (int, float) and -1 <= v <= 1 and math.isfinite(v) for v in axes)
        )
    return True


class Bridge:
    def __init__(self, sim_port):
        self.url = f"http://127.0.0.1:{sim_port}"
        self.clients = set()
        self.driver = None
        self.expiry = 0
        self.epoch = 0
        self.seq = 0
        self.recent = deque(maxlen=10)
        self.lock = asyncio.Lock()
        self.config = None
        self.state = None

    async def running(self, app):
        async with aiohttp.ClientSession(
            timeout=aiohttp.ClientTimeout(total=0.45), raise_for_status=True
        ) as self.http:
            task = asyncio.create_task(self.sample())
            try:
                yield
            finally:
                task.cancel()
                with contextlib.suppress(asyncio.CancelledError):
                    await task
                await self.release()

    async def shutdown(self, app):
        for ws in tuple(self.clients):
            await ws.close(code=1001, message=b"Console stopping")

    async def read(self, path):
        async with self.http.get(self.url + path, allow_redirects=False) as response:
            return await response.json()

    async def forward(self, action, axes=None):
        try:
            async with self.http.post(
                self.url + "/command",
                json={"action": action, "axes": axes},
                allow_redirects=False,
                timeout=aiohttp.ClientTimeout(total=0.16),
            ) as response:
                return response.status == 200 and (await response.json()).get("ok") is True
        except (aiohttp.ClientError, TimeoutError, ValueError):
            return False

    def disarm(self):
        self.driver = None
        self.epoch += 1
        self.recent.clear()

    async def release(self, ws=None, expired=False):
        async with self.lock:
            if self.driver is None or (ws is not None and self.driver is not ws):
                return
            if expired and time.monotonic() < self.expiry:
                return
            self.disarm()
            await self.forward("stop")

    async def handle(self, ws, msg):
        if not valid_command(msg):
            return "Invalid command"
        action = msg["action"]
        async with self.lock:
            now = time.monotonic()
            if action != "stop":
                if self.state is None or not any(
                    n == msg["frame"] and now - t < STALE for n, t in self.recent
                ):
                    return "Telemetry expired"
                if self.driver is not None and self.driver is not ws:
                    return "Another pilot is driving"
                if action == "drive" and self.state["paused"]:
                    return "Resume before driving"
            # Stop is always permitted. Invalidate pre-stop frames from every peer.
            if action == "drive":
                self.driver = ws
                self.expiry = now + DRIVE_TIMEOUT
            else:
                self.disarm()
            if not await self.forward(action, msg.get("axes") if action == "drive" else None):
                self.disarm()
                return "Simulator unavailable"
        return None

    async def deliver(self, ws, packet):
        try:
            await asyncio.wait_for(ws.send_str(packet), 0.1)
        except (TimeoutError, ConnectionError, RuntimeError):
            self.clients.discard(ws)
            await ws.close(drain=False)

    async def sample(self):
        while True:
            start = time.monotonic()
            if self.clients:
                try:
                    if self.config is None:
                        self.config = await self.read("/config")
                    state = await self.read("/state")
                    if (
                        not isinstance(state, dict)
                        or not {"pose", "t_s", "FL_rpm", "paused"} <= state.keys()
                    ):
                        raise ValueError("Unknown simulator")
                    self.state = state
                    await self.release(expired=True)
                    self.seq += 1
                    self.recent.append((self.seq, start))
                    packet = dict(
                        type="state",
                        state=state,
                        frame=self.seq,
                        epoch=self.epoch,
                        clients=len(self.clients),
                        upstream_ms=round(1000 * (time.monotonic() - start), 1),
                    )
                    if self.driver is None:
                        packet["control"] = "free"
                except (aiohttp.ClientError, TimeoutError, ValueError):
                    self.state = self.config = None
                    self.recent.clear()
                    await self.release()
                    packet = {"type": "offline"}
                for ws in tuple(self.clients):
                    if self.config is not None and not ws.get(CONFIGURED):
                        await self.deliver(ws, json.dumps({"type": "config", "config": self.config}))
                        ws[CONFIGURED] = True
                    elif self.config is None:
                        ws[CONFIGURED] = False
                jobs = []
                for ws in tuple(self.clients):
                    data = packet.copy()
                    if self.driver is not None:
                        data["control"] = "driving" if ws is self.driver else "observer"
                    jobs.append(self.deliver(ws, json.dumps(data, separators=(",", ":"))))
                await asyncio.gather(*jobs)
            await asyncio.sleep(
                max(0, (PERIOD if self.state is not None else 0.35) - (time.monotonic() - start))
            )

    async def socket(self, req):
        ws = web.WebSocketResponse(heartbeat=10, max_msg_size=1024, compress=False)
        await ws.prepare(req)
        self.clients.add(ws)
        times = deque()
        try:
            async for msg in ws:
                if msg.type != aiohttp.WSMsgType.TEXT:
                    break
                now = time.monotonic()
                while times and now - times[0] >= 1:
                    times.popleft()
                times.append(now)
                if len(times) > 45:
                    await ws.close(code=1008, message=b"Rate limit")
                    break
                try:
                    obj = json.loads(msg.data)
                except (ValueError, RecursionError):
                    obj = None
                if isinstance(obj, dict) and type(obj.get("ping")) is int:
                    await ws.send_json({"type": "pong", "ping": obj["ping"]})
                    continue
                error = await self.handle(ws, obj)
                await ws.send_json(
                    {"type": "error", "message": error}
                    if error
                    else {"type": "ack", "action": obj["action"]}
                )
        finally:
            self.clients.discard(ws)
            await self.release(ws)
        return ws

    async def csv(self, req):
        try:
            async with self.http.get(
                self.url + "/telemetry.csv",
                allow_redirects=False,
                timeout=aiohttp.ClientTimeout(total=5),
            ) as result:
                if result.content_type != "text/csv":
                    raise ValueError
                return web.Response(
                    body=await result.read(),
                    content_type="text/csv",
                    headers={"Content-Disposition": 'attachment; filename="titanbot-telemetry.csv"'},
                )
        except (aiohttp.ClientError, TimeoutError, ValueError):
            raise web.HTTPServiceUnavailable(text="Simulator unavailable") from None
