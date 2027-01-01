"""jyotish: command line.

jyotish setup                         download the JPL ephemeris (once, ~32 MB)
jyotish serve [--port 8077]           the web app on this PC
jyotish kundli 1990-08-15 06:30 --place Delhi
jyotish panchang [--date 2026-12-28] --place Varanasi
jyotish match BRIDE_DATE TIME PLACE GROOM_DATE TIME PLACE
jyotish ask "मेरी साढ़ेसाती कब है?" --birth 1990-08-15 06:30 --place Delhi
jyotish corpus add FILE --source FILE.toml
jyotish corpus check ID --page PAGE --by REVIEWER
jyotish corpus list
"""

from __future__ import annotations

import argparse
import json
import sys
from datetime import date, datetime
from pathlib import Path
from zoneinfo import ZoneInfo

from . import ephemeris, kundli, matching, panchang, places, rag
from .knowledge import corpus


def _place(name: str) -> dict:
    hits = places.search(name)
    if not hits:
        sys.exit(f"unknown place {name!r}: use a city from places.py")
    return hits[0]


def _chart(d: str, t: str, place: str) -> kundli.Kundli:
    p = _place(place)
    moment = datetime.fromisoformat(f"{d}T{t}").replace(tzinfo=ZoneInfo(p["tz"]))
    return kundli.compute(moment, p["lat"], p["lon"], p["name"])


def _print(obj) -> None:
    sys.stdout.reconfigure(encoding="utf-8")
    print(json.dumps(obj, ensure_ascii=False, indent=1, default=str))


def main(argv: list[str] | None = None) -> None:
    ap = argparse.ArgumentParser(
        prog="jyotish", description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter
    )
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("setup")
    s = sub.add_parser("serve")
    s.add_argument("--port", type=int, default=8077)
    s.add_argument("--host", default="127.0.0.1")
    k = sub.add_parser("kundli")
    k.add_argument("date")
    k.add_argument("time")
    k.add_argument("--place", required=True)
    p = sub.add_parser("panchang")
    p.add_argument("--date")
    p.add_argument("--place", default="Delhi")
    m = sub.add_parser("match")
    for who in ("bride", "groom"):
        m.add_argument(f"{who}_date")
        m.add_argument(f"{who}_time")
        m.add_argument(f"{who}_place")
    a = sub.add_parser("ask")
    a.add_argument("question")
    a.add_argument("--birth", nargs=2, metavar=("DATE", "TIME"))
    a.add_argument("--place", default="Delhi")
    a.add_argument("--lang", default="hi")
    a.add_argument("--no-llm", action="store_true")
    c = sub.add_parser("corpus")
    csub = c.add_subparsers(dest="action", required=True)
    add = csub.add_parser("add")
    add.add_argument("file")
    add.add_argument("--source", required=True)
    check = csub.add_parser("check")
    check.add_argument("id")
    check.add_argument("--page", required=True)
    check.add_argument("--by", required=True)
    csub.add_parser("list")
    args = ap.parse_args(argv)

    if args.cmd == "setup":
        path = ephemeris.ensure_ephemeris()
        print(f"ephemeris ready: {path} ({path.stat().st_size // 1_000_000} MB)")
    elif args.cmd == "serve":
        import uvicorn

        ephemeris.ensure_ephemeris()
        uvicorn.run("jyotish_vidya.api:app", host=args.host, port=args.port, access_log=False)
    elif args.cmd == "kundli":
        _print(_chart(args.date, args.time, args.place).as_dict())
    elif args.cmd == "panchang":
        pl = _place(args.place)
        d = date.fromisoformat(args.date) if args.date else datetime.now(ZoneInfo(pl["tz"])).date()
        _print(panchang.compute(d, pl["lat"], pl["lon"], pl["tz"], pl["name"]))
    elif args.cmd == "match":
        _print(
            matching.match(
                _chart(args.bride_date, args.bride_time, args.bride_place),
                _chart(args.groom_date, args.groom_time, args.groom_place),
            )
        )
    elif args.cmd == "ask":
        ch = _chart(args.birth[0], args.birth[1], args.place) if args.birth else None
        _print(rag.answer(args.question, ch, lang=args.lang, use_llm=not args.no_llm))
    elif args.cmd == "corpus":
        if args.action == "add":
            _print(corpus.add(Path(args.file), Path(args.source)))
        elif args.action == "check":
            _print(corpus.check(args.id, args.page, args.by))
        else:
            _print(corpus.listing())


if __name__ == "__main__":
    main()
