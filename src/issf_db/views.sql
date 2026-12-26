-- Views over the scoring tables. Run after schema.sql.

DROP VIEW IF EXISTS v_gap_to_cut;
DROP VIEW IF EXISTS v_qualification_rank;
DROP VIEW IF EXISTS v_qualification;

-- One row per entry with its six series in the event's scoring unit:
-- tenths of a point for DECIMAL events, whole points for INTEGER events.
CREATE VIEW v_qualification AS
SELECT
    e.entry_id,
    e.competition_id,
    e.event_code,
    ev.scoring,
    a.display_name AS athlete,
    a.nation,
    COALESCE(e.inner_tens, 0) AS inner_tens,
    SUM(CASE WHEN s.series_no = 1 THEN CASE ev.scoring WHEN 'DECIMAL' THEN s.decimal_tenths ELSE s.integer_points END END) AS s1,
    SUM(CASE WHEN s.series_no = 2 THEN CASE ev.scoring WHEN 'DECIMAL' THEN s.decimal_tenths ELSE s.integer_points END END) AS s2,
    SUM(CASE WHEN s.series_no = 3 THEN CASE ev.scoring WHEN 'DECIMAL' THEN s.decimal_tenths ELSE s.integer_points END END) AS s3,
    SUM(CASE WHEN s.series_no = 4 THEN CASE ev.scoring WHEN 'DECIMAL' THEN s.decimal_tenths ELSE s.integer_points END END) AS s4,
    SUM(CASE WHEN s.series_no = 5 THEN CASE ev.scoring WHEN 'DECIMAL' THEN s.decimal_tenths ELSE s.integer_points END END) AS s5,
    SUM(CASE WHEN s.series_no = 6 THEN CASE ev.scoring WHEN 'DECIMAL' THEN s.decimal_tenths ELSE s.integer_points END END) AS s6,
    SUM(CASE ev.scoring WHEN 'DECIMAL' THEN s.decimal_tenths ELSE s.integer_points END) AS total,
    COUNT(s.series_no) AS series_count
FROM entry e
JOIN event ev   ON ev.event_code = e.event_code
JOIN athlete a  ON a.athlete_id = e.athlete_id
LEFT JOIN series s ON s.entry_id = e.entry_id
GROUP BY e.entry_id;

-- Ranking inside each competition + event. Same rules as ranking.py:
-- INTEGER: total, inner tens, series 6..1; DECIMAL: total, series 6..1.
CREATE VIEW v_qualification_rank AS
SELECT
    q.*,
    RANK() OVER (
        PARTITION BY q.competition_id, q.event_code
        ORDER BY q.total DESC,
                 CASE WHEN q.scoring = 'INTEGER' THEN q.inner_tens ELSE 0 END DESC,
                 q.s6 DESC, q.s5 DESC, q.s4 DESC, q.s3 DESC, q.s2 DESC, q.s1 DESC
    ) AS qual_rank
FROM v_qualification q
WHERE q.series_count = 6;

-- Gap to the finals cut (8th place) and to the qualification winner,
-- in total and as an average per 10-shot series. Decimal events only.
CREATE VIEW v_gap_to_cut AS
SELECT
    q.competition_id,
    c.name AS competition,
    c.match_date,
    q.athlete,
    q.total                                   AS total_tenths,
    c.finals_cut_tenths,
    c.winner_qual_tenths,
    c.finals_cut_tenths - q.total             AS gap_to_cut_tenths,
    c.winner_qual_tenths - q.total            AS gap_to_winner_tenths,
    ROUND((c.finals_cut_tenths - q.total) / 60.0, 2)  AS gap_to_cut_per_series,
    ROUND((c.winner_qual_tenths - q.total) / 60.0, 2) AS gap_to_winner_per_series
FROM v_qualification q
JOIN competition c ON c.competition_id = q.competition_id
WHERE q.scoring = 'DECIMAL' AND q.series_count = 6 AND c.finals_cut_tenths IS NOT NULL;
