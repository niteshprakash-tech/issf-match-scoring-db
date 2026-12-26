import random

import pytest

from issf_db import api
from issf_db.scoring import ScoreError


@pytest.fixture
def comp(conn):
    api.add_event(conn, "AP60M")
    api.add_event(conn, "AR60W")
    api.add_competition(conn, "T1", "Rule Example Cup", "Test Range", "2026-12-01", 6290, 6340)
    return conn


def _sorted(ranked):
    return sorted((r.rank, r.result.athlete) for r in ranked)


def test_sql_view_matches_python_on_integer_ties(comp):
    api.add_entry(comp, "T1", "AP60M", "Athlete 01", "AAA", series_integer=[96, 97, 95, 96, 98, 97], inner_tens=18)
    api.add_entry(comp, "T1", "AP60M", "Athlete 02", "BBB", series_integer=[97, 96, 96, 95, 97, 98], inner_tens=21)
    api.add_entry(comp, "T1", "AP60M", "Athlete 03", "CCC", series_integer=[97, 96, 96, 95, 97, 98], inner_tens=21)
    py = api.qualification(comp, "T1", "AP60M")
    assert _sorted(py) == api.qualification_sql(comp, "T1", "AP60M")
    assert [r.rank for r in py] == [1, 1, 3]


def test_sql_view_matches_python_on_random_decimal_field(comp):
    rng = random.Random(7)
    for i in range(1, 31):
        # coarse values so that equal totals and series ties really occur
        series = [rng.choice([1030, 1035, 1040, 1045]) for _ in range(6)]
        api.add_entry(comp, "T1", "AR60W", f"Athlete {i:02d}", "XXX",
                      series_decimal=series, inner_tens=rng.randint(20, 50))
    py = api.qualification(comp, "T1", "AR60W")
    assert _sorted(py) == api.qualification_sql(comp, "T1", "AR60W")


def test_entry_from_shots_stores_both_scorings(comp):
    shots = [105] * 10 + [98] * 50      # 10.5 x10, 9.8 x50
    eid = api.add_entry(comp, "T1", "AP60M", "Athlete 04", "DDD", shots=shots)
    row = comp.execute("SELECT SUM(decimal_tenths), SUM(integer_points) FROM series WHERE entry_id=?",
                       (eid,)).fetchone()
    assert tuple(row) == (5950, 550)
    assert comp.execute("SELECT COUNT(*) FROM shot WHERE entry_id=?", (eid,)).fetchone()[0] == 60


def test_integer_event_refuses_decimal_only_series(comp):
    with pytest.raises(ScoreError, match="integer-scored"):
        api.add_entry(comp, "T1", "AP60M", "Athlete 05", "EEE", series_decimal=[950] * 6)


def test_bad_entry_is_rolled_back(comp):
    with pytest.raises(ScoreError):
        api.add_entry(comp, "T1", "AR60W", "Athlete 06", "FFF",
                      series_decimal=[1000] * 6, printed_total_tenths=6001)
    assert comp.execute("SELECT COUNT(*) FROM entry").fetchone()[0] == 0
