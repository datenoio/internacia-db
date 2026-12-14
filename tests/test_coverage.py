"""Country coverage report: per-country rows, dataset metrics and the Markdown summary."""
import subprocess
import sys
from pathlib import Path

import duckdb
import pytest

from internacia_builder.coverage import (
    SMALL_BLOC_MAX,
    TRADE_RELATIONS_MIN,
    country_rows,
    coverage_markdown,
    coverage_report,
    dataset_metrics,
    un_member_summary,
)
from internacia_builder.paths import datasets_dir

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "scripts" / "country_coverage_report.py"


@pytest.fixture
def con():
    """Three countries, a small bloc, a large bloc and a handful of agreements."""
    con = duckdb.connect(":memory:")
    con.execute("CREATE TABLE _meta (dataset VARCHAR, version VARCHAR)")
    con.execute("INSERT INTO _meta VALUES ('countries', '9.9.9')")
    con.execute(
        "CREATE TABLE countries (code VARCHAR, name VARCHAR, un_member BOOLEAN, subregion VARCHAR, code_status VARCHAR)"
    )
    con.execute(
        "INSERT INTO countries VALUES "
        "('AA', 'Aland', true, 'North', 'official_iso3166_1'), "
        "('BB', 'Bland', true, 'North', 'official_iso3166_1'), "
        "('CC', 'Cland', false, 'South', 'official_iso3166_1'), "
        "('XX', 'Xland', false, 'South', 'user_assigned')"
    )
    con.execute(
        "CREATE TABLE current_memberships "
        "(intblock_id VARCHAR, country_code VARCHAR, include_type VARCHAR, joined VARCHAR)"
    )
    # SMALL: AA (dated) and BB (undated). BIG: more members than a small bloc may have, none dated.
    con.execute(
        "INSERT INTO current_memberships VALUES "
        "('SMALL', 'AA', 'country', '2001-01-01'), ('SMALL', 'BB', 'country', NULL), "
        "('SMALL', 'ZZ9', 'territory', NULL), ('BIG', 'AA', 'country', NULL)"
    )
    con.execute(
        "INSERT INTO current_memberships "
        f"SELECT 'BIG', 'M' || i, 'country', NULL FROM range({SMALL_BLOC_MAX}) t(i)"
    )
    con.execute(
        "CREATE TABLE trade_agreements (id VARCHAR, agreement_type VARCHAR, verification VARCHAR, "
        "signed VARCHAR, wikidata_id VARCHAR, party_count BIGINT)"
    )
    con.execute(
        "INSERT INTO trade_agreements VALUES "
        "('AABB', 'fta', 'official', '2000-01-01', 'Q1', 2), "
        "('PLURI', 'fta', 'catalogue', NULL, NULL, 3), "
        "('AABB-BIT', 'investment', 'catalogue', '1999-01-01', NULL, 2), "
        "('AABB-FW', 'framework', 'official', '1998-01-01', NULL, 2)"
    )
    con.execute(
        "INSERT INTO trade_agreements "
        f"SELECT 'AAT' || i || '-TRA', 'trade_relations', 'official', '1990-01-01', NULL, 2 "
        f"FROM range({TRADE_RELATIONS_MIN}) t(i)"
    )
    con.execute("CREATE TABLE trade_agreement_parties (agreement_id VARCHAR, party_id VARCHAR, party_type VARCHAR)")
    con.execute(
        "INSERT INTO trade_agreement_parties VALUES "
        "('AABB', 'AA', 'country'), ('AABB', 'BB', 'country'), "
        "('PLURI', 'AA', 'country'), ('PLURI', 'SMALL', 'intblock'), "
        "('AABB-BIT', 'AA', 'country'), ('AABB-BIT', 'BB', 'country'), "
        "('AABB-FW', 'AA', 'country'), ('AABB-FW', 'BB', 'country')"
    )
    con.execute(
        "INSERT INTO trade_agreement_parties "
        f"SELECT 'AAT' || i || '-TRA', 'AA', 'country' FROM range({TRADE_RELATIONS_MIN}) t(i)"
    )
    yield con
    con.close()


def test_country_rows_count_memberships_and_direct_agreements(con):
    rows = {row["code"]: row for row in country_rows(con)}
    assert set(rows) == {"AA", "BB", "CC"}  # ISO 3166-1 codes only
    aa = rows["AA"]
    assert (aa["memberships"], aa["small_bloc_memberships"], aa["dated_memberships"]) == (2, 1, 1)
    assert aa["joined_share"] == 0.5
    assert (aa["trade_agreements"], aa["bilateral_trade_agreements"], aa["official_trade_agreements"]) == (2, 1, 1)
    assert (aa["trade_relations"], aa["framework"], aa["investment"], aa["official_investment"]) == (
        TRADE_RELATIONS_MIN,
        1,
        1,
        0,
    )
    bb = rows["BB"]
    assert (bb["memberships"], bb["joined_share"], bb["trade_agreements"], bb["trade_relations"]) == (1, 0.0, 1, 0)
    cc = rows["CC"]
    assert (cc["memberships"], cc["trade_agreements"], cc["investment"], cc["joined_share"]) == (0, 0, 0, 0.0)


def test_dataset_metrics(con):
    rows = country_rows(con)
    metrics = dataset_metrics(con, rows)
    assert (metrics["blocs"], metrics["blocs_without_dates"]) == (2, 1)
    assert metrics["memberships"] == 3 + SMALL_BLOC_MAX  # territory includes are not counted
    assert metrics["joined_share_blocs_up_to_60"] == round(1 / (3 + SMALL_BLOC_MAX), 4)
    assert metrics["joined_share_blocs_over_120"] == 0.0  # no such bloc: no division by zero
    assert metrics["fta_official_share"] == 0.5 and metrics["fta_signed_share"] == 0.5
    assert metrics["investment_official_share"] == 0.0
    assert metrics["trade_agreement_wikidata_share"] == round(1 / 3, 4)
    assert metrics["countries_with_trade_relations"] == 1


def test_un_member_summary_ranks_members_only(con):
    summary = un_member_summary(country_rows(con), lowest=1)
    assert summary["countries"] == 2
    assert summary["median_memberships"] == 1.5
    assert summary["without_bilateral_trade_agreements"] == 0
    assert summary["lowest_memberships"] == [{"code": "BB", "memberships": 1}]
    assert summary["lowest_joined_share"] == [{"code": "BB", "joined_share": 0.0}]


def test_markdown_summary(con):
    text = coverage_markdown(coverage_report(con))
    assert text.startswith("### Country coverage (data 9.9.9)\n")
    assert "| Blocs with no dated membership | 1 of 2 |" in text
    assert "| `fta` records with `signed` | 50.0% |" in text
    assert "- Fewest memberships: BB 1, AA 2" in text
    assert "- Lowest share of memberships with `joined`: BB 0%, AA 50%" in text


def test_script_on_the_build():
    result = subprocess.run([sys.executable, str(SCRIPT), "--markdown"], capture_output=True, text=True, check=False)
    assert result.returncode == 0, result.stderr
    assert result.stdout.startswith("### Country coverage")
    con = duckdb.connect(str(datasets_dir() / "internacia.duckdb"), read_only=True)
    try:
        report = coverage_report(con)
    finally:
        con.close()
    members = [row for row in report["countries"] if row["un_member"]]
    assert len(members) == 193 and len(report["countries"]) == 249
    assert all(row["memberships"] > 0 for row in members)
    assert all(row["dated_memberships"] <= row["memberships"] for row in report["countries"])


def test_script_without_a_build(tmp_path):
    result = subprocess.run(
        [sys.executable, str(SCRIPT), "--db", str(tmp_path / "missing.duckdb")],
        capture_output=True,
        text=True,
        check=False,
    )
    assert result.returncode == 2
    assert "scripts/builder.py build" in result.stderr
