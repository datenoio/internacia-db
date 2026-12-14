### Added

- `scripts/country_coverage_report.py` reads the built DuckDB file and reports, per country, its
  current intblock memberships, those in blocs of at most 25 members, the share with a `joined`
  date, and the agreements it is a direct party to (trade, bilateral, `trade_relations`,
  `framework`, `investment`, and how many are `verification: official`). `--markdown` prints a
  summary with dataset metrics, which pull request CI adds to the job summary. The report is
  advisory and fails no check.
- `docs/data-quality-roadmap.md`: a per-country baseline of bloc and trade agreement coverage and
  a staged plan with target metrics.
