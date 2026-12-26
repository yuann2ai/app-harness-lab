"""Bounded, transient demo workspaces for an HTTPS hostname behind a loopback proxy."""

import asyncio
import hashlib
import ipaddress
import re
import secrets
import sqlite3
import time
from collections import OrderedDict, deque
from contextlib import contextmanager
from contextvars import ContextVar
from dataclasses import dataclass

from fastapi.responses import JSONResponse, RedirectResponse

from .db import Problem, initialize, require

VISIT = "__Host-scope_visit"
IDLE = 30 * 60
CAPACITY = 384
MAX_PAGES = 192
NAME = re.compile(r"(?=.{1,253}$)(?:[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?\.)+[a-z]{2,63}")


@dataclass
class Visit:
    db: sqlite3.Connection
    last: float
    active: int = 0
    retired: bool = False


class Budgets:
    """Sliding one-minute windows. Keep no raw IP addresses or prompts."""

    def __init__(self):
        self.salt = secrets.token_bytes(32)
        self.buckets = OrderedDict()

    def charge(self, req, action, maximum, now):
        raw = req.headers.get("cf-connecting-ip", "")
        try:
            addr = ipaddress.ip_address(raw)
            address = addr.packed[:8] if addr.version == 6 else addr.packed
        except ValueError:
            address = b"origin"
        digest = hashlib.blake2s(address, key=self.salt, digest_size=16).digest()
        for scope, limit in ((digest, maximum), (None, maximum * 12)):
            key = (scope, action)
            window = self.buckets.setdefault(key, deque())
            self.buckets.move_to_end(key)
            while window and window[0] <= now - 60:
                window.popleft()
            require(len(window) < limit, 429, "잠시 후 다시 시도해 주세요. 분당 체험 횟수를 넘었습니다.")
            window.append(now)
        while len(self.buckets) > 4096:
            self.buckets.popitem(last=False)


class DemoSpaces:
    """One ASGI event loop. Each transaction is synchronous and contains no await."""

    def __init__(self, host, *, clock=time.monotonic, capacity=CAPACITY):
        if not NAME.fullmatch(host) or host.endswith(".localhost"):
            raise ValueError("an exact HTTPS domain name is required")
        self.host = host
        self.origin = "https://" + host
        self.clock = clock
        self.capacity = capacity
        self.visits = {}
        self.current = ContextVar("demo_visit")
        self.limits = Budgets()
        self.timer = None

    def sweep(self):
        now = self.clock()
        for token, visit in list(self.visits.items()):
            if not visit.active and (visit.retired or visit.last + IDLE <= now):
                visit.db.close()
                del self.visits[token]

    def start(self):
        self.sweep()
        self.timer = asyncio.get_running_loop().call_later(30, self.start)

    def stop(self):
        if self.timer:
            self.timer.cancel()
        for visit in self.visits.values():
            visit.db.close()
        self.visits.clear()

    def new(self, now):
        self.sweep()
        require(len(self.visits) < self.capacity, 503, "체험 공간이 가득 찼습니다. 잠시 후 다시 시도해 주세요.")
        db = sqlite3.connect(":memory:", isolation_level=None)
        db.row_factory = sqlite3.Row
        try:
            db.execute("PRAGMA temp_store=MEMORY")
            db.execute(f"PRAGMA max_page_count={MAX_PAGES}")
            initialize(db, True)
            db.commit()
        except BaseException:
            db.close()
            raise
        token = secrets.token_urlsafe(32)
        self.visits[token] = Visit(db, now)
        return token

    @contextmanager
    def transaction(self, write=False):
        visit = self.current.get()
        require(not visit.retired, 409, "체험이 종료되었습니다. 새로고침해 주세요.")
        db = visit.db
        try:
            db.execute("BEGIN IMMEDIATE" if write else "BEGIN")
            yield db
            db.commit()
        except sqlite3.OperationalError as exc:
            db.rollback()
            if getattr(exc, "sqlite_errorcode", None) == sqlite3.SQLITE_FULL:
                raise Problem(409, "체험 공간이 가득 찼습니다. 새 체험을 시작해 주세요.") from exc
            raise
        except BaseException:
            db.rollback()
            raise

    def reset(self):
        visit = self.current.get()
        require(visit.active == 1, 409, "다른 요청을 처리 중입니다. 잠시 후 다시 시도하세요.")
        visit.retired = True

    def admit(self, req):
        now = self.clock()
        path = req.url.path
        self.limits.charge(req, "api", 240, now)
        if req.method not in {"GET", "HEAD"}:
            self.limits.charge(req, "write", 75, now)
            if path.rstrip("/") == "/api/ask":
                self.limits.charge(req, "ask", 15, now)
        token = req.cookies.get(VISIT)
        visit = self.visits.get(token)
        fresh = not visit or visit.retired or visit.last + IDLE <= now
        if fresh:
            require(req.method == "GET" and path == "/api/state", 401, "체험 시간이 만료되었습니다.")
            self.limits.charge(req, "new", 12, now)
            token = self.new(now)
            visit = self.visits[token]
        elif path != "/api/status":
            visit.last = now
        require(visit.active < 8, 429, "이전 요청이 끝나면 다시 시도해 주세요.")
        return token, visit, fresh

    async def serve(self, req, handler):
        if req.headers.get("host", "").lower() not in (self.host, self.host + ":443", self.host + ":80"):
            return JSONResponse({"detail": "허용되지 않은 주소입니다."}, 400)
        # The service binds only to loopback. Only the tunnel sets the external protocol.
        scheme = req.headers.get("x-forwarded-proto", req.url.scheme)
        if scheme == "http" and req.method in ("GET", "HEAD"):
            return RedirectResponse(self.origin + "/", 308)
        if scheme != "https":
            return JSONResponse({"detail": "HTTPS가 필요합니다."}, 403)
        if not req.url.path.startswith("/api/"):
            return await handler(req)
        if req.headers.get("x-scope") != "1" or req.headers.get("sec-fetch-site", "same-origin") not in ("same-origin", "none"):
            return JSONResponse({"detail": "같은 사이트의 요청만 허용합니다."}, 403)
        try:
            token, visit, fresh = self.admit(req)
        except Problem as exc:
            return JSONResponse({"detail": exc.text}, exc.code)
        marker = self.current.set(visit)
        visit.active += 1
        try:
            response = await handler(req)
            if visit.retired:
                response.delete_cookie(VISIT, secure=True, httponly=True, samesite="strict")
            elif fresh:
                response.set_cookie(VISIT, token, secure=True, httponly=True, samesite="strict")
            return response
        finally:
            self.current.reset(marker)
            visit.active -= 1
            if visit.retired:
                self.sweep()
