"""Optional model workers over an existing private tailnet. No public model endpoint."""

from __future__ import annotations

import asyncio
import contextlib
import ipaddress
import json
import re
import secrets
import subprocess
import time

from . import engine

PORT = 18921
TARGET = 18922
LIMIT = 65536
NETWORK = ipaddress.ip_network("100.64.0.0/10")
REMOTE = ("plan", "check")


def peer_ip(name):
    if not name or not re.fullmatch("[a-zA-Z0-9-]+", name):
        raise ValueError("expected an exact paired machine name")
    devices = json.loads(subprocess.check_output(["tailscale", "status", "--json"], timeout=12))
    found = [
        p for p in devices["Peer"].values() if p["DNSName"].split(".")[0].casefold() == name.casefold()
    ]
    if len(found) != 1:
        raise ValueError("expected exactly one paired machine")
    return next(addr for addr in found[0]["TailscaleIPs"] if ipaddress.ip_address(addr) in NETWORK)


def peer_role(raw, peers):
    if not raw.endswith(b"\r\n") or len(raw) > 108:
        return None
    args = raw.decode("ascii").split()
    if len(args) != 6 or args[:2] != ["PROXY", "TCP4"]:
        return None
    if ipaddress.ip_address(args[2]) not in NETWORK:
        return None
    return peers.get(args[2])


async def send(writer, packet):
    data = (
        json.dumps(packet, separators=(",", ":"), ensure_ascii=False, allow_nan=False).encode() + b"\n"
    )
    if len(data) > LIMIT:
        raise ValueError("frame size")
    writer.write(data)
    await asyncio.wait_for(writer.drain(), 8)


async def receive(reader, timeout=30):
    data = await asyncio.wait_for(reader.readline(), timeout)
    if not data or len(data) > LIMIT:
        raise ConnectionError
    obj = json.loads(data)
    if not isinstance(obj, dict):
        raise TypeError("packet")
    return obj


async def close(writer):
    writer.close()
    with contextlib.suppress(Exception):
        await asyncio.wait_for(writer.wait_closed(), 2)


class Runtime:
    def __init__(self, ai="off", peers=None, *, listen_port=TARGET):
        self.listen_port = listen_port
        self.ai = ai
        self.enabled = ai != "off"
        self.peers = peers or {}
        if ai == "cluster" and (len(self.peers) != 2 or set(self.peers.values()) != set(REMOTE)):
            raise ValueError("two distinct paired peers required")
        self.writers = {}
        self.waiting = {}
        self.seen = {}
        self.server = None
        self.poller = None
        self.locks = {k: asyncio.Lock() for k in engine.TAGS}

    def role_model(self, role):
        return engine.TAGS["select" if self.ai == "local" else role]

    def status(self):
        return {
            "mode": self.ai,
            "nodes": [
                {
                    "role": r,
                    "model": self.role_model(r),
                    "ready": r in self.seen and time.monotonic() - self.seen[r] < 28,
                }
                for r in engine.TAGS
            ],
        }

    async def monitor(self):
        while True:
            if await asyncio.to_thread(engine.ready, "select"):
                for role in ("select",) if self.ai == "cluster" else engine.TAGS:
                    self.seen[role] = time.monotonic()
            else:
                for role in ("select",) if self.ai == "cluster" else engine.TAGS:
                    self.seen.pop(role, None)
            await asyncio.sleep(7)

    async def start(self):
        if self.ai == "cluster":
            self.server = await asyncio.start_server(self.accept, "127.0.0.1", self.listen_port, limit=LIMIT)
        if self.enabled:
            self.poller = asyncio.create_task(self.monitor())

    async def stop(self):
        if self.poller:
            self.poller.cancel()
            await asyncio.gather(self.poller, return_exceptions=True)
        if self.server:
            self.server.close()
            await self.server.wait_closed()
        for w in list(self.writers.values()):
            await close(w)

    async def accept(self, reader, writer):
        role = None
        try:
            role = peer_role(await asyncio.wait_for(reader.readline(), 5), self.peers)
            if role not in REMOTE or role in self.writers:
                return
            self.writers[role] = writer
            while True:
                packet = await receive(reader)
                if packet.get("kind") == "state":
                    if packet.get("model") != engine.TAGS[role]:
                        break
                    if packet.get("ready") is True:
                        self.seen[role] = time.monotonic()
                    else:
                        self.seen.pop(role, None)
                    await send(writer, {"kind": "ack"})
                elif packet.get("kind") == "reply":
                    entry = self.waiting.get(packet.get("id"))
                    if entry and entry[0] == role and not entry[1].done():
                        entry[1].set_result(packet.get("answer"))
                else:
                    break
        except (TimeoutError, ValueError, ConnectionError, TypeError, OSError):
            pass
        finally:
            if self.writers.get(role) is writer:
                self.writers.pop(role, None)
                self.seen.pop(role, None)
                for r, f in list(self.waiting.values()):
                    if role == r and not f.done():
                        f.set_exception(ConnectionError())
            await close(writer)

    async def call(self, role, payload):
        local = self.ai == "local" or role == "select"
        async with self.locks["select" if local else role]:
            if local and self.enabled:
                return await asyncio.to_thread(engine.infer, role, payload, self.role_model(role))
            writer = self.writers.get(role)
            if writer is None or role not in self.seen:
                raise ConnectionError
            job = secrets.token_hex(16)
            future = asyncio.get_running_loop().create_future()
            self.waiting[job] = (role, future)
            try:
                await send(writer, {"kind": "task", "id": job, "payload": payload})
                return await asyncio.wait_for(future, 120)
            finally:
                self.waiting.pop(job, None)


async def heartbeat(writer, role):
    while True:
        available = await asyncio.to_thread(engine.ready, role)
        await send(writer, {"kind": "state", "model": engine.TAGS[role], "ready": available})
        await asyncio.sleep(7)


async def answer(writer, role, packet):
    try:
        output = await asyncio.to_thread(engine.infer, role, packet["payload"])
    except Exception:
        output = None
    await send(writer, {"kind": "reply", "id": packet.get("id"), "answer": output})


async def worker(role, host, port=PORT):
    if role not in REMOTE:
        raise ValueError("unknown worker")
    while True:
        writer = None
        tasks = []
        try:
            reader, writer = await asyncio.wait_for(asyncio.open_connection(host, port, limit=LIMIT), 10)
            beat = asyncio.create_task(heartbeat(writer, role))
            tasks.append(beat)
            active = None
            while not beat.done():
                data = await receive(reader)
                if data.get("kind") == "ack":
                    continue
                if data.get("kind") != "task" or (active and not active.done()):
                    break
                if active:
                    await active
                    tasks.remove(active)
                active = asyncio.create_task(answer(writer, role, data))
                tasks.append(active)
        except (OSError, TimeoutError, KeyError, TypeError, ValueError):
            pass
        finally:
            for t in tasks:
                t.cancel()
            await asyncio.gather(*tasks, return_exceptions=True)
            if writer is not None:
                await close(writer)
        await asyncio.sleep(4)
