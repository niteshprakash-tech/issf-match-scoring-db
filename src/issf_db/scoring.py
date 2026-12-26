"""Shot and series scoring for ISSF 10m events.

Scores are handled as integers in tenths of a point. A decimal shot value is
0.0-10.9; its integer value is the whole-ring part (10.4 -> 10, 9.9 -> 9).
A 60-shot qualification is six 10-shot series.
"""

from __future__ import annotations

from dataclasses import dataclass
from decimal import Decimal, InvalidOperation

SHOTS_PER_SERIES = 10
SERIES_PER_MATCH = 6
MAX_SHOT_TENTHS = 109


class ScoreError(ValueError):
    """A score that breaks the scoring rules or does not add up."""


def to_tenths(value: str | float | int) -> int:
    """Convert '98.7' (or 98.7) to 987, refusing more than one decimal place."""
    try:
        d = Decimal(str(value).strip())
    except InvalidOperation as exc:
        raise ScoreError(f"not a score: {value!r}") from exc
    tenths = d * 10
    if tenths != tenths.to_integral_value():
        raise ScoreError(f"more than one decimal place: {value!r}")
    return int(tenths)


def fmt(tenths: int | None) -> str:
    """987 -> '98.7'; None -> 'n/a'."""
    if tenths is None:
        return "n/a"
    sign = "-" if tenths < 0 else ""
    t = abs(tenths)
    return f"{sign}{t // 10}.{t % 10}"


def check_shot(tenths: int) -> int:
    if not 0 <= tenths <= MAX_SHOT_TENTHS:
        raise ScoreError(f"shot value {fmt(tenths)} outside 0.0-10.9")
    return tenths


def integer_value(shot_tenths: int) -> int:
    """Integer score of one decimal shot: the ring it is in (10.9 -> 10)."""
    return check_shot(shot_tenths) // 10


@dataclass(frozen=True)
class SeriesScore:
    decimal_tenths: int
    integer_points: int


def series_from_shots(shots: list[int]) -> list[SeriesScore]:
    """Split 60 shots (tenths) into six series with decimal and integer totals."""
    if len(shots) != SHOTS_PER_SERIES * SERIES_PER_MATCH:
        raise ScoreError(f"expected 60 shots, got {len(shots)}")
    out = []
    for i in range(SERIES_PER_MATCH):
        chunk = shots[i * SHOTS_PER_SERIES:(i + 1) * SHOTS_PER_SERIES]
        out.append(SeriesScore(sum(check_shot(s) for s in chunk),
                               sum(integer_value(s) for s in chunk)))
    return out


def check_series(series_tenths: list[int], printed_total_tenths: int | None = None) -> int:
    """Validate six decimal series and return their total.

    Each series must be possible for 10 shots (0.0-109.0). If a printed total
    is given (from a result list) the series must add up to it exactly.
    """
    if len(series_tenths) != SERIES_PER_MATCH:
        raise ScoreError(f"expected 6 series, got {len(series_tenths)}")
    for n, s in enumerate(series_tenths, 1):
        if not 0 <= s <= MAX_SHOT_TENTHS * SHOTS_PER_SERIES:
            raise ScoreError(f"series {n} value {fmt(s)} impossible for 10 shots")
    total = sum(series_tenths)
    if printed_total_tenths is not None and total != printed_total_tenths:
        raise ScoreError(
            f"series add up to {fmt(total)} but printed total is {fmt(printed_total_tenths)}")
    return total
