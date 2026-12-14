# Change: Country coverage report

## Why

`docs/data-quality-roadmap.md` measured, per country, how much the build holds about its blocs
and trade agreements: every UN member state has at least 146 memberships, but 48% of memberships
have a `joined` date, sub-Saharan countries have almost no bilateral trade agreement records, and
96% of investment treaty records rest on a catalogue alone. The figures were computed by hand
with DuckDB queries. Stage 0 of the roadmap asks for them to be tracked, so that later walks can
show their effect and a regression is visible in review.

The maintainer asked on 2026-12-10 to continue with the roadmap after it was committed; this is
its first step.

## What Changes

- **New module `internacia_builder/coverage.py`** and **script
  `scripts/country_coverage_report.py`**. The script reads the built DuckDB file
  (`INTERNACIA_DATASETS_DIR`, else `data/datasets`) and prints JSON with one row per ISO 3166-1
  country: current memberships, memberships in blocs of at most 25 members, memberships with a
  `joined` date, and the agreements the country is a direct party to (trade, bilateral trade,
  `trade_relations`, `framework`, `investment`, and how many are `verification: official`).
- **Dataset metrics** in the same report, matching the roadmap's target table: share of
  memberships with `joined` (overall, in blocs of more than 120 members and in blocs of up to 60),
  blocs with no dated membership, share of `official` `investment` and `fta` records, share of
  `fta` records with `signed`, countries party to 15 or more `trade_relations` records, and the
  share of trade agreement records with a `wikidata_id`.
- **`--markdown`** prints the metrics and the UN member states with the lowest values. Pull
  request CI appends it to the job summary, next to the `last_verified` KPI.
- **Advisory only.** The report fails no check and sets no threshold. A low value can be a fact
  about the country and not a gap in the data.

## Impact

- Affected specs: `dev-tooling` (country coverage report).
- Affected code: `internacia_builder/coverage.py`, `scripts/country_coverage_report.py`,
  `tests/test_coverage.py`, `.github/workflows/validate.yml`.
- Affected docs: `docs/data-quality-roadmap.md`, `docs/architecture.md`.
- Consumers: no export changes. The report is not a release asset.
