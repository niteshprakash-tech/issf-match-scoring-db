from pathlib import Path

import pytest

from issf_db import api, loader

DATA = Path(__file__).resolve().parents[1] / "data"


@pytest.fixture
def loaded(conn):
    loader.load_all(conn, DATA)
    return conn


def test_real_2019_results_load_and_add_up(loaded):
    rows = loaded.execute(
        "SELECT competition_id, total FROM v_qualification WHERE athlete = 'Nitesh Prakash' "
        "ORDER BY competition_id").fetchall()
    assert {r[0]: r[1] for r in rows} == {
        "IS19-D1": 5834, "IS19-D2": 5818, "IS19-D3": 5769, "MC19-D1": 5878, "MC19-D2": 5665}


def test_gap_to_cut_view_on_real_results(loaded):
    r = loaded.execute("SELECT * FROM v_gap_to_cut WHERE competition_id = 'MC19-D1'").fetchone()
    assert r["gap_to_cut_tenths"] == 6255 - 5878          # 37.7 points
    assert r["gap_to_winner_tenths"] == 6304 - 5878       # 42.6 points
    assert r["gap_to_cut_per_series"] == pytest.approx(6.28, abs=0.01)


def test_tampered_real_row_is_refused(conn, tmp_path):
    text = (DATA / "nitesh_2019.csv").read_text().replace("587.8", "588.8")
    bad = tmp_path / "bad.csv"
    bad.write_text(text)
    with pytest.raises(ValueError, match="printed total"):
        loader.load_nitesh_2019(conn, bad)


def test_rule_example_pistol_ranking(loaded):
    ranked = api.qualification(loaded, "RX-AP", "AP60M")
    names = [r.result.athlete for r in ranked]
    assert names[:4] == ["Athlete 05", "Athlete 02", "Athlete 01", "Athlete 04"]
    assert ranked[2].decided_by == "inner tens"
    assert ranked[3].decided_by == "inner tens" and ranked[4].decided_by == "series 5"
    assert [(r.rank, r.result.athlete) for r in ranked] == \
        sorted(api.qualification_sql(loaded, "RX-AP", "AP60M"))


def test_rule_example_final_with_shoot_off(loaded):
    places = api.final(loaded, "RX-AR", "AR60W")
    assert places[-1].place == 8 and places[-1].shoot_off == (97,)
    assert places[0].after_shot == 24 and len(places) == 8


def test_no_other_real_names_in_fixtures():
    text = (DATA / "rule_examples.json").read_text()
    import json, re
    names = set(json.loads(text)["final"]["nations"]) | {
        q["athlete"] for q in json.loads(text)["qualification"]}
    assert all(re.fullmatch(r"Athlete \d{2}", n) for n in names)
