import copy
import json

import pytest
from conftest import HOST, apply, as_user, mapping, query
from fastapi.testclient import TestClient

from scope.auth import create_person
from scope.db import Database
from scope.webapp import create_app


def test_login_and_private_mode(tmp_path):
    path = tmp_path / "private.sqlite3"
    store = Database(path)
    import secrets

    password = secrets.token_urlsafe(30)
    with store.transaction(True) as db:
        create_person(db, "kim", password, "연구원", "개발", "연구팀", 2)
    assert password.encode() not in path.read_bytes()
    with pytest.raises(RuntimeError):
        Database(path, True)
    with TestClient(create_app(path), base_url=HOST, headers={"X-Scope": "1"}) as client:
        assert client.get("/api/state").json() == {"me": None, "personas": [], "demo": False}
        assert client.post("/api/demo", json={"person": "admin"}).status_code == 404
        assert client.get("/api/documents").status_code == 401
        assert (
            client.post("/api/login", json={"login": "kim", "password": "incorrect"}).status_code == 401
        )
        made = client.post("/api/login", json={"login": "kim", "password": password})
        assert (
            "HttpOnly" in made.headers["set-cookie"]
            and "samesite=strict" in made.headers["set-cookie"].lower()
        )
        state = client.get("/api/state").json()
        assert state["me"]["grade_id"] == 2
        client.headers["X-Workspace"] = state["context"]
        assert client.get("/api/documents").json()["items"] == []
        assert client.post("/api/logout", json={}).status_code == 200
        assert client.get("/api/documents").status_code == 401


def test_request_boundary(client):
    assert (
        client.post(
            "/api/demo", json={"person": "lead"}, headers={"Origin": "https://example.org"}
        ).status_code
        == 403
    )
    assert client.post("/api/demo", json={"person": "lead"}, headers={"X-Scope": "0"}).status_code == 403
    assert client.get("/api/state", headers={"Host": "example.org"}).status_code == 400
    assert client.get("/api/state").headers["Cache-Control"] == "private, no-store"


def make_doc(c, published=False):
    s = c.get("/api/state").json()
    return {
        "version": s["version"],
        "body": "평일 오전 9시에 도서관을 엽니다.",
        "topic": "신관 안내",
        "title": "도서관 안내",
        "keywords": "이용시간,개관",
        "access": "invited",
        "grade_id": 2,
        "published": published,
    }


def test_document_lifecycle_and_own_scope(client):
    as_user(client, "lead")
    data = make_doc(client)
    made = client.post("/api/documents", json=data).json()
    path = "/api/documents/" + made["id"]
    st = as_user(client, "lead")
    assert not query(client, "신관 이용시간")["items"]

    def grant(recipient, right):
        return client.post(
            path + "/grants",
            json={
                "version": client.get("/api/state").json()["version"],
                "recipient": recipient,
                "permission": right,
            },
        )

    assert grant("editor", "edit").status_code == 200
    assert grant("staff", "read").status_code == 200
    as_user(client, "staff")
    assert client.get(path).status_code == 404
    st = as_user(client, "editor")
    assert client.get(path).status_code == 200
    data.update(version=st["version"], published=True)
    assert client.put(path, json={**data, "access": "organization"}).status_code == 403
    assert grant("ops", "owner").status_code == 403
    assert client.put(path, json=data).status_code == 200
    st = as_user(client, "staff")
    assert query(client, "신관 이용시간")["items"][0]["doc"]["id"] == made["id"]
    data.update(version=st["version"])
    assert client.put(path, json=data).status_code == 403
    as_user(client, "lead")
    assert grant("staff", None).status_code == 200
    as_user(client, "staff")
    assert client.get(path).status_code == 404
    assert not query(client, "신관 이용시간")["items"]


def test_invitations_never_raise_clearance_and_general_access_remains(client):
    me = as_user(client, "lead")
    grant = {"version": me["version"], "recipient": "staff", "permission": "read"}
    assert client.post("/api/documents/media/grants", json=grant).status_code == 409
    assert client.post("/api/documents/event/grants", json=grant).status_code == 200
    grant.update(version=me["version"] + 1, permission=None)
    assert client.post("/api/documents/event/grants", json=grant).status_code == 200
    as_user(client, "staff")
    assert client.get("/api/documents/event").status_code == 200


def test_request_requires_an_explicit_document_and_tracks_responses(client):
    as_user(client, "ops")
    r = client.post("/api/requests", json={"recipient": "lead", "note": "검토용"}).json()
    path = "/api/requests/" + r["id"]
    st = as_user(client, "lead")
    assert st["pending"] == 1
    body = {"decision": "granted", "version": st["version"]}
    assert client.post(path, json=body).status_code == 422
    assert client.get("/api/status").json()["pending"] == 1
    assert client.post(path, json={**body, "decision": "declined"}).status_code == 200
    as_user(client, "ops")
    assert client.get("/api/status").json()["resolved"] == 1
    as_user(client, "staff")
    assert client.get("/api/status").json()["resolved"] == 0


def test_multiple_amounts_never_create_a_misleading_total(client):
    from scope.search import render

    as_user(client, "lead")
    docs = client.get("/api/documents").json()["items"]
    event = next(d for d in docs if d["id"] == "event")
    docs.append({**event, "id": "third-amount", "amount": 80})
    assert render("A+B", docs, ["event", "media"], {})["totals"] == []


def test_request_approval_and_inbox_privacy(client):
    as_user(client, "ops")
    r = client.post("/api/requests", json={"recipient": "lead", "note": "행사 운영 검토용"}).json()["id"]
    endpoint = "/api/requests/" + r
    st = as_user(client, "staff")
    assert client.get("/api/requests").json() == []
    act = {"decision": "granted", "doc": "event", "version": st["version"]}
    assert client.post(endpoint, json=act).status_code == 404
    assert client.get("/api/documents/event").status_code == 200
    as_user(client, "lead")
    assert client.post(endpoint, json=act).status_code == 200
    new = as_user(client, "ops")
    assert client.get("/api/documents/event").status_code == 200
    assert client.get("/api/documents/media").status_code == 404
    assert client.post(endpoint, json={**act, "version": new["version"]}).status_code == 409


def test_server_uses_only_accessible_candidates_and_trusts_no_model_numbers(tmp_path):
    class BadSuggestions:
        enabled = True
        inputs = []

        def role_model(self, role):
            return "test-model"

        def status(self):
            return {}

        async def start(self):
            pass

        async def stop(self):
            pass

        async def call(self, role, data):
            self.inputs.append(copy.deepcopy(data))
            return {"refs": [99], "body": "숨겨진 문서에서 가져왔다고 주장하는 문장"}

    model = BadSuggestions()
    with TestClient(
        create_app(tmp_path / "ai.db", True, model), base_url=HOST, headers={"X-Scope": "1"}
    ) as client:
        as_user(client, "staff")
        result = query(client, "A+B")
        assert len(model.inputs) == 3
        assert all([i["slot"] for i in d["records"]] == ["A"] for d in model.inputs)
        assert "브랜드 검색" not in json.dumps(model.inputs, ensure_ascii=False)
        assert not result["totals"] and "주장하는" not in str(result)
        assert result["trace"]["mode"] == "limited"


def test_midflight_revocation_discards_result(tmp_path):
    class Pausing:
        enabled = True
        roles = []

        def status(self):
            return {}

        def role_model(self, r):
            return "test"

        async def start(self):
            pass

        async def stop(self):
            pass

        async def call(self, r, data):
            from scope.policy import apply as commit
            from scope.policy import grades, preview

            self.roles.append(r)
            with self.store.transaction(True) as db:
                values = {
                    "grades": grades(db),
                    "version": 1,
                    "assignments": {x[0]: x[1] for x in db.execute("SELECT id,grade_id FROM people")},
                }
                values["assignments"]["lead"] = 2
                commit(db, "admin", preview(db, "admin", values)["proposal"])
            return {"refs": [1, 2]}

    model = Pausing()
    app = create_app(tmp_path / "race.db", True, model)
    model.store = app.state.database
    with TestClient(app, base_url=HOST, headers={"X-Scope": "1"}) as client:
        as_user(client, "lead")
        x = client.post("/api/ask", json={"question": "A+B"})
        assert x.status_code == 409
        assert model.roles == ["plan"]
        assert client.get("/api/state").json()["history"] == []


def test_grade_is_checked_even_with_owner_role(client):
    as_user(client, "admin")
    form = mapping(client)
    form["assignments"]["lead"] = 1
    apply(client, form)
    as_user(client, "lead")
    assert client.get("/api/documents/media").status_code == 404
    assert client.get("/api/documents/event").status_code == 404
