"""Point-in-time membership: membership_periods, memberships_as_of and the partial_date macros."""

from datetime import timedelta

import duckdb
import pytest

from internacia_builder.partial_dates import DATE_BOUND_FIELDS, bound_columns
from internacia_builder.paths import datasets_dir

RECIPE = (
    "SELECT intblock_id, country_code FROM {prefix}membership_periods "
    "WHERE start_basis <> 'unknown' AND end_basis <> 'unknown' "
    "AND start_latest <= DATE '{d}' AND (end_earliest IS NULL OR end_earliest > DATE '{d}')"
)


@pytest.fixture(scope="module")
def con():
    with duckdb.connect(str(datasets_dir() / "internacia.duckdb"), read_only=True) as connection:
        yield connection


def _count(con, sql, *params):
    return con.execute(sql, list(params)).fetchone()[0]


def test_nato_roster_over_time(con):
    counts = [
        _count(con, "SELECT count(*) FROM memberships_as_of(?) WHERE intblock_id = 'NATO'", d)
        for d in ("1990-01-01", "2000-01-01", "2020-01-01")
    ]
    assert counts == [16, 19, 29]


def test_default_returns_only_stated_and_inferred(con):
    values = {r[0] for r in con.execute("SELECT DISTINCT as_of_certainty FROM memberships_as_of('1990-01-01')").fetchall()}
    assert values <= {"stated", "inferred"}
    uncertain = {
        r[0]
        for r in con.execute(
            "SELECT DISTINCT as_of_certainty FROM memberships_as_of('1990-01-01', include_uncertain := true)"
        ).fetchall()
    }
    assert {"partial", "unknown"} <= uncertain


def test_current_memberships_are_a_subset_of_the_uncertain_answer_for_today(con):
    missing = _count(
        con,
        "SELECT count(*) FROM current_memberships c "
        "ANTI JOIN memberships_as_of(current_date, include_uncertain := true) a USING (intblock_id, country_code)",
    )
    assert missing == 0


def test_departure_date_is_exclusive(con):
    row = con.execute(
        "SELECT intblock_id, country_code, left_earliest FROM membership_periods "
        "WHERE end_basis = 'left' AND left_precision = 'day' AND joined_precision = 'day' "
        "AND joined_latest < left_earliest - INTERVAL 1 DAY ORDER BY intblock_id, country_code LIMIT 1"
    ).fetchone()
    block, country, left = row
    on_left = "SELECT as_of_certainty FROM memberships_as_of(?) WHERE intblock_id = ? AND country_code = ?"
    assert con.execute(on_left, [left, block, country]).fetchall() == []
    assert con.execute(on_left, [left - timedelta(days=1), block, country]).fetchall() == [("stated",)]


def test_founding_member_without_joined_is_inferred(con):
    block, country, start = con.execute(
        "SELECT intblock_id, country_code, start_latest FROM membership_periods "
        "WHERE start_basis = 'founding' AND end_basis = 'open' ORDER BY intblock_id, country_code LIMIT 1"
    ).fetchone()
    certainty = con.execute(
        "SELECT as_of_certainty FROM memberships_as_of(?) WHERE intblock_id = ? AND country_code = ?",
        [start, block, country],
    ).fetchall()
    assert certainty == [("inferred",)]


def test_former_member_without_left_is_unknown(con):
    block, country = con.execute(
        "SELECT p.intblock_id, p.country_code FROM membership_periods p JOIN intblocks i ON i.id = p.intblock_id "
        "WHERE p.status = 'former_member' AND p.\"left\" IS NULL AND i.dissolved IS NULL "
        "AND p.start_basis = 'joined' ORDER BY 1, 2 LIMIT 1"
    ).fetchone()
    rows = con.execute(
        "SELECT end_basis, as_of_certainty FROM memberships_as_of(current_date, include_uncertain := true) "
        "WHERE intblock_id = ? AND country_code = ?",
        [block, country],
    ).fetchall()
    assert rows == [("unknown", "unknown")]


def test_start_is_not_clipped_to_founded(con):
    start = con.execute(
        "SELECT start_earliest FROM membership_periods WHERE intblock_id = 'AFUNION' AND country_code = 'GH'"
    ).fetchone()[0]
    founded = con.execute("SELECT founded_earliest FROM intblocks WHERE id = 'AFUNION'").fetchone()[0]
    assert start < founded


@pytest.mark.parametrize("d", ["1960-01-01", "1995-06-01", "2019-12-31"])
def test_view_recipe_equals_default_macro(con, d):
    recipe = set(con.execute(RECIPE.format(prefix="", d=d)).fetchall())
    macro = set(con.execute("SELECT intblock_id, country_code FROM memberships_as_of(?)", [d]).fetchall())
    assert recipe == macro


@pytest.mark.parametrize(("table", "field"), [(t, f) for t, fields in DATE_BOUND_FIELDS.items() for f in fields])
def test_scalar_macros_match_bounds_columns(con, table, field):
    earliest, latest, precision = bound_columns(field)
    mismatches = _count(
        con,
        f'SELECT count(*) FROM (SELECT DISTINCT "{field}" AS v, {earliest} AS e, {latest} AS l, {precision} AS p '
        f'FROM {table} WHERE "{field}" IS NOT NULL) '
        "WHERE partial_date_earliest(v) IS DISTINCT FROM e OR partial_date_latest(v) IS DISTINCT FROM l "
        "OR partial_date_precision(v) IS DISTINCT FROM p",
    )
    assert mismatches == 0


def test_attached_database():
    con = duckdb.connect()
    con.execute(f"ATTACH '{datasets_dir() / 'internacia.duckdb'}' AS i (READ_ONLY)")
    assert _count(con, "SELECT count(*) FROM i.membership_periods") == _count(con, "SELECT count(*) FROM i.memberships")
    assert con.execute("SELECT i.partial_date_earliest('1990')").fetchone()[0].isoformat() == "1990-01-01"
    assert _count(con, f"SELECT count(*) FROM ({RECIPE.format(prefix='i.', d='2000-01-01')}) r") > 0
    # A table macro binds its view in the caller's catalog: documented, so check it stays true.
    with pytest.raises(duckdb.CatalogException):
        con.execute("SELECT count(*) FROM i.memberships_as_of('2000-01-01')").fetchall()
    con.close()
