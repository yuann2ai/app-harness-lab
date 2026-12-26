"""Server-side identities and expiring opaque sessions."""

import hashlib
import secrets
import time
from collections import deque

from argon2 import PasswordHasher
from argon2.exceptions import InvalidHashError, VerificationError

from .db import key, require

HASHER = PasswordHasher()
COOKIE = "scope_sid"
SESSION_SECONDS = 8 * 60 * 60


def digest(token):
    return hashlib.sha256(token.encode()).hexdigest()


def create_person(db, login, password, name, title, team, grade_id, admin=False):
    require(
        not db.execute("SELECT demo FROM settings").fetchone()[0],
        403,
        "체험 공간에는 실제 계정을 등록할 수 없습니다.",
    )
    require(12 <= len(password) <= 256, 422, "비밀번호는 12~256자로 지정하세요.")
    uid = key()
    db.execute(
        """INSERT INTO people VALUES(?,?,?,?,?,?,?,?)""",
        (uid, login, HASHER.hash(password), name, title, team, grade_id, int(admin)),
    )
    db.execute("UPDATE settings SET version=version+1")
    return uid


class LoginLimiter:
    """Per-host limiter for a loopback-only server."""

    def __init__(self):
        self.attempts = deque()
        self.dummy = HASHER.hash(secrets.token_urlsafe(32))

    def verify(self, row, password):
        t = time.monotonic()
        while self.attempts and self.attempts[0] <= t - 60:
            self.attempts.popleft()
        require(len(self.attempts) < 10, 429, "로그인 시도가 많습니다. 잠시 후 다시 시도해 주세요.")
        self.attempts.append(t)
        try:
            ok = HASHER.verify(row["password_hash"] if row else self.dummy, password)
        except (VerificationError, InvalidHashError):
            ok = False
        require(row and ok, 401, "아이디 또는 비밀번호가 올바르지 않습니다.")
        return row["id"]


def cookie_name(request):
    return "__Host-scope_sid" if request.app.state.public_demo else COOKIE


def issue(db, person, old_token, response, *, public=False):
    now = int(time.time())
    db.execute("DELETE FROM sessions WHERE digest=? OR expires<=?", (digest(old_token), now))
    token = secrets.token_urlsafe(40)
    db.execute(
        "INSERT INTO sessions VALUES(?,?,?,?)", (digest(token), person, key(), now + SESSION_SECONDS)
    )
    response.set_cookie(
        "__Host-scope_sid" if public else COOKIE,
        token, max_age=None if public else SESSION_SECONDS,
        httponly=True, samesite="strict", secure=public, path="/" if public else "/api",
    )


def session(db, request):
    token = request.cookies.get(cookie_name(request), "")
    if not token or len(token) > 120:
        return None
    return db.execute(
        "SELECT person,context FROM sessions WHERE digest=? AND expires>?",
        (digest(token), int(time.time())),
    ).fetchone()


def current(db, request):
    s = session(db, request)
    require(s, 401, "세션이 만료됐습니다. 다시 로그인해 주세요.")
    require(
        secrets.compare_digest(s["context"].encode(), request.headers.get("x-workspace", "").encode()),
        409,
        "계정이 변경됐습니다. 최신 화면을 불러오세요.",
    )
    return s["person"]
