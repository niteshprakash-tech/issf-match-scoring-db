"""Rule examples with invented athletes."""

from issf_db.ranking import QualResult, rank


def test_integer_tie_broken_by_inner_tens():
    a = QualResult("Athlete 01", (96, 97, 95, 96, 98, 97), inner_tens=18)
    b = QualResult("Athlete 02", (97, 96, 96, 95, 97, 98), inner_tens=21)
    r = rank([a, b], "INTEGER")
    assert [x.result.athlete for x in r] == ["Athlete 02", "Athlete 01"]
    assert r[1].decided_by == "inner tens" and r[1].rank == 2


def test_integer_then_last_series_backwards():
    # same total 579, same inner tens; series 6 equal, series 5 decides
    a = QualResult("Athlete 03", (95, 97, 96, 97, 96, 98), inner_tens=15)
    b = QualResult("Athlete 04", (97, 96, 96, 95, 97, 98), inner_tens=15)
    r = rank([a, b], "INTEGER")
    assert r[0].result.athlete == "Athlete 04"
    assert r[1].decided_by == "series 5"


def test_decimal_ignores_inner_tens_and_uses_last_series():
    a = QualResult("Athlete 05", (1040, 1035, 1042, 1038, 1041, 1044), inner_tens=40)
    b = QualResult("Athlete 06", (1035, 1040, 1042, 1038, 1040, 1045), inner_tens=10)
    assert a.total == b.total
    r = rank([a, b], "DECIMAL")
    assert r[0].result.athlete == "Athlete 06"
    assert r[1].decided_by == "series 6"


def test_complete_tie_shares_rank_and_next_rank_skips():
    s = (100, 100, 100, 100, 100, 100)
    rows = [QualResult("Athlete 07", s, 5), QualResult("Athlete 08", s, 5),
            QualResult("Athlete 09", (90,) * 6, 0)]
    r = rank(rows, "INTEGER")
    assert [x.rank for x in r] == [1, 1, 3]
    assert r[1].decided_by == "tie"


def test_missing_inner_tens_counts_as_zero():
    a = QualResult("Athlete 10", (95,) * 6, None)
    b = QualResult("Athlete 11", (95,) * 6, 1)
    assert rank([a, b], "INTEGER")[0].result.athlete == "Athlete 11"
