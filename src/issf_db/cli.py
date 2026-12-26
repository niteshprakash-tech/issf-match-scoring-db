"""Command line: issf-db {init,load,ranking,final,gaps}."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

from . import api, loader
from .db import connect, init_db
from .scoring import fmt

DEFAULT_DB = "issf.db"
DEFAULT_DATA = Path(__file__).resolve().parents[2] / "data"


def _open(path: str):
    conn = connect(path)
    init_db(conn)
    return conn


def cmd_init(a) -> None:
    _open(a.db).close()
    print(f"schema ready in {a.db}")


def cmd_load(a) -> None:
    conn = _open(a.db)
    loader.load_all(conn, a.data)
    n = conn.execute("SELECT COUNT(*) FROM entry").fetchone()[0]
    print(f"loaded {n} qualification entries from {a.data}")


def cmd_ranking(a) -> None:
    conn = _open(a.db)
    scoring = conn.execute("SELECT scoring FROM event WHERE event_code = ?", (a.event,)).fetchone()
    if scoring is None:
        sys.exit(f"unknown event {a.event}")
    show = fmt if scoring[0] == "DECIMAL" else str
    print(f"{'Rk':>3}  {'Athlete':<16} {'Series':<36} {'Total':>6} {'X':>3}  Decided by")
    for r in api.qualification(conn, a.competition, a.event):
        q = r.result
        series = " ".join(f"{show(s):>5}" for s in q.series)
        print(f"{r.rank:>3}  {q.athlete:<16} {series:<36} {show(q.total):>6} "
              f"{q.inner_tens if q.inner_tens is not None else '-':>3}  {r.decided_by}")


def cmd_final(a) -> None:
    conn = _open(a.db)
    print(f"{'Pl':>3}  {'Athlete':<16} {'Score':>6}  Placed after")
    for p in api.final(conn, a.competition, a.event):
        extra = f" (shoot-off {' '.join(fmt(s) for s in p.shoot_off)})" if p.shoot_off else ""
        print(f"{p.place:>3}  {p.athlete:<16} {fmt(p.score_tenths):>6}  shot {p.after_shot}{extra}")


def cmd_gaps(a) -> None:
    conn = _open(a.db)
    print(f"{'Match':<24} {'Date':<10} {'Total':>6} {'Cut':>6} {'Gap':>5} {'/series':>7} "
          f"{'Winner':>6} {'Gap':>5}")
    for r in conn.execute("SELECT * FROM v_gap_to_cut WHERE athlete = ? ORDER BY match_date",
                          (a.athlete,)):
        print(f"{r['competition']:<24} {r['match_date']:<10} {fmt(r['total_tenths']):>6} "
              f"{fmt(r['finals_cut_tenths']):>6} {fmt(r['gap_to_cut_tenths']):>5} "
              f"{r['gap_to_cut_per_series']:>7.2f} {fmt(r['winner_qual_tenths']):>6} "
              f"{fmt(r['gap_to_winner_tenths']):>5}")


def main(argv: list[str] | None = None) -> None:
    p = argparse.ArgumentParser(prog="issf-db", description=__doc__)
    p.add_argument("--db", default=DEFAULT_DB, help=f"SQLite file (default {DEFAULT_DB})")
    sub = p.add_subparsers(dest="cmd", required=True)
    sub.add_parser("init", help="create tables and views").set_defaults(fn=cmd_init)
    s = sub.add_parser("load", help="load fixtures")
    s.add_argument("--data", default=str(DEFAULT_DATA))
    s.set_defaults(fn=cmd_load)
    for name, fn, help_ in (("ranking", cmd_ranking, "qualification ranking"),
                            ("final", cmd_final, "elimination final")):
        s = sub.add_parser(name, help=help_)
        s.add_argument("competition")
        s.add_argument("event")
        s.set_defaults(fn=fn)
    s = sub.add_parser("gaps", help="gap to finals cut and winner")
    s.add_argument("--athlete", default=loader.ATHLETE)
    s.set_defaults(fn=cmd_gaps)
    a = p.parse_args(argv)
    a.fn(a)


if __name__ == "__main__":
    main()
