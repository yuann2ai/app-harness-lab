"""Exhaustive tests for rank vs immutable ID and presentation label."""

from itertools import permutations

from scope import policy
from scope.db import Database, version
from scope.fixtures import USERS


def test_every_rank_order_and_pair_with_effect_preview(tmp_path):
    store = Database(tmp_path / "matrix.sqlite3", demo=True)
    ids = tuple(range(1, 6))
    members = {u[0]: grade for u, grade in zip(USERS, ids, strict=True)}
    with store.transaction(True) as db:
        # The same classification scope for every row isolates the effect of rank.
        for doc in ids:
            db.execute(
                """INSERT INTO docs(id,owner,team,updated,title,topic,body,keywords,grade_id,access,published,metric)
                    VALUES(?, 'admin','테스트','2026-01-01','연습','표','등급 검증','',?,'organization',1,'')""",
                (f"matrix-{doc}", doc),
            )

        def pairs():
            return {(person, d["id"]) for person in members for d in policy.visible(db, person)}

        before = pairs()
        count = 0
        for order in permutations(ids):
            # Rotate labels in the opposite direction: lexical order also must have no effect.
            grades = [{"id": i, "label": f"L{6 - order[i - 1]}", "priority": order[i - 1]} for i in ids]
            draft = {"grades": grades, "assignments": members, "version": version(db)}
            proposed = policy.preview(db, "admin", draft)
            policy.apply(db, "admin", proposed["proposal"])
            after = pairs()
            assert proposed["impact"]["gained"] == len(after - before)
            assert proposed["impact"]["lost"] == len(before - after)
            for actor, user in members.items():
                for doc in ids:
                    expected = order[user - 1] >= order[doc - 1]
                    assert ((actor, f"matrix-{doc}") in after) == expected, (order, actor, doc)
                    count += 1
            before = after
        assert count == 3000
