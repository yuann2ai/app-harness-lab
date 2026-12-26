import asyncio
import os
import time
from contextlib import contextmanager
from copy import deepcopy

import httpx
import pytest
from conftest import apply, as_user, mapping, query
from fastapi.testclient import TestClient

from scope.cluster import receive, send
from scope.public import IDLE, VISIT
from scope.relay import PrivateRuntime, valid_request
from scope.webapp import create_app

HOST = "demo.example.org"
BASE = "https://" + HOST
HEADERS = {"Origin": BASE, "X-Scope": "1", "X-Forwarded-Proto": "https"}
PERSON = "__Host-scope_sid"


@pytest.fixture
def public():
    app = create_app(None, True, public_host=HOST)
    with TestClient(app, base_url=BASE, headers=HEADERS) as c:
        assert app.state.database.timer
        yield c
    assert not app.state.database.visits


@contextmanager
def visitor(c):
    cookies = dict(c.cookies)
    headers = dict(c.headers)
    c.cookies.clear()
    c.headers.pop("X-Workspace", None)
    try:
        yield
    finally:
        c.cookies.clear()
        c.cookies.update(cookies)
        c.headers.update(headers)


def begin(c, person="staff"):
    r = c.get("/api/state")
    assert r.status_code == 200
    assert r.json()["visit_minutes"] == 30
    return as_user(c, person)


def test_only_temporary_workspaces_are_public(tmp_path):
    for args in [(tmp_path / "company.sqlite", False), (tmp_path / "demo.sqlite", True), (None, False)]:
        with pytest.raises(ValueError):
            create_app(*args, public_host=HOST)
    for invalid in ("*", "", "localhost", "*.example.org", HOST + "/more", BASE):
        with pytest.raises(ValueError):
            create_app(None, True, public_host=invalid)
    assert not list(tmp_path.iterdir())


def test_transport_and_cookie_scope(public):
    c = public
    assert c.get("/").status_code == 200
    assert c.get("/", headers={"Host": "other.example.org"}).status_code == 400
    redirect = c.get("/", headers={"X-Forwarded-Proto": "http"}, follow_redirects=False)
    assert redirect.status_code == 308 and redirect.headers["location"] == BASE + "/"
    assert c.get("/api/state", headers={"X-Scope": ""}).status_code == 403
    assert not c.app.state.database.visits
    r = c.get("/api/state")
    assert r.headers["Cache-Control"] == "private, no-store"
    cookie = r.headers["set-cookie"]
    assert VISIT in cookie
    for changed in ({"Origin": "https://unrelated.example"}, {"Origin": ""}, {"X-Forwarded-Proto": "http"},
                    {"Sec-Fetch-Site": "cross-site"}):
        assert c.post("/api/demo", json={"person": "lead"}, headers=changed).status_code == 403
    login = c.post("/api/demo", json={"person": "staff"})
    assert login.status_code == 200 and PERSON in login.headers["set-cookie"]
    for val in (cookie, login.headers["set-cookie"]):
        assert "Secure" in val and "HttpOnly" in val and "SameSite=strict" in val and "Path=/;" in val
        assert "Domain=" not in val
    assert c.get("/api/documents/media").status_code == 409


def test_independent_permissions_and_history(public):
    c = public
    first = begin(c)
    q = query(c)
    assert not q["totals"]
    sid_a = c.cookies[PERSON]
    visit_a = c.cookies[VISIT]
    with visitor(c):
        begin(c, "lead")
        assert c.cookies[VISIT] != visit_a
        assert query(c)["totals"][0]["amount"] == 40_000_000
        assert c.get("/api/history/" + q["id"]).status_code == 404
        as_user(c, "admin")
        form = mapping(c)
        form["grades"][1]["priority"], form["grades"][2]["priority"] = 3, 2
        impact = apply(c, form)
        assert impact
        assert c.get("/api/state").json()["version"] > first["version"]
        c.cookies.clear()
        assert c.get("/api/state").status_code == 200
        c.cookies.set(PERSON, sid_a, domain=HOST, path="/")
        assert c.get("/api/state").json()["me"] is None
    assert c.get("/api/state").json()["version"] == first["version"]
    assert c.get("/api/documents/media").status_code == 404
    assert c.get("/api/history/" + q["id"]).status_code == 200


def test_reset_and_idle_expiry(public):
    c = public
    pool = c.app.state.database
    clock = [time.monotonic()]
    pool.clock = lambda: clock[0]
    begin(c)
    query(c)
    old = c.cookies[VISIT]
    assert c.post("/api/demo/reset", json={}).status_code == 200
    assert old not in pool.visits and VISIT not in c.cookies and PERSON not in c.cookies
    assert begin(c)["history"] == []
    second = c.cookies[VISIT]
    clock[0] += IDLE - 1
    assert c.get("/api/status").status_code == 200
    clock[0] += 2
    assert c.get("/api/status").status_code == 401
    assert c.get("/api/state").json()["me"] is None
    assert second not in pool.visits


def test_capacity_and_limits(public):
    c = public
    c.app.state.database.capacity = 1
    begin(c)
    with visitor(c):
        assert c.get("/api/state").status_code == 503
    for _ in range(15):
        query(c)
    response = c.post("/api/ask", json={"question": "A+B"})
    assert response.status_code == 429 and response.headers["retry-after"] == "60"
    assert c.get("/api/status").is_success


def test_concurrent_visitors():
    async def main():
        app = create_app(None, True, public_host=HOST)

        async def one(visitor_id):
            async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url=BASE, headers=HEADERS) as c:
                await c.get("/api/state")
                r = await c.post("/api/demo", json={"person": "staff"})
                r.raise_for_status()
                c.headers["X-Workspace"] = (await c.get("/api/state")).json()["context"]
                question = "A+B " + str(visitor_id)
                (await c.post("/api/ask", json={"question": question})).raise_for_status()
                state = (await c.get("/api/state")).json()
                assert [h["prompt"] for h in state["history"]] == [question]
                return c.cookies[VISIT]

        try:
            assert len(set(await asyncio.gather(*(one(i) for i in range(8))))) == 8
        finally:
            app.state.database.stop()

    asyncio.run(main())


def packet():
    row = {"id": 1, "slot": None, "topic": "오로라", "title": "일정", "excerpt": "3월", "field": ""}
    return {"kind": "task", "role": "plan", "payload": {"records": [row], "plan": [], "question": "일정"},
            "id": "a"*32}


def test_private_relay_accepts_only_selectors():
    req = packet()
    assert valid_request(req)
    for role in ["other", None]:
        assert not valid_request(dict(req, role=role))
    changed = deepcopy(req)
    changed["payload"]["url"] = "unknown"
    assert not valid_request(changed)
    changed = deepcopy(req)
    changed["payload"]["records"][0]["id"] = 2
    assert not valid_request(changed)
    assert not valid_request({"kind": "task"})


@pytest.mark.skipif(os.name != "posix", reason="Unix domain sockets on the Linux origin")
def test_private_relay_socket(tmp_path):
    async def main():
        tmp_path.chmod(0o700)
        runtime = PrivateRuntime(tmp_path / "relay")
        await runtime.start()
        assert not runtime.enabled
        reader, writer = await asyncio.open_unix_connection(runtime.path)
        await send(writer, {"kind": "state", "ready": ["plan"]})
        assert (await receive(reader))["kind"] == "ack" and runtime.enabled
        task = asyncio.create_task(runtime.call("plan", packet()["payload"]))
        req = await receive(reader)
        assert valid_request(req)
        await send(writer, {"kind": "reply", "id": req["id"], "value": {"refs": [1]}})
        assert (await task)["refs"] == [1]
        writer.close()
        await writer.wait_closed()
        await runtime.stop()
    asyncio.run(main())
