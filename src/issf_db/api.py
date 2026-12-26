"""Python API over the database: insert results and read rankings."""

from __future__ import annotations

import sqlite3

from .finals import FinalPlace, run_final
from .ranking import QualResult, Ranked, rank
from .scoring import ScoreError, check_series, series_from_shots

EVENTS = {
    # code: (discipline, gender, scoring)
    "AR60M": ("AIR_RIFLE", "M", "DECIMAL"),
    "AR60W": ("AIR_RIFLE", "W", "DECIMAL"),
    "AP60M": ("AIR_PISTOL", "M", "INTEGER"),
    "AP60W": ("AIR_PISTOL", "W", "INTEGER"),
}


def add_event(conn: sqlite3.Connection, code: str) -> None:
    discipline, gender, scoring = EVENTS[code]
    conn.execute("INSERT OR IGNORE INTO event VALUES (?,?,?,60,?)",
                 (code, discipline, gender, scoring))


def add_competition(conn, competition_id, name, venue, match_date,
                    finals_cut_tenths=None, winner_qual_tenths=None) -> None:
    conn.execute("INSERT INTO competition VALUES (?,?,?,?,?,?)",
                 (competition_id, name, venue, match_date,
                  finals_cut_tenths, winner_qual_tenths))


def athlete_id(conn, display_name: str, nation: str) -> int:
    row = conn.execute("SELECT athlete_id FROM athlete WHERE display_name = ?",
                       (display_name,)).fetchone()
    if row:
        return row[0]
    return conn.execute("INSERT INTO athlete (display_name, nation) VALUES (?,?)",
                        (display_name, nation)).lastrowid


def _scoring(conn, event_code: str) -> str:
    row = conn.execute("SELECT scoring FROM event WHERE event_code = ?", (event_code,)).fetchone()
    if row is None:
        raise ScoreError(f"unknown event {event_code}")
    return row[0]


def add_entry(conn, competition_id: str, event_code: str, athlete: str, nation: str, *,
              series_decimal: list[int] | None = None,
              series_integer: list[int] | None = None,
              shots: list[int] | None = None,
              inner_tens: int | None = None,
              printed_total_tenths: int | None = None) -> int:
    """Insert one athlete's qualification.

    Give either six decimal series (tenths), six integer series, or 60 shots
    (tenths), from which both series totals are derived. Decimal series are
    checked against the printed total when one is given.
    """
    if shots is not None:
        derived = series_from_shots(shots)
        series_decimal = [s.decimal_tenths for s in derived]
        series_integer = [s.integer_points for s in derived]
    if series_decimal is None and series_integer is None:
        raise ScoreError("no scores given")
    if series_decimal is not None:
        check_series(series_decimal, printed_total_tenths)
    if series_integer is not None and len(series_integer) != 6:
        raise ScoreError("expected 6 integer series")
    if _scoring(conn, event_code) == "INTEGER" and series_integer is None:
        raise ScoreError(f"{event_code} is integer-scored: integer series or shots needed")

    with conn:
        aid = athlete_id(conn, athlete, nation)
        eid = conn.execute(
            "INSERT INTO entry (competition_id, event_code, athlete_id, inner_tens) VALUES (?,?,?,?)",
            (competition_id, event_code, aid, inner_tens)).lastrowid
        for n in range(6):
            conn.execute("INSERT INTO series VALUES (?,?,?,?)",
                         (eid, n + 1,
                          series_decimal[n] if series_decimal else None,
                          series_integer[n] if series_integer else None))
        if shots is not None:
            conn.executemany("INSERT INTO shot (entry_id, shot_no, decimal_tenths) VALUES (?,?,?)",
                             [(eid, n, s) for n, s in enumerate(shots, 1)])
    return eid


def qualification(conn, competition_id: str, event_code: str) -> list[Ranked]:
    """Rank an event in Python from the v_qualification view."""
    scoring = _scoring(conn, event_code)
    rows = conn.execute(
        "SELECT athlete, nation, inner_tens, s1, s2, s3, s4, s5, s6 FROM v_qualification "
        "WHERE competition_id = ? AND event_code = ? AND series_count = 6",
        (competition_id, event_code)).fetchall()
    results = [QualResult(r["athlete"], tuple(r[f"s{i}"] for i in range(1, 7)),
                          r["inner_tens"], r["nation"]) for r in rows]
    return rank(results, scoring)


def qualification_sql(conn, competition_id: str, event_code: str) -> list[tuple[int, str]]:
    """The same ranking as computed by the v_qualification_rank SQL view."""
    return [(r["qual_rank"], r["athlete"]) for r in conn.execute(
        "SELECT qual_rank, athlete FROM v_qualification_rank "
        "WHERE competition_id = ? AND event_code = ? ORDER BY qual_rank, athlete",
        (competition_id, event_code))]


def add_final(conn, competition_id: str, event_code: str,
              shots: dict[str, list[int]], nations: dict[str, str],
              shoot_offs: dict[int, dict[str, list[int]]] | None = None) -> None:
    """Store finalists' shots (tenths) and any shoot-off shots."""
    with conn:
        for athlete, values in shots.items():
            aid = athlete_id(conn, athlete, nations[athlete])
            conn.executemany("INSERT INTO final_shot VALUES (?,?,?,?,?)",
                             [(competition_id, event_code, aid, n, v)
                              for n, v in enumerate(values, 1)])
        for stage, per_athlete in (shoot_offs or {}).items():
            for athlete, values in per_athlete.items():
                aid = athlete_id(conn, athlete, nations[athlete])
                conn.executemany("INSERT INTO final_shoot_off VALUES (?,?,?,?,?,?)",
                                 [(competition_id, event_code, int(stage), aid, n, v)
                                  for n, v in enumerate(values, 1)])


def final(conn, competition_id: str, event_code: str) -> list[FinalPlace]:
    """Read a stored final and play out its elimination sequence."""
    shots: dict[str, list[int]] = {}
    for r in conn.execute(
            "SELECT a.display_name, f.decimal_tenths FROM final_shot f "
            "JOIN athlete a ON a.athlete_id = f.athlete_id "
            "WHERE f.competition_id = ? AND f.event_code = ? ORDER BY a.display_name, f.shot_no",
            (competition_id, event_code)):
        shots.setdefault(r[0], []).append(r[1])
    shoot_offs: dict[int, dict[str, list[int]]] = {}
    for r in conn.execute(
            "SELECT s.after_shot, a.display_name, s.decimal_tenths FROM final_shoot_off s "
            "JOIN athlete a ON a.athlete_id = s.athlete_id "
            "WHERE s.competition_id = ? AND s.event_code = ? ORDER BY s.after_shot, a.display_name, s.seq",
            (competition_id, event_code)):
        shoot_offs.setdefault(r[0], {}).setdefault(r[1], []).append(r[2])
    return run_final(shots, shoot_offs)
