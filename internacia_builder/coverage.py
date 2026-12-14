"""Country coverage: how much the build holds about each country's blocs and agreements.

The figures show where to look, not what is missing: a country with few memberships may simply
take part in few organizations. They are read from the built DuckDB file, so they count what a
consumer sees (``current_memberships``, ``trade_agreement_parties``). The baseline and the
targets are in docs/data-quality-roadmap.md.
"""

from __future__ import annotations

from statistics import median
from typing import Any

# Bloc sizes, in current country members.
SMALL_BLOC_MAX = 25
MID_BLOC_MAX = 60
LARGE_BLOC_MIN = 121
# A country counts as having trade relations coverage of its own from this many records.
TRADE_RELATIONS_MIN = 15
# Agreement types that are not trade agreements in the narrow sense (docs/agents/query.md).
NON_TRADE_TYPES = ("investment", "trade_relations", "framework", "preference_scheme")

_NON_TRADE_SQL = ", ".join(f"'{name}'" for name in NON_TRADE_TYPES)

_COUNTRIES_SQL = f"""
WITH sz AS (
  SELECT intblock_id, count(DISTINCT country_code) AS n
  FROM current_memberships WHERE include_type = 'country' GROUP BY 1
),
m AS (
  SELECT m.country_code AS code,
         count(DISTINCT m.intblock_id) AS memberships,
         count(DISTINCT m.intblock_id) FILTER (WHERE sz.n <= {SMALL_BLOC_MAX}) AS small_bloc_memberships,
         count(DISTINCT m.intblock_id) FILTER (WHERE m.joined IS NOT NULL) AS dated_memberships
  FROM current_memberships m JOIN sz USING (intblock_id)
  WHERE m.include_type = 'country' GROUP BY 1
),
t AS (
  SELECT p.party_id AS code,
         count(DISTINCT a.id) FILTER (WHERE a.agreement_type NOT IN ({_NON_TRADE_SQL})) AS trade_agreements,
         count(DISTINCT a.id) FILTER (WHERE a.agreement_type NOT IN ({_NON_TRADE_SQL})
           AND a.party_count = 2) AS bilateral_trade_agreements,
         count(DISTINCT a.id) FILTER (WHERE a.agreement_type NOT IN ({_NON_TRADE_SQL})
           AND a.verification = 'official') AS official_trade_agreements,
         count(DISTINCT a.id) FILTER (WHERE a.agreement_type = 'trade_relations') AS trade_relations,
         count(DISTINCT a.id) FILTER (WHERE a.agreement_type = 'framework') AS framework,
         count(DISTINCT a.id) FILTER (WHERE a.agreement_type = 'investment') AS investment,
         count(DISTINCT a.id) FILTER (WHERE a.agreement_type = 'investment'
           AND a.verification = 'official') AS official_investment
  FROM trade_agreement_parties p JOIN trade_agreements a ON a.id = p.agreement_id
  WHERE p.party_type = 'country' GROUP BY 1
)
SELECT c.code, c.name, c.un_member, c.subregion,
       coalesce(m.memberships, 0), coalesce(m.small_bloc_memberships, 0), coalesce(m.dated_memberships, 0),
       coalesce(t.trade_agreements, 0), coalesce(t.bilateral_trade_agreements, 0),
       coalesce(t.official_trade_agreements, 0), coalesce(t.trade_relations, 0), coalesce(t.framework, 0),
       coalesce(t.investment, 0), coalesce(t.official_investment, 0)
FROM countries c LEFT JOIN m USING (code) LEFT JOIN t USING (code)
WHERE c.code_status = 'official_iso3166_1'
ORDER BY c.code
"""

_COUNTRY_FIELDS = (
    "code",
    "name",
    "un_member",
    "subregion",
    "memberships",
    "small_bloc_memberships",
    "dated_memberships",
    "trade_agreements",
    "bilateral_trade_agreements",
    "official_trade_agreements",
    "trade_relations",
    "framework",
    "investment",
    "official_investment",
)

_JOINED_SQL = f"""
WITH per_bloc AS (
  SELECT intblock_id, count(*) AS n, count(joined) AS dated, count(DISTINCT country_code) AS size
  FROM current_memberships WHERE include_type = 'country' GROUP BY 1
)
SELECT count(*) AS blocs,
       count(*) FILTER (WHERE dated = 0) AS blocs_without_dates,
       sum(n) AS memberships,
       sum(dated) AS dated,
       coalesce(sum(n) FILTER (WHERE size >= {LARGE_BLOC_MIN}), 0) AS large_memberships,
       coalesce(sum(dated) FILTER (WHERE size >= {LARGE_BLOC_MIN}), 0) AS large_dated,
       coalesce(sum(n) FILTER (WHERE size <= {MID_BLOC_MAX}), 0) AS mid_memberships,
       coalesce(sum(dated) FILTER (WHERE size <= {MID_BLOC_MAX}), 0) AS mid_dated
FROM per_bloc
"""

_AGREEMENTS_SQL = """
SELECT count(*) FILTER (WHERE agreement_type = 'fta') AS fta,
       count(*) FILTER (WHERE agreement_type = 'fta' AND verification = 'official') AS fta_official,
       count(*) FILTER (WHERE agreement_type = 'fta' AND signed IS NOT NULL) AS fta_signed,
       count(*) FILTER (WHERE agreement_type = 'investment') AS investment,
       count(*) FILTER (WHERE agreement_type = 'investment' AND verification = 'official') AS investment_official,
       count(*) FILTER (WHERE agreement_type NOT IN ('investment', 'trade_relations')) AS linkable,
       count(*) FILTER (WHERE agreement_type NOT IN ('investment', 'trade_relations')
         AND wikidata_id IS NOT NULL) AS linkable_wikidata
FROM trade_agreements
"""


def _share(part: int, total: int) -> float:
    return round(part / total, 4) if total else 0.0


def country_rows(con: Any) -> list[dict[str, Any]]:
    """One row per ISO 3166-1 country: memberships and the agreements it is a direct party to."""
    rows = []
    for values in con.execute(_COUNTRIES_SQL).fetchall():
        row = dict(zip(_COUNTRY_FIELDS, values, strict=True))
        row["un_member"] = bool(row["un_member"])
        row["joined_share"] = _share(row["dated_memberships"], row["memberships"])
        rows.append(row)
    return rows


def dataset_metrics(con: Any, rows: list[dict[str, Any]]) -> dict[str, Any]:
    """The roadmap's target metrics that the build can answer."""
    joined = dict(
        zip(
            (
                "blocs",
                "blocs_without_dates",
                "memberships",
                "dated",
                "large_memberships",
                "large_dated",
                "mid_memberships",
                "mid_dated",
            ),
            (int(value or 0) for value in con.execute(_JOINED_SQL).fetchone()),
            strict=True,
        )
    )
    agreements = dict(
        zip(
            (
                "fta",
                "fta_official",
                "fta_signed",
                "investment",
                "investment_official",
                "linkable",
                "linkable_wikidata",
            ),
            (int(value or 0) for value in con.execute(_AGREEMENTS_SQL).fetchone()),
            strict=True,
        )
    )
    return {
        "memberships": joined["memberships"],
        "joined_share": _share(joined["dated"], joined["memberships"]),
        "joined_share_blocs_over_120": _share(joined["large_dated"], joined["large_memberships"]),
        "joined_share_blocs_up_to_60": _share(joined["mid_dated"], joined["mid_memberships"]),
        "blocs": joined["blocs"],
        "blocs_without_dates": joined["blocs_without_dates"],
        "investment_official_share": _share(agreements["investment_official"], agreements["investment"]),
        "fta_official_share": _share(agreements["fta_official"], agreements["fta"]),
        "fta_signed_share": _share(agreements["fta_signed"], agreements["fta"]),
        "trade_agreement_wikidata_share": _share(agreements["linkable_wikidata"], agreements["linkable"]),
        "countries_with_trade_relations": sum(1 for row in rows if row["trade_relations"] >= TRADE_RELATIONS_MIN),
    }


def un_member_summary(rows: list[dict[str, Any]], lowest: int = 10) -> dict[str, Any]:
    """Medians over UN member states and the countries with the least recorded about them."""
    members = [row for row in rows if row["un_member"]]

    def bottom(key: str) -> list[dict[str, Any]]:
        ranked = sorted(members, key=lambda row: (row[key], row["code"]))[:lowest]
        return [{"code": row["code"], key: row[key]} for row in ranked]

    def middle(key: str) -> float:
        return float(median(row[key] for row in members)) if members else 0.0

    return {
        "countries": len(members),
        "median_memberships": middle("memberships"),
        "median_small_bloc_memberships": middle("small_bloc_memberships"),
        "median_trade_agreements": middle("trade_agreements"),
        "without_bilateral_trade_agreements": sum(1 for row in members if not row["bilateral_trade_agreements"]),
        "lowest_memberships": bottom("memberships"),
        "lowest_small_bloc_memberships": bottom("small_bloc_memberships"),
        "lowest_joined_share": bottom("joined_share"),
        "lowest_trade_agreements": bottom("trade_agreements"),
    }


def data_version(con: Any) -> str | None:
    """The data version recorded in the build's ``_meta`` table."""
    row = con.execute("SELECT version FROM _meta LIMIT 1").fetchone()
    return str(row[0]) if row and row[0] is not None else None


def coverage_report(con: Any) -> dict[str, Any]:
    """The whole report: dataset metrics, the UN member summary and the per-country rows."""
    rows = country_rows(con)
    return {
        "data_version": data_version(con),
        "metrics": dataset_metrics(con, rows),
        "un_members": un_member_summary(rows),
        "countries": rows,
    }


def _ranked(items: list[dict[str, Any]], key: str, *, percent: bool = False) -> str:
    return ", ".join(f"{item['code']} {item[key]:.0%}" if percent else f"{item['code']} {item[key]}" for item in items)


def coverage_markdown(report: dict[str, Any]) -> str:
    """The report without the per-country rows, as Markdown (CI job summaries)."""
    metrics, members = report["metrics"], report["un_members"]
    version = f" (data {report['data_version']})" if report.get("data_version") else ""
    lines = [
        f"### Country coverage{version}",
        "",
        "| Metric | Value |",
        "|---|---|",
        f"| Memberships with `joined` | {metrics['joined_share']:.1%} of {metrics['memberships']} |",
        f"| Memberships with `joined`, blocs of more than {LARGE_BLOC_MIN - 1} members | "
        f"{metrics['joined_share_blocs_over_120']:.1%} |",
        f"| Memberships with `joined`, blocs of up to {MID_BLOC_MAX} members | "
        f"{metrics['joined_share_blocs_up_to_60']:.1%} |",
        f"| Blocs with no dated membership | {metrics['blocs_without_dates']} of {metrics['blocs']} |",
        f"| `investment` records with `verification: official` | {metrics['investment_official_share']:.1%} |",
        f"| `fta` records with `verification: official` | {metrics['fta_official_share']:.1%} |",
        f"| `fta` records with `signed` | {metrics['fta_signed_share']:.1%} |",
        f"| Countries party to {TRADE_RELATIONS_MIN} or more `trade_relations` records | "
        f"{metrics['countries_with_trade_relations']} |",
        f"| Trade agreement records with `wikidata_id` (not `investment`, not `trade_relations`) | "
        f"{metrics['trade_agreement_wikidata_share']:.1%} |",
        "",
        f"UN member states ({members['countries']}): median {members['median_memberships']:g} memberships, "
        f"{members['median_small_bloc_memberships']:g} in blocs of up to {SMALL_BLOC_MAX} members, "
        f"{members['median_trade_agreements']:g} trade agreements as direct party; "
        f"{members['without_bilateral_trade_agreements']} have no bilateral trade agreement record.",
        "",
        f"- Fewest memberships: {_ranked(members['lowest_memberships'], 'memberships')}",
        f"- Fewest memberships in blocs of up to {SMALL_BLOC_MAX} members: "
        f"{_ranked(members['lowest_small_bloc_memberships'], 'small_bloc_memberships')}",
        f"- Lowest share of memberships with `joined`: "
        f"{_ranked(members['lowest_joined_share'], 'joined_share', percent=True)}",
        f"- Fewest trade agreements as direct party: {_ranked(members['lowest_trade_agreements'], 'trade_agreements')}",
    ]
    return "\n".join(lines) + "\n"
