"""Qualification ranking with ISSF-style tie-breaks.

Integer scoring (e.g. air pistol): higher total, then more inner tens, then
the higher last series, comparing series backwards (6, 5, ... 1).

Decimal scoring (air rifle): higher decimal total, then the last series
backwards. Inner tens are not used here because the decimal value already
separates shots inside the ten ring.

Athletes still level after every tie-break share the rank (1, 2, 2, 4). The
real rules go further (shot by shot, then shoot-off); this project stops at
series level because that is what published result lists contain.
"""

from __future__ import annotations

from dataclasses import dataclass, field


@dataclass(frozen=True)
class QualResult:
    athlete: str
    series: tuple[int, ...]          # six values: tenths (decimal) or points (integer)
    inner_tens: int | None = None
    nation: str = ""

    @property
    def total(self) -> int:
        return sum(self.series)


@dataclass(frozen=True)
class Ranked:
    rank: int
    result: QualResult
    decided_by: str = field(default="total")


def sort_key(r: QualResult, scoring: str) -> tuple:
    backwards = tuple(reversed(r.series))
    if scoring == "INTEGER":
        return (r.total, r.inner_tens or 0) + backwards
    if scoring == "DECIMAL":
        return (r.total,) + backwards
    raise ValueError(f"unknown scoring {scoring!r}")


def _decider(a: QualResult, b: QualResult, scoring: str) -> str:
    """Name the first tie-break that separates a from b (or 'tie')."""
    if a.total != b.total:
        return "total"
    if scoring == "INTEGER" and (a.inner_tens or 0) != (b.inner_tens or 0):
        return "inner tens"
    for n in range(6, 0, -1):
        if a.series[n - 1] != b.series[n - 1]:
            return f"series {n}"
    return "tie"


def rank(results: list[QualResult], scoring: str) -> list[Ranked]:
    """Return results best-first with competition ranks and the deciding rule."""
    ordered = sorted(results, key=lambda r: sort_key(r, scoring), reverse=True)
    out: list[Ranked] = []
    for i, r in enumerate(ordered):
        if i == 0:
            out.append(Ranked(1, r, "total"))
            continue
        prev = out[-1]
        why = _decider(prev.result, r, scoring)
        # decided_by on row i explains why it is below row i-1
        out.append(Ranked(prev.rank if why == "tie" else i + 1, r, why))
    return out
