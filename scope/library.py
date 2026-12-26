"""Publishing, named sharing and internal permission requests. No messages leave this app."""

from .db import key, match_version, now, record, require, rows
from .policy import document, identity, visible

FIELDS = (
    "title",
    "topic",
    "body",
    "keywords",
    "slot",
    "amount",
    "metric",
    "grade_id",
    "access",
    "published",
)


def details(db, person, doc):
    item = document(db, person, doc)
    if item["permission"] == "owner":
        item["shares"] = rows(
            db, "SELECT person,permission FROM grants WHERE doc=? ORDER BY person", (doc,)
        )
    return item


def save(db, person, body, doc=None):
    me = identity(db, person)
    match_version(db, body["version"])
    target = db.execute("SELECT priority FROM grades WHERE id=?", (body["grade_id"],)).fetchone()
    require(
        target and target[0] <= me["priority"],
        403,
        "현재 권한으로 열 수 있는 등급만 지정할 수 있습니다.",
    )
    if body["slot"] is not None:
        require(body["amount"] is not None and body["metric"], 422, "금액과 항목명을 입력하세요.")
    else:
        require(
            body["amount"] is None and not body["metric"], 422, "금액 항목에는 A 또는 B가 필요합니다."
        )
    params = [body[x] for x in FIELDS]
    if doc:
        old = document(db, person, doc)
        require(old["permission"] in ("edit", "owner"))
        if old["permission"] != "owner":
            require(
                all(old[x] == body[x] for x in ("grade_id", "access")),
                403,
                "공개 범위와 등급은 소유자만 바꿀 수 있습니다.",
            )
        db.execute(
            f"""UPDATE docs SET {",".join(k + "=?" for k in FIELDS)},rev=rev+1,updated=? WHERE id=?""",
            [*params, now(), doc],
        )
    else:
        doc = key()
        db.execute(
            f"""INSERT INTO docs(id,owner,team,updated,{",".join(FIELDS)})
            VALUES(?,?,?, ?,{",".join("?" for _ in FIELDS)})""",
            [doc, person, me["team"], now(), *params],
        )
    record(
        db,
        person,
        "document",
        {
            "doc": doc,
            "published": body["published"],
            "grade_id": body["grade_id"],
            "access": body["access"],
        },
    )
    return details(db, person, doc)


def set_grant(db, person, doc, recipient, right):
    item = document(db, person, doc)
    require(item["permission"] == "owner")
    require(
        recipient != item["owner"] and recipient != person,
        422,
        "원 소유자와 자신의 역할은 여기서 바꿀 수 없습니다.",
    )
    found = db.execute("SELECT id FROM people WHERE id=?", (recipient,)).fetchone()
    require(found, 404, "계정을 확인하세요.")
    if right:
        # Access and clearance are cumulative. A named share cannot lift the grade floor.
        require(
            identity(db, recipient)["priority"] >= item["priority"],
            409,
            "상대방의 보안등급이 부족합니다. 보안 관리자에게 등급 검토를 요청하세요.",
        )
        db.execute(
            """INSERT INTO grants(doc,person,permission) VALUES(?,?,?)
             ON CONFLICT(doc,person) DO UPDATE SET permission=excluded.permission""",
            (doc, recipient, right),
        )
    else:
        db.execute("DELETE FROM grants WHERE doc=? AND person=?", (doc, recipient))
    record(db, person, "grant", {"doc": doc, "recipient": recipient, "permission": right})


def requests_for(db, person):
    return rows(
        db,
        """SELECT r.id,r.creator,r.recipient,r.state,r.note,r.created,r.resolved,
        f.name AS sender,t.name AS receiver FROM requests r
        JOIN people f ON f.id=r.creator JOIN people t ON t.id=r.recipient
        WHERE r.creator=? OR r.recipient=? ORDER BY r.created DESC""",
        (person, person),
    )


def submit_request(db, person, recipient, note):
    require(
        person != recipient and db.execute("SELECT 1 FROM people WHERE id=?", (recipient,)).fetchone(),
        422,
        "받는 사람을 확인하세요.",
    )
    require(
        db.execute(
            "SELECT COUNT(*) FROM requests WHERE creator=? AND state='pending'", (person,)
        ).fetchone()[0]
        < 25,
        429,
        "처리를 기다리는 요청이 많습니다.",
    )
    req = key()
    db.execute(
        "INSERT INTO requests(id,creator,recipient,note,created) VALUES(?,?,?,?,?)",
        (req, person, recipient, note, now()),
    )
    record(db, person, "request", {"ticket": req, "state": "pending"}, change=False)
    return req


def resolve(db, person, ticket, decision, doc):
    row = db.execute(
        "SELECT * FROM requests WHERE id=? AND (creator=? OR recipient=?)", (ticket, person, person)
    ).fetchone()
    require(row, 404, "요청을 찾을 수 없습니다.")
    require(row["state"] == "pending", 409, "이미 처리한 요청입니다.")
    if decision == "cancelled":
        require(person == row["creator"])
    else:
        require(person == row["recipient"])
        if decision == "granted":
            item = document(db, person, doc)
            require(
                item["permission"] == "owner" and item["published"],
                403,
                "직접 소유한 게시 문서만 공유할 수 있습니다.",
            )
            require(not visible(db, row["creator"], doc), 409, "이미 열람할 수 있는 문서입니다.")
            set_grant(db, person, doc, row["creator"], "read")
    db.execute("UPDATE requests SET state=?,resolved=? WHERE id=?", (decision, now(), ticket))
    record(db, person, "request", {"ticket": ticket, "state": decision}, change=False)
