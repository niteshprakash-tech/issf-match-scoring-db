import pytest

from issf_db.scoring import (ScoreError, check_series, fmt, integer_value,
                             series_from_shots, to_tenths)


def test_to_tenths_is_exact_and_rejects_hundredths():
    assert to_tenths("98.7") == 987
    assert to_tenths(100.9) == 1009
    assert to_tenths("10") == 100
    with pytest.raises(ScoreError):
        to_tenths("10.45")


def test_fmt_round_trips():
    assert fmt(5878) == "587.8"
    assert fmt(-627) == "-62.7"
    assert fmt(None) == "n/a"


@pytest.mark.parametrize("decimal,integer", [(109, 10), (100, 10), (99, 9), (0, 0)])
def test_integer_value_is_the_ring(decimal, integer):
    assert integer_value(decimal) == integer


def test_shot_out_of_range():
    with pytest.raises(ScoreError):
        integer_value(110)


def test_series_from_shots_decimal_and_integer_totals():
    # series 1: ten shots of 10.4 -> 104.0 decimal, 100 integer; others 9.6 -> 96.0 / 90
    shots = [104] * 10 + [96] * 50
    series = series_from_shots(shots)
    assert series[0].decimal_tenths == 1040 and series[0].integer_points == 100
    assert all(s.decimal_tenths == 960 and s.integer_points == 90 for s in series[1:])


def test_check_series_matches_printed_total():
    # Meyton Cup 2019 day 1 (real result list)
    series = [to_tenths(v) for v in ("97.9", "97.3", "100.9", "95.1", "98.6", "98.0")]
    assert check_series(series, to_tenths("587.8")) == 5878
    with pytest.raises(ScoreError, match="printed total"):
        check_series(series, to_tenths("587.9"))


def test_check_series_rejects_impossible_series():
    with pytest.raises(ScoreError):
        check_series([1091, 0, 0, 0, 0, 0])
