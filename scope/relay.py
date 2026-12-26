"""Private, outbound GPU bridge. There is no HTTP endpoint for model requests.

The web process listens on a protected Unix socket. A fixed SSH session from the
GPU coordinator carries only structured selector requests and numeric results.
"""
from __future__ import annotations

import argparse
import asyncio
import contextlib
import os
import re
import secrets
import selectors
import socket
import sys
import time
from pathlib import Path

from . import engine
from .cluster import LIMIT, Runtime, close, peer_ip, receive, send

DISCONNECTED = (ConnectionError, OSError, TimeoutError, ValueError, KeyError, TypeError)
ROLES = frozenset(engine.TAGS)


class PrivateRuntime:
    """Accept a single local relay from the same service account."""

    def __init__(self, path):
        self.path = Path(path)
        self.server = self.writer = None
        self.waiting = {}
        self.connected = set()
        self.last = 0
        self.locks = {r: asyncio.Lock() for r in ROLES}

    @property
    def enabled(self):
        return self.writer is not None and self.last + 16 > time.monotonic() and bool(self.connected)

    def role_model(self, role):
        return engine.TAGS[role]

    def status(self):
        return {
            "mode": "cluster",
            "nodes": [
                {"role": role, "model": model, "ready": self.enabled and role in self.connected}
                for role, model in engine.TAGS.items()
            ],
        }

    async def start(self):
        if self.path.parent.stat().st_mode & 0o077:
            raise RuntimeError("Relay directory must be private to the service account")
        self.server = await asyncio.start_unix_server(self.accept, path=self.path, limit=LIMIT)
        self.path.chmod(0o600)

    async def stop(self):
        if self.server:
            self.server.close()
            await self.server.wait_closed()
        if self.writer:
            await close(self.writer)

    async def accept(self, reader, writer):
        if self.writer:
            await close(writer)
            return
        self.writer = writer
        try:
            while True:
                data = await receive(reader, timeout=18)
                if data.get("kind") == "state":
                    roles = data.get("ready")
                    if not isinstance(roles, list) or not set(roles) <= ROLES:
                        break
                    self.connected = set(roles)
                    self.last = time.monotonic()
                    await send(writer, {"kind": "ack"})
                elif data.get("kind") == "reply":
                    future = self.waiting.get(data["id"])
                    if future and not future.done():
                        future.set_result(data.get("value"))
                else:
                    break
        except DISCONNECTED:
            pass
        finally:
            self.writer = None
            self.connected.clear()
            for future in self.waiting.values():
                if not future.done():
                    future.set_result(None)
            await close(writer)

    async def call(self, role, payload):
        if not self.enabled or role not in self.connected:
            raise ConnectionError
        async with self.locks[role]:
            if not self.enabled or role not in self.connected:
                raise ConnectionError
            job = secrets.token_hex(16)
            result = asyncio.get_running_loop().create_future()
            self.waiting[job] = result
            try:
                await send(self.writer, {"kind": "task", "role": role, "id": job, "payload": payload})
                value = await asyncio.wait_for(result, 32)
                if value is None:
                    raise ConnectionError
                return engine.validate_reply(value, len(payload["records"]))
            finally:
                self.waiting.pop(job, None)


def pipe(path):
    """Run as the unprivileged app user. No commands, URLs or file names come from jobs."""
    with socket.socket(socket.AF_UNIX, socket.SOCK_STREAM) as sock, selectors.DefaultSelector() as mux:
        sock.connect(path)
        mux.register(sock, selectors.EVENT_READ)
        mux.register(sys.stdin, selectors.EVENT_READ)
        while True:
            for source, _ in mux.select():
                if source.fileobj is sock:
                    chunk = sock.recv(LIMIT)
                    if not chunk:
                        return
                    sys.stdout.buffer.write(chunk)
                    sys.stdout.buffer.flush()
                else:
                    chunk = os.read(sys.stdin.fileno(), LIMIT)
                    if not chunk:
                        return
                    sock.sendall(chunk)


def valid_request(data):
    if data.get("kind") != "task" or data.get("role") not in ROLES:
        return False
    if not re.fullmatch("[0-9a-f]{32}", str(data.get("id", ""))):
        return False
    job = data.get("payload")
    if not isinstance(job, dict) or set(job) != {"question", "records", "plan"}:
        return False
    if not isinstance(job["question"], str) or not 1 <= len(job["question"]) <= 600:
        return False
    records = job["records"]
    if not isinstance(records, list) or not 1 <= len(records) <= 10:
        return False
    if not isinstance(job["plan"], list) or len(job["plan"]) > len(records):
        return False
    if any(type(n) is not int or not 1 <= n <= len(records) for n in job["plan"]):
        return False
    for i, row in enumerate(records, 1):
        if not isinstance(row, dict) or set(row) != {"id", "topic", "title", "excerpt", "field", "slot"}:
            return False
        if row["id"] != i or row["slot"] not in (None, "A", "B"):
            return False
        for field, limit in (("topic", 42), ("title", 65), ("excerpt", 170), ("field", 30)):
            if not isinstance(row[field], str) or len(row[field]) > limit:
                return False
    return True


async def run_bridge(runtime, command):
    proc = await asyncio.create_subprocess_exec(
        *command, stdin=asyncio.subprocess.PIPE, stdout=asyncio.subprocess.PIPE,
        stderr=asyncio.subprocess.DEVNULL, limit=LIMIT,
    )
    pending = {}

    async def state():
        while True:
            ready = [n["role"] for n in runtime.status()["nodes"] if n["ready"]]
            await send(proc.stdin, {"kind": "state", "ready": ready})
            await asyncio.sleep(5)

    async def answer(data):
        try:
            value = await runtime.call(data["role"], data["payload"])
            value = engine.validate_reply(value, len(data["payload"]["records"]))
        except Exception:
            value = None
        with contextlib.suppress(*DISCONNECTED):
            await send(proc.stdin, {"kind": "reply", "id": data["id"], "value": value})

    heartbeat = asyncio.create_task(state())
    try:
        while not heartbeat.done():
            data = await receive(proc.stdout, timeout=22)
            if data.get("kind") == "ack":
                continue
            if not valid_request(data):
                raise ValueError("invalid selector job")
            role = data["role"]
            if role in pending and not pending[role].done():
                await send(proc.stdin, {"kind": "reply", "id": data["id"], "value": None})
                continue
            pending[role] = asyncio.create_task(answer(data))
    finally:
        tasks = [heartbeat, *pending.values()]
        for task in tasks:
            task.cancel()
        await asyncio.gather(*tasks, return_exceptions=True)
        proc.stdin.close()
        await proc.wait()


async def hub(planner, reviewer, port, command):
    if not command:
        raise ValueError("A local SSH command is required")
    peers = {peer_ip(planner): "plan", peer_ip(reviewer): "check"}
    runtime = Runtime("cluster", peers, listen_port=port)
    await runtime.start()
    try:
        while True:
            try:
                await run_bridge(runtime, command)
            except DISCONNECTED:
                pass
            await asyncio.sleep(8)
    finally:
        await runtime.stop()


def main():
    parser = argparse.ArgumentParser()
    sub = parser.add_subparsers(dest="action", required=True)
    wire = sub.add_parser("pipe")
    wire.add_argument("socket")
    local = sub.add_parser("hub")
    local.add_argument("--planner", required=True)
    local.add_argument("--reviewer", required=True)
    local.add_argument("--port", type=int, required=True)
    local.add_argument("command", nargs=argparse.REMAINDER)
    args = parser.parse_args()
    if args.action == "pipe":
        pipe(args.socket)
    else:
        cmd = args.command
        asyncio.run(hub(args.planner, args.reviewer, args.port, cmd[1:] if cmd[:1] == ["--"] else cmd))


if __name__ == "__main__":
    main()
