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


@pytest.mark.parametrize("tenths", [-1, 1091])
def test_series_decimal_out_of_range_rejected(conn, tenths):
    _base(conn)
    with pytest.raises(sqlite3.IntegrityError):
        conn.execute("INSERT INTO series VALUES (1,1,?,NULL)", (tenths,))


def test_shot_above_ten_point_nine_rejected(conn):
    _base(conn)
    conn.execute("INSERT INTO shot VALUES (1,1,109,1)")
    with pytest.raises(sqlite3.IntegrityError):
        conn.execute("INSERT INTO shot VALUES (1,2,110,0)")


def test_inner_ten_flag_requires_a_ten(conn):
    _base(conn)
    with pytest.raises(sqlite3.IntegrityError):
        conn.execute("INSERT INTO shot VALUES (1,1,99,1)")


def test_entry_needs_existing_athlete(conn):
    _base(conn)
    with pytest.raises(sqlite3.IntegrityError):
        conn.execute("INSERT INTO entry VALUES (2,'C1','AR60M',99,NULL)")
