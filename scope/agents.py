"""A LangGraph pipeline where role outputs are non-authoritative, bounded references."""

import asyncio
import os
import time
from typing import TypedDict

from .engine import TAGS, validate_reply
from .search import find_candidates

for name in ("LANGCHAIN_TRACING", "LANGCHAIN_TRACING_V2", "LANGSMITH_TRACING", "LANGSMITH_TRACING_V2"):
    os.environ[name] = "false"


class State(TypedDict, total=False):
    question: str
    records: list
    plan: list
    select: list
    check: list
    pinned: bool
    selection: list


def compact_records(items):
    # No user identity, grade, ACL, internal identifiers or hidden records leave the authorization gate.
    return [
        {
            "id": i,
            "topic": d["topic"][:42],
            "title": d["title"][:65],
            "excerpt": d["body"][:170],
            "field": d["metric"][:30],
            "slot": d["slot"],
        }
        for i, d in enumerate(items, 1)
    ]


async def retrieve(question, allowed, runtime, *, use_ai, still_allowed):
    started = time.perf_counter()
    candidates, pinned = find_candidates(question, allowed)
    records = compact_records(candidates)
    spans = []

    def elapsed():
        return round(1000 * (time.perf_counter() - started))

    async def ask_agent(state, role):
        first = elapsed()
        if not still_allowed():
            raise PermissionError("session or version changed")
        payload = {"question": question, "records": records, "plan": state.get("plan", [])}
        span = {"agent": role, "model": runtime.role_model(role), "start_ms": first, "status": "ok"}
        try:
            raw = await asyncio.wait_for(runtime.call(role, payload), timeout=125)
            value = validate_reply(raw, len(records))
            refs = value.pop("refs")
            span.update(value)
        except Exception:
            # A failed selector cannot supply data, alter permissions, or erase exact matches.
            refs = []
            span["status"] = "unavailable"
        span["duration_ms"] = elapsed() - first
        spans.append(span)
        return {role: refs}

    def bind(role):
        async def invoke(s):
            return await ask_agent(s, role)

        return invoke

    def decide(s):
        # Exact field matches remain mandatory. Three selectors can rank them and
        # find semantic matches by agreement when there is no precise lexical hit.
        votes = {i: sum(i in s.get(k, []) for k in TAGS) for i in range(1, len(records) + 1)}
        pool = [i for i in votes if pinned or (votes[i] >= 2 and i in s.get("check", []))]
        return {"selection": sorted(pool, key=lambda i: (-votes[i], i))}

    mode = "extract"
    if candidates and use_ai and runtime.enabled:
        from langgraph.graph import END, START, StateGraph

        graph = StateGraph(State)
        for role in TAGS:
            graph.add_node(role, bind(role))
        graph.add_node("decide", decide)
        graph.add_edge(START, "plan")
        for role in ("select", "check"):
            graph.add_edge("plan", role)
        graph.add_edge(["select", "check"], "decide")
        graph.add_edge("decide", END)
        state = await graph.compile().ainvoke(
            {"question": question, "records": records, "pinned": pinned}
        )
        selection = state["selection"]
        mode = "assisted" if all(s["status"] == "ok" for s in spans) else "limited"
    else:
        selection = list(range(1, len(records) + 1)) if pinned else []
    return [candidates[i - 1]["id"] for i in selection], {
        "mode": mode,
        "duration_ms": elapsed(),
        "spans": sorted(spans, key=lambda x: x["start_ms"]),
    }
