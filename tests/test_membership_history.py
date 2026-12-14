"""Membership history across re-admissions: prior_periods, membership_history, memberships_as_of.

See openspec/changes/add-membership-history.
"""

from datetime import date

import duckdb
import jsonschema
import pytest

from internacia_builder import build as builder
from internacia_builder.export import build_membership_prior_period_rows
from internacia_builder.paths import datasets_dir, project_root
from internacia_builder.schemas import get_membership_history_schema, get_membership_prior_periods_schema
from internacia_builder.validate import intblock_rules
from internacia_builder.yaml_io import safe_load

HISTORY_RECIPE = (
    "SELECT intblock_id, country_code, period FROM {prefix}membership_history "
    "WHERE start_basis <> 'unknown' AND end_basis <> 'unknown' "
    "AND start_latest <= DATE '{d}' AND (end_earliest IS NULL OR end_earliest > DATE '{d}')"
)


def _types(issues):
    return [i["issue_type"] for i in issues]


def _record(*includes):
    return {"id": "T", "includes": list(includes)}


def _inc(code, joined=None, prior=None, **extra):
    inc = {"id": code, "type": "country", "status": "member", **extra}
    if joined is not None:
        inc["joined"] = joined
    if prior is not None:
        inc["prior_periods"] = prior
    return inc


# --- validation ---------------------------------------------------------------------------


def test_valid_history_passes():
    record = _record(_inc("US", "1980-02-18", [{"joined": "1934", "left": "1977-11-06"}]))
    assert intblock_rules.check_intblock_prior_periods(record) == []


def test_prior_period_without_left():
    record = _record(_inc("ES", "1956-05-28", [{"joined": "1919"}]))
    issues = intblock_rules.check_intblock_prior_periods(record)
    assert [(i["issue_type"], i["field"]) for i in issues] == [("PRIOR_PERIOD_ORDER", "includes[0].prior_periods[0].left")]


def test_prior_period_after_latest_start():
    record = _record(_inc("PK", "1989-10-01", [{"joined": "1947", "left": "1990"}]))
    issues = intblock_rules.check_intblock_prior_periods(record)
    assert [(i["issue_type"], i["field"]) for i in issues] == [("PRIOR_PERIOD_ORDER", "includes[0].joined")]


def test_prior_periods_out_of_order():
    record = _record(_inc("XX", "2000", [{"joined": "1975", "left": "1985"}, {"joined": "1980", "left": "1990"}]))
    issues = intblock_rules.check_intblock_prior_periods(record)
    assert [(i["issue_type"], i["field"]) for i in issues] == [
        ("PRIOR_PERIOD_ORDER", "includes[0].prior_periods[1].joined")
    ]


def test_prior_period_without_joined_is_ordered_by_its_left():
    record = _record(_inc("XX", "2000", [{"left": "1985"}, {"left": "1980"}]))
    assert _types(intblock_rules.check_intblock_prior_periods(record)) == ["PRIOR_PERIOD_ORDER"]
    record = _record(_inc("XX", "2000", [{"left": "1980"}, {"left": "1985"}]))
    assert intblock_rules.check_intblock_prior_periods(record) == []


def test_prior_period_joined_after_its_left():
    record = _record(_inc("XX", "2000", [{"joined": "1990", "left": "1985"}]))
    issues = intblock_rules.check_intblock_prior_periods(record)
    assert [(i["issue_type"], i["field"]) for i in issues] == [("PRIOR_PERIOD_ORDER", "includes[0].prior_periods[0].joined")]


def test_coarse_dates_that_touch_pass():
    record = _record(_inc("ZA", "1972-05", [{"joined": "1931", "left": "1972"}]))
    assert intblock_rules.check_intblock_prior_periods(record) == []


def test_history_without_latest_start():
    record = _record(_inc("ZA", None, [{"joined": "1931", "left": "1961-05-31"}]))
    issues = intblock_rules.check_intblock_prior_periods(record)
    assert [(i["issue_type"], i["field"]) for i in issues] == [("PRIOR_PERIOD_ORDER", "includes[0].joined")]


def test_prior_periods_must_be_a_list_of_mappings():
    record = _record(_inc("ZA", "1994", "1931/1961"))
    assert _types(intblock_rules.check_intblock_prior_periods(record)) == ["PRIOR_PERIOD_ORDER"]


def test_includes_without_prior_periods_are_skipped():
    record = _record(_inc("NO", None), _inc("SE", "1995", []))
    assert intblock_rules.check_intblock_prior_periods(record) == []


def test_prior_period_dates_use_the_partial_date_grammar():
    record = {"includes": [_inc("ES", "1956", [{"joined": "1919-00", "left": "1941"}])]}
    issues = intblock_rules.check_intblock_partial_dates(record)
    assert [(i["issue_type"], i["field"]) for i in issues] == [
        ("PARTIAL_DATE_FORMAT", "includes[0].prior_periods[0].joined")
    ]


def test_second_include_entry_points_to_prior_periods():
    record = {"includes": [_inc("ZA", "1931"), _inc("ZA", "1994")]}
    issues = [i for i in intblock_rules.check_intblock_membership_consistency(record, {})
              if i["issue_type"] == "DUPLICATE_INCLUDE_ENTRY"]
    assert issues and "prior_periods" in issues[0]["suggested_action"]


def test_json_schema_shape():
    schema = safe_load((project_root() / "data" / "schemas" / "intblocks.schema.json").read_text(encoding="utf-8"))
    item = schema["properties"]["includes"]["items"]
    validator = jsonschema.Draft7Validator({"type": "object", "properties": {"inc": item}})
    ok = _inc("ES", "1956-05-28", [{"joined": "1919", "left": "1941", "note": "Withdrew."}], name="Spain")
    assert not list(validator.iter_errors({"inc": ok}))
    for bad in ([{"joined": "1919"}], [{"left": "1941", "status": "member"}], [], [{"left": "1941s"}]):
        assert list(validator.iter_errors({"inc": _inc("ES", "1956", bad, name="Spain")})), bad


# --- fixture build ------------------------------------------------------------------------

COUNTRY = {
    "code": "ES",
    "name": "Spain",
    "iso3code": "ESP",
    "numeric_code": "724",
    "entity_type": "sovereign_state",
    "code_status": "official_iso3166_1",
    "borders": [],
}
INTBLOCK = {
    "id": "TESTILO",
    "name": "Test Labour Organization",
    "blocktype": ["political"],
    "status": "formal",
    "founded": "1919-04-11",
    "includes": [
        _inc("ES", "1956-05-28", [{"joined": "1919", "left": "1941", "note": "Withdrew in 1941."}]),
        _inc("XX", "1970", [{"joined": "1919", "left": "1938"}, {"left": "1960"}]),
        _inc("ZA", "1972-05", [{"joined": "1950", "left": "1972"}]),
        _inc("NO", "1990"),
        {"id": "OTHER", "name": "Other body", "type": "organization", "status": "member",
         "prior_periods": [{"left": "1950"}]},
    ],
}
BLOCKTYPE = {"id": "political", "name": "Political"}


@pytest.fixture(scope="module")
def fixture_db(tmp_path_factory):
    out = tmp_path_factory.mktemp("history") / "test.duckdb"
    intblocks = builder.clean_data([INTBLOCK], "intblocks")
    prior = build_membership_prior_period_rows(intblocks)
    builder.create_duckdb_database(
        builder.clean_data([COUNTRY], "countries"),
        intblocks,
        builder.clean_data([BLOCKTYPE], "blocktypes"),
        out,
        countries_schema=builder.get_countries_schema(),
        intblocks_schema=builder.get_intblocks_schema(),
        blocktypes_schema=builder.get_blocktypes_schema(),
        memberships_data=builder.build_membership_rows(intblocks),
        reference_tables=[("membership_prior_periods", prior, get_membership_prior_periods_schema())],
    )
    with duckdb.connect(str(out), read_only=True) as con:
        yield con


def test_prior_period_rows():
    rows = build_membership_prior_period_rows(builder.clean_data([INTBLOCK], "intblocks"))
    assert [(r["country_code"], r["period"], r["joined"], r["left"]) for r in rows] == [
        ("ES", 1, "1919", "1941"),
        ("XX", 1, "1919", "1938"),
        ("XX", 2, None, "1960"),
        ("ZA", 1, "1950", "1972"),
    ]
    es = rows[0]
    assert (es["left_earliest"], es["left_latest"], es["left_precision"]) == (date(1941, 1, 1), date(1941, 12, 31), "year")
    assert es["note"] == "Withdrew in 1941."


def test_history_view_rows(fixture_db):
    rows = fixture_db.execute(
        "SELECT country_code, period, is_latest, status, start_basis, start_earliest, end_basis "
        "FROM membership_history ORDER BY country_code, period"
    ).fetchall()
    founded = date(1919, 4, 11)
    assert rows == [
        ("ES", 1, False, "former_member", "joined", date(1919, 1, 1), "left"),
        ("ES", 2, True, "member", "joined", date(1956, 5, 28), "open"),
        ("NO", 1, True, "member", "joined", date(1990, 1, 1), "open"),
        ("XX", 1, False, "former_member", "joined", date(1919, 1, 1), "left"),
        ("XX", 2, False, "former_member", "unknown", founded, "left"),
        ("XX", 3, True, "member", "joined", date(1970, 1, 1), "open"),
        ("ZA", 1, False, "former_member", "joined", date(1950, 1, 1), "left"),
        ("ZA", 2, True, "member", "joined", date(1972, 5, 1), "open"),
    ]


def test_history_view_columns(fixture_db):
    columns = [r[0] for r in fixture_db.execute("DESCRIBE membership_history").fetchall()]
    assert columns == get_membership_history_schema().names


def test_latest_rows_equal_membership_periods(fixture_db):
    differing = fixture_db.execute(
        "SELECT count(*) FROM (SELECT * EXCLUDE (period, is_latest) FROM membership_history WHERE is_latest "
        "EXCEPT ALL SELECT * FROM membership_periods)"
    ).fetchone()[0]
    assert differing == 0


def _as_of(con, d, uncertain=False):
    return con.execute(
        "SELECT country_code, period, as_of_certainty FROM memberships_as_of(?, include_uncertain := ?) "
        "ORDER BY country_code, period",
        [d, uncertain],
    ).fetchall()


def test_date_inside_an_earlier_period(fixture_db):
    assert ("ES", 1, "stated") in _as_of(fixture_db, "1930-01-01")


def test_date_inside_the_gap(fixture_db):
    assert not [r for r in _as_of(fixture_db, "1950-01-01", uncertain=True) if r[0] == "ES"]


def test_prior_period_without_joined_is_unknown(fixture_db):
    rows = [r for r in _as_of(fixture_db, "1950-01-01", uncertain=True) if r[0] == "XX"]
    assert rows == [("XX", 2, "unknown")]


def test_coarse_change_date(fixture_db):
    assert [r for r in _as_of(fixture_db, "1972-06-01") if r[0] == "ZA"] == [("ZA", 2, "stated")]
    assert [r for r in _as_of(fixture_db, "1972-06-01", uncertain=True) if r[0] == "ZA"] == [
        ("ZA", 1, "partial"),
        ("ZA", 2, "stated"),
    ]


def test_macro_columns_end_with_period_and_is_latest(fixture_db):
    columns = [r[0] for r in fixture_db.execute("DESCRIBE SELECT * FROM memberships_as_of('2000-01-01')").fetchall()]
    assert columns[-3:] == ["as_of_certainty", "period", "is_latest"]


# --- the real build -----------------------------------------------------------------------


@pytest.fixture(scope="module")
def con():
    with duckdb.connect(str(datasets_dir() / "internacia.duckdb"), read_only=True) as connection:
        yield connection


def _count(con, sql, *params):
    return con.execute(sql, list(params)).fetchone()[0]


def test_build_history_latest_rows_equal_membership_periods(con):
    assert _count(con, "SELECT count(*) FROM membership_history WHERE is_latest") == _count(
        con, "SELECT count(*) FROM membership_periods"
    )
    differing = _count(
        con,
        "SELECT count(*) FROM (SELECT * EXCLUDE (period, is_latest) FROM membership_history WHERE is_latest "
        "EXCEPT ALL SELECT * FROM membership_periods)",
    )
    assert differing == 0


def test_build_history_counts(con):
    assert _count(con, "SELECT count(*) FROM membership_history") == _count(
        con, "SELECT count(*) FROM memberships"
    ) + _count(con, "SELECT count(*) FROM membership_prior_periods")


@pytest.mark.parametrize("d", ["1930-01-01", "1960-01-01", "1995-06-01", "2019-12-31"])
def test_build_default_macro_returns_one_row_per_edge(con, d):
    duplicates = _count(
        con,
        "SELECT count(*) FROM (SELECT intblock_id, country_code FROM memberships_as_of(?) "
        "GROUP BY ALL HAVING count(*) > 1)",
        d,
    )
    assert duplicates == 0


@pytest.mark.parametrize("d", ["1930-01-01", "1995-06-01"])
def test_build_uncertain_second_rows_are_adjacent_and_partial(con, d):
    bad = _count(
        con,
        "SELECT count(*) FROM (SELECT intblock_id, country_code, max(period) - min(period) AS gap, "
        "count(*) FILTER (WHERE as_of_certainty = 'partial') AS partial, count(*) AS n "
        "FROM memberships_as_of(?, include_uncertain := true) GROUP BY ALL HAVING count(*) > 1) "
        "WHERE n > 2 OR gap <> 1 OR partial = 0",
        d,
    )
    assert bad == 0


@pytest.mark.parametrize("d", ["1930-01-01", "1960-01-01", "2019-12-31"])
def test_build_history_recipe_equals_default_macro(con, d):
    recipe = set(con.execute(HISTORY_RECIPE.format(prefix="", d=d)).fetchall())
    macro = set(con.execute("SELECT intblock_id, country_code, period FROM memberships_as_of(?)", [d]).fetchall())
    assert recipe == macro


def test_build_attached_database():
    con = duckdb.connect()
    con.execute(f"ATTACH '{datasets_dir() / 'internacia.duckdb'}' AS i (READ_ONLY)")
    assert _count(con, "SELECT count(*) FROM i.membership_history") == _count(
        con, "SELECT count(*) FROM i.memberships"
    ) + _count(con, "SELECT count(*) FROM i.membership_prior_periods")
    assert _count(con, f"SELECT count(*) FROM ({HISTORY_RECIPE.format(prefix='i.', d='2000-01-01')}) r") > 0
    con.close()
