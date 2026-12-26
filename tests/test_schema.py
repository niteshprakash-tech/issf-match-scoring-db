import sqlite3

import pytest


def _base(conn):
    conn.execute("INSERT INTO competition VALUES ('C1','Test Cup','Nowhere','2026-01-01',NULL,NULL)")
    conn.execute("INSERT INTO event VALUES ('AR60M','AIR_RIFLE','M',60,'DECIMAL')")
    conn.execute("INSERT INTO athlete VALUES (1,'Athlete 01','AAA')")
    conn.execute("INSERT INTO entry VALUES (1,'C1','AR60M',1,NULL)")


def test_schema_is_idempotent(conn):
    from issf_db.db import init_db

    init_db(conn)  # second run must not fail
    tables = {r[0] for r in conn.execute("SELECT name FROM sqlite_master WHERE type='table'")}
    assert {"competition", "event", "athlete", "entry", "series", "shot"} <= tables


def test_check_constraints_reject_impossible_scores(conn):
    _base(conn)
    conn.execute("INSERT INTO shot VALUES (1,1,109,1)")      # 10.9 inner ten is fine
    bad = [
        ("INSERT INTO series VALUES (1,1,-1,NULL)", ()),      # negative series
        ("INSERT INTO series VALUES (1,2,1091,NULL)", ()),    # >109.0 for 10 shots
        ("INSERT INTO shot VALUES (1,2,110,0)", ()),          # shot above 10.9
        ("INSERT INTO shot VALUES (1,3,99,1)", ()),           # inner ten on a 9.9
    ]
    for sql, args in bad:
        with pytest.raises(sqlite3.IntegrityError):
            conn.execute(sql, args)


def test_entry_needs_existing_athlete(conn):
    _base(conn)
    with pytest.raises(sqlite3.IntegrityError):
        conn.execute("INSERT INTO entry VALUES (2,'C1','AR60M',99,NULL)")
