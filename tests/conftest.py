import pytest
from fastapi.testclient import TestClient

from scope.webapp import create_app

HOST = "http://127.0.0.1:8912"


@pytest.fixture
def client(tmp_path):
    with TestClient(
        create_app(tmp_path / "sandbox.db", True), base_url=HOST, headers={"X-Scope": "1"}
    ) as c:
        yield c


def as_user(c, person):
    assert c.post("/api/demo", json={"person": person}).status_code == 200
    me = c.get("/api/state").json()
    c.headers["X-Workspace"] = me["context"]
    return me


def query(c, question="A+B"):
    answer = c.post("/api/ask", json={"question": question})
    assert answer.status_code == 200
    return answer.json()


def mapping(c):
    sheet = c.get("/api/policy").json()
    return {
        "grades": [{k: v for k, v in g.items() if k != "original"} for g in sheet["grades"]],
        "version": sheet["version"],
        "assignments": {m["id"]: m["grade_id"] for m in sheet["members"]},
    }


def preview(c, form):
    response = c.post("/api/policy/preview", json=form)
    assert response.status_code == 200
    return response.json()


def apply(c, form):
    proposed = preview(c, form)
    assert c.post("/api/policy/apply", json={"proposal": proposed["proposal"]}).status_code == 200
    return proposed["impact"]
