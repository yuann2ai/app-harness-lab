"""Central SQL gates and versioned security labels. Identity, display and order are separate."""

import json
import re
import time

from .db import dump, key, match_version, record, require, rows, version

# All references to 'd' in a response (including AI candidates, drafts and previews)
# must go through the same clearance and scope gates. ACLs never bypass clearance.
RELATION = """
FROM people p CROSS JOIN docs d
LEFT JOIN grants g ON g.person=p.id AND g.doc=d.id
"""
SCOPE = """
(d.owner=p.id OR g.permission IN ('owner','edit')
 OR (d.published=1 AND (d.access='organization'
          OR (d.access='team' AND d.team=p.team) OR g.permission='read')))
"""
ROLE = """CASE WHEN d.owner=p.id THEN 'owner'
        WHEN g.permission IS NOT NULL THEN g.permission ELSE 'read' END"""
LEVELS = """JOIN grades pg ON pg.id=p.grade_id JOIN grades dg ON dg.id=d.grade_id"""


def identity(db, person):
    found = db.execute(
        """SELECT p.id,p.name,p.title,p.team,p.admin,p.grade_id,
        gr.label, gr.priority FROM people p JOIN grades gr ON p.grade_id=gr.id WHERE p.id=?""",
        (person,),
    ).fetchone()
    require(found, 401, "먼저 로그인해 주세요.")
    return dict(found)


def directory(db):
    return rows(db, "SELECT id,name,team,title FROM people ORDER BY team,name")


def grades(db):
    return rows(db, "SELECT id,original,label,priority FROM grades ORDER BY id")


def visible(db, person, doc=None, *, answers=False):
    """Filter before loading any content. Even an editor cannot cite drafts in an answer."""
    where = "p.id=? AND pg.priority>=dg.priority AND " + SCOPE
    params = [person]
    if doc is not None:
        where += " AND d.id=?"
        params.append(doc)
    if answers:
        where += " AND d.published=1"
    return rows(
        db,
        f"""SELECT d.*, dg.label, dg.priority, o.name as owner_name, {ROLE} AS permission
         {RELATION} {LEVELS} JOIN people o ON o.id=d.owner
         WHERE {where} ORDER BY d.updated DESC,d.id""",
        params,
    )


def document(db, person, doc):
    require(isinstance(doc, str) and doc, 422, "대상 문서를 선택하세요.")
    found = visible(db, person, doc)
    require(found, 404, "문서를 찾을 수 없습니다.")
    return found[0]


def require_admin(db, person):
    require(identity(db, person)["admin"] == 1)


def overview(db, person):
    me = identity(db, person)
    data = {"grades": grades(db), "version": version(db), "members": [], "audits": []}
    if me["admin"]:
        data["members"] = rows(
            db, "SELECT id,name,team,title,grade_id,admin FROM people ORDER BY team,name"
        )
        data["audits"] = rows(
            db,
            """SELECT e.id,e.action,e.created,p.name,e.version,e.details
            FROM events e JOIN people p ON e.actor=p.id ORDER BY e.id DESC LIMIT 50""",
        )
        for e in data["audits"]:
            # Audit readers need the action, not a second index of inaccessible documents.
            e["details"] = json.loads(e["details"]) if e["action"] == "policy" else {}
    return data


def validate(db, changes):
    entries = changes["grades"]
    require(
        len(entries) == 5 and {v["id"] for v in entries} == set(range(1, 6)),
        422,
        "기존 등급 ID 다섯 개가 필요합니다.",
    )
    labels = {e["label"].casefold() for e in entries}
    require(
        len(labels) == 5 and all(re.fullmatch(r"[가-힣a-zA-Z0-9_-]{1,16}", v["label"]) for v in entries),
        422,
        "등급명은 중복 없이 한글, 영문, 숫자, 밑줄, 하이픈 1~16자로 지정하세요.",
    )
    require(
        {v["priority"] for v in entries} == set(range(1, 6)),
        422,
        "실제 권한 순위는 1~5를 한 번씩 사용하세요.",
    )
    actual = {r[0] for r in db.execute("SELECT id FROM people")}
    assignments = changes["assignments"]
    require(
        set(assignments) == actual and all(x in range(1, 6) for x in assignments.values()),
        409,
        "사용자 목록 또는 배정이 바뀌었습니다. 새로고침 후 다시 시도하세요.",
    )


def impact(db, changes):
    """Consider only pairs which pass publication, team and invitation checks, without loading text."""
    old = {g["id"]: g["priority"] for g in grades(db)}
    new = {g["id"]: g["priority"] for g in changes["grades"]}
    result = {}
    pairs = db.execute(f"""SELECT p.id,p.name,p.grade_id AS user_grade,d.grade_id AS doc_grade
                           {RELATION} WHERE {SCOPE}""")
    for row in pairs:
        uid = row["id"]
        before = old[row["user_grade"]] >= old[row["doc_grade"]]
        after = new[changes["assignments"][uid]] >= new[row["doc_grade"]]
        if before != after:
            info = result.setdefault(uid, {"name": row["name"], "id": uid, "gained": 0, "lost": 0})
            info["gained" if after else "lost"] += 1
    people = list(result.values())
    return {
        "people": people,
        "gained": sum(r["gained"] for r in people),
        "lost": sum(r["lost"] for r in people),
    }


def preview(db, person, changes):
    require_admin(db, person)
    match_version(db, changes["version"])
    validate(db, changes)
    proposal = key()
    ts = int(time.time())
    db.execute("DELETE FROM proposals WHERE expires<=? OR actor=?", (ts, person))
    db.execute(
        "INSERT INTO proposals VALUES(?,?,?,?,?)",
        (proposal, person, version(db), ts + 300, dump(changes)),
    )
    return {"proposal": proposal, "impact": impact(db, changes)}


def apply(db, person, proposal):
    require_admin(db, person)
    row = db.execute(
        "SELECT * FROM proposals WHERE actor=? AND id=? AND expires>?",
        (person, proposal, int(time.time())),
    ).fetchone()
    require(row, 409, "미리보기가 만료됐습니다. 영향을 다시 확인해 주세요.")
    match_version(db, row["version"])
    data = json.loads(row["changes"])
    validate(db, data)
    impact_data = impact(db, data)
    current = grades(db)
    before = {r[0]: r[1] for r in db.execute("SELECT id,grade_id FROM people")}
    reassign = [
        {"person": p, "from": before[p], "to": v}
        for p, v in data["assignments"].items()
        if before[p] != v
    ]
    new_id = version(db) + 1
    db.executemany(
        "INSERT INTO mappings(map_id,grade_id,label,priority) VALUES(?,?,?,?)",
        [(new_id, g["id"], g["label"], g["priority"]) for g in data["grades"]],
    )
    db.executemany("UPDATE people SET grade_id=? WHERE id=?", [(r["to"], r["person"]) for r in reassign])
    db.execute("UPDATE settings SET map_id=? WHERE id=1", (new_id,))
    db.execute("DELETE FROM proposals WHERE actor=?", (person,))
    record(
        db,
        person,
        "policy",
        {
            "before": current,
            "after": grades(db),
            "assignments": reassign,
            "gained": impact_data["gained"],
            "lost": impact_data["lost"],
        },
    )
    return overview(db, person)
