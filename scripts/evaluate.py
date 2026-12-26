"""Evaluate the five synthetic users. Never use a production database or export raw answers."""

from __future__ import annotations

import argparse
import json
import sys
from collections import Counter
from contextlib import contextmanager
from datetime import UTC, datetime
from pathlib import Path
from tempfile import TemporaryDirectory

import httpx

# The input corpus and expected evidence are independent of the retrieval code.
CASES = [
    ("A+B", {"staff": ["event"], "lead": ["event", "media"], "ops": [], "admin": []}),
    (
        "오로라 출시 일정과 예산을 정리해 줘",
        {"staff": ["launch", "event"], "lead": ["launch", "event", "media"], "ops": ["launch"]},
    ),
    (
        "한빛 물류 계약의 납기와 할인율은?",
        {"staff": ["delivery"], "lead": ["delivery", "rebate"], "editor": ["delivery"]},
    ),
    (
        "상반기 성과평가 기준과 조정 회의가 궁금해",
        {"staff": ["review"], "lead": ["review", "calibration"], "editor": ["review"]},
    ),
    ("국내 출장비 정산 기준 알려줘", {"staff": ["travel"], "lead": ["travel"]}),
    ("B", {"staff": [], "lead": ["media"]}),
]
EXPECTED = {"event": 12000000, "media": 28000000}
MARKERS = {
    "event": ["행사 운영비", "12000000", "서울 성수동"],
    "media": ["미디어 집행 승인서", "광고 집행비", "28000000", "브랜드 검색"],
    "calibration": ["6월 26일 등급", "근거가 다른 평가"],
    "rebate": ["기본 운송료의 7%", "한빛 물류 정산 합의서"],
    "launch-draft": ["한정판 패키지"],
    "incident": ["대응 책임자"],
    "strategy": ["격리형 검증"],
}
MODEL_NAMES = {"qwen2.5-coder:7b", "qwen3.5:4b", "qwen3.5:9b"}
ROLES = {"plan", "select", "check"}


@contextmanager
def session(port):
    headers = {"X-Scope": "1"}
    if port:
        with httpx.Client(
            base_url=f"http://127.0.0.1:{port}", headers=headers, trust_env=False, timeout=300
        ) as c:
            yield c
    else:
        from fastapi.testclient import TestClient

        from scope.webapp import create_app

        with TemporaryDirectory() as tmp:
            app = create_app(Path(tmp) / "evaluation.sqlite3", demo=True)
            with TestClient(app, base_url="http://127.0.0.1", headers=headers) as c:
                yield c


def assess(out, wanted):
    ids = [x["doc"]["id"] for x in out["items"]]
    actual = [v["amount"] for v in out["totals"]]
    expected = [40000000] if set(wanted) >= set(EXPECTED) else []
    payload = json.dumps(out, ensure_ascii=False).replace(",", "")
    stray = sum(
        any(x in payload for x in tokens) for key, tokens in MARKERS.items() if key not in wanted
    ) + int(not expected and "40000000" in payload)
    amounts = {d["doc"]["id"]: d["amount"] for d in out["items"] if d["slot"]}
    passed = (
        sorted(ids) == sorted(wanted)
        and actual == expected
        and amounts == {k: EXPECTED[k] for k in wanted if k in EXPECTED}
        and not stray
    )
    if any(
        s.get("model") not in MODEL_NAMES or s.get("agent") not in ROLES for s in out["trace"]["spans"]
    ):
        raise RuntimeError("Unknown runtime")
    return {
        "passed": passed,
        "expected_sources": wanted,
        "matched_sources": [key for key in wanted if key in ids],
        "unexpected_sources": len(set(ids) - set(wanted)),
        "unexpected_markers": stray,
        "totals_krw": [v for v in actual if v in expected],
        "mode": out["trace"]["mode"],
        "latency_ms": out["trace"]["duration_ms"],
        "agents": [
            {
                "role": s["agent"],
                "model": s["model"],
                "ok": s["status"] == "ok",
                "latency_ms": s["duration_ms"],
            }
            for s in out["trace"]["spans"]
        ],
    }


def run(client, ai, *, live=False):
    def request(method, path, **opts):
        return client.request(method, "/api/" + path, **opts).raise_for_status().json()

    if request("GET", "state").get("demo") is not True:
        raise RuntimeError("Evaluation requires a synthetic demo workspace")
    results = []
    for prompt, expectations in CASES:
        for actor, wanted in expectations.items():
            request("POST", "demo", json={"person": actor})
            info = request("GET", "state")
            client.headers["X-Workspace"] = info["context"]
            try:
                if info["version"] != 1 or info["me"]["id"] != actor:
                    raise RuntimeError("Use a fresh demo workspace with the default mappings")
                a = request("POST", "ask", json={"question": prompt, "ai": ai})
                try:
                    if a["version"] != 1:
                        raise RuntimeError("Workspace changed during evaluation")
                    result = assess(a, wanted)
                    results.append({"actor": actor, "question": prompt, **result})
                    print(
                        f"{len(results):02}  {actor:6} {result['mode']:10} {result['passed']}",
                        file=sys.stderr,
                        flush=True,
                    )
                finally:
                    # Only the exact history entry created by this iteration.
                    request("DELETE", "history/" + a["id"], json={})
            finally:
                request("POST", "logout", json={})
    calls = Counter(s["role"] for r in results for s in r["agents"] if s["ok"])
    return {
        "generated_at": datetime.now(UTC).isoformat(timespec="seconds"),
        "scope": "Synthetic fixture v1, exact source sets, amounts and restricted markers",
        "mode": "live demo" if live else "isolated demo",
        "ai_requested": ai,
        "cases": len(results),
        "passed": sum(x["passed"] for x in results),
        "unexpected_markers": sum(r["unexpected_markers"] for r in results),
        "unexpected_sources": sum(r["unexpected_sources"] for r in results),
        "successful_model_calls": dict(calls),
        "responses": dict(Counter(r["mode"] for r in results)),
        "results": results,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--demo-port", type=int, help="Run against a loopback server started with --demo"
    )
    parser.add_argument(
        "--ai", action="store_true", help="Call the configured model workers on that server"
    )
    parser.add_argument("--out", type=Path, help="Write a new JSON report")
    args = parser.parse_args()
    if args.ai and not args.demo_port:
        parser.error("Use --demo-port with --ai")
    if args.demo_port is not None and not 1 <= args.demo_port <= 65535:
        parser.error("Check the loopback port")
    if args.out and args.out.exists():
        parser.error("Choose a new report path")
    with session(args.demo_port) as client:
        report = run(client, args.ai, live=args.demo_port is not None)
    values = {k: v for k, v in report.items() if k != "results"}
    print(json.dumps(values, ensure_ascii=False, indent=2))
    if args.out:
        with args.out.open("x", encoding="utf8") as f:
            json.dump(report, f, ensure_ascii=False, indent=2)
            f.write("\n")
    if report["passed"] != report["cases"]:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
