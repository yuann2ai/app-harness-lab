"""The application owns this SQLite database. Demo and account workspaces never mix."""

import json
import secrets
import sqlite3
from contextlib import contextmanager
from datetime import UTC, datetime
from pathlib import Path

from .fixtures import seed


class Problem(Exception):
    def __init__(self, code: int, text: str):
        super().__init__(text)
        self.code = code
        self.text = text


def require(condition, code=403, text="이 작업을 수행할 권한이 없습니다."):
    if not condition:
        raise Problem(code, text)


def key():
    return secrets.token_hex(16)


def now():
    return datetime.now(UTC).isoformat(timespec="microseconds")


def dump(x):
    return json.dumps(x, ensure_ascii=False, allow_nan=False, separators=(",", ":"))


class Database:
    def __init__(self, path, demo=False):
        self.path = Path(path).resolve()
        self.demo = demo
        self.path.parent.mkdir(parents=True, exist_ok=True)
        with self.transaction(write=True) as db:
            db.executescript(Path(__file__).with_name("schema.sql").read_text(encoding="utf8"))
            db.execute("BEGIN IMMEDIATE")
            settings = db.execute("SELECT * FROM settings").fetchone()
            if settings:
                if bool(settings["demo"]) != demo:
                    raise RuntimeError("데모와 업무 계정의 데이터는 별도 경로를 사용하세요.")
                return
            db.execute("INSERT INTO settings(id,demo) VALUES(1,?)", (demo,))
            for i in range(1, 6):
                db.execute("INSERT INTO grade_ids VALUES(?,?)", (i, str(i)))
                db.execute("INSERT INTO mappings VALUES(1,?,?,?)", (i, f"A{chr(64 + i)}1", i))
            if demo:
                seed(db)

    @contextmanager
    def transaction(self, write=False):
        db = sqlite3.connect(self.path, timeout=6, isolation_level=None)
        db.row_factory = sqlite3.Row
        try:
            db.execute("PRAGMA foreign_keys=ON")
            db.execute("BEGIN IMMEDIATE" if write else "BEGIN")
            yield db
            db.commit()
        except BaseException:
            db.rollback()
            raise
        finally:
            db.close()


def rows(db, sql, args=()):
    return [dict(row) for row in db.execute(sql, args)]


def version(db):
    return db.execute("SELECT version FROM settings WHERE id=1").fetchone()[0]


def match_version(db, revision):
    require(
        version(db) == revision, 409, "권한 또는 문서가 변경됐습니다. 최신 상태에서 다시 확인하세요."
    )


def record(db, actor, action, details, change=True):
    if change:
        db.execute("UPDATE settings SET version=version+1 WHERE id=1")
    db.execute(
        "INSERT INTO events(created,actor,action,details,version) VALUES(?,?,?,?,?)",
        (now(), actor, action, dump(details), version(db)),
    )
