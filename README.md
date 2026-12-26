# issf-match-scoring-db

A small competition-results database for ISSF 10m air rifle and air pistol.
It stores qualification results as six 10-shot series (and optionally single
shots), computes totals in decimal scoring (rifle) and integer scoring
(pistol), ranks athletes with tie-breaks, and plays out the 24-shot
elimination final stage by stage, including shoot-offs. The schema and the
ranking itself are SQL (SQLite views with a `RANK()` window function); a thin
Python API loads data and runs the same ranking in Python, and the tests
check that the two always agree. One fixture set is my own real 2019
qualification results; every other athlete in the data is invented
("Athlete 01", ...).

## Quick start

```bash
python -m venv .venv && source .venv/bin/activate
pip install -e '.[dev]'

issf-db --db issf.db load                   # schema + fixtures from data/
issf-db --db issf.db ranking RX-AP AP60M    # qualification ranking (invented field)
issf-db --db issf.db final RX-AR AR60W      # elimination final (invented field)
issf-db --db issf.db gaps                   # my 2019 results vs finals cut and winner
```

## Sample output

Copied from a real run.

Qualification ranking, integer scoring (rule-example field, invented athletes):

```
 Rk  Athlete          Series                                Total   X  Decided by
  1  Athlete 05          98    97    97    96    97    97     582  12  total
  2  Athlete 02          97    96    96    95    97    98     579  21  total
  3  Athlete 01          96    97    95    96    98    97     579  18  inner tens
  4  Athlete 04          97    96    96    95    97    98     579  15  inner tens
  5  Athlete 03          95    97    96    97    96    98     579  15  series 5
  6  Athlete 08          96    96    95    97    96    95     575  14  total
  7  Athlete 10          96    95    97    96    95    96     575  13  inner tens
  8  Athlete 07          95    95    96    96    94    95     571  10  total
  9  Athlete 06          94    95    96    93    95    96     569   9  total
 10  Athlete 09          93    94    95    92    96    94     564   7  total
```

"Decided by" names the rule that puts an athlete below the one above: four
athletes share 579, Athlete 02/01/04 are separated by inner tens, and
Athletes 04 and 03 (both 15 inner tens, equal series 6) by series 5.

Elimination final (synthetic shots, invented athletes):

```
 Pl  Athlete           Score  Placed after
  1  Athlete 18        255.8  shot 24
  2  Athlete 17        251.1  shot 24
  3  Athlete 16        229.5  shot 22
  4  Athlete 15        207.1  shot 20
  5  Athlete 14        184.1  shot 18
  6  Athlete 13        162.5  shot 16
  7  Athlete 11        140.8  shot 14
  8  Athlete 12        120.5  shot 12 (shoot-off 9.7)
```

My real 2019 results (10m Air Rifle Men, 60 shots, decimal) against the
finals cut (8th place) and the qualification winner:

```
Match                    Date        Total    Cut   Gap /series Winner   Gap
Meyton Cup 2019 day 1    2019-01-21  587.8  625.5  37.7    6.28  630.4  42.6
Meyton Cup 2019 day 2    2019-01-22  566.5  625.4  58.9    9.82  630.1  63.6
InterShoot 2019 day 1    2019-01-31  583.4  620.7  37.3    6.22  627.7  44.3
InterShoot 2019 day 2    2019-02-01  581.8  621.4  39.6    6.60  628.6  46.8
InterShoot 2019 day 3    2019-02-02  576.9  621.4  44.5    7.42  628.1  51.2
```

These were international fields with national-team shooters. The useful
number is the per-series gap: reaching the cut meant finding about 6 to 10
points in every 10-shot series.

## Rules implemented

| Area | Rule as implemented |
|------|---------------------|
| Shot value | Decimal 0.0-10.9; integer value is the ring (10.9 -> 10, 9.9 -> 9) |
| Storage | All scores are integers in tenths (98.7 -> 987), so sums and ties are exact |
| Qualification | 60 shots = six 10-shot series; series must add up to the printed total |
| Ties, integer scoring | total, then inner tens, then last series backwards (6, 5, ... 1) |
| Ties, decimal scoring | decimal total, then last series backwards (inner tens are not needed: the decimal value already separates shots inside the ten) |
| Still level | shared rank (1, 1, 3); shot-by-shot backwards and shoot-offs are not modelled for qualification because result lists only show series |
| Final | 8 finalists from zero, 24 decimal shots; lowest eliminated after shot 12, then after every 2nd shot; bronze after 22, gold/silver after 24 |
| Final ties | a tie for the elimination place needs a shoot-off; the shoot-off shots are data, and a missing or still-tied shoot-off is reported as an error |

## Project layout

```
src/issf_db/
  schema.sql   tables: competition, event, athlete, entry, series, shot,
               final_shot, final_shoot_off; CHECK constraints on every score
  views.sql    v_qualification (series pivot + total), v_qualification_rank
               (RANK() with tie-breaks), v_gap_to_cut
  db.py        open SQLite, create schema and views
  scoring.py   tenths conversion, integer value of a shot, series checks
  ranking.py   Python tie-break ranking; reports which rule decided each place
  finals.py    the elimination sequence with shoot-offs
  api.py       insert competitions/entries/finals; read rankings and finals
  loader.py    load data/nitesh_2019.csv and data/rule_examples.json
  cli.py       issf-db init | load | ranking | final | gaps
data/
  nitesh_2019.csv      my real 2019 qualification results (5 matches)
  rule_examples.json   invented athletes for tie-break and final examples
tests/                 25 pytest tests
```

## Data

* `data/nitesh_2019.csv`: my own results from the official 2019 result lists
  (series, totals, inner tens where printed, finals cut and winner's
  qualification score). The loader refuses a row whose series do not add up
  to the printed total. No other athlete from those lists is stored.
* `data/rule_examples.json`: invented athletes and synthetic shots, written
  to exercise each tie-break and a final with a shoot-off.

## Running the tests

```bash
pytest -v
```

The tests cover the CHECK constraints, scoring and series validation, each
tie-break rule from a worked example, agreement between the SQL view and the
Python ranking (including a random field with forced ties), the final's
elimination order and shoot-offs, the real-data loader, and the CLI end to
end. GitHub Actions runs them on Python 3.10 and 3.12 and then runs the CLI.

## Why I built it

I shot 10m air rifle for India at the Meyton Cup (Austria) and InterShoot
(Netherlands) in 2019, and I have spent 13 years in banking IT writing and
supporting Oracle SQL and PL/SQL. This project puts the two together: the
ISSF rule book is a precise specification, and turning its tie-break and
elimination rules into constraints, views and tests is the same discipline
as getting settlement logic right in a bank.

## License

MIT - see [LICENSE](LICENSE).
