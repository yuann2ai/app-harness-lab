"""Search and deterministic, cited rendering over an already authorized snapshot."""

from __future__ import annotations

import re
import unicodedata
from collections import Counter, defaultdict


def normalize(text):
    return unicodedata.normalize("NFKC", text).casefold()


def compact(text):
    return re.sub(r"[^가-힣0-9a-z]", "", normalize(text))


def terms(text):
    return [x for x in re.findall(r"[a-z0-9가-힣]+", normalize(text)) if len(x) >= 2]


def contains(text, phrases):
    return any(x and x in text for x in phrases)


def explicit_slots(question):
    # English aliases can be followed by Korean particles, e.g. A와 B.
    q = normalize(question)
    return {x.upper() for x in re.findall(r"(?<![a-z0-9])([ab])(?![a-z0-9])", q)}


def sentences(d):
    return [s.strip() for s in re.split(r"(?<=[.?!。])\s+|\n+", d["body"]) if s.strip()]


def find_candidates(question, allowed):
    """A deterministic core for exact references, plus optional semantic retrieval."""
    q = compact(question)
    keys = explicit_slots(question)
    a = contains(q, ["행사비", "운영비", "쇼케이스", "행사운영", "대관", "오프라인행사"])
    b = contains(q, ["광고", "매체비", "캠페인비", "홍보비", "미디어집행", "마케팅비"])
    broad_cost = contains(
        q, ["예산", "금액", "비용", "총액", "합계", "총비용", "얼마", "전체비용", "지출", "원인가"]
    )
    overall = contains(q, ["전체예산", "예산총액", "총예산", "예산합계", "총비용", "둘다", "모두합"])
    topics = {
        d["topic"] for d in allowed if compact(d["topic"]) in q or contains(q, terms(d["topic"])[:1])
    }
    if not topics:
        topics = {d["topic"] for d in allowed if contains(q, terms(d["topic"])[1:])}
    if keys and not topics:
        topics = {d["topic"] for d in allowed if d["slot"]}
    tag_topics = {
        d["topic"]
        for d in allowed
        if contains(q, [compact(t) for t in d["keywords"].split(",") if len(compact(t)) > 1])
    }
    # Multiple projects may be explicitly mentioned. A broad word such as 정산 alone
    # must not pull another project into a request which already names a project.
    pool = [d for d in allowed if not topics or d["topic"] in topics]
    strong = []
    weak = []
    for d in pool:
        title = compact(d["title"])
        aliases = [compact(x) for x in d["keywords"].split(",") if len(compact(x)) >= 2]
        tag_hit = contains(q, aliases)
        strict = title in q or tag_hit
        score = 90 if title in q else 50 if tag_hit else 0
        slot = d["slot"]
        if slot:
            if keys:
                strict = slot in keys
                score = 120 if strict else 0
            elif (a or b) and not overall:
                strict = (slot == "A" and a) or (slot == "B" and b)
                score = 100 if strict else 0
            elif broad_cost and (topics or not tag_topics or d["topic"] in tag_topics):
                strict = True
                score = 75
            elif d["metric"] and compact(d["metric"]) in q:
                strict = True
                score = 85
        elif keys and not tag_hit and title not in q:
            continue
        if strict:
            strong.append((score, d))
        elif slot and (keys or a or b or broad_cost):
            continue
        elif contains(q, [t for t in terms(d["title"]) if t not in terms(d["topic"])]) or (
            topics
            and contains(q, ["현황", "정리", "알려", "요약", "전체", "상황", "계획", "준비", "브리핑"])
        ):
            weak.append(d)
    if strong:
        strong.sort(key=lambda pair: -pair[0])
        return [d for _, d in strong[:10]], True
    # No guessing a different answer for a deliberately narrow or missing request.
    if keys or a or b:
        return [], True
    if weak:
        overview = contains(q, ["현황", "요약", "브리핑", "전부", "관련문서", "모든", "상황", "전체"])
        return weak[:10], bool(overview or len(weak) == 1)
    if topics and any(q == compact(x) or q in terms(x) for x in topics):
        return pool[:10], True
    return pool[:10], False


def public_doc(item):
    return {
        key: item[key] for key in ("id", "title", "grade_id", "label", "topic", "team", "updated", "rev")
    }


def render(question, docs, selected, trace):
    """Selection may only control ordered IDs. Text and amounts are never model-generated."""
    index = {d["id"]: d for d in docs if d["published"]}
    # A truncated or ranked set can hide a duplicate from the answer renderer.
    components = Counter((d["topic"], d["owner"]) for d in index.values() if d["slot"])
    ordered = [index[x] for x in dict.fromkeys(selected) if x in index]
    lines = []
    money = defaultdict(list)
    for number, d in enumerate(ordered, 1):
        excerpt = sentences(d)[:2]
        text = " ".join(excerpt)[:470]
        if len(" ".join(excerpt)) > 470:
            text += "…"
        amount = d["amount"]
        lines.append(
            {
                "ref": number,
                "doc": public_doc(d),
                "text": text,
                "metric": d["metric"],
                "slot": d["slot"],
                "amount": amount,
            }
        )
        if d["slot"]:
            money[(d["topic"], d["owner"])].append((d, number))
    totals = []
    for (topic, owner), pairs in money.items():
        if components[topic, owner] == len(pairs) == 2 and {d["slot"] for d, _ in pairs} == {"A", "B"}:
            totals.append(
                {
                    "topic": topic,
                    "amount": sum(d["amount"] for d, _ in pairs),
                    "refs": [i for _, i in pairs],
                }
            )
    return {"question": question, "items": lines, "totals": totals, "trace": trace}


def text_answer(answer):
    if not answer["items"]:
        return "현재 열람 가능한 문서에서 질문에 맞는 근거를 찾지 못했습니다."
    pieces = []
    for total in answer["totals"]:
        pieces.append(f"{total['topic']} · 두 항목 합계 {total['amount']:,}원")
    for item in answer["items"]:
        heading = f"{item['metric']} {item['amount']:,}원\n" if item["slot"] else ""
        pieces.append(f"[{item['ref']}] {heading}{item['text']}")
    pieces.append(
        "근거 문서\n" + "\n".join(f"[{s['ref']}] {s['doc']['title']}" for s in answer["items"])
    )
    return "\n\n".join(pieces)
