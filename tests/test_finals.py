"""Finals elimination with invented finalists."""

import pytest

from issf_db.finals import FinalTieError, run_final
from issf_db.scoring import ScoreError


def _field():
    # Athlete k shoots a constant 10.k for all 24 shots: 10.1 is worst, 10.8 best,
    # so eliminations go strictly in order of k.
    return {f"Athlete 0{k}": [100 + k] * 24 for k in range(1, 9)}


def test_elimination_order_and_stages():
    places = run_final(_field())
    assert [p.athlete for p in places] == [f"Athlete 0{k}" for k in range(8, 0, -1)]
    assert [p.after_shot for p in places] == [24, 24, 22, 20, 18, 16, 14, 12]
    eighth = places[-1]
    assert eighth.place == 8 and eighth.score_tenths == 12 * 101


def test_eliminated_athlete_needs_only_shots_up_to_elimination():
    field = _field()
    field["Athlete 01"] = field["Athlete 01"][:12]
    assert run_final(field)[-1].athlete == "Athlete 01"


def test_tie_without_shoot_off_is_reported():
    field = _field()
    field["Athlete 02"] = [101] * 24          # level with Athlete 01 after shot 12
    with pytest.raises(FinalTieError, match="after shot 12"):
        run_final(field)


def test_shoot_off_decides_elimination():
    field = _field()
    field["Athlete 02"] = [101] * 24
    places = run_final(field, {12: {"Athlete 01": [104], "Athlete 02": [99]}})
    assert places[-1].athlete == "Athlete 02" and places[-1].shoot_off == (99,)
    assert places[-2].athlete == "Athlete 01"


def test_gold_decided_after_shot_24():
    field = _field()
    # Athlete 07 trails Athlete 08 by 0.1 per shot until shot 22, then two 10.9s vs 9.0s
    field["Athlete 08"] = [108] * 22 + [90, 90]
    field["Athlete 07"] = [107] * 22 + [109, 109]
    places = run_final(field)
    assert places[0].athlete == "Athlete 07" and places[1].athlete == "Athlete 08"


def test_final_needs_eight_finalists():
    with pytest.raises(ScoreError):
        run_final({"Athlete 01": [100] * 24})
