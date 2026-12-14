"""Partial dates: the one grammar for source dates, and their DATE bounds in exports.

Source dates keep the precision their source gives: ``YYYY``, ``YYYY-MM`` or ``YYYY-MM-DD``.
Intblock ``founded`` may also be an ISO 8601 interval of two such dates (``1990/1999``),
for a founding known only to a span such as a decade. The validators, the quality
analyzer and the builder all parse with :func:`parse_partial_date`, so a value that
passes validation always has bounds.

Columnar exports carry three derived columns per covered date (``DATE_BOUND_FIELDS``):
``<field>_earliest`` and ``<field>_latest`` (the first and last day the value allows,
inclusive) and ``<field>_precision`` (``PRECISIONS``). See
``openspec/changes/add-point-in-time-memberships``.
"""

from __future__ import annotations

import calendar
import re
from dataclasses import dataclass
from datetime import date
from typing import Any

PRECISIONS = ("day", "month", "year", "range")

_PARTIAL_RE = re.compile(r"^(\d{4})(?:-(\d{2})(?:-(\d{2}))?)?$")

# Export table -> source date fields that get bounds columns, in column order.
DATE_BOUND_FIELDS: dict[str, tuple[str, ...]] = {
    "intblocks": ("founded", "dissolved"),
    "memberships": ("joined", "left"),
    "membership_prior_periods": ("joined", "left"),
    "trade_agreements": ("signed", "in_force", "provisional_application", "ended"),
    "trade_agreement_parties": ("joined", "left"),
}

# (table, field) pairs whose values may be an interval.
INTERVAL_FIELDS = frozenset({("intblocks", "founded")})

GRAMMAR_HINT = "YYYY, YYYY-MM or YYYY-MM-DD"


@dataclass(frozen=True)
class PartialDate:
    """The days a partial date allows (inclusive) and the precision it was written at."""

    earliest: date
    latest: date
    precision: str


def _parse_single(text: str) -> PartialDate | None:
    m = _PARTIAL_RE.match(text)
    if not m:
        return None
    year = int(m.group(1))
    month = int(m.group(2)) if m.group(2) else None
    day = int(m.group(3)) if m.group(3) else None
    try:
        if month is None:
            return PartialDate(date(year, 1, 1), date(year, 12, 31), "year")
        if day is None:
            last = calendar.monthrange(year, month)[1]
            return PartialDate(date(year, month, 1), date(year, month, last), "month")
        value = date(year, month, day)
    except ValueError:
        # Year 0, month 00 or 13, day 00 or 30 February: not a calendar date.
        return None
    return PartialDate(value, value, "day")


def parse_partial_date(value: Any, *, allow_interval: bool = False) -> PartialDate | None:
    """Parse a source date. None when the value is missing or not in the grammar.

    With ``allow_interval``, ``<partial>/<partial>`` is accepted when its start is not
    after its end at either bound; its precision is ``range``.
    """
    if value is None or value == "":
        return None
    text = str(value)
    if "/" in text:
        if not allow_interval:
            return None
        start_text, _, end_text = text.partition("/")
        start, end = _parse_single(start_text), _parse_single(end_text)
        if start is None or end is None or start.earliest > end.earliest or start.latest > end.latest:
            return None
        return PartialDate(start.earliest, end.latest, "range")
    return _parse_single(text)


def is_valid_partial_date(value: Any, *, allow_interval: bool = False) -> bool:
    """True for a missing value or one in the grammar."""
    if value is None or value == "":
        return True
    return parse_partial_date(value, allow_interval=allow_interval) is not None


def bound_columns(field: str) -> tuple[str, str, str]:
    return (f"{field}_earliest", f"{field}_latest", f"{field}_precision")


def derived_columns(table: str) -> list[str]:
    """Names of the bounds columns of ``table``, in column order."""
    return [column for field in DATE_BOUND_FIELDS.get(table, ()) for column in bound_columns(field)]


def suggested_interval(value: Any) -> str | None:
    """``1990/1999`` for the retired decade form ``1990s``; None for anything else."""
    m = re.fullmatch(r"(\d{3})0s", str(value or ""))
    return f"{m.group(1)}0/{m.group(1)}9" if m else None


def add_date_bounds(table: str, rows: list[dict[str, Any]], key: str = "id") -> list[dict[str, Any]]:
    """Copies of ``rows`` with the bounds columns of ``table`` added.

    Raises ValueError naming the row and field for a value outside the grammar, so a build
    never exports a date without bounds.
    """
    fields = DATE_BOUND_FIELDS.get(table, ())
    out: list[dict[str, Any]] = []
    for row in rows:
        new = dict(row)
        for field in fields:
            raw = row.get(field)
            parsed = parse_partial_date(raw, allow_interval=(table, field) in INTERVAL_FIELDS)
            if parsed is None and raw not in (None, ""):
                ident = row.get(key) or "/".join(
                    str(row.get(k)) for k in ("intblock_id", "agreement_id", "country_code", "party_id") if row.get(k)
                )
                raise ValueError(f"{table} {ident}: {field} {raw!r} is not a partial date ({GRAMMAR_HINT})")
            earliest, latest, precision = bound_columns(field)
            new[earliest] = parsed.earliest if parsed else None
            new[latest] = parsed.latest if parsed else None
            new[precision] = parsed.precision if parsed else None
        out.append(new)
    return out
