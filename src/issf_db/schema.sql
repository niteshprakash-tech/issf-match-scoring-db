-- ISSF 10m match scoring database (SQLite).
-- All scores are stored as integers in TENTHS of a point (98.7 -> 987) so that
-- totals and comparisons are exact; the views divide by 10.0 for display.

PRAGMA foreign_keys = ON;

CREATE TABLE IF NOT EXISTS competition (
    competition_id  TEXT PRIMARY KEY,           -- e.g. 'MC19-D1'
    name            TEXT NOT NULL,
    venue           TEXT NOT NULL,
    match_date      TEXT NOT NULL,              -- ISO date
    finals_cut_tenths  INTEGER CHECK (finals_cut_tenths  BETWEEN 0 AND 6540),
    winner_qual_tenths INTEGER CHECK (winner_qual_tenths BETWEEN 0 AND 6540)
);

CREATE TABLE IF NOT EXISTS event (
    event_code      TEXT PRIMARY KEY,           -- 'AR60M', 'AP60W', ...
    discipline      TEXT NOT NULL CHECK (discipline IN ('AIR_RIFLE', 'AIR_PISTOL')),
    gender          TEXT NOT NULL CHECK (gender IN ('M', 'W')),
    shots           INTEGER NOT NULL CHECK (shots = 60),
    scoring         TEXT NOT NULL CHECK (scoring IN ('DECIMAL', 'INTEGER'))
);

CREATE TABLE IF NOT EXISTS athlete (
    athlete_id      INTEGER PRIMARY KEY,
    display_name    TEXT NOT NULL UNIQUE,       -- real name only for Nitesh; others 'Athlete 01'
    nation          TEXT NOT NULL CHECK (length(nation) = 3)
);

CREATE TABLE IF NOT EXISTS entry (
    entry_id        INTEGER PRIMARY KEY,
    competition_id  TEXT NOT NULL REFERENCES competition(competition_id),
    event_code      TEXT NOT NULL REFERENCES event(event_code),
    athlete_id      INTEGER NOT NULL REFERENCES athlete(athlete_id),
    inner_tens      INTEGER CHECK (inner_tens BETWEEN 0 AND 60),   -- NULL when not published
    UNIQUE (competition_id, event_code, athlete_id)
);

-- One row per 10-shot series. Decimal value for rifle; for integer-scored
-- events the decimal column still holds the electronic value when known.
CREATE TABLE IF NOT EXISTS series (
    entry_id        INTEGER NOT NULL REFERENCES entry(entry_id),
    series_no       INTEGER NOT NULL CHECK (series_no BETWEEN 1 AND 6),
    decimal_tenths  INTEGER CHECK (decimal_tenths BETWEEN 0 AND 1090),
    integer_points  INTEGER CHECK (integer_points BETWEEN 0 AND 100),
    PRIMARY KEY (entry_id, series_no),
    CHECK (decimal_tenths IS NOT NULL OR integer_points IS NOT NULL)
);

-- Optional shot-level detail (none exists for the real 2019 results).
CREATE TABLE IF NOT EXISTS shot (
    entry_id        INTEGER NOT NULL REFERENCES entry(entry_id),
    shot_no         INTEGER NOT NULL CHECK (shot_no BETWEEN 1 AND 60),
    decimal_tenths  INTEGER NOT NULL CHECK (decimal_tenths BETWEEN 0 AND 109),
    is_inner_ten    INTEGER NOT NULL DEFAULT 0 CHECK (is_inner_ten IN (0, 1)),
    PRIMARY KEY (entry_id, shot_no),
    CHECK (is_inner_ten = 0 OR decimal_tenths >= 100)
);

-- Finals: up to 24 decimal shots per finalist, plus any shoot-off shots.
CREATE TABLE IF NOT EXISTS final_shot (
    competition_id  TEXT NOT NULL REFERENCES competition(competition_id),
    event_code      TEXT NOT NULL REFERENCES event(event_code),
    athlete_id      INTEGER NOT NULL REFERENCES athlete(athlete_id),
    shot_no         INTEGER NOT NULL CHECK (shot_no BETWEEN 1 AND 24),
    decimal_tenths  INTEGER NOT NULL CHECK (decimal_tenths BETWEEN 0 AND 109),
    PRIMARY KEY (competition_id, event_code, athlete_id, shot_no)
);

CREATE TABLE IF NOT EXISTS final_shoot_off (
    competition_id  TEXT NOT NULL REFERENCES competition(competition_id),
    event_code      TEXT NOT NULL REFERENCES event(event_code),
    after_shot      INTEGER NOT NULL CHECK (after_shot IN (12, 14, 16, 18, 20, 22, 24)),
    athlete_id      INTEGER NOT NULL REFERENCES athlete(athlete_id),
    seq             INTEGER NOT NULL CHECK (seq >= 1),
    decimal_tenths  INTEGER NOT NULL CHECK (decimal_tenths BETWEEN 0 AND 109),
    PRIMARY KEY (competition_id, event_code, after_shot, athlete_id, seq)
);
