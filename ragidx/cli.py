"""Command line entry point for ragidx."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from .store import build_index, connect, search


def cmd_build(args):
    try:
        stats = build_index(args.notes, args.db)
    except FileNotFoundError:
        print(f"notes directory not found: {args.notes}", file=sys.stderr)
        return 2
    print(json.dumps(stats, indent=2))
    return 0


def cmd_query(args):
    db = Path(args.db)
    if not db.exists():
        print(f"index not found: {db}", file=sys.stderr)
        return 2
    conn = connect(db)
    try:
        results = search(conn, args.text, top_k=args.top_k)
    finally:
        conn.close()
    if args.json:
        print(json.dumps(results, indent=2))
    else:
        for rank, item in enumerate(results, start=1):
            print(f"{rank}. {item['title']}  ({item['score']:.3f})")
            print(f"   {item['path']}")
    return 0 if results else 1


def build_parser():
    parser = argparse.ArgumentParser(
        prog="ragidx", description="Keyword index over local notes"
    )
    sub = parser.add_subparsers(dest="command", required=True)

    build = sub.add_parser("build", help="index a notes directory")
    build.add_argument("notes")
    build.add_argument("--db", default="idx.db")
    build.set_defaults(func=cmd_build)

    query = sub.add_parser("query", help="look up the top matching notes")
    query.add_argument("text")
    query.add_argument("--db", default="idx.db")
    query.add_argument("--top-k", type=int, default=5)
    query.add_argument("--json", action="store_true")
    query.set_defaults(func=cmd_query)
    return parser


def main(argv=None):
    parser = build_parser()
    args = parser.parse_args(argv)
    if getattr(args, "top_k", 1) < 1:
        parser.error("--top-k must be at least 1")
    return args.func(args)


if __name__ == "__main__":
    raise SystemExit(main())
