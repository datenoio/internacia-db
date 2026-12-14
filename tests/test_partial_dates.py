"""The partial-date grammar, its bounds columns, and the checks that enforce it."""

from datetime import date

import pytest

from internacia_builder.partial_dates import (
    DATE_BOUND_FIELDS,
    add_date_bounds,
    derived_columns,
    is_valid_partial_date,
    parse_partial_date,
    suggested_interval,
)
from internacia_builder.validate import border_rules, trade_agreement_rules


@pytest.mark.parametrize(
    ("value", "earliest", "latest", "precision"),
    [
        ("1995-06-01", date(1995, 6, 1), date(1995, 6, 1), "day"),
        ("1995-06", date(1995, 6, 1), date(1995, 6, 30), "month"),
        ("2024-02", date(2024, 2, 1), date(2024, 2, 29), "month"),
        ("1995", date(1995, 1, 1), date(1995, 12, 31), "year"),
    ],
)
def test_bounds_of_each_precision(value, earliest, latest, precision):
    parsed = parse_partial_date(value)
    assert (parsed.earliest, parsed.latest, parsed.precision) == (earliest, latest, precision)


def test_interval_only_where_allowed():
    assert parse_partial_date("1990/1999") is None
    parsed = parse_partial_date("1990/1999", allow_interval=True)
    assert (parsed.earliest, parsed.latest, parsed.precision) == (date(1990, 1, 1), date(1999, 12, 31), "range")


@pytest.mark.parametrize(
    "value", ["1990s", "1999/1990", "1995/1995-01", "2023-02-30", "1991-00-00", "2023-13", "0000", "95", "1990-1-1"]
)
def test_values_outside_the_grammar(value):
    assert parse_partial_date(value, allow_interval=True) is None
    assert not is_valid_partial_date(value, allow_interval=True)


def test_missing_values_are_valid_and_unbounded():
    assert is_valid_partial_date(None) and is_valid_partial_date("")
    assert parse_partial_date(None) is None


def test_decade_hint():
    assert suggested_interval("1990s") == "1990/1999"
    assert suggested_interval("1995") is None


def test_add_date_bounds_appends_columns_and_keeps_source_rows():
    rows = [{"intblock_id": "EU", "country_code": "GB", "joined": "1973-01-01", "left": "2020-01"}]
    bounded = add_date_bounds("memberships", rows)
    assert "joined_earliest" not in rows[0]
    assert bounded[0]["left_latest"] == date(2020, 1, 31)
    assert bounded[0]["left_precision"] == "month"
    assert list(bounded[0])[-6:] == derived_columns("memberships")


def test_add_date_bounds_rejects_a_value_it_cannot_bound():
    with pytest.raises(ValueError, match="EU/GB: joined '1970s'"):
        add_date_bounds("memberships", [{"intblock_id": "EU", "country_code": "GB", "joined": "1970s"}])


def test_add_date_bounds_leaves_other_tables_alone():
    rows = [{"code": "FR", "name": "France"}]
    assert add_date_bounds("countries", rows) == rows
    assert set(DATE_BOUND_FIELDS) == {
        "intblocks", "memberships", "membership_prior_periods", "trade_agreements", "trade_agreement_parties"
    }


def test_trade_agreement_impossible_date_reported():
    record = {"id": "X-Y", "signed": "2023-02-30", "parties": [{"id": "FR", "left": "2020-13"}]}
    issues = trade_agreement_rules.check_partial_dates([record], ["data/trade_agreements/X-Y.yaml"], [])
    assert [(i["issue_type"], i["field"]) for i in issues] == [
        ("PARTIAL_DATE_FORMAT", "signed"),
        ("PARTIAL_DATE_FORMAT", "parties[FR].left"),
    ]


def test_linked_intblock_with_interval_founded_reported():
    record = {"id": "PIGS-FTA", "intblock": "PIGS"}
    intblocks = [{"id": "PIGS", "founded": "1990/1999"}]
    issues = trade_agreement_rules.check_partial_dates([record], ["data/trade_agreements/PIGS-FTA.yaml"], intblocks)
    assert [(i["issue_type"], i["field"]) for i in issues] == [("PARTIAL_DATE_FORMAT", "intblock")]


def test_border_status_partial_dates():
    document = {"entries": [{"countries": ["ARM", "TUR"], "since": "1993", "until": "2023-02-30"}]}
    issues = border_rules.check_border_status_partial_dates(document)
    assert [(i["issue_type"], i["field"]) for i in issues] == [("PARTIAL_DATE_FORMAT", "entries[0].until")]
