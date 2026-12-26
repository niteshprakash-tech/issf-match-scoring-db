"""Load fixture files into the database.

* data/nitesh_2019.csv  - Nitesh Prakash's real 2019 qualification results
  (10m Air Rifle Men, decimal), copied from the official result lists. Each
  row is checked: the six series must add up exactly to the printed total.
* data/rule_examples.json - invented athletes ("Athlete 01"...) used to
  exercise tie-breaks and the final.
"""

from __future__ import annotations

import csv
import json
from pathlib import Path

from . import api
from .scoring import to_tenths

ATHLETE = "Nitesh Prakash"
NATION = "IND"


def load_nitesh_2019(conn, path: str | Path) -> int:
    """Load the real 2019 results; returns the number of matches loaded."""
    api.add_event(conn, "AR60M")
    n = 0
    with open(path, newline="", encoding="utf-8") as fh:
        for row in csv.DictReader(fh):
            api.add_competition(conn, row["competition_id"], row["competition"], row["venue"],
                                row["date"], to_tenths(row["finals_cut"]),
                                to_tenths(row["winner_score"]))
            api.add_entry(conn, row["competition_id"], "AR60M", ATHLETE, NATION,
                          series_decimal=[to_tenths(row[f"s{i}"]) for i in range(1, 7)],
                          inner_tens=int(row["inner_tens"]) if row["inner_tens"] else None,
                          printed_total_tenths=to_tenths(row["total"]))
            n += 1
    return n


def load_rule_examples(conn, path: str | Path) -> None:
    data = json.loads(Path(path).read_text(encoding="utf-8"))
    for c in data["competitions"]:
        api.add_competition(conn, c["competition_id"], c["name"], c["venue"], c["date"])
    for q in data["qualification"]:
        api.add_event(conn, q["event_code"])
        api.add_entry(conn, q["competition_id"], q["event_code"], q["athlete"], q["nation"],
                      series_integer=q.get("series_integer"),
                      series_decimal=[to_tenths(v) for v in q["series_decimal"]]
                      if "series_decimal" in q else None,
                      inner_tens=q.get("inner_tens"))
    f = data["final"]
    api.add_event(conn, f["event_code"])
    api.add_final(conn, f["competition_id"], f["event_code"],
                  {a: [to_tenths(v) for v in vs] for a, vs in f["shots"].items()},
                  f["nations"],
                  {int(stage): {a: [to_tenths(v) for v in vs] for a, vs in per.items()}
                   for stage, per in f.get("shoot_offs", {}).items()})


def load_all(conn, data_dir: str | Path) -> None:
    d = Path(data_dir)
    load_nitesh_2019(conn, d / "nitesh_2019.csv")
    load_rule_examples(conn, d / "rule_examples.json")
