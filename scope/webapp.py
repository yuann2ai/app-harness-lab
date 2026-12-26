"""Loopback-only application. All data APIs resolve the principal on the server."""

from __future__ import annotations

import asyncio
import json
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI, Request, Response
from fastapi.exceptions import RequestValidationError
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from starlette.middleware.trustedhost import TrustedHostMiddleware

from . import agents, auth, library, policy, search
from . import contracts as c
from .cluster import Runtime
from .db import Database, Problem, dump, key, match_version, now, require, rows, version
from .public import IDLE, DemoSpaces


def answer(db, person, r):
    allowed = policy.visible(db, person, answers=True)
    same = r["version"] == version(db)
    trace = json.loads(r["trace"]) if same else {"mode": "rechecked", "spans": []}
    out = search.render(r["prompt"], allowed, json.loads(r["selected"]), trace)
    out.update(
        id=r["id"],
        pinned=bool(r["pinned"]),
        created=r["created"],
        version=version(db),
        rechecked=not same,
    )
    out["text"] = search.text_answer(out)
    return out


def past(db, person, rid):
    found = db.execute("SELECT * FROM questions WHERE id=? AND person=?", (rid, person)).fetchone()
    require(found, 404, "질문을 찾을 수 없습니다.")
    return found


def inbox_status(db, person):
    return dict(
        db.execute(
            """SELECT COUNT(*) AS requests, COUNT(resolved) AS resolved,
                  COUNT(CASE WHEN recipient=? AND state='pending' THEN 1 END) AS pending
           FROM requests WHERE creator=? OR recipient=?""",
            (person, person, person),
        ).fetchone()
    )


def create_app(path, demo=False, runtime=None, *, public_host=None):
    public = public_host is not None
    if public and (not demo or path is not None):
        raise ValueError("public access requires a disposable, isolated demo")
    spaces = DemoSpaces(public_host) if public else None
    database = spaces if public else Database(path, demo)
    ai = runtime or Runtime()
    limiter = None if demo else auth.LoginLimiter()
    tx = database.transaction
    queue = asyncio.Semaphore(2)
    static = Path(__file__).parent / "web"

    @asynccontextmanager
    async def lifecycle(_):
        await ai.start()
        if spaces:
            spaces.start()
        try:
            yield
        finally:
            if spaces:
                spaces.stop()
            await ai.stop()

    app = FastAPI(title="Scope", lifespan=lifecycle, openapi_url=None, docs_url=None, redoc_url=None)
    app.add_middleware(TrustedHostMiddleware, allowed_hosts=[public_host] if public else ["127.0.0.1", "localhost"])
    app.state.public_demo = public
    app.state.database = database

    @app.middleware("http")
    async def boundary(req: Request, call_next):
        if req.method not in {"GET", "HEAD"}:
            if req.method not in {"POST", "PUT", "DELETE"}:
                return Response(status_code=405)
            origin = req.headers.get("origin")
            expected = spaces.origin if public else str(req.base_url).rstrip("/")
            if ((origin or public) and origin != expected) or req.headers.get("x-scope") != "1":
                return Response(status_code=403)
            if req.headers.get("sec-fetch-site", "same-origin") not in ("same-origin", "none"):
                return Response(status_code=403)
            if req.headers.get("content-type", "").split(";")[0] != "application/json":
                return Response(status_code=415)
            size = req.headers.get("content-length", "")
            if not size.isdigit() or len(size) > 6 or int(size) > 125000:
                return Response(status_code=413)
        res = await spaces.serve(req, call_next) if public else await call_next(req)
        if public:
            res.headers["Strict-Transport-Security"] = "max-age=86400"
            res.headers["Permissions-Policy"] = "camera=(), microphone=(), geolocation=()"
            res.headers["X-Robots-Tag"] = "noindex, nofollow"
            if res.status_code == 429:
                res.headers["Retry-After"] = "60"
        res.headers["Cache-Control"] = "private, no-store"
        res.headers["X-Content-Type-Options"] = "nosniff"
        res.headers["Referrer-Policy"] = "no-referrer"
        res.headers["X-Frame-Options"] = "DENY"
        res.headers["Content-Security-Policy"] = (
            "default-src 'self'; style-src 'self' 'unsafe-inline'; img-src 'self' data:; "
            "object-src 'none'; frame-ancestors 'none'; base-uri 'none'; form-action 'self'"
        )
        return res

    @app.exception_handler(Problem)
    async def problem(_, ex):
        return JSONResponse({"detail": ex.text}, status_code=ex.code)

    @app.exception_handler(RequestValidationError)
    async def invalid(_, ex):
        return JSONResponse({"detail": "입력 형식과 필수 항목을 확인하세요."}, status_code=422)

    @app.get("/api/state")
    async def state(request: Request):
        with tx() as db:
            s = auth.session(db, request)
            base = {"demo": demo, "personas": policy.directory(db) if demo else [], "me": None}
            if public:
                base["visit_minutes"] = IDLE // 60
            if not s:
                return base
            p = s["person"]
            base.update(
                context=s["context"],
                me=policy.identity(db, p),
                version=version(db),
                grades=policy.grades(db),
                engine=ai.status(),
                directory=policy.directory(db),
                history=rows(
                    db,
                    """SELECT id,prompt,created,pinned FROM questions WHERE person=?
                           ORDER BY pinned DESC,created DESC LIMIT 60""",
                    (p,),
                ),
                **inbox_status(db, p),
            )
            return base

    @app.get("/api/status")
    async def status(request: Request):
        with tx() as db:
            p = auth.current(db, request)
            return {
                "version": version(db),
                "engine": ai.status(),
                **inbox_status(db, p),
            }

    @app.post("/api/login")
    async def login(request: Request, body: c.Login, response: Response):
        require(not demo, 404, "업무 계정 모드에서만 사용할 수 있습니다.")
        with tx() as db:
            row = db.execute(
                "SELECT id,password_hash FROM people WHERE login=?", (body.login,)
            ).fetchone()
        actor = await asyncio.to_thread(limiter.verify, row, body.password)
        with tx(True) as db:
            auth.issue(db, actor, request.cookies.get(auth.COOKIE, ""), response)
        return {"ok": True}

    if demo:

        @app.post("/api/demo")
        async def login_demo(request: Request, body: c.Persona, response: Response):
            with tx(True) as db:
                policy.identity(db, body.person)
                auth.issue(db, body.person, request.cookies.get(auth.cookie_name(request), ""), response, public=public)
            return {"ok": True}

    @app.post("/api/logout")
    async def logout(request: Request, response: Response):
        with tx(True) as db:
            auth.current(db, request)
            db.execute(
                "DELETE FROM sessions WHERE digest=?", (auth.digest(request.cookies[auth.cookie_name(request)]),)
            )
        response.delete_cookie(auth.cookie_name(request), path="/" if public else "/api", secure=public, samesite="strict")
        return {"ok": True}

    if public:
        @app.post("/api/demo/reset")
        async def restart_visit(request: Request, response: Response):
            with tx() as db:
                auth.current(db, request)
            spaces.reset()
            response.delete_cookie(auth.cookie_name(request), secure=True, httponly=True, samesite="strict")
            return {"ok": True}

    @app.get("/api/documents")
    async def documents(request: Request):
        with tx() as db:
            person = auth.current(db, request)
            return {"items": policy.visible(db, person), "version": version(db)}

    @app.get("/api/documents/{doc}")
    async def get_doc(request: Request, doc: str):
        with tx() as db:
            return library.details(db, auth.current(db, request), doc)

    @app.post("/api/documents")
    async def add_doc(request: Request, body: c.Document):
        with tx(True) as db:
            return library.save(db, auth.current(db, request), body.model_dump())

    @app.put("/api/documents/{doc}")
    async def edit_doc(request: Request, body: c.Document, doc: str):
        with tx(True) as db:
            return library.save(db, auth.current(db, request), body.model_dump(), doc)

    @app.post("/api/documents/{doc}/grants")
    async def grant(request: Request, body: c.Grant, doc: str):
        with tx(True) as db:
            person = auth.current(db, request)
            match_version(db, body.version)
            library.set_grant(db, person, doc, body.recipient, body.permission)
            return library.details(db, person, doc)

    @app.post("/api/ask")
    async def ask(request: Request, body: c.Question):
        with tx() as db:
            person = auth.current(db, request)
            rev = version(db)
            allowed = policy.visible(db, person, answers=True)

        def still_allowed():
            with tx() as check:
                return auth.current(check, request) == person and version(check) == rev

        require(not queue.locked(), 429, "질문을 처리하고 있습니다. 잠시 후 다시 시도하세요.")
        try:
            async with queue:
                ids, trace = await agents.retrieve(
                    body.question, allowed, ai, use_ai=body.ai, still_allowed=still_allowed
                )
        except PermissionError as err:
            raise Problem(409, "처리 중 권한이 변경됐습니다. 다시 질문해 주세요.") from err
        with tx(True) as db:
            require(auth.current(db, request) == person, 401, "로그인 상태를 확인해 주세요.")
            match_version(db, rev)
            rid = key()
            db.execute(
                "INSERT INTO questions(id,person,prompt,created,selected,version,trace) VALUES(?,?,?,?,?,?,?)",
                (rid, person, body.question, now(), dump(ids), rev, dump(trace)),
            )
            return answer(db, person, past(db, person, rid))

    @app.get("/api/history/{rid}")
    async def history(request: Request, rid: str):
        with tx() as db:
            person = auth.current(db, request)
            return answer(db, person, past(db, person, rid))

    @app.put("/api/history/{rid}")
    async def favorite(request: Request, rid: str, body: c.Pin):
        with tx(True) as db:
            person = auth.current(db, request)
            past(db, person, rid)
            db.execute(
                "UPDATE questions SET pinned=? WHERE id=? AND person=?", (body.pinned, rid, person)
            )
        return {"ok": True}

    @app.delete("/api/history/{rid}")
    async def delete_question(request: Request, rid: str):
        with tx(True) as db:
            person = auth.current(db, request)
            past(db, person, rid)
            db.execute("DELETE FROM questions WHERE id=? AND person=?", (rid, person))
        return {"ok": True}

    @app.get("/api/policy")
    async def mapping(request: Request):
        with tx() as db:
            return policy.overview(db, auth.current(db, request))

    @app.post("/api/policy/preview")
    async def proposed(request: Request, body: c.Mapping):
        with tx(True) as db:
            return policy.preview(db, auth.current(db, request), body.model_dump())

    @app.post("/api/policy/apply")
    async def publish(request: Request, body: c.Apply):
        with tx(True) as db:
            return policy.apply(db, auth.current(db, request), body.proposal)

    @app.get("/api/requests")
    async def requests(request: Request):
        with tx() as db:
            return library.requests_for(db, auth.current(db, request))

    @app.post("/api/requests")
    async def ticket(request: Request, body: c.Ticket):
        with tx(True) as db:
            return {
                "id": library.submit_request(db, auth.current(db, request), body.recipient, body.note)
            }

    @app.post("/api/requests/{ticket}")
    async def resolve(request: Request, ticket: str, body: c.Decision):
        with tx(True) as db:
            person = auth.current(db, request)
            match_version(db, body.version)
            library.resolve(db, person, ticket, body.decision, body.doc)
        return {"ok": True}

    @app.get("/")
    async def index():
        return FileResponse(static / "index.html")

    app.mount("/static", StaticFiles(directory=static))
    return app
