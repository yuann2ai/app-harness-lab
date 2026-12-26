"""CLI. Nothing listens on a public interface and no background tasks are installed."""

import argparse
import asyncio
import getpass
import os
import sqlite3
from pathlib import Path

from .cluster import PORT, Runtime, peer_ip, worker
from .db import Database, Problem

PRIVATE = Path(".scope") / "company.sqlite3"
DEMO = Path(".scope") / "demo.sqlite3"


def main():
    for flag in (
        "LANGCHAIN_TRACING",
        "LANGCHAIN_TRACING_V2",
        "LANGSMITH_TRACING",
        "LANGSMITH_TRACING_V2",
    ):
        os.environ[flag] = "false"
    cli = argparse.ArgumentParser(prog="python -m scope")
    sub = cli.add_subparsers(dest="command", required=True)
    w = sub.add_parser("worker")
    w.add_argument("role", choices=["plan", "check"])
    w.add_argument("--coordinator", required=True)
    w.add_argument("--port", type=int, default=PORT)
    public = sub.add_parser("public-demo", help="Temporary visitor spaces behind an HTTPS tunnel")
    public.add_argument("--hostname", required=True)
    public.add_argument("--port", type=int, default=8912)
    public.add_argument("--relay-socket", type=Path)
    user = sub.add_parser("create-user")
    user.add_argument("--db", type=Path, default=PRIVATE)
    for field in ("login", "name", "team", "title"):
        user.add_argument("--" + field, required=True)
    user.add_argument("--grade", required=True, type=int, choices=range(1, 6))
    user.add_argument("--admin", action="store_true")
    app = sub.add_parser("serve")
    app.add_argument("--port", type=int, default=8912)
    app.add_argument("--db", type=Path)
    app.add_argument("--demo", action="store_true", help="Fictitious workspace with an account chooser")
    app.add_argument("--ai", choices=["off", "local", "cluster"], default="off")
    app.add_argument("--planner")
    app.add_argument("--reviewer")
    args = cli.parse_args()
    if args.command == "worker":
        asyncio.run(worker(args.role, peer_ip(args.coordinator), args.port))
        return
    if args.command == "create-user":
        from .auth import create_person

        for field in (args.name, args.login, args.team, args.title):
            if not field.strip() or len(field) > 64:
                cli.error("아이디, 이름, 팀과 직책은 1~64자로 입력하세요.")
        pw = getpass.getpass("비밀번호 (12자 이상) ")
        if pw != getpass.getpass("비밀번호 확인 "):
            cli.error("비밀번호가 다릅니다.")
        try:
            with Database(args.db).transaction(True) as db:
                create_person(
                    db,
                    args.login.strip(),
                    pw,
                    args.name.strip(),
                    args.title.strip(),
                    args.team.strip(),
                    args.grade,
                    args.admin,
                )
        except sqlite3.IntegrityError:
            cli.error("아이디를 확인하세요.")
        except Problem as err:
            cli.error(err.text)
        print("계정이 생성되었습니다.")
        return
    import uvicorn

    from .webapp import create_app

    if args.command == "public-demo":
        from .relay import PrivateRuntime

        runtime = PrivateRuntime(args.relay_socket) if args.relay_socket else None
        application = create_app(None, True, runtime, public_host=args.hostname)
        uvicorn.run(
            application, host="127.0.0.1", port=args.port, proxy_headers=False, access_log=False,
            server_header=False, limit_concurrency=96, timeout_keep_alive=5, ws="none",
        )
        return

    peers = {}
    if args.ai == "cluster":
        if not args.planner or not args.reviewer:
            cli.error("cluster 모드는 --planner 및 --reviewer가 필요합니다.")
        peers = {peer_ip(args.planner): "plan", peer_ip(args.reviewer): "check"}
    data = args.db or (DEMO if args.demo else PRIVATE)
    if not args.demo and not data.exists():
        cli.error("create-user로 첫 계정을 생성하거나 --demo로 체험 공간을 여세요.")
    runtime = Runtime(args.ai, peers)
    uvicorn.run(
        create_app(data, args.demo, runtime),
        host="127.0.0.1",
        port=args.port,
        access_log=False,
        proxy_headers=False,
    )


if __name__ == "__main__":
    main()
