"""The 10m elimination final (8 finalists, 24 decimal shots).

Finalists start from zero. After 10 shots (two 5-shot series) everyone
continues with single shots; after shot 12 the lowest cumulative score is
eliminated in 8th place, then one more after every second shot (14, 16, 18,
20, 22). After shot 22 the bronze is decided, and after shot 24 the higher of
the last two wins gold.

A tie for the elimination place is decided by a shoot-off of single shots;
shoot-off values are supplied per stage, because they are real shots fired,
not something the program can decide.
"""

from __future__ import annotations

from dataclasses import dataclass

from .scoring import ScoreError, check_shot

FINALISTS = 8
STAGES = (12, 14, 16, 18, 20, 22, 24)   # shot after which someone is placed


class FinalTieError(ScoreError):
    """Tie for an elimination place with no (or an undecided) shoot-off."""


@dataclass(frozen=True)
class FinalPlace:
    place: int
    athlete: str
    score_tenths: int          # cumulative score when placed
    after_shot: int
    shoot_off: tuple[int, ...] = ()


def _cum(shots: list[int], n: int, athlete: str) -> int:
    if len(shots) < n:
        raise ScoreError(f"{athlete} has {len(shots)} shots but was still in after shot {n}")
    return sum(check_shot(s) for s in shots[:n])


def run_final(shots: dict[str, list[int]],
              shoot_offs: dict[int, dict[str, list[int]]] | None = None) -> list[FinalPlace]:
    """Play out the elimination sequence and return places 1-8 (1 first)."""
    if len(shots) != FINALISTS:
        raise ScoreError(f"a final has {FINALISTS} finalists, got {len(shots)}")
    shoot_offs = shoot_offs or {}
    remaining = list(shots)
    placed: list[FinalPlace] = []

    for stage in STAGES:
        totals = {a: _cum(shots[a], stage, a) for a in remaining}
        low = min(totals.values())
        lowest = [a for a in remaining if totals[a] == low]
        so: dict[str, list[int]] = {}
        if len(lowest) > 1:
            so = shoot_offs.get(stage, {})
            if not all(a in so for a in lowest):
                raise FinalTieError(f"tie after shot {stage} between {', '.join(sorted(lowest))}: shoot-off needed")
            keys = {a: tuple(check_shot(v) for v in so[a]) for a in lowest}
            worst = min(keys.values())
            losers = [a for a in lowest if keys[a] == worst]
            if len(losers) > 1:
                raise FinalTieError(f"shoot-off after shot {stage} still tied: {', '.join(sorted(losers))}")
            out = losers[0]
        else:
            out = lowest[0]
        place = len(remaining)
        placed.append(FinalPlace(place, out, totals[out], stage, tuple(so.get(out, ()))))
        remaining.remove(out)
        if stage == STAGES[-1]:
            winner = remaining[0]
            placed.append(FinalPlace(1, winner, totals[winner], stage, tuple(so.get(winner, ()))))
    return sorted(placed, key=lambda p: p.place)
